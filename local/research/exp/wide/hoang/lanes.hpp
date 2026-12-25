// Mode 40, inside Solver. Drafts come from the planner in laneplan.hpp. A lane moves as one
// rigid block, so the interlocked lattice inside keeps its exact offsets. The regular beam
// fills voids and the front with the remaining pieces. Local search changes lane order,
// piece counts and direction. From 40% of the time on, the drafts of the best plans are
// repaired piece by piece (patch.hpp) and race each other. Only saveFit() output leaves.
struct LaneRun {
  vector<Pose> seq;
  double h = 0;
  int cnt = 0;
  bool fix = false; // joined across sections, must keep its place in the width
};
using LaneSection = vector<LaneRun>;
using LanePlan = vector<LaneSection>;

struct LaneSearch {
  LaneSearch(Solver &solver, int n) : s(solver), target(n) {}
  Solver &s;
  int target, total = 0;
  double slack = .32, small = inf;
  vector<int> demand;
  vector<vector<Item>> extra;
  vector<double> reach; // longest extent of each type
  mt19937 rng{4051};
  // Tiny types rarely decide the length. Search without them and add them only to
  // drafts that are short enough for the exact repair.
  double tiny = 0, skim = 0, span = 130;
  struct Pending {
    Branch b;
    vector<int> need;
    bool ready = false;
  };
  int evals = 0, cut = 0;
  // Profiles depend on the type, the angle and the offset inside a strip. Quantise
  // that offset to dy / 8, the exact repair absorbs the difference.
  struct Key {
    int id, sub;
    double a;
    bool operator<(const Key &o) const { return tie(id, sub, a) < tie(o.id, o.sub, o.a); }
  };
  map<Key, Profile> cache;
  map<Key, double> lift;
  const Profile &marks(int id, double a, int sub) {
    Key k{id, sub, a};
    auto it = cache.find(k);
    if (it == cache.end())
      it = cache.emplace(k, Profile(id, s.shapes[id], a, false, sub * dy / 8, false, true)).first;
    return it->second;
  }
  const Profile &chord(int id, double a, double &up) {
    Key k{id, -1, a};
    auto it = cache.find(k);
    if (it == cache.end()) {
      Profile f(id, s.shapes[id], a, false);
      double lower = f.y;
      if (f.size())
        sampleChords(f, s.shapes[id], slack);
      lift[k] = lower - f.y;
      it = cache.emplace(k, std::move(f)).first;
    }
    up = lift[k];
    return it->second;
  }
  struct Box {
    double w, h;
  };
  Box box(const Pose &b) const {
    double x0 = inf, y0 = inf, x1 = -inf, y1 = -inf, c = cos(b.a), t = sin(b.a);
    for (auto &q : s.shapes[b.id].v) {
      double x = c * q.x - t * q.y, y = t * q.x + c * q.y;
      x0 = min(x0, x), x1 = max(x1, x), y0 = min(y0, y), y1 = max(y1, y);
    }
    return {x1 - x0 + 2 * R, y1 - y0 + 2 * R};
  }

  // Lay the lanes, then complete the kits. Returns the length of the full draft.
  double build(const LanePlan &plan, int variant, Pending &out, double stop = inf) {
    ++evals;
    Branch seed;
    seed.rows.resize(H);
    seed.starts.assign(H + 1, -1);
    seed.ends.assign(H + 1, -1);
    seed.plan.n = target;
    vector<int> need = demand;
    vector<double> front(H, 0.);
    for (auto &sec : plan) {
      double base = 0;
      for (auto &lane : sec) {
        double shift = -inf;
        vector<int> take(need.size());
        vector<Pose> use;
        for (int k = 0; k < min(lane.cnt, int(lane.seq.size())); ++k) {
          Pose b = lane.seq[k];
          if (take[b.id] >= need[b.id])
            continue;
          take[b.id]++;
          b.y += base;
          double up;
          const Profile &f = chord(b.id, b.a, up);
          if (!f.size())
            continue;
          int n = f.size(), row = int(lround((b.y + up) / dy));
          int skip = n > 8 ? 1 : 0;
          for (int j = skip; j < n - skip; ++j)
            if (row + j >= 0 && row + j < H)
              shift = max(shift, front[row + j] - f.l[j] - b.x);
          use.push_back(b);
        }
        base += lane.h;
        for (auto &b : use) {
          double x = b.x + shift, y = clamp(b.y, 0., W);
          int at = int(lround(8 * y / dy)), row = at / 8;
          const Profile *pf = &marks(b.id, b.a, at % 8);
          if (!pf->size() || x + pf->w > 1.03 * L)
            continue;
          if (row + pf->size() > H) {
            // Rounding can push the last lane over the edge by part of a strip.
            pf = &marks(b.id, b.a, 0);
            row = H - pf->size();
            if (row < 0)
              continue;
          }
          const Profile &f = *pf;
          for (int j = 0; j < f.size(); ++j)
            seed.rows[row + j].mark(x + f.l[j], x + f.r[j]);
          seed.starts[row] = seed.ends[row + f.size()] = b.id;
          seed.plan.poses.push_back({b.id, f.a, x + f.x - R, row * dy + f.y - R});
          seed.plan.used = max(seed.plan.used, x + f.w);
          need[b.id]--;
        }
      }
      for (int j = 0; j < H; ++j)
        front[j] = seed.rows[j].end;
    }
    if (seed.plan.used > stop) {
      ++cut;
      return max(seed.plan.used, 1.03 * L);
    }
    double used = fill(seed, need, variant, stop, false);
    if (used < 1.06 * L)
      out = {std::move(seed), std::move(need), true};
    return used;
  }

  // Add the missing pieces, largest type first. The length never shrinks, so a draft
  // that is already too long can stop before the slow search for small voids.
  double fill(Branch &seed, vector<int> &need, int variant, double stop, bool all) {
    for (int id : s.order) {
      if (!need[id] || (!all && s.shapes[id].area < tiny && reach[id] < span))
        continue;
      Branch best;
      double rank = inf;
      auto &group = s.singles[id];
      const size_t plain = group.size();
      if (all || s.shapes[id].area < skim)
        group.insert(group.end(), extra[id].begin(), extra[id].end());
      // The voids of a branch are the same for every policy. Fill them once.
      Branch voids = seed;
      const size_t before = voids.plan.poses.size();
      voids.plan = s.place(target, id, Policy{{id}}, voids, demand[id] - need[id], 1);
      if (!voids.plan.n)
        break;
      const int inside = int(voids.plan.poses.size() - before);
      for (int t = 0; t < (all ? 3 : 2) && !expired(); ++t) {
        Policy p{{id}};
        if (t || variant) {
          p.cavity = 50 + rng() % 250;
          p.join = (rng() % 65) * .01;
          p.width = .18 + (rng() % 130) * .01;
          p.bias = rng() % 7;
        }
        Branch c = voids;
        if (inside < need[id])
          c.plan = s.place(target, id, p, c, demand[id] - need[id] + inside, 2);
        if (!c.plan.n)
          continue;
        // Extra rotations are for voids. On the front they only add ragged edges.
        double value = s.skyline(c, small) + (id == s.order.back() ? 50 * c.plan.used : 0);
        if (value < rank)
          rank = value, best = std::move(c);
        if (t == 0 && best.plan.used <= seed.plan.used + 1e-6)
          break;
      }
      group.erase(group.begin() + plain, group.end());
      if (rank >= inf)
        return 1.09 * L;
      seed = std::move(best);
      need[id] = 0;
      if (seed.plan.used > stop) {
        ++cut;
        return max(seed.plan.used, 1.03 * L);
      }
    }
    return seed.plan.used;
  }

  void turn(LaneRun &lane) const {
    double end = 0;
    for (auto &b : lane.seq)
      end = max(end, b.x + box(b).w);
    for (auto &b : lane.seq) {
      Box z = box(b);
      b = {b.id, b.a + pi, end - b.x - z.w, lane.h - b.y - z.h};
    }
    sort(lane.seq.begin(), lane.seq.end(),
         [](auto &a, auto &b) { return a.x < b.x; });
    double low = lane.seq.empty() ? 0 : lane.seq[0].x;
    for (auto &b : lane.seq)
      b.x -= low;
  }
};

#include "patch.hpp"
#include "tune.hpp"
#include "floor.hpp"

// Turn section proposals into many integer drafts: order of sections and lanes, and
// the number of pieces per lane vary. Small types may stay out of the lanes.
vector<TunePlan> planLanes(const vector<int> &demand, mt19937 &rng, double budget,
                           bool debug, pair<double, double> reuse, bool join, bool tie, unique_ptr<Tuner> &tuner) {
  const double first = chrono::duration<double>(deadline - Clock::now()).count();
  double largest = 0;
  for (auto &s : shapes)
    largest = max(largest, s.area);
  vector<LaneKind> all;
  cell = .6;
  for (int i = 0; i < int(shapes.size()); ++i)
    if (shapes[i].area >= .035 * largest)
      for (auto &v : laneKinds(i, .5))
        all.push_back(v);
  if (tie) {
    vector<int> use;
    Vec need, price;
    for (int i = 0; i < int(shapes.size()); ++i)
      if (any_of(all.begin(), all.end(), [&](auto &v) { return v.id == i; }))
        use.push_back(i), need.push_back(demand[i]);
    laneStacks(all, use, need, 2500, reuse.first, &price);
    if (!price.empty())
      tieLanes(all, price, knob("TIE_SEC", min(1.5, .05 * budget)), 2500, reuse.first);
    if (debug)
      cerr << "plan ties " << count_if(all.begin(), all.end(), [](auto &v) { return v.kind == 't'; }) << "\n";
  }
  tuner = make_unique<Tuner>(*this, all, demand);
  // The planner always gets a share of the time that the lane kinds left over.
  const double until = min(.8 * budget, .85 * chrono::duration<double>(deadline - Clock::now()).count());
  vector<Proposal> found;
  // Matched seams lose less cloth than ragged ones, but which of the two a plan gets is not
  // known yet. Plan for both and let the outlines decide in tunePlans().
  vector<vector<Stack>> store(8);
  deque<Stack> fresh;
  int slot = 0;
  vector<Proposal> group[2];
  Vec lps;
  for (int g = 0; g < 2; ++g)
    for (double limit : {.10, .035})
      for (double typical : {2500., 1300.}) {
        const double lost = g ? reuse.second : reuse.first;
        vector<int> use;
        Vec need;
        double free = 0;
        for (int i = 0; i < int(shapes.size()); ++i)
          if (shapes[i].area >= limit * largest &&
              any_of(all.begin(), all.end(), [&](auto &v) { return v.id == i; })) {
            use.push_back(i);
            need.push_back(demand[i]);
          } else
            free += shapes[i].area * demand[i];
        auto &stacks = store[slot++];
        stacks = laneStacks(all, use, need, typical, lost);
        lps.push_back(relaxed + .35 * free / W);
        for (auto &p : laneProposals(stacks, use, need, .74, until, all, lost, fresh, 60, join)) {
          p.cost += .35 * free / W; // most of the small pieces fit in voids
          group[g].push_back(std::move(p));
        }
      }
  for (auto &g : group)
    stable_sort(g.begin(), g.end(), [](auto &a, auto &b) { return a.cost < b.cost; });
  for (size_t q = 0; q < max(group[0].size(), group[1].size()); ++q)
    for (auto &g : group)
      if (q < g.size())
        found.push_back(std::move(g[q]));
  if (debug)
    cerr << "plan kinds " << all.size() << " proposals " << found.size() << " best "
         << (found.empty() ? 0 : found[0].cost) << " sections "
         << (found.empty() ? 0 : found[0].parts.size()) << " t "
         << first - chrono::duration<double>(deadline - Clock::now()).count() << "\n";
  if (debug && knob("LPONLY", 0)) {
    map<char, int> n;
    if (!found.empty())
      for (auto &part : found[0].parts)
        for (auto [k, c] : part.stack->lanes)
          n[all[k].kind] += c, n['o'] += all[k].kind == 't' && (all[ties[k].a].kind == 't' || all[ties[k].a].only || all[ties[k].b].only);
    for (double x : lps)
      cerr << "relaxed " << x << "\n";
    cerr << "LP " << (found.empty() ? 9999 : found[0].cost) << " tied " << n['t'] << " ragged " << n['o'] << " kinds " << all.size() << "\n";
    if (knob("LPONLY", 0) == 2)
      exit(0);
  }
  // Free floor plans start from the section plans. They are the only ones for kits with so
  // many types that no choice of four sections matches.
  vector<TunePlan> open;
  {
    const double share = (found.empty() ? .25 : .12) * budget;
    vector<vector<FloorBlock>> seeds;
    for (size_t q = 0; q < found.size() && q < 150; ++q) {
      vector<FloorBlock> blocks;
      for (auto &part : found[q].parts)
        for (auto [k, c] : part.stack->lanes) {
          const int n = int(lround(all[k].rate * part.length - all[k].lost * found[q].reuse));
          for (int i = 0; i < c && n > 0; ++i)
            blocks.push_back({k, n});
        }
      seeds.push_back(std::move(blocks));
    }
    vector<pair<double, TunePlan>> both;
    for (double limit : {.10, .035}) {
      double free = 0;
      for (int i = 0; i < int(shapes.size()); ++i)
        if (shapes[i].area < limit * largest)
          free += shapes[i].area * demand[i];
      auto set = floorPlans(all, demand, limit, share / 2, rng, debug, seeds);
      for (size_t j = 0; j < min(size_t(60), set.size()); ++j)
        both.push_back({set[j].cost + .35 * free / W, floorDraft(all, set[j])});
    }
    stable_sort(both.begin(), both.end(), [](auto &a, auto &b) { return a.first < b.first; });
    if (debug)
      cerr << "floor plans " << both.size() << " best " << (both.empty() ? 0 : both[0].first) << "\n";
    for (auto &b : both)
      open.push_back(std::move(b.second));
  }
  vector<TunePlan> out;
  for (int r = 0; r < 160 && !found.empty(); ++r) {
    int pick = r;
    if (r >= min(60, int(found.size())))
      pick = min(int(found.size()) - 1, int(-6. * log((rng() % 9999 + 1) / 1e4)));
    auto parts = found[pick].parts;
    vector<const Stack *> view;
    for (auto &q : parts)
      view.push_back(q.stack);
    auto links = join ? linkLanes(view) : LaneLinks{};
    const bool joined = !links.through.empty() ||
                        any_of(links.link.begin(), links.link.end(), [](auto &x) { return !x.empty(); });
    if (!joined)
      shuffle(parts.begin(), parts.end(), rng);
    else if (rng() % 2) {
      reverse(parts.begin(), parts.end());
      view.clear();
      for (auto &q : parts)
        view.push_back(q.stack);
      links = linkLanes(view);
    }
    vector<int> rank(shapes.size());
    iota(rank.begin(), rank.end(), 0);
    shuffle(rank.begin(), rank.end(), rng);
    vector<double> stretch;
    for (auto &q : parts)
      stretch.push_back(q.length * (.975 + .045 * (rng() % 1000) / 1000.) + 10);
    auto makeRun = [&](int k, double length) {
      TuneLane lane;
      lane.h = all[k].h;
      lane.kind = k;
      for (auto &b : tuner->poses(k)) {
        if (b.x > length)
          break;
        lane.cnt += b.x + (all[k].kind == 'r' ? all[k].bx : all[k].by) <= length;
      }
      return lane;
    };
    TunePlan plan;
    const int width = int(floor(W + 1e-6));
    for (size_t j = 0; j < parts.size(); ++j) {
      // Joined lanes keep one height range in both sections: lanes along the whole sheet
      // and links with an even number at the bottom, links with an odd number at the top.
      map<int, int> rest;
      for (auto [k, c] : parts[j].stack->lanes)
        rest[k] += c;
      vector<TuneLane> bottom, top, sec;
      double total = 0;
      auto put = [&](vector<TuneLane> &to, const map<int, int> &lanes, bool starts, double length) {
        for (auto [k, c] : lanes) {
          rest[k] -= c;
          for (int i = 0; i < c; ++i) {
            TuneLane lane;
            if (starts)
              lane = makeRun(k, length);
            lane.h = all[k].h;
            lane.fix = true;
            to.push_back(lane);
          }
        }
      };
      put(bottom, links.through, j == 0, accumulate(stretch.begin(), stretch.end(), 0.));
      if (j > 0 && joined)
        put((j - 1) % 2 ? top : bottom, links.link[j - 1], false, 0);
      if (j + 1 < parts.size() && joined)
        put(j % 2 ? top : bottom, links.link[j], true, stretch[j] + stretch[j + 1]);
      for (auto [k, c] : rest) {
        if (c < 1)
          continue;
        const TuneLane lane = makeRun(k, stretch[j]);
        for (int i = 0; i < c; ++i)
          sec.push_back(lane);
      }
      auto key = [&](const TuneLane &l) { return l.kind < 0 ? 0 : rank[all[l.kind].id]; };
      stable_sort(sec.begin(), sec.end(), [&](auto &a, auto &b) { return key(a) < key(b); });
      if (rng() % 4 == 0)
        reverse(sec.begin(), sec.end());
      sec.insert(sec.begin(), bottom.begin(), bottom.end());
      if (!top.empty()) {
        for (auto *group : {&sec, &top})
          for (auto &l : *group)
            total += l.h;
        TuneLane spacer;
        spacer.h = max(0., width - total);
        spacer.fix = true;
        sec.push_back(spacer);
        sec.insert(sec.end(), top.begin(), top.end());
      }
      plan.push_back(std::move(sec));
    }
    out.push_back(std::move(plan));
  }
  if (!out.empty()) {
    auto seeds = out;
    seeds.resize(min(size_t(64), seeds.size()));
    auto mixed = tunePlans(*tuner, std::move(seeds), .15 * budget, rng, debug);
    for (size_t k = 0; k < out.size() && mixed.size() < 90; ++k)
      mixed.push_back(std::move(out[k]));
    out = std::move(mixed);
  }
  // Alternate the two kinds of plans, the time for first drafts may run out.
  vector<TunePlan> turns;
  for (size_t a = 0, b = 0; a < open.size() || b < out.size();) {
    for (int k = 0; k < 2 && b < out.size(); ++k)
      turns.push_back(std::move(out[b++]));
    if (a < open.size())
      turns.push_back(std::move(open[a++]));
  }
  return turns;
}

Layout laneDrafts(int target, int rounds) {
  if (!targetOnly || !locked.empty() || !warm.empty() || target < 1)
    return {};
  LaneSearch z{*this, target};
  for (auto &sh : shapes) {
    if (sh.radius || sh.v.size() < 3)
      return {};
    z.demand.push_back(target * sh.count);
    z.total += z.demand.back();
  }
  const auto begin = Clock::now();
  const double budget = chrono::duration<double>(deadline - begin).count();
  auto spent = [&] { return chrono::duration<double>(Clock::now() - begin).count(); };
#ifdef SEAMNEST_RESEARCH
  const bool debug = getenv("SEAMNEST_LANE_DEBUG");
#else
  const bool debug = getenv("SEAMNEST_LANE_DEBUG");
#endif
  // How much of the ragged lane ends stays empty differs from sheet to sheet, and so does
  // the use of lanes that run on through the seams or of tied lanes. Every worker assumes
  // something else.
  struct Style {
    pair<double, double> reuse;
    bool join, tie;
  };
  constexpr Style styles[]{{{.1, .25}, true, false}, {{.2, .35}, false, false}, {{.1, .25}, true, true},
                           {{0., .2}, false, false}, {{.1, .25}, false, true}, {{.2, .4}, true, false}};
  const Style style = styles[max(0, rounds - 1) % 6];
  unique_ptr<Tuner> tuner;
  const auto plans = planLanes(z.demand, z.rng, budget, debug, style.reuse, style.join, style.tie, tuner);
  double largest = 0;
  for (auto &sh : shapes)
    largest = max(largest, sh.area);
  mode = 23;
  prepare();
  densify();
  chords(z.slack);
  // Voids of a lattice are slanted wedges. Offer more rotations to the smaller types,
  // the search tries them in this order and stops at the first void that fits.
  for (auto &sh : shapes) {
    double far = 0;
    for (auto &a : sh.v)
      for (auto &b : sh.v)
        far = max(far, hypot(a.x - b.x, a.y - b.y));
    z.reach.push_back(far);
  }
  z.extra.resize(shapes.size());
  for (int id : order) {
    if (shapes[id].area > .16 * largest)
      continue;
    vector<double> base;
    for (auto &item : singles[id])
      base.push_back(item.p.a);
    for (double tilt : {.07, -.07, .14, -.14, .24, -.24, .4, -.4, .6, -.6})
      for (double a : base) {
        Profile f(id, shapes[id], a + tilt, false, 0, false, true);
        if (!f.size() || f.size() > H)
          continue;
        sampleChords(f, shapes[id], z.slack);
        z.extra[id].push_back({f, {{id, f.a, f.x, f.y}}});
      }
  }
  z.rng.seed(4051 + H + rounds);
  for (int id : order) {
    if (singles[id].empty())
      return {};
    for (auto &s : singles[id])
      z.small = min(z.small, min(s.p.w, s.p.h));
  }
  struct Chain {
    TunePlan plan, bestPlan;
    double cur, best;
    LaneSearch::Pending top; // draft of the best plan
  };
  // A draft under local repair.
  struct Racer {
    TunePlan plan;
    unique_ptr<Patch> patch;
    vector<int> need;
    double draft, low, time = 0;
  };
  struct Draft {
    double used;
    LaneSearch::Pending v;
    bool tried;
  };
  z.tiny = z.skim = min(2600., .06 * largest);
  const double SMALL = knob("SMALL", 0), LARGE = knob("LARGE", 1500), COVER = knob("COVER", -60);
  if (SMALL > 0)
    z.tiny = SMALL * largest, z.span = inf;
  mt19937 seat(977);
  vector<Draft> pool;
  vector<Chain> chains;
  Layout failed;
  double shortest = inf, fitTime = 0;
  auto keep = [&](double used, LaneSearch::Pending &&v) {
    shortest = min(shortest, used);
    if (used > L + 150 || !v.ready)
      return;
    if (any_of(pool.begin(), pool.end(), [&](auto &d) { return abs(d.used - used) < .3; }))
      return;
    pool.push_back({used, std::move(v), false});
    sort(pool.begin(), pool.end(), [](auto &a, auto &b) { return a.used < b.used; });
    if (pool.size() > 40)
      pool.pop_back();
  };
  // Repair the shortest untried draft. Spend at most a third of the time here
  // until the end, a slightly shorter draft is usually much easier to close.
  struct Close {
    double loss;
    RepairFit fit;
    Layout v;
    int visits;
  };
  vector<Close> close;
  unsigned shake = 731;
  auto retry = [&](int steps) -> bool {
    auto it = min_element(close.begin(), close.end(), [](auto &a, auto &b) {
      return a.loss * (1 + .5 * a.visits) < b.loss * (1 + .5 * b.visits);
    });
    double t = spent(), before = it->loss;
    it->visits++;
    RepairFit fit = it->fit;
    Layout v = it->v, r = untangle(fit, v, it->loss, steps, shake += 97);
    fitTime += spent() - t;
    if (r.n) {
      failed = r;
      return true;
    }
    if (fit.total < it->loss) {
      it->loss = fit.total;
      it->fit = std::move(fit);
    }
    if (debug)
      cerr << "again loss " << before << " -> " << it->loss << " t " << spent() << "\n";
    return false;
  };
  int strikes = 0;
  auto repair = [&](int steps) -> bool {
    for (auto &d : pool) {
      if (d.tried)
        continue;
      d.tried = true;
      double t = spent();
      // Squeeze the large pieces alone, then seat the small ones in the voids that are left.
      const bool later = SMALL > 0 && any_of(d.v.need.begin(), d.v.need.end(), [](int k) { return k > 0; });
      const vector<int> need = d.v.need;
      double full = later ? d.used : z.fill(d.v.b, d.v.need, 0, L + 160, true);
      Layout v = std::move(d.v.b.plan);
      d.v = {};
      // Tiny pieces left out of the search cost real length on this sheet.
      strikes += full > max(L, d.used) + 12;
      if (!later && (full > L + 160 || int(v.poses.size()) != z.total)) {
        if (debug)
          cerr << "fit used " << d.used << " tiny pieces need " << full << "\n";
        return false;
      }
      auto fit = startFit(v);
      double loss = smooth(fit, v, 18), first = loss;
      if (later) {
        const double alone = loss, from = spent();
        double missing = 0;
        int stuck = -1, seated = loss < LARGE ? insertSmall(fit, v, need, seat, missing, stuck, COVER) : -2;
        if (seated >= 0)
          loss = smooth(fit, v, 18);
        if (debug)
          cerr << "seat used " << d.used << " alone " << alone << " seated " << seated << "/" << accumulate(need.begin(), need.end(), 0)
               << " left " << missing << " stuck " << stuck << " loss " << loss << " in " << spent() - from << "\n";
        if (seated < 0 || int(v.poses.size()) != z.total) {
          fitTime += spent() - t;
          return false;
        }
      }
      if (loss > 0 && loss < 1500) {
        Layout r = untangle(fit, v, loss, steps);
        if (r.n)
          v = r, loss = 0;
      }
      fitTime += spent() - t;
      if (loss && fit.total > 0 && fit.total < 220) {
        close.push_back({fit.total, fit, v, 0});
        sort(close.begin(), close.end(), [](auto &a, auto &b) { return a.loss < b.loss; });
        if (close.size() > 4)
          close.pop_back();
      }
      if (debug)
        cerr << "fit left " << (loss ? fit.total : 0) << " used " << d.used << " full " << full << " loss " << first << " -> "
             << (loss ? "no" : "OK") << " t " << spent() << "\n";
      if (!loss) {
        failed = v;
        return true;
      }
      return false;
    }
    return false;
  };
  auto done = [&]() {
    failed.n = target;
    failed.repairs = z.evals;
    if (debug)
      cerr << "evals " << z.evals << " cut " << z.cut << " best " << shortest << "\n";
    return failed;
  };
  const double lastStart = max(.4 * budget, spent() + .15 * budget);
  for (auto &p : plans) {
    if (p.empty() || expired() || spent() > lastStart)
      break;
    LaneSearch::Pending v;
    double used = z.build(tuner->lanes(p), 0, v, L * 1.09);
    chains.push_back({p, p, used, used, v});
    keep(used, std::move(v));
  }
  if (chains.empty())
    return failed;
  sort(chains.begin(), chains.end(), [](auto &a, auto &b) { return a.best < b.best; });
  if (debug)
    cerr << "start " << chains.size() << " plans, best " << chains[0].best << " t " << spent() << "\n";
  if (chains.size() > 8)
    chains.resize(8);
  const Patch::Stock stock(z);
  vector<Racer> racers;
  auto enter = [&](const TunePlan &plan, double used, const LaneSearch::Pending &v) {
    return Racer{plan, make_unique<Patch>(z, stock, v.b, unsigned(z.rng())), v.need, used, used};
  };
  // Length a racer should reach: what it has now minus what repair still wins on average
  // after that many seconds. Measured on training sheets.
  auto score = [](const Racer &c) {
    constexpr double at[]{.25, .5, 1, 2, 4, 8, 16, 32}, left[]{70, 55, 39, 23, 11, 0, -8, -15};
    if (c.time <= at[0])
      return c.low - 132 + (132 - left[0]) * c.time / at[0];
    for (int i = 1; i < 8; ++i)
      if (c.time <= at[i])
        return c.low - left[i - 1] - (left[i] - left[i - 1]) * log2(c.time / at[i - 1]);
    return c.low - left[7];
  };
  auto rank = [&] {
    sort(racers.begin(), racers.end(), [&](auto &a, auto &b) { return score(a) < score(b); });
  };
  auto run = [&](Racer &c, double until) {
    const double from = spent() - c.time;
    while (spent() - from < until && !expired())
      if (c.patch->work(20)) {
        c.low = c.patch->far();
        keep(c.low, {c.patch->branch(target), c.need, true});
        c.patch->begin();
      }
    c.time = spent() - from;
  };
  // One turn of the race. New plans come from the leaders and have to keep up from the start.
  constexpr double raceFrom = .4, raceBirths = .88;
  auto race = [&](double part) {
    if (part < raceBirths && z.rng() % 10 < 6) {
      const auto &from = racers[min(racers.size() - 1, size_t(z.rng() % 2 ? z.rng() % 3 : 0))];
      TunePlan q;
      double low = inf;
      for (int t = 1 + z.rng() % 8; t > 0; --t) {
        TunePlan o = from.plan;
        for (int k = 1 + z.rng() % 2; k > 0; --k)
          tuner->mutate(o, z.rng);
        const double r = tuner->rate(o);
        if (r < low)
          low = r, q = std::move(o);
      }
      LaneSearch::Pending v;
      const double stop = from.draft + 60, used = z.build(tuner->lanes(q), z.rng() % 3, v, stop);
      if (!v.ready || used > stop)
        return;
      Racer c = enter(q, used, v);
      const double best = score(racers[0]);
      for (double t : {.25, .5, 1.}) {
        run(c, t);
        if (score(c) > best + 15)
          break;
      }
      racers.push_back(std::move(c));
      rank();
      if (racers.size() > 10)
        racers.pop_back();
      return;
    }
    const size_t top = min(racers.size(), size_t(part < raceBirths ? 3 : part < (1 + raceBirths) / 2 ? 2 : 1));
    auto c = min_element(racers.begin(), racers.begin() + top, [](auto &a, auto &b) { return a.time < b.time; });
    run(*c, c->time + .3);
    rank();
  };
  double nextFit = 0;
  constexpr int looks = 8;
  while (!expired() && spent() < budget - .05) {
    double part = spent() / budget;
    // The race goes on without the tiny pieces. Taking them in halfway solved no more sheets.
    if (!SMALL && strikes >= 2 && z.tiny > 0 && racers.empty()) {
      z.tiny = 0;
      pool.clear();
      shortest = inf;
      for (auto &c : chains) {
        c.plan = c.bestPlan, c.top = {};
        c.cur = c.best = z.build(tuner->lanes(c.plan), 0, c.top, L * 1.05);
        keep(c.best, LaneSearch::Pending(c.top));
      }
      if (debug)
        cerr << "fit now with tiny pieces, best " << shortest << " t " << spent() << "\n";
    }
    if (part >= raceFrom && racers.empty()) {
      sort(chains.begin(), chains.end(), [](auto &a, auto &b) { return a.best < b.best; });
      for (auto &c : chains)
        if (c.top.ready) {
          racers.push_back(enter(c.bestPlan, c.best, c.top));
          run(racers.back(), .25);
        }
      rank();
    }
    if (!racers.empty())
      race(part);
    // Without a draft to repair: 8 chains, then 4, 2 and finally the best one.
    size_t live = min(chains.size(), size_t(part < .5 ? 8 : part < .68 ? 4 : part < .85 ? 2 : 1));
    if (live < chains.size()) {
      sort(chains.begin(), chains.end(), [](auto &a, auto &b) { return a.best < b.best; });
      chains.resize(live);
      for (auto &c : chains)
        c.plan = c.bestPlan, c.cur = c.best;
    }
    for (auto &c : chains) {
      if (expired() || !racers.empty())
        break;
      // Rate a few changes by their outlines and build only the most promising one.
      TunePlan q;
      double low = inf;
      for (int t = 1 + z.rng() % looks; t > 0; --t) {
        TunePlan o = c.plan;
        for (int k = 1 + (z.rng() % 3 == 0); k > 0; --k)
          tuner->mutate(o, z.rng);
        const double r = tuner->rate(o);
        if (r < low)
          low = r, q = std::move(o);
      }
      LaneSearch::Pending v;
      double used = z.build(tuner->lanes(q), z.rng() % 3, v, c.cur + 3 * (9. * (1 - part) + .6));
      double temp = 9. * (1 - part) + .6;
      if (used < c.cur || exp((c.cur - used) / temp) > (z.rng() % 100000) / 100000.) {
        c.cur = used;
        c.plan = q;
      }
      if (used < c.best) {
        c.best = used;
        c.bestPlan = std::move(q);
        c.top = v;
      }
      keep(used, std::move(v));
    }
    if (!close.empty() && close[0].loss < 90 && fitTime < (part < .5 ? .3 : .5) * spent()) {
      if (retry(30))
        return done();
    }
    if (!pool.empty() && spent() > nextFit && fitTime < .3 * spent() + .5) {
      if (pool[0].used < L + 125 && repair(24))
        return done();
      nextFit = spent() + .4;
    }
  }
  if (debug)
    cerr << "evals " << z.evals << " cut " << z.cut << " best " << shortest << "\n";
  failed = {};
  failed.repairs = z.evals;
  failed.used = shortest;
  return failed;
}
