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
  // A lane may change to another type of about the same height on its own, while the
  // neighbouring lanes go on. The second block slides against the first one.
  vector<Pose> tail{};
  double tailH = 0;
  int tailCnt = 0;
};
using LaneSection = vector<LaneRun>;
using LanePlan = vector<LaneSection>;

struct LaneSearch {
  LaneSearch(Solver &solver, int n) : s(solver), target(n) {}
  Solver &s;
  int target, total = 0;
  double slack = .32, small = inf;
  vector<int> demand;
  BatchRuns runs;
  vector<vector<Item>> extra;
  vector<double> reach; // longest extent of each type
  mt19937 rng{4051};
  // Tiny types rarely decide the length. Search without them and add them only to
  // drafts that are short enough for the exact repair.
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
      auto lay = [&](const vector<Pose> &seq, int cnt, bool chained) {
        double shift = -inf;
        vector<int> take(need.size());
        vector<Pose> use;
        for (int k = 0; k < min(cnt, int(seq.size())); ++k) {
          Pose b = seq[k];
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
              shift = max(shift, (chained ? seed.rows[row + j].end : front[row + j]) - f.l[j] - b.x);
          use.push_back(b);
        }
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
      };
      for (auto &lane : sec) {
        lay(lane.seq, lane.cnt, false);
        if (lane.tailCnt)
          lay(lane.tail, lane.tailCnt, true);
        base += lane.h;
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
      if (all)
        group.insert(group.end(), extra[id].begin(), extra[id].end());
      for (int t = 0; t < (all ? 3 : 2) && !expired(); ++t) {
        Policy p{{id}};
        if (t || variant) {
          p.cavity = 50 + rng() % 250;
          p.join = (rng() % 65) * .01;
          p.width = .18 + (rng() % 130) * .01;
          p.bias = rng() % 7;
        }
        Branch c = seed;
        c.plan = s.attempt(target, {}, 0, &p, nullptr, &c, demand[id] - need[id]);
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

  void flip(vector<Pose> &seq, double h) const {
    double end = 0;
    for (auto &b : seq)
      end = max(end, b.x + box(b).w);
    for (auto &b : seq) {
      Box z = box(b);
      b = {b.id, b.a + pi, end - b.x - z.w, h - b.y - z.h};
    }
    sort(seq.begin(), seq.end(), [](auto &a, auto &b) { return a.x < b.x; });
    double low = seq.empty() ? 0 : seq[0].x;
    for (auto &b : seq)
      b.x -= low;
  }
  void turn(LaneRun &lane) const {
    flip(lane.seq, lane.h);
    flip(lane.tail, lane.h);
  }
  // Length of the first cnt pieces of a block.
  double extent(const vector<Pose> &seq, int cnt) const {
    double end = 0;
    for (int k = 0; k < min(cnt, int(seq.size())); ++k)
      end = max(end, seq[k].x + box(seq[k]).w);
    return end;
  }
  const vector<LaneKind> *kinds = nullptr;
  // A dense lane kind that fits into the given height, or null.
  const LaneKind *draw(double least, double most, int avoid) {
    const LaneKind *best = nullptr;
    double top = 0;
    for (int t = 0; t < 40; ++t) {
      auto &k = (*kinds)[rng() % kinds->size()];
      if (k.h < least || k.h > most || k.id == avoid)
        continue;
      double v = k.rate * s.shapes[k.id].area / most * (.9 + .1 * (rng() % 1000) / 1000.);
      if (v > top)
        top = v, best = &k;
    }
    return best;
  }
  void splice(LaneRun &lane) {
    if (!kinds || kinds->empty() || lane.seq.empty())
      return;
    double length = extent(lane.seq, lane.cnt);
    int keep = int(lane.cnt * (.25 + .7 * (rng() % 1000) / 1000.));
    auto *k = draw(lane.h * .84, lane.h + .5, lane.seq[0].id);
    if (!k || keep < 1)
      return;
    double rest = length - extent(lane.seq, keep);
    lane.tail = s.laneSequence(*k, rest * 1.3 + 250);
    if (k->h < lane.h - 3 && rng() % 2)
      for (auto &b : lane.tail)
        b.y += lane.h - k->h;
    lane.cnt = keep;
    lane.tailCnt = 0;
    while (lane.tailCnt < int(lane.tail.size()) &&
           lane.tail[lane.tailCnt].x + box(lane.tail[lane.tailCnt]).w <= rest + 25)
      lane.tailCnt++;
    lane.tailH = k->h;
    if (!lane.tailCnt)
      lane.tail.clear();
  }
  void replace(LaneSection &sec, int l) {
    double used = 0;
    for (auto &x : sec)
      used += x.h;
    double room = W - used + sec[l].h, length = extent(sec[l].seq, sec[l].cnt);
    if (sec[l].tailCnt)
      length += extent(sec[l].tail, sec[l].tailCnt);
    if (!kinds || kinds->empty())
      return;
    auto *k = draw(room * .82, room, -1);
    if (!k)
      return;
    LaneRun lane;
    lane.h = k->h;
    lane.seq = s.laneSequence(*k, length * 1.12 + 250);
    while (lane.cnt < int(lane.seq.size()) &&
           lane.seq[lane.cnt].x + box(lane.seq[lane.cnt]).w <= length + 15)
      lane.cnt++;
    sec[l] = std::move(lane);
  }

  void mutate(LanePlan &p) {
    int a = rng() % p.size();
    auto &sec = p[a];
    if (sec.empty())
      return;
    int l = rng() % sec.size(), op = rng() % 100;
    auto adjust = [&](LaneRun &x, int by) {
      x.cnt = clamp(x.cnt + by, 0, int(x.seq.size()));
    };
    if (rng() % 100 < 22 && !getenv("SEAMNEST_NO_SPLICE")) {
      auto &x = sec[l];
      int kind = rng() % 10;
      if (kind < 3 && x.tailCnt)
        x.tailCnt = clamp(x.tailCnt + (rng() % 2 ? 1 : -1), 0, int(x.tail.size()));
      else if (kind == 3 && x.tailCnt) {
        x.tail.clear();
        x.tailCnt = 0;
      } else if (kind == 4 && x.tailCnt) {
        // Exchange one piece of the first block for one of the second.
        int by = rng() % 2 ? 1 : -1;
        x.cnt = clamp(x.cnt + by, 1, int(x.seq.size()));
        x.tailCnt = clamp(x.tailCnt - by, 0, int(x.tail.size()));
      } else if (kind < 8)
        splice(x);
      else
        replace(sec, l);
      return;
    }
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
      if (m == l)
        reverse(sec.begin(), sec.end());
      else
        swap(sec[l], sec[m]);
    } else if (op < 78 && p.size() > 1)
      swap(p[a], p[(a + 1 + rng() % (p.size() - 1)) % p.size()]);
    else if (op < 90)
      turn(sec[l]);
    else {
      for (auto &x : sec)
        turn(x);
      reverse(sec.begin(), sec.end());
    }
  }
};

// Turn section proposals into many integer drafts: order of sections and lanes, and
// the number of pieces per lane vary. Small types may stay out of the lanes.
vector<LanePlan> planLanes(const vector<int> &demand, mt19937 &rng, double budget,
                           bool debug, vector<LaneKind> &all) const {
  const double first = chrono::duration<double>(deadline - Clock::now()).count();
  vector<vector<LaneKind>> byType(shapes.size());
  double largest = 0;
  for (auto &s : shapes)
    largest = max(largest, s.area);
  for (int i = 0; i < int(shapes.size()); ++i)
    if (shapes[i].area >= .035 * largest)
      for (auto &v : laneKinds(i, 1.))
        all.push_back(v);
  vector<Proposal> found;
  vector<vector<Stack>> store(4);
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
      stacks = laneStacks(all, use, need, typical, .7);
      auto part = laneProposals(stacks, use, need, .74, .8 * budget);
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
  vector<LanePlan> out;
  for (int r = 0; r < 160 && !found.empty(); ++r) {
    int pick = r < int(found.size()) && r < 60 ? r : min(int(found.size()) - 1, int(-6. * log((rng() % 9999 + 1) / 1e4)));
    auto parts = found[pick].parts;
    shuffle(parts.begin(), parts.end(), rng);
    vector<int> rank(shapes.size());
    iota(rank.begin(), rank.end(), 0);
    shuffle(rank.begin(), rank.end(), rng);
    LanePlan plan;
    for (auto &part : parts) {
      double stretch = part.length * (.975 + .045 * (rng() % 1000) / 1000.) + 10;
      LaneSection sec;
      for (auto [k, copies] : part.stack->lanes) {
        LaneRun lane;
        lane.h = all[k].h;
        lane.seq = laneSequence(all[k], stretch * 1.12 + 250);
        for (auto &b : lane.seq)
          lane.cnt += b.x + all[k].bx * (all[k].kind == 'r') + all[k].by * (all[k].kind != 'r') <= stretch;
        for (int c = 0; c < copies; ++c)
          sec.push_back(lane);
      }
      auto key = [&](const LaneRun &l) { return l.seq.empty() ? 0 : rank[l.seq[0].id]; };
      stable_sort(sec.begin(), sec.end(), [&](auto &a, auto &b) { return key(a) < key(b); });
      if (rng() % 4 == 0)
        reverse(sec.begin(), sec.end());
      plan.push_back(std::move(sec));
    }
    out.push_back(std::move(plan));
  }
  return out;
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
  const bool debug = getenv("SEAMNEST_LANE_DEBUG");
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
  vector<LaneKind> kinds;
  if (warm.empty())
    plans = planLanes(z.demand, z.rng, budget, debug, kinds);
  z.kinds = &kinds;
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
  z.runs.resize(order.size());
  z.rng.seed(4051 + H + rounds);
  for (int id : order) {
    if (singles[id].empty())
      return {};
    for (auto &s : singles[id])
      z.small = min(z.small, min(s.p.w, s.p.h));
    z.runs[id] = columnRuns(id, target, 0);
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
  z.tiny = min(2600., .06 * largest);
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
    if (const char *path = getenv("SEAMNEST_LANE_DUMP"); path && it->loss < .05) {
      ofstream file(path + to_string(int(1)));
      file << setprecision(12);
      for (auto &b : it->fit.v) {
        auto p = b.c - b.rotate(b.off);
        file << b.id << " " << b.a << " " << p.x << " " << p.y << "\n";
      }
    }
    if (debug)
      cerr << "again loss " << before << " -> " << it->loss << " t " << spent() << "\n";
    return false;
  };
  auto repair = [&](int steps) -> bool {
    for (auto &d : pool) {
      if (d.tried)
        continue;
      d.tried = true;
      double t = spent();
      double full = z.fill(d.v.b, d.v.need, 0, L + 160, true);
      Layout v = std::move(d.v.b.plan);
      d.v = {};
      if (full > L + 160 || int(v.poses.size()) != z.total) {
        if (debug)
          cerr << "fit used " << d.used << " tiny pieces need " << full << "\n";
        return false;
      }
      if (const char *path = getenv("SEAMNEST_LANE_DUMP")) {
        ofstream file(path + to_string(int(d.used * 10)));
        file << setprecision(12);
        for (auto &b : v.poses)
          file << b.id << " " << b.a << " " << b.x << " " << b.y << "\n";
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
  for (auto &p : plans) {
    if (p.empty() || expired() || spent() > .4 * budget)
      break;
    LaneSearch::Pending v;
    double used = z.build(p, 0, v, L * 1.05);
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
