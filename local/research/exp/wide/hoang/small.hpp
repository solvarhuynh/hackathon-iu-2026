// Insertion of small pieces into the real voids of a squeezed draft, by Le Minh Hoang (option-1).
static constexpr bool ONE = false;
struct Cavities : Map {
  Cavities(double width, double height, double grid) : Map(width, height, grid) {}
  // Distances only decrease when a piece is added. Refresh a window around it
  // and append the new local maxima. Stale maxima are re-read when used.
  void add(const B &b, double reach) {
    mark(b);
    int x0 = max(1, int((b.low.x - reach) / step)),
        x1 = min(nx - 2, int((b.high.x + reach) / step)),
        y0 = max(1, int((b.low.y - reach) / step)),
        y1 = min(ny - 2, int((b.high.y + reach) / step));
    for (int y = y0; y <= y1; y++)
      for (int x = x0; x <= x1; x++) {
        auto *p = val.data() + nx * y + x;
        if (*p)
          *p = min(*p, min(min(p[-1], p[-nx]) + 1.f,
                           min(p[-nx - 1], p[-nx + 1]) + 1.4142f));
      }
    for (int y = y1; y >= y0; y--)
      for (int x = x1; x >= x0; x--) {
        auto *p = val.data() + nx * y + x;
        if (*p)
          *p = min(*p, min(min(p[1], p[nx]) + 1.f,
                           min(p[nx - 1], p[nx + 1]) + 1.4142f));
      }
    for (int y = y0; y <= y1; y++)
      for (int x = x0; x <= x1; x++) {
        auto *p = val.data() + nx * y + x;
        if (*p >= 1.f && *p >= p[-1] && *p >= p[1] && *p >= p[nx] &&
            *p >= p[-nx])
          spots.push_back({*p * step, V{x * step, y * step}});
      }
  }
};

// Find the tightest cavity that holds the piece. If none does, return the
// pose with the smallest estimated overlap.
Move nestle(const Cavities &map, int id, const Field &f, mt19937 &rng) const {
  Move win{id, {}, 0, -inf};
  if (f.poles.empty())
    return win;
  const double r = f.poles[0].r, gap = max(1., 2 * R - .01);
  auto test = [&](V p, double a, double floor) {
    double ca = cos(a), sa = sin(a), sc = 1e6;
    for (auto &h : f.poles) {
      V q{p.x + h.p.x * ca - h.p.y * sa, p.y + h.p.x * sa + h.p.y * ca};
      sc = min(sc, map.get(q) - h.r - gap);
      if (sc < floor)
        break;
    }
    return sc;
  };
  vector<pair<double, V>> spots;
  for (auto &s : map.spots) {
    double w = map.get(s.second);
    if (w >= .55 * r)
      spots.push_back({w, s.second});
  }
  // Tight voids first. Wide ones remain available for larger pieces.
  sort(spots.begin(), spots.end(),
       [](auto &a, auto &b) { return a.first < b.first; });
  for (auto &[w, c] : spots) {
    if (expired())
      break;
    Move local{id, {}, 0, -inf};
    for (int j = 0; j < (ONE ? 1 : 24); j++) {
      double a = j * pi / 12;
      V h = f.poles[0].p;
      V o = c - V{h.x * cos(a) - h.y * sin(a), h.x * sin(a) + h.y * cos(a)};
      double sc = test(o, a, local.score);
      if (sc > local.score)
        local = {id, o, a, sc};
    }
    if (local.score < max(-12., win.score - 5))
      continue;
    for (int k = 0; k < 60 && local.score < .3; k++) {
      double jump = k < 25 ? 8. : k < 45 ? 3. : 1.;
      auto ran = [&]() { return (int(rng() % 201) - 100) * .01 * jump; };
      V p = local.p + V{ran(), ran()};
      double a = local.a + ran() * (ONE ? 0. : .04);
      double sc = test(p, a, local.score);
      if (sc > local.score)
        local = {id, p, a, sc};
    }
    if (local.score > win.score)
      win = local;
    if (win.score >= 0)
      break;
  }
  return win;
}

// Outline samples locate a piece in the distance map more precisely than
// interior disks, whose union misses the corners of small rectangles.
struct Outline {
  vector<V> pts;
  double reach = 0;
  Outline(const B &b, double every) {
    V p = b.pts.back();
    for (V q : b.pts) {
      int n = max(1, int(ceil(sqrt(compaction::norm2(q - p)) / every)));
      for (int k = 0; k < n; k++)
        pts.push_back(p + (q - p) * (double(k) / n) - b.c);
      p = q;
    }
    for (V v : pts)
      reach = max(reach, sqrt(compaction::norm2(v)));
    // Distant points reject an infeasible pose earliest.
    stable_sort(pts.begin(), pts.end(), [](V a, V b) {
      return compaction::norm2(a) > compaction::norm2(b);
    });
  }
};
struct Seat {
  double cost;
  V p;
  double a;
  bool operator<(const Seat &o) const { return cost > o.cost; }
};
// Mean clearance around the outline, or a negative value on a collision.
static double snug(const Cavities &map, const Outline &o, V p, double a) {
  const double c = cos(a), s = sin(a);
  double sum = 0;
  for (V v : o.pts) {
    double d = map.get({p.x + v.x * c - v.y * s, p.y + v.x * s + v.y * c});
    if (d < 1.)
      return -1;
    sum += min(d, 16.);
  }
  return sum / o.pts.size();
}
// Propose poses whose largest interior disk touches the side of a cavity.
void seats(const Cavities &map, const Outline &o, const Pole &core,
           const vector<double> &angles, V low, V high,
           priority_queue<Seat> &heap) const {
  int x0 = max(1, int(low.x / map.step)),
      x1 = min(map.nx - 2, int(high.x / map.step));
  int y0 = max(1, int(low.y / map.step)),
      y1 = min(map.ny - 2, int(high.y / map.step));
  const double least = core.r / map.step, most = least + 2.6;
  for (int y = y0; y <= y1; y++) {
    if (expired())
      return;
    for (int x = x0; x <= x1; x++) {
      const float *q = map.val.data() + map.nx * y + x;
      const double d = *q;
      if (d < least)
        continue;
      // Keep the contour, plus the ridges of voids that are barely wider.
      if (d > most && !(d < least + 9 && d >= q[1] && d >= q[-1] &&
                        d >= q[map.nx] && d >= q[-map.nx]))
        continue;
      Seat best{inf, {}, 0};
      for (double a : angles) {
        double c = cos(a), s = sin(a);
        V p{x * map.step - core.p.x * c + core.p.y * s,
            y * map.step - core.p.x * s - core.p.y * c};
        double cost = snug(map, o, p, a);
        if (cost >= 0 && cost < best.cost)
          best = {cost, p, a};
      }
      if (best.cost < inf)
        heap.push(best);
    }
  }
}

// Return the number of copies seated without a collision on the map.
// stuck names the type that lacks room, or stays negative.
int insertSmall(RepairFit &fit, Layout &plan, const vector<int> &need,
                mt19937 &rng, double &missingArea, int &stuck, double worstCover) {
  if (fields.empty())
    for (int k = 0; k < int(shapes.size()); k++) {
      B temp(shapes[k], Pose{k, 0, 0, 0});
      temp.position();
      fields.emplace_back(temp);
    }
  auto &source = denseShapes.empty() ? shapes : denseShapes;
  Cavities map(fit.len, fit.width, 2);
  for (auto &b : fit.v) {
    b.position();
    map.mark(b);
  }
  map.distances();
  auto put = [&](int id, V p, double a) {
    B b(source[id], Pose{id, 0, 0, 0});
    b.c = p;
    b.a = a;
    b.position();
    map.add(b, 60);
    auto q = b.c - b.rotate(b.off);
    plan.poses.push_back({id, b.a, q.x, q.y});
    fit.v.push_back(b);
  };
  vector<int> missing;
  int seated = 0;
  double worst = 0;
  for (int id : order) {
    if (!need[id])
      continue;
    if (fields[id].poles.empty())
      return -1;
    B home(shapes[id], Pose{id, 0, 0, 0});
    home.position();
    const Outline outline(home, 5);
    const Pole core = fields[id].poles[0];
    vector<double> angles;
    for (int k = 0; k < (ONE ? 1 : 24); k++)
      angles.push_back(ONE ? 0. : shapes[id].angle + k * pi / 12);
    priority_queue<Seat> heap;
    seats(map, outline, core, angles, {0, 0}, {fit.len, fit.width}, heap);
    int left = need[id];
    while (left && !heap.empty()) {
      if (expired())
        return -1;
      Seat s = heap.top();
      heap.pop();
      // Later copies make old seats infeasible or tighter.
      double cost = snug(map, outline, s.p, s.a);
      if (cost < 0)
        continue;
      if (cost < s.cost - .3) {
        s.cost = cost;
        heap.push(s);
        continue;
      }
      put(id, s.p, s.a);
      seated++;
      left--;
      double r = 2 * outline.reach + 6;
      if (left)
        seats(map, outline, core, angles, s.p - V{r, r}, s.p + V{r, r}, heap);
    }
    missing.insert(missing.end(), left, id);
    missingArea += left * shapes[id].area;
    if (left * shapes[id].area > worst) {
      worst = left * shapes[id].area;
      stuck = id;
    }
  }
  // The rest starts with a small overlap. The neighbours have to make room.
  for (int id : missing) {
    if (expired())
      return -1;
    auto pos = nestle(map, id, fields[id], rng);
    if (pos.score < worstCover) {
      if (!expired())
        stuck = id;
      return -1;
    }
    put(id, pos.p, pos.a);
  }
  return seated;
}

