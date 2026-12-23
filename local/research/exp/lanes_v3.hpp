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
};
using LaneSection = vector<LaneRun>;
using LanePlan = vector<LaneSection>;

struct LaneSearch {
  Solver &s;
  int target, total = 0;
  double slack, small = inf;
  vector<int> demand;
  BatchRuns runs;
  mt19937 rng{4051};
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
  double build(const LanePlan &plan, int variant, Layout &out, double stop = inf) {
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
      return max(seed.plan.used, 1.05 * L);
    }
    WeaveState q;
    for (int id : s.order)
      if (need[id])
        q.jobs.push_back({id, need[id]});
    if (q.jobs.empty()) {
      out = seed.plan;
      return seed.plan.used;
    }
    s.rebuildPortions(q, seed, target, variant, small, runs, rng);
    if (q.path.size() != q.jobs.size() ||
        int(q.path.back()->plan.poses.size()) != total)
      return max(q.score, 1.09 * L);
    out = q.path.back()->plan;
    return q.score;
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

  void mutate(LanePlan &p) {
    int a = rng() % p.size();
    auto &sec = p[a];
    if (sec.empty())
      return;
    int l = rng() % sec.size(), op = rng() % 100;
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

Layout laneDrafts(int target, int rounds) {
  if (!targetOnly || !locked.empty() || warm.empty() || target < 1)
    return {};
  LaneSearch z{*this, target, 0, .32, inf, {}, {}};
  for (auto &sh : shapes) {
    if (sh.radius || sh.v.size() < 3)
      return {};
    z.demand.push_back(target * sh.count);
    z.total += z.demand.back();
  }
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
  const auto begin = Clock::now();
  const double budget = chrono::duration<double>(deadline - begin).count();
  auto spent = [&] { return chrono::duration<double>(Clock::now() - begin).count(); };
  mode = 23;
  prepare();
  chords(z.slack);
  z.runs.resize(order.size());
  z.rng.seed(4051 + H + rounds);
  for (int id : order) {
    if (singles[id].empty())
      return {};
    for (auto &s : singles[id])
      z.small = min(z.small, min(s.p.w, s.p.h));
    z.runs[id] = columnRuns(id, target, 0);
  }
  const bool debug = getenv("SEAMNEST_LANE_DEBUG");
  struct Chain {
    LanePlan plan, bestPlan;
    double cur, best;
    int visits = 0;
  };
  struct Draft {
    double used;
    Layout v;
    bool tried;
  };
  vector<Draft> pool;
  vector<Chain> chains;
  Layout failed;
  double shortest = inf, fitTime = 0;
  auto keep = [&](double used, Layout &v) {
    shortest = min(shortest, used);
    if (used > L + 150 || int(v.poses.size()) != z.total)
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
  auto repair = [&](int steps) -> bool {
    for (auto &d : pool) {
      if (d.tried)
        continue;
      d.tried = true;
      double t = spent();
      Layout v = d.v;
      auto fit = startFit(v);
      double loss = smooth(fit, v, 18), first = loss;
      if (loss > 0 && loss < 1500) {
        Layout r = untangle(fit, v, loss, steps);
        if (r.n)
          v = r, loss = 0;
      }
      fitTime += spent() - t;
      if (debug)
        cerr << "fit used " << d.used << " loss " << first << " -> "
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
    if (p.empty() || expired() || spent() > .35 * budget)
      break;
    Layout v;
    double used = z.build(p, chains.size() % 2 ? 5 : 0, v);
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
      Layout v;
      double used = z.build(q, z.rng() % 4 ? 6 : 0, v, c.cur + 22);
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
