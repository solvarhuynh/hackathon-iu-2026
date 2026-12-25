// Mode 40, inside Solver. The whole search for one more kit:
//   1. Plan. laneplan.hpp and bands.hpp stack lanes of interlocked pieces, tune.hpp matches their ends.
//   2. Draft. The lanes are laid on strips of 4 mm, smaller pieces fill what is left. The cloth of the
//      draft is some mm higher than the real one, so a stack does not have to fit to the millimetre.
//   3. Race. Every draft gets short independent repairs (patch.hpp), then the true outlines are
//      pressed into the real cloth. The overlap that is left ranks the plans, the best have variants.
//   4. Polish. The layouts with the least overlap are finished piece by piece (polish.hpp).
// Only saveFit() output leaves.
// The strips of the solver, replaced for a while.
struct Strips {
  const double width = W, old = dy;
  const int count = H;
  Strips(double height, int rows, double strip) { W = height, H = rows, dy = strip; }
  ~Strips() { W = width, dy = old, H = count; }
  Strips(const Strips &) = delete;
};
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
  // Tiny types rarely decide the length. Search without them and add them only before the press.
  double tiny = 0;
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

  // Lay the lanes, then complete the kits. Returns the length of the full draft. Filling the
  // voids is cheap and partly luck, so the same lanes may be filled several times.
  double build(const LanePlan &plan, int variant, Pending &out, double stop = inf, int tries = 1) {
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
    seed.laid = seed.plan.poses.size();
    double low = inf;
    for (int k = 0; k < tries && !expired(); ++k) {
      Branch b = k + 1 < tries ? seed : std::move(seed);
      vector<int> left = need;
      const double used = fill(b, left, k ? 1 : variant, min(stop, low), false);
      if (used >= low)
        continue;
      low = used;
      if (used < 1.06 * L)
        out = {std::move(b), std::move(left), true};
    }
    return low;
  }

  // Add the missing pieces, largest type first. The length never shrinks, so a draft
  // that is already too long can stop before the slow search for small voids.
  double fill(Branch &seed, vector<int> &need, int variant, double stop, bool all) {
    for (int id : s.order) {
      if (!need[id] || (!all && s.shapes[id].area < tiny && reach[id] < 130.))
        continue;
      Branch best;
      double rank = inf;
      auto &group = s.singles[id];
      const size_t plain = group.size();
      if (all || s.shapes[id].area < tiny)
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
#include "polish.hpp"
#include "tune.hpp"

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
      tieLanes(all, price, min(1.5, .05 * budget), 2500, reuse.first);
    if (debug)
      cerr << "plan ties " << count_if(all.begin(), all.end(), [](auto &v) { return v.kind == 't'; }) << "\n";
  }
  tuner = make_unique<Tuner>(*this, all, demand);
  // The planner always gets a share of the time that the lane kinds left over.
  const double until = min(.86 * budget, .85 * chrono::duration<double>(deadline - Clock::now()).count());
  vector<Proposal> found;
  // Matched seams lose less cloth than ragged ones, but which of the two a plan gets is not
  // known yet. Plan for both and let the outlines decide in tunePlans().
  vector<vector<Stack>> store(8);
  deque<Stack> fresh;
  int slot = 0;
  vector<Proposal> group[2];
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
  // Independent bands. They also serve kits with so many types that no choice of four sections
  // matches.
  vector<TunePlan> bands;
  {
    vector<pair<double, BandPlan>> states;
    for (double limit : {.10, .035}) {
      vector<int> use;
      Vec need;
      double free = 0;
      for (int i = 0; i < int(shapes.size()); ++i)
        if (shapes[i].area >= limit * largest && any_of(all.begin(), all.end(), [&](auto &v) { return v.id == i; }))
          use.push_back(i), need.push_back(demand[i]);
        else
          free += shapes[i].area * demand[i];
      if (use.empty())
        continue;
      const BandSearch search(*this, all, use, need);
      for (int count : {2, 3, 4})
        for (auto &z : search.anneal(count, min(.1 * budget, 2.5) / 6, rng))
          if (z.cost < 1e8)
            states.push_back({z.cost + .35 * free / W, std::move(z)});
    }
    stable_sort(states.begin(), states.end(), [](auto &a, auto &b) { return a.first < b.first; });
    const int many = states.size();
    for (int r = 0; r < 64 && many; ++r) {
      const int pick = r < min(24, many) ? r : min(many - 1, int(-5. * log((rng() % 9999 + 1) / 1e4)));
      // On a narrow sheet every band may be lower than the lowest lane. Such a plan is empty.
      if (auto plan = bandDraft(states[pick].second, *tuner, rng); !plan.empty())
        bands.push_back(std::move(plan));
    }
    if (debug && many)
      cerr << "bands best " << states[0].first << " of " << many << " with " << states[0].second.h.size() << " bands\n";
    if (many)
      bands = tunePlans(*tuner, std::move(bands), min(.05 * budget, 1.2), rng, debug);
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
              lane = tuner->cut(k, length);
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
        const TuneLane lane = tuner->cut(k, stretch[j]);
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
    auto mixed = tunePlans(*tuner, std::move(seeds), min(.05 * budget, 1.2), rng, debug);
    for (size_t k = 0; k < out.size() && mixed.size() < 90; ++k)
      mixed.push_back(std::move(out[k]));
    out = std::move(mixed);
  }
  // Alternate the two kinds of plans, the time for first drafts may run out.
  vector<TunePlan> turns;
  for (size_t a = 0, b = 0; a < bands.size() || b < out.size();) {
    for (int k = 0; k < 2 && b < out.size(); ++k)
      turns.push_back(std::move(out[b++]));
    for (int k = 0; k < 2 && a < bands.size(); ++k)
      turns.push_back(std::move(bands[a++]));
  }
  return turns;
}

Layout laneDrafts(int target, int rounds) {
  if (!targetOnly || !locked.empty() || !warm.empty() || target < 1)
    return {};
  for (auto &sh : shapes)
    if (sh.radius || sh.v.size() < 3)
      return {};
  // The lanes of a stack hardly ever add up to the exact width, and a stack that is a little too high
  // used to be lost. On a cloth with some mm more it stays, and the press takes the extra height out
  // together with the extra length. Every worker searches on another height.
  constexpr double rise[]{12, 8, 16};
  const double cloth = W, high = W + rise[max(0, rounds - 1) % 3] * min(1., W / 1500);
  const int count = max(1, int(ceil(high / dy - 1e-9)));
  const Strips strips(high, count, high / count);
  LaneSearch z{*this, target};
  for (auto &sh : shapes) {
    z.demand.push_back(target * sh.count);
    z.total += z.demand.back();
  }
  const auto begin = Clock::now();
  const double budget = chrono::duration<double>(deadline - begin).count();
  auto spent = [&] { return chrono::duration<double>(Clock::now() - begin).count(); };
#ifdef SEAMNEST_RESEARCH
  const bool debug = getenv("SEAMNEST_LANE_DEBUG");
#else
  constexpr bool debug = false;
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
  z.tiny = min(2600., .06 * largest);
  z.rng.seed(4051 + H + rounds);
  for (int id : order) {
    if (singles[id].empty())
      return {};
    for (auto &s : singles[id])
      z.small = min(z.small, min(s.p.w, s.p.h));
  }

  // A plan with its draft. Every repair starts from this draft again.
  struct Racer {
    TunePlan plan;
    LaneSearch::Pending start;
    double draft, low, loss = inf; // length as built and after repair, overlap that is left on the sheet
    int runs = 0;
  };
  vector<Racer> racers;
  double shortest = inf, fitTime = 0;
  Layout found;
  auto result = [&](int kits) {
    found.n = kits, found.repairs = z.evals;
    if (!kits)
      found.used = shortest;
    if (debug)
      cerr << "evals " << z.evals << " cut " << z.cut << " best " << shortest << "\n";
    return found;
  };
  // Some changes of a plan, rated by the outlines of the lanes. Only the most promising one is built.
  auto change = [&](const TunePlan &plan) {
    TunePlan best;
    double low = inf;
    for (int t = 1 + z.rng() % 8; t > 0; --t) {
      TunePlan next = plan;
      for (int k = 1 + z.rng() % 2; k > 0; --k)
        tuner->mutate(next, z.rng);
      if (const double r = tuner->rate(next); r < low)
        low = r, best = std::move(next);
    }
    return best;
  };

  // The first drafts. The best plans get more fillings, eight of them start the race.
  const double lastStart = spent() + min(.1 * budget, 4.);
  for (auto &p : plans) {
    if (p.empty() || expired() || spent() > lastStart)
      break;
    LaneSearch::Pending v;
    const double used = z.build(tuner->lanes(p), 0, v, L * 1.09);
    racers.push_back({p, std::move(v), used, used});
  }
  auto shorter = [](auto &a, auto &b) { return a.draft < b.draft; };
  sort(racers.begin(), racers.end(), shorter);
  for (size_t j = 0; j < min(size_t(16), racers.size()); ++j) {
    auto &c = racers[j];
    LaneSearch::Pending v;
    const double used = z.build(tuner->lanes(c.plan), 1, v, c.draft, 12);
    if (used < c.draft && v.ready)
      c.draft = c.low = used, c.start = std::move(v);
  }
  sort(racers.begin(), racers.end(), shorter);
  if (racers.size() > 8)
    racers.resize(8);
  if (debug && !racers.empty())
    cerr << "start with " << racers[0].draft << " t " << spent() << "\n";
  // On very dense kits every draft is far too long. Change the plans until one can be repaired.
  auto ready = [](const Racer &c) { return c.start.ready; };
  while (!racers.empty() && !expired() && none_of(racers.begin(), racers.end(), ready))
    for (auto &c : racers) {
      TunePlan next = change(c.plan);
      LaneSearch::Pending v;
      const double used = z.build(tuner->lanes(next), z.rng() % 3, v, c.draft, 3);
      if (used < c.draft)
        c = {std::move(next), std::move(v), used, used};
      shortest = min(shortest, c.draft);
    }
  racers.erase(remove_if(racers.begin(), racers.end(), [&](auto &c) { return !ready(c); }), racers.end());

  // Press a draft into the sheet with the true outlines. The overlap that is left tells much better
  // than the length of the draft whether the pieces can fit. The closest layouts wait for polish().
  struct Close {
    double loss;
    RepairFit fit;
    Layout v;
    size_t laid;
    int visits = 0;
    double rank() const { return loss * (1 + .5 * visits); }
  };
  constexpr double hopeless = 1000;
  vector<Close> close;
  auto press = [&](LaneSearch::Pending v) -> double {
    const double t = spent(), full = z.fill(v.b, v.need, 0, L + 160, true);
    if (full > L + 160 || int(v.b.plan.poses.size()) != z.total)
      return inf;
    Layout sheet = std::move(v.b.plan);
    auto fit = startFit(sheet, cloth);
    const double loss = smooth(fit, sheet, 18);
    fitTime += spent() - t;
    if (debug)
      cerr << "press full " << full << " loss " << loss << " t " << spent() << "\n";
    if (!loss)
      found = std::move(sheet);
    else if (loss < 1.5 * hopeless) {
      close.push_back({loss, std::move(fit), std::move(sheet), v.b.laid});
      sort(close.begin(), close.end(), [](auto &a, auto &b) { return a.loss < b.loss; });
      if (close.size() > 4)
        close.pop_back();
    }
    return loss;
  };
  unique_ptr<Polish::Kit> kit;
  unsigned shake = 731;
  auto polish = [&]() -> bool {
    const auto it = min_element(close.begin(), close.end(), [](auto &a, auto &b) { return a.rank() < b.rank(); });
    if (it == close.end() || it->rank() > hopeless || fitTime > .5 * spent())
      return false;
    const double t = spent(), before = it->loss;
    ++it->visits;
    if (!kit)
      kit = make_unique<Polish::Kit>(z, cloth);
    const bool good = Polish(z, *kit, it->laid, shake += 97).run(it->fit, it->v, it->loss, 1.5);
    fitTime += spent() - t;
    if (debug)
      cerr << "polish " << before << " -> " << it->loss << " t " << spent() << "\n";
    if (good)
      found = it->v;
    return good;
  };
  vector<unique_ptr<Patch::Stock>> stocks;
  for (double hide : {.32, .45, .2, .1})
    stocks.push_back(make_unique<Patch::Stock>(z, hide));
  // One short repair of a draft. On the strips it would get shorter for minutes, but with the true
  // outlines nothing is won after the first seconds. Many independent repairs win more, each with
  // another guess of how much a strip hides. After every rung only the better half goes on.
  constexpr double rungs[]{.25, .5, 1, 2};
  vector<double> seen[4];
  auto trial = [&](Racer &c) -> bool {
    Patch patch(z, *stocks[z.rng() % stocks.size()], c.start.b, unsigned(z.rng()));
    LaneSearch::Pending best = c.start;
    double low = c.draft, ran = 0;
    bool fresh = c.runs++ == 0;
    for (int k = 0; k < 4 && !expired(); ++k) {
      const double from = spent() - ran;
      while (spent() - from < rungs[k] && !expired())
        if (patch.work(20)) {
          low = patch.far(), best = {patch.branch(target), c.start.need, true};
          patch.begin(), fresh = true;
        }
      ran = rungs[k];
      c.low = min(c.low, low), shortest = min(shortest, low);
      if (low > L + 130 - 10 * k)
        break;
      if (!fresh)
        continue;
      fresh = false;
      const double loss = press(best);
      if (!loss)
        return true;
      c.loss = min(c.loss, loss);
      auto &all = seen[k];
      all.insert(upper_bound(all.begin(), all.end(), loss), loss);
      if (loss > all[all.size() / 2])
        break;
    }
    return false;
  };
  // One turn of the race: a new plan from one of the leaders, or another repair of a leader.
  auto race = [&]() -> bool {
    auto idle = find_if(racers.begin(), racers.end(), [](auto &c) { return !c.runs; });
    if (idle != racers.end() || z.rng() % 10 < 3) {
      auto c = idle != racers.end() ? idle
                                    : min_element(racers.begin(), racers.begin() + min(size_t(3), racers.size()),
                                                  [](auto &a, auto &b) { return a.runs < b.runs; });
      if (trial(*c))
        return true;
    } else {
      const auto &from = racers[min(racers.size() - 1, size_t(z.rng() % 2 ? z.rng() % 3 : 0))];
      TunePlan next = change(from.plan);
      LaneSearch::Pending v;
      const double stop = from.draft + 60, used = z.build(tuner->lanes(next), z.rng() % 3, v, stop, 6);
      if (!v.ready || used > stop)
        return false;
      Racer c{std::move(next), std::move(v), used, used};
      if (trial(c))
        return true;
      racers.push_back(std::move(c));
    }
    auto key = [](const Racer &c) { return c.loss < inf ? c.loss : 1e6 + c.low; };
    sort(racers.begin(), racers.end(), [&](auto &a, auto &b) { return key(a) < key(b); });
    if (racers.size() > 10)
      racers.pop_back();
    return false;
  };
  while (!racers.empty() && !expired() && spent() < budget - .05)
    if (race() || polish())
      return result(target);
  return result(0);
}
