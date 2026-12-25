// Match the lane ends at the seams, inside Solver after bands.hpp. A real draft costs tens
// of milliseconds, so the local search sees few lane orders. Here a section plan is rated
// by its outlines alone: every lane is pushed against the front with its true ragged ends.
// That takes microseconds and lets annealing choose the order, the direction, the length
// and the lattice of every lane before the first draft is built.
struct TuneLane {
  int kind = -1, cnt = 0;
  bool turn = false, fix = false;
  double h = 0; // height range in the stack, a placeholder has no kind
};
using TunePlan = vector<vector<TuneLane>>;
struct Tuner {
  static constexpr double step = 6, singleLoss = .4;
  struct Outline {
    vector<float> l, r;
    vector<pair<int, int>> made; // pieces per type
  };
  const Solver &s;
  const vector<LaneKind> all; // outlives the planner
  const vector<int> demand;
  const double width = floor(W + 1e-6);
  const int rows = max(1, int(width / step));
  vector<vector<Pose>> chain;
  vector<vector<Outline>> cache; // [2 * kind + turn][count]
  vector<vector<int>> menu;      // kinds of a type by height
  vector<double> worth;          // roll length of one piece
  vector<float> front;
  vector<int> left;
  Tuner(const Solver &solver, const vector<LaneKind> &kinds, const vector<int> &need)
      : s(solver), all(kinds), demand(need), chain(kinds.size()), cache(2 * kinds.size()), menu(need.size()) {
    for (int k = 0; k < int(all.size()); ++k)
      if (all[k].more.empty())
        menu[all[k].id].push_back(k);
    for (auto &m : menu)
      stable_sort(m.begin(), m.end(), [&](int a, int b) { return all[a].h < all[b].h; });
    // Single large pieces leave wide gaps, small ones mostly find a void.
    double largest = 0;
    for (auto &sh : s.shapes)
      largest = max(largest, sh.area);
    for (size_t i = 0; i < s.shapes.size(); ++i) {
      double density = 0;
      for (int k : menu[i])
        density = max(density, all[k].rate * s.shapes[i].area / all[k].h);
      const double single = 1 + singleLoss * min(1., s.shapes[i].area / (.3 * largest));
      worth.push_back(s.shapes[i].area * single / (W * max(.5, density)));
    }
  }
  const vector<Pose> &poses(int k) {
    if (chain[k].empty())
      chain[k] = all[k].kind == 't' ? s.tiedSequence(all, s.ties[k], 1.12 * L + 250) : s.laneSequence(all[k], 1.12 * L + 250);
    return chain[k];
  }
  // A lane of this kind with as many pieces as end before the given length.
  TuneLane cut(int k, double length) {
    TuneLane lane;
    lane.kind = k, lane.h = all[k].h;
    for (auto &b : poses(k)) {
      if (b.x > length)
        break;
      lane.cnt += b.x + (all[k].kind == 'r' ? all[k].bx : all[k].by) <= length;
    }
    return lane;
  }
  int period(int k) const {
    auto unit = [&](int q) { return all[q].kind == 'r' ? all[q].r : all[q].kind == 'a' ? 2 : 1; };
    if (all[k].kind != 't')
      return unit(k);
    return s.ties[k].i * unit(s.ties[k].a) + s.ties[k].j * unit(s.ties[k].b);
  }
  // Chords of a piece at the row centres. The exact repair absorbs what lies between.
  void stamp(const Pose &b, Outline &e) const {
    const double c = cos(b.a), t = sin(b.a);
    static thread_local vector<Point> v;
    v.clear();
    double x0 = inf, y0 = inf;
    for (auto &q : s.shapes[b.id].v) {
      v.push_back({c * q.x - t * q.y, t * q.x + c * q.y});
      x0 = min(x0, v.back().x), y0 = min(y0, v.back().y);
    }
    Point p = v.back();
    p.x += b.x - x0 + R, p.y += b.y - y0 + R;
    for (auto q : v) {
      q.x += b.x - x0 + R, q.y += b.y - y0 + R;
      const double lo = min(p.y, q.y), hi = max(p.y, q.y);
      const int j0 = max(0, int(ceil(lo / step - .5))), j1 = min(int(e.l.size()) - 1, int(floor(hi / step - .5)));
      const double slope = hi > lo ? (q.x - p.x) / (q.y - p.y) : 0, pad = R * min(3., sqrt(1 + slope * slope));
      for (int j = j0; j <= j1; ++j) {
        const double x = p.x + slope * ((j + .5) * step - p.y);
        e.l[j] = min(e.l[j], float(x - pad)), e.r[j] = max(e.r[j], float(x + pad));
      }
      p = q;
    }
  }
  const Outline &outline(const TuneLane &a) {
    auto &group = cache[2 * a.kind + a.turn];
    if (int(group.size()) <= a.cnt)
      group.resize(a.cnt + 8);
    Outline &e = group[a.cnt];
    if (!e.l.empty())
      return e;
    const auto &v = all[a.kind];
    const auto &seq = poses(a.kind);
    const int n = max(1, int(v.h / step)), have = min(a.cnt, int(seq.size()));
    e.l.assign(n, 1e9f), e.r.assign(n, -1e9f);
    map<int, int> made;
    const double reach = 2.2 * max(v.bx, v.by), last = have ? seq[have - 1].x : 0;
    for (int k = 0; k < have; ++k) {
      made[seq[k].id]++;
      if (seq[k].x < reach || seq[k].x > last - reach)
        stamp(seq[k], e);
    }
    e.made.assign(made.begin(), made.end());
    if (a.turn) {
      Outline o = e;
      for (int j = 0; j < n; ++j)
        o.l[n - 1 - j] = -e.r[j], o.r[n - 1 - j] = -e.l[j];
      e = std::move(o);
    }
    return e;
  }
  double rate(const TunePlan &plan) {
    front.assign(rows, 0.f);
    left = demand;
    for (auto &sec : plan) {
      double base = 0;
      for (auto &a : sec) {
        if (a.kind >= 0 && a.cnt > 0) {
          const Outline &e = outline(a);
          const int from = min(int(lround(base / step)), rows - 1), n = min(int(e.l.size()), rows - from);
          float x = -1e9f, *f = front.data() + from;
          const float *l = e.l.data(), *r = e.r.data();
          for (int j = 0; j < n; ++j)
            x = max(x, f[j] - l[j]);
          for (int j = 0; j < n; ++j)
            f[j] = max(f[j], x + r[j]);
          for (auto &[id, c] : e.made)
            left[id] -= c;
        }
        base += a.h;
      }
    }
    double mean = 0, top = 0;
    for (float x : front)
      mean += x, top = max(top, double(x));
    mean /= rows;
    double cost = mean + .6 * (top - mean);
    for (size_t i = 0; i < left.size(); ++i) // pieces to fill in later, or lanes that end early
      if (!menu[i].empty())
        cost += worth[i] * (left[i] > 0 ? left[i] : -.35 * left[i]);
    return cost;
  }
  bool mutate(TunePlan &p, mt19937 &rng) {
    const int a = rng() % p.size(), op = rng() % 100;
    auto &sec = p[a];
    if (sec.empty())
      return false;
    const int l = rng() % sec.size();
    TuneLane &x = sec[l];
    // A run of a band starts with an empty lane: h is the lower edge of the band, cnt its height.
    auto band = [](const vector<TuneLane> &v) { return v[0].kind < 0 && v[0].cnt > 0; };
    auto fixed = [&](const vector<TuneLane> &v) { return !band(v) && any_of(v.begin(), v.end(), [](auto &q) { return q.fix; }); };
    auto room = [&](const vector<TuneLane> &v) { return (band(v) ? v[0].h + v[0].cnt : width) + 1e-6; };
    if (op < 22) {
      if (x.kind < 0)
        return false;
      x.cnt = clamp(x.cnt + (rng() % 2 ? 1 : -1) * (1 + int(rng() % 3 == 0)), 0, int(poses(x.kind).size()));
    } else if (op < 40) {
      // Move pieces to another lane of the same type.
      if (x.kind < 0)
        return false;
      TuneLane *to = nullptr;
      int seen = 0;
      for (auto &v : p)
        for (auto &q : v)
          if (&q != &x && q.kind >= 0 && all[q.kind].id == all[x.kind].id && rng() % ++seen == 0)
            to = &q;
      const int by = 1 + rng() % 3;
      if (!to || x.cnt < by)
        return false;
      x.cnt -= by, to->cnt = min(to->cnt + by, int(poses(to->kind).size()));
    } else if (op < 58) {
      const int m = rng() % sec.size();
      if (m == l || x.fix || sec[m].fix)
        return false;
      swap(x, sec[m]);
    } else if (op < 72) {
      if (x.kind < 0)
        return false;
      x.turn = !x.turn;
    } else if (op < 86) {
      // Another lattice of the same type that fits into the free width.
      if (x.kind < 0 || x.fix || !all[x.kind].more.empty())
        return false;
      double total = 0;
      for (auto &q : sec)
        total += q.h;
      auto &m = menu[all[x.kind].id];
      const int at = find(m.begin(), m.end(), x.kind) - m.begin();
      const int k = m[clamp(at + int(rng() % 13) - 6, 0, int(m.size()) - 1)];
      if (k == x.kind || total - x.h + all[k].h > room(sec))
        return false;
      x.cnt = max(1, int(lround(x.cnt * all[k].rate / all[x.kind].rate)));
      x.kind = k, x.h = all[k].h;
    } else if (op < 92) {
      if (p.size() < 2 || fixed(sec))
        return false;
      auto &o = p[(a + 1 + rng() % (p.size() - 1)) % p.size()];
      if (o.empty() || fixed(o) || band(o) != band(sec) || (band(o) && o[0].h != sec[0].h))
        return false;
      swap(sec, o);
    } else if (op < 96) {
      if (fixed(sec))
        return false;
      reverse(sec.begin() + band(sec), sec.end());
      for (auto &q : sec)
        q.turn = !q.turn;
    } else {
      // Exchange two lanes of different sections when both still fit.
      if (p.size() < 2 || x.fix || x.kind < 0)
        return false;
      auto &o = p[(a + 1 + rng() % (p.size() - 1)) % p.size()];
      if (o.empty())
        return false;
      auto &y = o[rng() % o.size()];
      if (y.fix || y.kind < 0)
        return false;
      auto total = [](auto &v) {
        double t = 0;
        for (auto &q : v)
          t += q.h;
        return t;
      };
      if (total(sec) - x.h + y.h > room(sec) || total(o) - y.h + x.h > room(o))
        return false;
      swap(x, y);
    }
    return true;
  }
  LaneRun run(const TuneLane &a) {
    LaneRun lane;
    lane.h = a.h;
    lane.fix = a.fix;
    if (a.kind < 0)
      return lane;
    lane.seq = poses(a.kind);
    lane.cnt = min(a.cnt, int(lane.seq.size()));
    if (a.turn) {
      lane.seq.resize(min(int(lane.seq.size()), lane.cnt + 2 * period(a.kind)));
      LaneSearch(const_cast<Solver &>(s), 1).turn(lane);
    } else
      lane.seq.resize(min(int(lane.seq.size()), lane.cnt + 12 + lane.cnt / 4));
    return lane;
  }
  LanePlan lanes(const TunePlan &plan) {
    LanePlan out;
    for (auto &sec : plan) {
      out.emplace_back();
      for (auto &a : sec)
        out.back().push_back(run(a));
    }
    return out;
  }
};

// A band plan as lanes: every run is a section with an empty lane up to its band.
TunePlan bandDraft(const BandPlan &z, Tuner &tuner, mt19937 &rng) const {
  vector<int> order(z.h.size());
  iota(order.begin(), order.end(), 0);
  shuffle(order.begin(), order.end(), rng);
  TunePlan plan;
  double y = 0;
  for (int j : order) {
    vector<int> turn(z.runs[j].size());
    iota(turn.begin(), turn.end(), 0);
    shuffle(turn.begin(), turn.end(), rng);
    for (int r : turn) {
      const double length = z.length[j][r] * (.975 + .045 * (rng() % 1000) / 1000.) + 10;
      vector<TuneLane> sec{{-1, z.h[j], false, true, y}};
      auto lanes = z.runs[j][r].lanes;
      shuffle(lanes.begin(), lanes.end(), rng);
      for (auto [k, c] : lanes)
        sec.insert(sec.end(), c, tuner.cut(k, length));
      if (sec.size() > 1)
        plan.push_back(std::move(sec));
    }
    y += z.h[j];
  }
  return plan;
}

// Anneal many plans side by side and drop the worst half again and again.
vector<TunePlan> tunePlans(Tuner &t, vector<TunePlan> plans, double seconds, mt19937 &rng, bool debug) const {
  struct Chain {
    TunePlan cur, top;
    double e, best;
  };
  vector<Chain> chains;
  vector<pair<double, TunePlan>> found;
  for (auto &p : plans) {
    double e = t.rate(p);
    chains.push_back({p, p, e, e});
  }
  if (chains.empty())
    return {};
  const auto begin = Clock::now();
  const int all = chains.size();
  long evals = 0;
  double first = inf;
  for (auto &c : chains)
    first = min(first, c.e);
  auto better = [](auto &a, auto &b) { return a.best < b.best; };
  for (;;) {
    const double part = chrono::duration<double>(Clock::now() - begin).count() / seconds;
    if (part >= 1 || expired())
      break;
    const size_t live = max(4, int(all * pow(.5, floor(part * 5))));
    if (live < chains.size()) {
      stable_sort(chains.begin(), chains.end(), better);
      for (size_t j = live; j < chains.size(); ++j)
        found.push_back({chains[j].best, chains[j].top});
      chains.resize(live);
    }
    const double temp = 25 * pow(.03, part);
    for (auto &c : chains)
      for (int k = 0; k < 200; ++k) {
        TunePlan q = c.cur;
        if (!t.mutate(q, rng))
          continue;
        const double e = t.rate(q);
        ++evals;
        if (e < c.e || exp((c.e - e) / temp) > (rng() % 1000003) / 1000003.) {
          c.e = e, c.cur = std::move(q);
          if (e < c.best - 1e-6) {
            c.best = e, c.top = c.cur;
            if (part > .8)
              found.push_back({e, c.top});
          }
        }
      }
  }
  for (auto &c : chains)
    found.push_back({c.best, c.top});
  stable_sort(found.begin(), found.end(), [](auto &a, auto &b) { return a.first < b.first; });
  vector<TunePlan> out;
  double last = -inf;
  for (auto &[cost, plan] : found) {
    if (cost < last + .6)
      continue;
    last = cost;
    out.push_back(std::move(plan));
    if (out.size() >= 60)
      break;
  }
  if (debug)
    cerr << "tune " << all << " plans " << first << " -> " << found[0].first << " evals " << evals << "\n";
  return out;
}
