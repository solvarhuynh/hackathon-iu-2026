// Inside Solver, after laneplan.hpp. Two neighbouring lanes of different types usually
// leave a ragged gap. When their periods are close to a small ratio, a slight stretch
// gives both the same period and the bumps of one lane fit the hollows of the other.
struct LaneTie {
  int a = -1, b = -1;       // lane kinds, a lies below b
  int i = 1, j = 1;         // units of each lane in the common period
  bool ta = false, tb = false; // turned by 180 degrees
  double period = 0, phase = 0, depth = 0, start = 0;
};
vector<LaneTie> ties;

// Clearance from both lane edges to the material of one unit, in strips along the lane.
struct LaneEdge {
  Vec top, low; // absolute heights
  double period = 0, h = 0;
};
static constexpr double edgeStep = 1.5;
static double lanePeriod(const LaneKind &v) { return v.kind == 'r' ? v.u * v.cell : v.per; }
void turnPose(Pose &b, double h) const {
  double x0 = inf, y0 = inf, x1 = -inf, y1 = -inf, c = cos(b.a), s = sin(b.a);
  for (auto &w : shapes[b.id].v) {
    double x = c * w.x - s * w.y, y = s * w.x + c * w.y;
    x0 = min(x0, x), x1 = max(x1, x), y0 = min(y0, y), y1 = max(y1, y);
  }
  b = {b.id, b.a + pi, -b.x - (x1 - x0 + 2 * R), h - b.y - (y1 - y0 + 2 * R)};
}
// The rows of a lattice would collide when it is stretched.
static bool rigid(const LaneKind &v) { return v.kind == 't' || (v.kind == 'r' && v.r > 1); }
vector<Pose> laneUnit(const LaneKind &v) const {
  vector<Pose> out;
  if (v.kind != 'r') {
    double low = max(0, v.k) * v.cell;
    out.push_back({v.id, v.a - pi / 2, 0, low + v.inset});
    if (v.kind == 'a')
      out.push_back({v.id, v.a + pi / 2, v.y1, low - v.k * v.cell});
  } else
    for (int q = 0; q < v.r; ++q)
      out.push_back({v.id, v.a + (q % 2) * pi, ((q / 2) * v.vx + (q % 2) * v.i) % v.u * v.cell + (q % 2) * v.inset,
                     (q / 2) * v.per + (q % 2) * v.y1});
  return out;
}
// One period of a lane or of a chain of tied lanes. A chain ties a chain to one more lane.
vector<Pose> unitOf(const vector<LaneKind> &all, int k) const {
  if (all[k].kind != 't')
    return laneUnit(all[k]);
  const LaneTie &t = ties[k];
  vector<Pose> out;
  auto add = [&](int q, int units, bool turned, double phase, double base) {
    const auto unit = unitOf(all, q);
    for (int j = 0; j < units; ++j)
      for (auto b : unit) {
        b.x += j * t.period / units;
        if (turned)
          turnPose(b, all[q].h);
        b.x = fmod(b.x + phase, t.period);
        if (b.x < 0)
          b.x += t.period;
        b.y += base;
        out.push_back(b);
      }
  };
  add(t.a, t.i, t.ta, 0, 0);
  add(t.b, t.j, t.tb, t.phase, all[t.a].h - t.depth);
  return out;
}
LaneEdge laneEdge(const vector<LaneKind> &all, int kind) const {
  const LaneKind &v = all[kind];
  LaneEdge e;
  e.period = lanePeriod(v);
  e.h = v.h;
  for (auto &b : unitOf(all, kind)) {
    vector<Point> p;
    double x0 = inf, y0 = inf, x1 = -inf, c = cos(b.a), s = sin(b.a);
    for (auto &q : shapes[b.id].v) {
      p.push_back({c * q.x - s * q.y, s * q.x + c * q.y});
      x0 = min(x0, p.back().x), x1 = max(x1, p.back().x), y0 = min(y0, p.back().y);
    }
    size_t need = size_t((b.x + x1 - x0 + 2 * R) / edgeStep) + 2;
    if (e.top.size() < need)
      e.top.resize(need, -inf), e.low.resize(need, inf);
    for (size_t k = 0; k < p.size(); ++k) {
      Point u = p[k], w = p[(k + 1) % p.size()];
      if (u.x > w.x)
        swap(u, w);
      double ux = u.x - x0 + b.x + R, wx = w.x - x0 + b.x + R;
      double uy = u.y - y0 + b.y + R, wy = w.y - y0 + b.y + R;
      for (int j = max(0, int((ux - R) / edgeStep)); j <= int((wx + R) / edgeStep) && j < int(need); ++j) {
        double l = clamp(j * edgeStep - R, ux, wx), r = clamp((j + 1) * edgeStep + R, ux, wx);
        double yl = wx - ux > 1e-9 ? uy + (wy - uy) * (l - ux) / (wx - ux) : max(uy, wy);
        double yr = wx - ux > 1e-9 ? uy + (wy - uy) * (r - ux) / (wx - ux) : min(uy, wy);
        e.top[j] = max(e.top[j], max(yl, yr) + R);
        e.low[j] = min(e.low[j], min(yl, yr) - R);
      }
    }
  }
  return e;
}
// Free depth at the edge that faces the neighbour, for n units in the common period.
Vec laneHollow(const LaneEdge &e, int n, double period, bool top) const {
  int N = max(1, int(period / edgeStep));
  double q = period / N;
  Vec out(N, e.h);
  for (int t = 0; t < n; ++t)
    for (int k = 0; k < int(e.top.size()); ++k) {
      if (e.top[k] == -inf)
        continue;
      double free = max(0., top ? e.h - e.top[k] : e.low[k]);
      double x = t * period / n + k * edgeStep;
      for (int j = int(x / q); j <= int((x + edgeStep - 1e-9) / q); ++j)
        out[j % N] = min(out[j % N], free);
    }
  return out;
}

// Poses of two tied lanes in the frame of the pair.
mutable double unitLow = 0;
vector<Pose> tiedSequence(const vector<LaneKind> &all, const LaneTie &t, double length) const {
  vector<Pose> out;
  auto add = [&](int k, int units, bool turned, double phase, double base) {
    const LaneKind &v = all[k];
    auto unit = unitOf(all, k);
    const int last = min(3000, int((length + 2 * t.period) * units / t.period) + 1);
    for (int q = -last; q <= last; ++q)
      for (auto b : unit) {
        b.x += q * t.period / units;
        if (turned)
          turnPose(b, v.h);
        b.x += phase - t.start;
        b.y += base;
        if (b.x >= -1e-6 && b.x <= length)
          out.push_back(b);
      }
  };
  add(t.a, t.i, t.ta, 0, 0);
  add(t.b, t.j, t.tb, t.phase, all[t.a].h - t.depth);
  sort(out.begin(), out.end(), [](auto &a, auto &b) { return a.x < b.x; });
  if (!out.empty()) {
    unitLow = out[0].x;
    for (auto &b : out)
      b.x -= unitLow;
  }
  return out;
}

// price: value of one piece per type, scaled so that a full stack is worth 1 per mm.
void tieLanes(vector<LaneKind> &all, const Vec &price, double seconds, double typical,
              double reuse) {
  constexpr double least = 3; // mm of width a tie has to win
  ties.assign(all.size(), {});
  const int width = int(floor(W + 1e-6)), n = all.size();
  auto begin = Clock::now();
  auto spent = [&] { return chrono::duration<double>(Clock::now() - begin).count(); };
  vector<LaneEdge> edge(n);
  vector<double> waste(n), hope(n);
  vector<int> use, chains;
  const int rounds = int(knob("CHAIN", 0)), wide = int(knob("CHAINS", 400));
  const double more = knob("CHAIN_SEC", 1);
  auto mean = [&](const Vec &v) { return accumulate(v.begin(), v.end(), 0.) / v.size(); };
  for (int k = 0; k < n; ++k) {
    auto &v = all[k];
    // Width this lane wastes at the current prices. A tie has to win it back.
    waste[k] = v.h - W * price[v.id] * max(v.rate - reuse * v.lost / typical, .3 * v.rate);
    if (waste[k] > 90)
      continue;
    edge[k] = laneEdge(all, k);
    if (edge[k].period < 20)
      continue;
    hope[k] = max(mean(laneHollow(edge[k], 1, edge[k].period, true)), mean(laneHollow(edge[k], 1, edge[k].period, false))) - waste[k];
    use.push_back(k);
  }
  sort(use.begin(), use.end(), [&](int a, int b) { return hope[a] > hope[b]; });
  struct Try {
    double hope;
    int a, b, i, j;
  };
  for (int round = 0; round <= rounds; ++round) {
  if (round)
    begin = Clock::now(), seconds = more;
  vector<Try> tries;
  if (!round)
  for (size_t q = 0; q < use.size(); ++q)
    for (size_t r = q; r < use.size(); ++r) {
      int a = use[q], b = use[r];
      if (hope[a] + hope[b] < least)
        break;
      if (all[a].h + all[b].h > width + 40)
        continue;
      for (int i = 1; i <= 3; ++i)
        for (int j = 1; j <= 3; ++j) {
          if (i > 1 && i == j)
            continue;
          double pa = i * edge[a].period, pb = j * edge[b].period, P = max(pa, pb);
          double loss = (1 - pa / P) * all[a].h + (1 - pb / P) * all[b].h;
          if (P > 1500 || hope[a] + hope[b] - loss < least)
            continue;
          if ((rigid(all[a]) && pa < P - 1e-6) || (rigid(all[b]) && pb < P - 1e-6))
            continue;
          tries.push_back({hope[a] + hope[b] - loss, a, b, i, j});
        }
    }
  for (int a : round ? chains : vector<int>{})
    for (int b : use) {
      if (hope[a] + hope[b] < least)
        break;
      if (all[a].h + all[b].h > width + 40)
        continue;
      for (int j = 1; j <= 6; ++j) {
        const double pb = j * edge[b].period, P = edge[a].period, loss = (1 - pb / P) * all[b].h;
        if (pb > P + 1e-6)
          break;
        if (hope[a] + hope[b] - loss < least || (rigid(all[b]) && pb < P - 1e-6))
          continue;
        tries.push_back({hope[a] + hope[b] - loss, a, b, 1, j});
      }
    }
  sort(tries.begin(), tries.end(), [](auto &a, auto &b) { return a.hope > b.hope; });
  struct Side {
    Vec v;
    double mean;
    vector<int> order;
  };
  map<tuple<int, int, int, int>, Side> cache; // kind, units, period, side
  vector<pair<double, LaneTie>> found;
  for (auto &z : tries) {
    if (expired() || spent() > seconds)
      break;
    int a = z.a, b = z.b, i = z.i, j = z.j;
    double pa = i * edge[a].period, pb = j * edge[b].period, P = max(pa, pb);
    double loss = (1 - pa / P) * all[a].h + (1 - pb / P) * all[b].h;
    auto side = [&](int k, int units, bool top) -> Side & {
      auto key = make_tuple(k, units, int(P * 100), int(top));
      auto it = cache.find(key);
      if (it == cache.end()) {
        Side s;
        s.v = laneHollow(edge[k], units, P, top);
        s.mean = mean(s.v);
        s.order.resize(s.v.size());
        iota(s.order.begin(), s.order.end(), 0);
        sort(s.order.begin(), s.order.end(), [&](int x, int y) { return s.v[x] < s.v[y]; });
        it = cache.emplace(key, std::move(s)).first;
      }
      return it->second;
    };
    LaneTie best;
    best.depth = loss + waste[a] + waste[b] + least;
    for (int f = 0; f < 4; ++f) {
      bool ta = f & 1, tb = f & 2;
      // The upper edge of a turned lane is its lower edge read backwards.
      Side &A = side(a, i, !ta), &B = side(b, j, tb);
      if (A.mean + B.mean < best.depth)
        continue;
      const int N = A.v.size();
      for (int s = 0; s < N; ++s) {
        double d = inf;
        for (int x : A.order) {
          int at = ta ? N - 1 - x : x, y = at - s;
          y = y < 0 ? y + N : y;
          if (tb)
            y = N - 1 - y;
          d = min(d, A.v[x] + B.v[y]);
          if (d <= best.depth)
            break;
        }
        if (d > best.depth)
          best = {a, b, i, j, ta, tb, P, s * P / N, d};
      }
    }
    if (best.a >= 0)
      found.push_back({best.depth - loss - waste[a] - waste[b], best});
  }
  sort(found.begin(), found.end(), [](auto &a, auto &b) { return a.first > b.first; });
  if (found.size() > 6000)
    found.resize(6000);
  chains.clear();
  for (auto &[gain, t] : found) {
    LaneKind v;
    v.kind = 't';
    v.h = int(ceil(all[t.a].h + all[t.b].h - t.depth));
    if (v.h > width)
      continue;
    v.per = t.period;
    // Start the ties at the piece that leaves the least cloth empty at the ragged ends.
    t.start = 0;
    auto unit = tiedSequence(all, t, t.period - 1e-3);
    vector<double> reach;
    for (auto &p : unit) {
      double x0 = inf, x1 = -inf, c = cos(p.a), s = sin(p.a);
      for (auto &q : shapes[p.id].v) {
        double x = c * q.x - s * q.y;
        x0 = min(x0, x), x1 = max(x1, x);
      }
      reach.push_back(x1 - x0 + 2 * R);
      v.by = max(v.by, reach.back());
    }
    double least = inf, from = 0;
    for (auto &p : unit) {
      map<int, pair<double, double>> sum; // rate and loss per type
      double cost = 0;
      for (size_t k = 0; k < unit.size(); ++k) {
        double lost = (fmod(unit[k].x - p.x + t.period, t.period) + reach[k]) / t.period - .75;
        sum[unit[k].id].first += 1 / t.period;
        sum[unit[k].id].second += lost;
        cost += lost * shapes[unit[k].id].area;
      }
      if (cost >= least)
        continue;
      least = cost;
      from = p.x + unitLow;
      v.more.clear();
      for (auto &[id, x] : sum)
        v.more.push_back({id, x.first, x.second});
      v.id = v.more[0].id;
      v.rate = v.more[0].rate;
      v.lost = v.more[0].lost;
      v.more.erase(v.more.begin());
    }
    t.start = from;
    all.push_back(v);
    ties.push_back(t);
    if (round < rounds && int(chains.size()) < wide) {
      const int k = all.size() - 1;
      edge.resize(all.size()), waste.resize(all.size()), hope.resize(all.size());
      edge[k] = laneEdge(all, k);
      // Its own gain counts already, the next lane only has to win back what that lane wastes.
      waste[k] = 0;
      hope[k] = max(mean(laneHollow(edge[k], 1, edge[k].period, true)), mean(laneHollow(edge[k], 1, edge[k].period, false)));
      chains.push_back(k);
    }
  }
  if (getenv("SEAMNEST_LANE_DEBUG"))
    cerr << "ties round " << round << " tries " << tries.size() << " found " << found.size() << " best " << (found.empty() ? 0 : found[0].first) << " t " << spent() << "\n";
  }
}
