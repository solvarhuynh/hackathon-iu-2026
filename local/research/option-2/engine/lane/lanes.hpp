// Mode 40, inside Solver. Lane drafts come from the planner as s.warm:
//   id >= 0   piece of the current lane: angle, lower left corner inside its lane
//   id == -2  closes a lane:    a = lane height, x = pieces in use (the rest are spares)
//   id == -3  closes a section, id == -1 closes a draft.
// A lane moves as one rigid block, so the interlocked lattice inside keeps its exact
// offsets. The regular beam fills voids and the front with the remaining pieces. Local
// search changes lane order, piece counts and direction. Only saveFit() output leaves.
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
  double tiny = 0, skim = 0;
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
      if (!need[id] || (!all && s.shapes[id].area < tiny && reach[id] < 130.))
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
    if (ONE && !TWO)
      return;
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

  void mutate(LanePlan &p) {
    int a = rng() % p.size();
    auto &sec = p[a];
    if (sec.empty())
      return;
    int l = rng() % sec.size(), op = rng() % (ONE && !TWO ? 78 : 100);
    if (sec.size() == 2 && sec[0].fix && sec[0].seq.empty()) {
      // A free block: the lane below only keeps its height above the edge.
      LaneRun &run = sec[1];
      if (run.seq.empty())
        return;
      if (ONE && !TWO && op >= 50 && op < 72)
        op = 88; // no turns, slide instead
      if (op < 25)
        run.cnt = clamp(run.cnt + (rng() % 2 ? 1 : -1), 0, int(run.seq.size()));
      else if (op < 50) {
        vector<int> same;
        for (int j = 0; j < int(p.size()); ++j)
          if (j != a && p[j].size() == 2 && !p[j][1].seq.empty() && p[j][1].seq[0].id == run.seq[0].id)
            same.push_back(j);
        const int by = rng() % 2 ? 1 : -1;
        run.cnt = clamp(run.cnt + by, 0, int(run.seq.size()));
        if (!same.empty()) {
          auto &o = p[same[rng() % same.size()]][1];
          o.cnt = clamp(o.cnt - by, 0, int(o.seq.size()));
        }
      } else if (op < 72) {
        turn(run);
      } else if (op < 88 && p.size() > 1) {
        int b = a + 1 < int(p.size()) ? a + 1 : a - 1;
        swap(p[a], p[b]);
      } else {
        // Let the block slide a little across the width.
        double top = floor(W + 1e-6) - run.h;
        sec[0].h = clamp(sec[0].h + (int(rng() % 21) - 10) * .8, 0., max(0., top));
      }
      return;
    }
    auto pinned = [](const LaneRun &x) { return x.fix; };
    auto adjust = [&](LaneRun &x, int by) {
      x.cnt = clamp(x.cnt + by, 0, int(x.seq.size()));
    };
    if (op < 34)
      adjust(sec[l], rng() % 2 ? 1 : -1);
    else if (op < 46) {
      // Lengthen or shorten a whole section, optionally at the cost of another.
      int by = rng() % 2 ? 1 : -1;
      for (auto &x : sec)
        adjust(x, by * max(1, int(lround(x.cnt * (.01 + .0004 * (rng() % 80))))));
      if (p.size() > 1 && rng() % 2)
        for (auto &x : p[(a + 1 + rng() % (p.size() - 1)) % p.size()])
          adjust(x, -by * max(1, int(lround(x.cnt * .025))));
    } else if (op < 68) {
      int m = rng() % sec.size();
      if (m == l) {
        if (none_of(sec.begin(), sec.end(), pinned))
          reverse(sec.begin(), sec.end());
      } else if (!sec[l].fix && !sec[m].fix)
        swap(sec[l], sec[m]);
    } else if (op < 78 && p.size() > 1) {
      auto &other = p[(a + 1 + rng() % (p.size() - 1)) % p.size()];
      if (none_of(sec.begin(), sec.end(), pinned) && none_of(other.begin(), other.end(), pinned))
        swap(sec, other);
    }
    else if (op < 90)
      turn(sec[l]);
    else if (none_of(sec.begin(), sec.end(), pinned)) {
      for (auto &x : sec)
        turn(x);
      reverse(sec.begin(), sec.end());
    }
  }
};

#include "floor.hpp"

// Turn section proposals into many integer drafts: order of sections and lanes, and
// the number of pieces per lane vary. Small types may stay out of the lanes.
vector<LanePlan> planLanes(const vector<int> &demand, mt19937 &rng, double budget,
                           bool debug, double reuse, bool join, bool tie) {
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
    laneStacks(all, use, need, 2500, reuse, &price);
    if (!price.empty())
      tieLanes(all, price, min(1.5, .05 * budget), 2500, reuse);
    if (debug)
      cerr << "plan ties " << count_if(all.begin(), all.end(), [](auto &v) { return v.kind == 't'; }) << "\n";
  }
  // The planner always gets a share of the time that the lane kinds left over.
  const double until = min(.8 * budget, .85 * chrono::duration<double>(deadline - Clock::now()).count());
  vector<Proposal> found;
  vector<vector<Stack>> store(4);
  deque<Stack> fresh;
  int slot = 0;
  for (double limit : {.10, .035})
    for (double typical : {2500., 1300.}) {
      vector<int> use;
      Vec need;
      for (int i = 0; i < int(shapes.size()); ++i)
        if (shapes[i].area >= limit * largest &&
            any_of(all.begin(), all.end(), [&](auto &v) { return v.id == i; })) {
          use.push_back(i);
          need.push_back(demand[i]);
        }
      auto &stacks = store[slot++];
      stacks = laneStacks(all, use, need, typical, reuse);
      auto part = laneProposals(stacks, use, need, .74, until, all, reuse, fresh, 60, join);
      double free = 0;
      for (int i = 0; i < int(shapes.size()); ++i)
        if (find(use.begin(), use.end(), i) == use.end())
          free += shapes[i].area * demand[i];
      for (auto &p : part) {
        p.cost += .35 * free / W; // most of the small pieces fit in voids
        found.push_back(p);
      }
    }
  stable_sort(found.begin(), found.end(), [](auto &a, auto &b) { return a.cost < b.cost; });
  if (debug)
    cerr << "plan kinds " << all.size() << " proposals " << found.size() << " best "
         << (found.empty() ? 0 : found[0].cost) << " sections "
         << (found.empty() ? 0 : found[0].parts.size()) << " t "
         << first - chrono::duration<double>(deadline - Clock::now()).count() << "\n";
  // Free floor plans start from the section plans. They are the only ones for kits with so
  // many types that no choice of four sections matches.
  vector<LanePlan> open;
  {
    const double share = (found.empty() ? .25 : .12) * budget;
    vector<vector<FloorBlock>> seeds;
    for (size_t q = 0; q < found.size() && q < 150; ++q) {
      vector<FloorBlock> blocks;
      for (auto &part : found[q].parts)
        for (auto [k, c] : part.stack->lanes) {
          const int n = int(lround(all[k].rate * part.length - all[k].lost * reuse));
          for (int i = 0; i < c && n > 0; ++i)
            blocks.push_back({k, n});
        }
      seeds.push_back(std::move(blocks));
    }
    vector<pair<double, LanePlan>> both;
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
  vector<LanePlan> out;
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
      LaneRun lane;
      lane.h = all[k].h;
      lane.seq = all[k].kind == 't' ? tiedSequence(all, ties[k], length * 1.12 + 250)
                                    : laneSequence(all[k], length * 1.12 + 250);
      for (auto &b : lane.seq)
        lane.cnt += b.x + all[k].bx * (all[k].kind == 'r') + all[k].by * (all[k].kind != 'r') <= length;
      return lane;
    };
    LanePlan plan;
    const int width = int(floor(W + 1e-6));
    for (size_t j = 0; j < parts.size(); ++j) {
      // Joined lanes keep one height range in both sections: lanes along the whole sheet
      // and links with an even number at the bottom, links with an odd number at the top.
      map<int, int> rest;
      for (auto [k, c] : parts[j].stack->lanes)
        rest[k] += c;
      LaneSection bottom, top, sec;
      double total = 0;
      auto put = [&](LaneSection &to, const map<int, int> &lanes, bool starts, double length) {
        for (auto [k, c] : lanes) {
          rest[k] -= c;
          for (int i = 0; i < c; ++i) {
            LaneRun lane;
            if (starts)
              lane = makeRun(k, length);
            lane.h = all[k].h;
            lane.fix = true;
            to.push_back(std::move(lane));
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
        LaneRun lane = makeRun(k, stretch[j]);
        for (int i = 0; i < c; ++i)
          sec.push_back(lane);
      }
      auto key = [&](const LaneRun &l) { return l.seq.empty() ? 0 : rank[l.seq[0].id]; };
      stable_sort(sec.begin(), sec.end(), [&](auto &a, auto &b) { return key(a) < key(b); });
      if (rng() % 4 == 0)
        reverse(sec.begin(), sec.end());
      sec.insert(sec.begin(), bottom.begin(), bottom.end());
      if (!top.empty()) {
        for (auto *group : {&sec, &top})
          for (auto &l : *group)
            total += l.h;
        LaneRun spacer;
        spacer.h = max(0., width - total);
        spacer.fix = true;
        sec.push_back(spacer);
        sec.insert(sec.end(), top.begin(), top.end());
      }
      plan.push_back(std::move(sec));
    }
    out.push_back(std::move(plan));
  }
  // Alternate the two kinds of plans, the time for first drafts may run out.
  vector<LanePlan> turns;
  for (size_t a = 0, b = 0; a < open.size() || b < out.size();) {
    for (int k = 0; k < 2 && b < out.size(); ++k)
      turns.push_back(std::move(out[b++]));
    if (a < open.size())
      turns.push_back(std::move(open[a++]));
  }
  return turns;
}

Layout laneDrafts(int target, int rounds) {
  if (!targetOnly || !locked.empty() || target < 1)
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
  constexpr bool debug = false;
#endif
  // How much of the ragged lane ends stays empty differs from sheet to sheet, and so does
  // the use of lanes that run on through the seams or of tied lanes. Every worker assumes
  // something else.
  struct Style {
    double reuse;
    bool join, tie;
  };
  constexpr Style styles[]{{.4, true, false}, {.4, false, false}, {.4, true, true},
                           {.25, false, false}, {.4, false, true}, {.55, true, false}};
  const Style style = styles[max(0, rounds - 1) % 6];
  vector<LanePlan> plans(1);
  LaneSection sec;
  LaneRun lane;
  for (auto &p : warm) {
    if (p.id >= int(shapes.size()))
      return {};
    if (p.id >= 0)
      lane.seq.push_back(p);
    else {
      if (p.id == -2) {
        lane.h = p.a;
        lane.cnt = int(p.x);
        sec.push_back(std::move(lane));
      } else if (p.id == -3)
        plans.back().push_back(std::move(sec));
      else
        plans.emplace_back();
      if (p.id == -3)
        sec = {};
      lane = {};
    }
  }
  if (warm.empty())
    plans = planLanes(z.demand, z.rng, budget, debug, style.reuse, style.join, style.tie);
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
    if (ONE || shapes[id].area > .16 * largest)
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
    LanePlan plan, bestPlan;
    double cur, best;
    int visits = 0;
  };
  struct Draft {
    double used;
    LaneSearch::Pending v;
    bool tried;
  };
  z.tiny = z.skim = min(2600., .06 * largest);
  vector<Draft> pool;
  vector<Chain> chains;
  Layout failed;
  double shortest = inf, fitTime = 0;
  auto keep = [&](double used, LaneSearch::Pending &v) {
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
      double full = z.fill(d.v.b, d.v.need, 0, L + 160, true);
      Layout v = std::move(d.v.b.plan);
      d.v = {};
      // Tiny pieces left out of the search cost real length on this sheet.
      strikes += full > max(L, d.used) + 12;
      if (full > L + 160 || int(v.poses.size()) != z.total) {
        if (debug)
          cerr << "fit used " << d.used << " tiny pieces need " << full << "\n";
        return false;
      }
      auto fit = startFit(v);
      double loss = smooth(fit, v, 18), first = loss;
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
    double used = z.build(p, 0, v, L * 1.09);
    keep(used, v);
    chains.push_back({p, p, used, used});
  }
  if (chains.empty())
    return failed;
  sort(chains.begin(), chains.end(), [](auto &a, auto &b) { return a.best < b.best; });
  if (debug)
    cerr << "start " << chains.size() << " plans, best " << chains[0].best << " t " << spent() << "\n";
  if (chains.size() > 8)
    chains.resize(8);
  double nextFit = 0;
  while (!expired() && spent() < budget - .05) {
    double part = spent() / budget;
    if (strikes >= 2 && z.tiny > 0) {
      z.tiny = 0;
      pool.clear();
      shortest = inf;
      for (auto &c : chains) {
        LaneSearch::Pending v;
        c.plan = c.bestPlan;
        c.cur = c.best = z.build(c.plan, 0, v, L * 1.05);
        keep(c.best, v);
      }
      if (debug)
        cerr << "fit now with tiny pieces, best " << shortest << " t " << spent() << "\n";
    }
    // Successive halving: 8 chains, then 4, 2 and finally the best one.
    size_t live = min(chains.size(), size_t(part < .5 ? 8 : part < .68 ? 4 : part < .85 ? 2 : 1));
    if (live < chains.size()) {
      sort(chains.begin(), chains.end(), [](auto &a, auto &b) { return a.best < b.best; });
      chains.resize(live);
      for (auto &c : chains)
        c.plan = c.bestPlan, c.cur = c.best;
    }
    for (auto &c : chains) {
      if (expired())
        break;
      LanePlan q = c.plan;
      for (int k = 1 + (z.rng() % 3 == 0); k > 0; --k)
        z.mutate(q);
      LaneSearch::Pending v;
      double used = z.build(q, z.rng() % 3, v, c.cur + 3 * (9. * (1 - part) + .6));
      double temp = 9. * (1 - part) + .6;
      if (used < c.cur || exp((c.cur - used) / temp) > (z.rng() % 100000) / 100000.) {
        c.cur = used;
        c.plan = q;
      }
      if (used < c.best) {
        c.best = used;
        c.bestPlan = std::move(q);
      }
      keep(used, v);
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
