// Nonlinear repair for polygonal layouts. Candidate layouts may overlap.
// Only save an exact fit on the original sheet, then recheck it in Python.
using V = compaction::Vector2;
using B = compaction::Body;
struct RepairFit : compaction::Squeeze {
  // Reuse inverse edge lengths and ray slopes for all nearby vertices
  // at this pose. Invalidate the cache after every continuous update.
  struct Edge {
    V p, dir;
    double ey, r2, slope;
  };
  vector<vector<Edge>> edges;
  bool linearize(double pad) {
    edges.resize(v.size());
    for (auto &group : edges)
      group.clear();
    int first = -1, second = -1;
    return sweep(pad, [&](int i, int j, double range) {
      if (seeCross) {
        // sweep visits (i, j) and then (j, i). Push a crossing pair once.
        if (i == second && j == first) {
          first = second = -1;
          return;
        }
        if (crossing(i, j)) {
          first = i;
          second = j;
          return;
        }
      }
      nearest(i, j, range);
    });
  }
  // Two pieces can cross like a plus sign with every vertex far outside the
  // other. The vertex contacts then report no loss, and even hold the pair in
  // place. Replace them by one push that pulls the shortest end back through
  // the overlap. Pushing by the width of the overlap would only slide it.
  bool seeCross = false;
  bool crossing(int i, int j) {
    const auto &a = v[i], &b = v[j];
    const V low{max(a.low.x, b.low.x), max(a.low.y, b.low.y)},
        high{min(a.high.x, b.high.x), min(a.high.y, b.high.y)};
    if (a.rad || b.rad || low.x >= high.x || low.y >= high.y)
      return false;
    auto within = [&](V p, V q) {
      return max(p.x, q.x) >= low.x && min(p.x, q.x) <= high.x &&
             max(p.y, q.y) >= low.y && min(p.y, q.y) <= high.y;
    };
    // Crossings on each outline, keyed by edge and position along that edge.
    struct Cut {
      int edge;
      double t;
      V p;
    };
    vector<Cut> cuts[2];
    const int na = a.pts.size(), nb = b.pts.size();
    vector<int> sides;
    for (int k = 0; k < nb; k++)
      if (within(b.pts[k], b.pts[(k + 1) % nb]))
        sides.push_back(k);
    for (int h = 0; h < na && !sides.empty(); h++) {
      const V p = a.pts[h], q = a.pts[(h + 1) % na];
      if (!within(p, q))
        continue;
      for (int k : sides) {
        const V u = b.pts[k], t = b.pts[(k + 1) % nb];
        const double s1 = turn(q - p, u - p), s2 = turn(q - p, t - p);
        const double r1 = turn(t - u, p - u), r2 = turn(t - u, q - u);
        if (s1 * s2 < 0 && r1 * r2 < 0) {
          const V x = u + (t - u) * (s1 / (s1 - s2));
          cuts[0].push_back({h, r1 / (r1 - r2), x});
          cuts[1].push_back({k, s1 / (s1 - s2), x});
        }
      }
    }
    if (cuts[0].size() < 2)
      return false;
    // A vertex well inside the other piece already gives a contact.
    for (const auto &[from, to] : {pair{&a, &b}, pair{&b, &a}})
      for (V q : from->pts) {
        if (q.x < low.x || q.x > high.x || q.y < low.y || q.y > high.y ||
            !separation::insidePoly(to->pts, q))
          continue;
        double near = inf;
        V r = to->pts.back();
        for (V t : to->pts) {
          near = min(near, separation::segDist(q, r, t));
          r = t;
        }
        if (near > 1)
          return false;
      }
    double least = inf;
    V along{0, 0}, tip{0, 0};
    for (int side = 0; side < 2; side++) {
      auto &list = cuts[side];
      const auto &pts = side ? b.pts : a.pts;
      const int n = pts.size(), m = list.size();
      sort(list.begin(), list.end(), [](const Cut &x, const Cut &y) {
        return x.edge != y.edge ? x.edge < y.edge : x.t < y.t;
      });
      for (int k = 0; k < m; k++) {
        const Cut &from = list[k], &to = list[(k + 1) % m];
        int inner = to.edge - from.edge;
        if (inner < 0 || (inner == 0 && k + 1 == m))
          inner += n;
        const V chord = to.p - from.p;
        const double size = sqrt(norm2(chord));
        if (!inner || size < 1e-6)
          continue;
        V dir = V{-chord.y, chord.x} * (1 / size), far = from.p;
        double sum = 0;
        for (int q = 1; q <= inner; q++)
          sum += dot(pts[(from.edge + q) % n] - from.p, dir);
        if (sum < 0)
          dir = dir * -1;
        double top = -inf, bottom = inf;
        for (int q = 1; q <= inner; q++) {
          const V x = pts[(from.edge + q) % n];
          if (dot(x, dir) > top) {
            top = dot(x, dir);
            far = x;
          }
        }
        for (auto &c : list)
          bottom = min(bottom, dot(c.p, dir));
        if (top - bottom < least) {
          least = top - bottom;
          // Pull piece a against dir, or push it along when the end is of b.
          along = side ? dir : dir * -1;
          tip = far;
        }
      }
    }
    if (least >= inf || least < .05)
      return false;
    add(i, j, tip, tip, along, least + clearance);
    return true;
  }
  void nearest(int i, int j, double pad) {
    const auto &a = v[i];
    auto &b = v[j];
    int n = b.pts.size();
    auto &cache = edges[j];
    if (cache.empty()) {
      cache.resize(n);
      auto p = b.pts.back();
      for (int k = 0; k < n; k++) {
        auto q = b.pts[k], d = q - p;
        cache[k] = {p, d, q.y, 1 / max(1e-18, norm2(d)),
                    d.y == 0 ? 0. : d.x / d.y};
        p = q;
      }
    }
    for (auto p : a.pts) {
      if (p.x < b.low.x - pad || p.x > b.high.x + pad || p.y < b.low.y - pad ||
          p.y > b.high.y + pad)
        continue;
      double dist = inf;
      V hit{0, 0};
      bool inside = false;
      for (int k = 0; k < n; k++) {
        auto &e = cache[k];
        V d = p - e.p;
        if ((e.p.y > p.y) != (e.ey > p.y) && d.x < d.y * e.slope)
          inside = !inside;
        double t = clamp(dot(d, e.dir) * e.r2, 0., 1.);
        V q = e.p + e.dir * t;
        double gap2 = norm2(q - p);
        if (gap2 < dist) {
          dist = gap2;
          hit = q;
        }
      }
      if (dist > pad * pad && !inside)
        continue;
      double d = sqrt(max(1e-20, dist)) * (inside ? -1. : 1.);
      add(i, j, p, hit, (p - hit) * (1 / d), clearance - d);
    }
  }
};
bool crossAware = false;
RepairFit startFit(const Layout &pl) {
  RepairFit a;
  a.locked = 0;
  a.spin = !ONE;
  a.seeCross = crossAware;
  a.width = W - 2 * R;
  a.clearance = 2 * R + .025;
  a.margin = .035;
  a.len = L - 2 * R;
  a.v.reserve(pl.poses.size());
  for (auto p : pl.poses)
    a.v.emplace_back(shapes[p.id], p);
  return a;
}
bool saveFit(RepairFit &a, Layout &pl) {
  if (a.violation >= .02)
    return false;
  // A final pass through the common exact predicates protects against
  // numerical differences from the cached polygon traversal.
  if (!static_cast<compaction::Squeeze &>(a).linearize(a.clearance + 1.) ||
      a.violation >= .02 || a.crosses())
    return false;
  pl.used = 0;
  for (int i = 0; i < int(a.v.size()); i++) {
    auto &b = a.v[i];
    auto p = b.c - b.rotate(b.off);
    pl.poses[i] = {b.id, b.a, p.x, p.y};
    pl.used = max(pl.used, b.high.x + 2 * R);
  }
  return true;
}
// Rasterize just for searching distant voids. Two chamfer sweeps
// approximate the distance to the nearest occupied point or sheet edge.
struct Map {
  int nx, ny;
  double step;
  vector<float> val;
  vector<pair<double, V>> spots;
  Map(double width, double height, double grid)
      : nx(int(width / grid) + 1), ny(int(height / grid) + 1), step(grid),
        val(nx * ny, 1e4) {
    for (int x = 0; x < nx; x++)
      val[x] = val[x + (ny - 1) * nx] = 0;
    for (int y = 0; y < ny; y++)
      val[y * nx] = val[y * nx + nx - 1] = 0;
  }
  void mark(const B &b) {
    vector<double> xs;
    xs.reserve(8);
    for (int y = max(0, int(ceil(b.low.y / step)));
         y < ny && y * step <= b.high.y; y++) {
      double h = y * step;
      xs.clear();
      auto p = b.pts.back();
      for (auto q : b.pts) {
        if ((p.y > h) != (q.y > h))
          xs.push_back((p.x + (q.x - p.x) * (h - p.y) / (q.y - p.y)) / step);
        p = q;
      }
      sort(xs.begin(), xs.end());
      for (size_t k = 1; k < xs.size(); k += 2) {
        int i = max(0, int(ceil(xs[k - 1]))),
            j = min(nx - 1, int(floor(xs[k])));
        if (i <= j)
          std::fill(val.data() + y * nx + i, val.data() + y * nx + j + 1, 0.);
      }
    }
  }
  void distances() {
    for (int y = 1; y < ny - 1; y++)
      for (int x = 1; x < nx - 1; x++) {
        auto *p = val.data() + nx * y + x;
        if (*p)
          *p = min(min(p[-1], p[-nx]) + 1.f,
                   min(p[-nx - 1], p[-nx + 1]) + 1.4142f);
      }
    for (int y = ny - 2; y > 0; y--)
      for (int x = nx - 2; x > 0; x--) {
        auto *p = val.data() + nx * y + x;
        if (*p)
          *p = min(*p, min(min(p[1], p[nx]) + 1.f,
                           min(p[nx - 1], p[nx + 1]) + 1.4142f));
      }
    for (int y = 1; y < ny - 1; y++)
      for (int x = 1; x < nx - 1; x++) {
        auto *p = val.data() + nx * y + x;
        if (*p >= 1.5f && *p >= p[-1] && *p >= p[1] && *p >= p[nx] &&
            *p >= p[-nx] && *p >= p[nx + 1] && *p >= p[-nx + 1] &&
            *p >= p[nx - 1] && *p >= p[-nx - 1])
          spots.push_back({*p * step, V{x * step, y * step}});
      }
    sort(spots.begin(), spots.end(),
         [](auto &a, auto &b) { return a.first > b.first; });
  }
  double get(V p) const {
    double x = p.x / step, y = p.y / step;
    if (x < 0 || x >= nx - 1 || y < 0 || y >= ny - 1)
      return min({x, y, nx - 1 - x, ny - 1 - y}) * step;
    int i = int(x), j = int(y);
    x -= i;
    y -= j;
    auto q = val.data() + i + nx * j;
    return ((q[0] * (1 - x) + q[1] * x) * (1 - y) +
            (q[nx] * (1 - x) + q[nx + 1] * x) * y) *
           step;
  }
};
// Cover a piece with interior disks. Match the largest disk to a
// distance maximum and refine translation and angle using the others.
struct Pole {
  V p;
  double r;
};
struct Field {
  vector<Pole> poles;

  Field(const B &b) {
    vector<Pole> all;
    double g = max(2.5, b.scale / 24);
    for (double x = b.low.x + .5 * g; x < b.high.x; x += g)
      for (double y = b.low.y + .5 * g; y < b.high.y; y += g) {
        V q{x, y};
        if (!separation::insidePoly(b.pts, q))
          continue;
        double d = inf;
        V p = b.pts.back();
        for (auto z : b.pts) {
          d = min(d, separation::segDist(q, z, p));
          p = z;
        }
        all.push_back({q - b.c, sqrt(d)});
      }
    for (int i = 0; i < 16 && !all.empty(); i++) {
      double best = 0;
      Pole add{};
      for (auto h : all) {
        double score = h.r;
        for (auto t : poles)
          score =
              min(score, sqrt(compaction::norm2(t.p - h.p)) + .35 * h.r - t.r);
        if (score > best) {
          best = score;
          add = h;
        }
      }
      if (best < 1)
        break;
      poles.push_back(add);
    }
  }
};
struct Move {
  int idx;
  V p;
  double a, score;
};
Move seek(const Map &map, int idx, const B &orig, const Field &f,
          mt19937 &rng) {
  Move win{idx, {}, 0, -inf};
  if (f.poles.empty())
    return win;
  double r = f.poles[0].r;
  const double gap = max(1., 2 * R - .01);
  auto test = [&](V p, double a) {
    double ca = cos(a), sa = sin(a);
    auto world = [&](V t) {
      return V{p.x + t.x * ca - t.y * sa, p.y + t.x * sa + t.y * ca};
    };
    double sc = 1e6;
    for (auto h : f.poles) {
      sc = min(sc, map.get(world(h.p)) - h.r - gap);
      if (sc < win.score - 3)
        return sc;
    }
    double sum = 0;
    for (auto h : f.poles) {
      double d = min(0., map.get(world(h.p)) - h.r - gap);
      sum += d * d;
    }
    return sc - .5 * sqrt(sum / f.poles.size());
  };
  auto check = [&](V p, double a) {
    double sc = test(p, a);
    if (sc > win.score)
      win = {idx, p, a, sc};
  };
  int k = 0;
  for (auto [w, c] : map.spots) {
    if (w < r - 22 || w < r + win.score - 4 || k++ > 60)
      break;
    for (int j = 0; j < 24; j += ONE ? (TWO ? 12 : 24) : 1) {
      double a = j * pi / 12 - orig.a;
      V h = f.poles[0].p;
      V o = c - V{h.x * cos(a) - h.y * sin(a), h.x * sin(a) + h.y * cos(a)};
      check(o, a);
    }
  }
  if (win.score < -100)
    return win;
  for (int k = 0; k < 45; k++) {
    double jump = (k < 20 ? 6. : 2.);
    double ang = win.a + (int(rng() % 201) - 100) * .001 * jump * (ONE ? 0. : .4);
    V p = win.p + V{(int(rng() % 201) - 100) * jump * .01,
                    (int(rng() % 201) - 100) * jump * .01};
    check(p, ang);
  }
  win.a += orig.a;
  return win;
}
vector<Field> fields;
// Weight movable pieces by the load on their contacts. Temporarily
// exclude a moved copy so the next proposal can release a different jam.
bool shift(RepairFit &a, mt19937 &rng, vector<int> &tabu) {
  vector<double> weight(a.v.size(), 0), pressure(shapes.size());
  vector<int> index(shapes.size(), -1);
  for (auto &e : a.constraints)
    if (e.depth > 0) {
      weight[e.i / 3] += e.depth * e.depth;
      if (e.j >= 0)
        weight[e.j / 3] += e.depth * e.depth;
    }
  for (int j = 0; j < int(a.v.size()); j++) {
    int i = a.v[j].id;
    if (tabu[j] > 0) {
      --tabu[j];
      continue;
    }
    if (weight[j] > pressure[i]) {
      pressure[i] = weight[j];
      index[i] = j;
    }
  }
  Map m(a.len, a.width, 5);
  for (auto &b : a.v)
    m.mark(b);
  m.distances();
  if (m.spots.empty())
    return false;
  vector<Move> tries;
  for (int i : order) {
    if (expired())
      return false;
    int idx = index[i];
    if (idx < 0 || shapes[i].area > 32000 || pressure[i] < 1e-6)
      continue;
    auto &b = a.v[idx];
    if (fields.empty()) {
      for (int k = 0; k < int(shapes.size()); k++) {
        if (expired()) {
          fields.clear();
          return false;
        }
        B temp(shapes[k], Pose{k, 0, 0, 0});
        temp.position();
        fields.emplace_back(temp);
      }
    }
    auto f = fields[i];
    for (auto &h : f.poles)
      h.p = b.rotate(h.p);
    auto cand = seek(m, idx, b, f, rng);
    if (cand.score < -15)
      continue;
    double cost = max(-cand.score, 0.);
    cand.score = (.1 + pressure[i]) / (1 + .22 * cost * cost) *
                 pow(2000 / shapes[i].area, .1);
    tries.push_back(cand);
  }
  if (tries.empty())
    return false;
  sort(tries.begin(), tries.end(),
       [](auto &x, auto &y) { return x.score > y.score; });
  auto act = tries[rng() % min(size_t(2), tries.size())];
  auto &b = a.v[act.idx];
  b.c = act.p;
  b.a = act.a;
  tabu[act.idx] = 5;
  return true;
}

// Track the least-squares residual at full sheet size. Extrapolate short
// successful steps, recompute contacts, and keep the best actual poses.
double smooth(RepairFit &a, Layout &pl, int rounds) {
  double width = a.width, len = a.len;
  double x = max(len, pl.used - 2 * R), y = width;
  for (auto &b : a.v) {
    b.position();
    y = max(y, b.high.y);
  }
  double best = inf;
  int stalled = 0;
  RepairFit found;
  for (int t = 0; t < rounds && !expired(); t++) {
    a.len = max(len, x * .991);
    a.width = max(width, y * .98);
    if (!a.linearize(t < 2 ? 18 : 8))
      break;
    if (a.len == len && a.width == width) {
      if (saveFit(a, pl))
        return 0;
      if (a.total == 0)
        break;
      if (a.total < best) {
        if (a.total < best * .95)
          stalled = 0;
        else
          stalled++;
        best = a.total;
        found = a;
      } else
        stalled++;
      if (stalled >= 4)
        break;
    }
    a.weight = (x > len || y > width) ? .004 : (a.total > 30 ? .001 : 0);
    vector<V> p;
    vector<double> ang;
    for (auto &b : a.v) {
      p.push_back(b.c);
      ang.push_back(b.a);
    }
    a.descend(a.total > 1 ? 90 : 180, 1 - a.len / x, 1 - a.width / y);
    if (x == len && y == width && t > 0 && a.total > .2 && a.total < 5000) {
      double maxChange = 0;
      for (int i = 0; i < int(a.v.size()); i++) {
        auto &b = a.v[i];
        maxChange = max(maxChange, sqrt(compaction::norm2(b.c - p[i])) +
                                       abs(b.a - ang[i]) * b.scale);
      }
      double factor = min(1.4, 2. / (maxChange + 1e-6));
      for (int i = 0; i < int(a.v.size()); i++) {
        auto &b = a.v[i];
        b.c = b.c + (b.c - p[i]) * factor;
        b.a += (b.a - ang[i]) * factor;
      }
    }
    x = a.len;
    y = a.width;
  }
  if (best < inf)
    a = std::move(found);
  return best;
}
// Sample horizontal chords through the actual polygon, positioning poses at
// real scale. Only the proposal envelope is coarse; check actual geometry.
static void sampleChords(Profile &f, const Shape &s, double slack) {
  int n = f.size();
  if (n < 3)
    return;
  double h = f.h, span = slack * min(1.0, sqrt(s.area) / 92);
  n = max(2, int(round((h - 2 * span) / dy)));
  double shift = (dy * n - h) / 2;
  f.y += shift;
  f.l.assign(n, inf);
  f.r.assign(n, -inf);
  double c = cos(f.a), b = sin(f.a);
  auto rot = [&](Point p) {
    return Point{c * p.x - b * p.y + f.x, b * p.x + c * p.y + f.y};
  };
  auto prev = rot(s.v.back());
  for (auto v : s.v) {
    auto q = rot(v);
    int a1 = max(0, int(ceil(min(q.y, prev.y) / dy - .5)));
    int a2 = min(n - 1, int(floor(max(q.y, prev.y) / dy - .5)));
    if (q.y != prev.y) {
      double slope = (q.x - prev.x) / (q.y - prev.y);
      for (int j = a1; j <= a2; j++) {
        double x = q.x + slope * ((j + .5) * dy - q.y);
        double t = (R - span) * min(2., sqrt(1 + slope * slope));
        f.l[j] = min(f.l[j], x - t);
        f.r[j] = max(f.r[j], x + t);
      }
    }
    prev = q;
  }
  for (int j = 0; j < n; j++)
    if (f.l[j] >= f.r[j]) {
      f.l[j] = 0;
      f.r[j] = f.w;
    }
  f.sum = accumulate(f.l.begin(), f.l.end(), 0.);
}

void chords(double slack) {
  for (int i : order) {
    auto &group = singles[i];
    auto &s = shapes[i];
    if (s.radius || (!ONE && group.size() < 2))
      continue;
    for (auto &item : group) {
      sampleChords(item.p, s, slack);
      item.parts[0].y = item.p.y;
    }
  }
}

// Estimate how many copies fit across the roll at each angle. Allow the
// ordinary placement step to use these angles too, including partial columns.
// This is a proposal score only. saveFit still uses the original polygons.
void addRowAngles(int target, double slack) {
  for (int id : order) {
    const auto &s = shapes[id];
    if (s.area < 13500)
      continue;
    for (int t = 0; t < 2; ++t) {
      double base = s.angle + t * pi / 2, angle = base, best = inf;
      for (int k = -18; k <= 18; ++k) {
        if (expired())
          return;
        double phi = base + k * .0075;
        double c = cos(phi), sn = sin(phi);
        double x0 = inf, y0 = inf, x1 = -inf, y1 = -inf;
        for (auto q : s.v) {
          double x = c * q.x - sn * q.y, y = sn * q.x + c * q.y;
          x0 = min(x0, x);
          x1 = max(x1, x);
          y0 = min(y0, y);
          y1 = max(y1, y);
        }
        double h = y1 - y0 + 2 * R, w = x1 - x0 + 2 * R;
        if (h > W || w > L)
          continue;
        int rows = max(1, int(round((h - 2 * slack) / dy)));
        int copies = H / rows;
        if (copies < 2 || copies > s.count * target)
          continue;
        double unused = 1 - copies * rows / double(H);
        double cost = w * h * (1 + .68 * unused);
        if (cost < best) {
          angle = phi;
          best = cost;
        }
      }
      if (abs(angle - base) < .012)
        continue;
      for (int k = 0; k < 2; ++k) {
        Profile f(id, s, angle + pi * k, false, 0, false, true);
        if (f.size() && f.size() <= H && f.w <= L)
          singles[id].push_back({f, {{id, f.a, f.x, f.y}}});
      }
    }
  }
}

// The temporary chords are used solely for predicting a contact topology.
// Reject unsupported inputs before constructing an approximate layout.
Layout relocate(int target, int config, bool columns, bool mixed) {
  const bool spanOrder = columns && !mixed && config == 12;
  const bool rowAngles = columns && !mixed && config == 21;
  if (spanOrder || rowAngles)
    config = 2;
  if (!targetOnly || !locked.empty() || !warm.empty() || target < 1 ||
      shapes.empty() || config < 1 || config > (mixed ? 5 : columns ? 4 : 3))
    return {};
  double area = 0, small = 0;
  int count = 0;
  for (const auto &shape : shapes) {
    if (shape.radius || shape.v.size() < 3)
      return {};
    double part = shape.area * shape.count;
    area += part;
    if (shape.area < 5000)
      small += part;
    count += shape.count;
  }
  if (count * target > 1800 || area * target > (L - 2 * R) * (W - 2 * R))
    return {};
  // With many small fillers, less initial overlap preserves more voids.
  const bool tilt = config == 4;
  const bool optimizeOrder = config == 5;
  if (config == 2 || tilt || optimizeOrder) {
    // A sparse target can afford more conservative proposal envelopes.
    bool sparse = columns && area * target < .75 * (L - 2 * R) * (W - 2 * R);
    config = sparse || small > .08 * area ? 1 : 3;
  }
  Layout empty, sol;
  RepairFit opt;
  mode = 23;
  prepare();
  if (rowAngles)
    addRowAngles(target, config * .4);
  chords(config * .4);
  if (spanOrder) {
    // Prioritize pieces with a large envelope even if their filled area is
    // small. Use the extrema across available profiles, not a new rotation.
    vector<double> envelope(shapes.size());
    for (int id : order) {
      double shortest = inf, longest = 0;
      for (const auto &v : singles[id]) {
        longest = max({longest, v.p.h, v.p.w});
        shortest = min({shortest, v.p.h, v.p.w});
      }
      envelope[id] = shortest * longest;
    }
    auto previous = order;
    stable_sort(order.begin(), order.end(), [&](int a, int b) {
      return envelope[a] > envelope[b];
    });
    if (order == previous)
      return empty;
  }
  vector<Layout> all;
  beam(target, columns ? 6 : 5, -1, &all, 841, columns, tilt ? config * .4 : 0,
       mixed, optimizeOrder);
  double best = inf;
  for (auto &v : all) {
    if (expired())
      break;
    auto a = startFit(v);
    double loss = smooth(a, v, 17);
    if (!loss)
      return v;
    if (loss < best) {
      best = loss;
      opt = std::move(a);
      sol = v;
    }
  }
  if (best >= inf)
    return empty;
  return untangle(opt, sol, best);
}

// The remaining loss is measured on the original sheet. A search draft
// may be infeasible, and only saveFit can promote it to a complete layout.
unsigned shake = 731;
// left receives the residual of opt. patience scales the limits on stalls.
Layout untangle(RepairFit &opt, Layout &sol, double best, int steps = 180,
                double *left = nullptr, int patience = 1) {
  Layout empty;
  sol.used = L;
  vector<int> tabu(sol.poses.size());

  mt19937 randoms{shake};
  int age = 0;
  for (int k = 0; k < steps && !expired(); k++) {
    if (best > 1500 || (age >= 6 * patience && best > 400) ||
        (age >= 15 * patience && best > 70))
      break;
    RepairFit a = opt;
    // Switch to a local perturbation when distant jumps stop working.
    if (k && (best > 0.5 || age > 1)) {
      if ((k % 3 == 2 && age > 2) || !shift(a, randoms, tabu)) {
        vector<double> loss(a.v.size());
        for (auto &e : a.constraints)
          if (e.depth > 0) {
            loss[e.i / 3] += e.depth * e.depth;
            if (e.j >= 0)
              loss[e.j / 3] += e.depth * e.depth;
          }
        int idx = discrete_distribution<int>(loss.begin(), loss.end())(randoms);
        auto c = a.v[idx].c;
        double mag = 3. + randoms() % 16;
        for (auto &b : a.v) {
          double dist = sqrt(compaction::norm2(b.c - c));
          if (dist > 450)
            continue;
          auto ran = [&]() {
            return (int(randoms() % 201) - 100) * .01 * mag *
                   max(.1, 1 - dist / 450);
          };
          b.c = b.c + V{ran(), ran()};
          if (!ONE) b.a += ran() / b.scale;
        }
      }
    }
    empty.repairs++;
    double loss = smooth(a, sol, best < 1 ? 17 : 9);

    if (!loss) {
      sol.repairs = k + 1;
      return sol;
    }
    if (loss < best) {
      age = (loss < best * .96) ? 0 : age + 1;
      best = loss;
      opt = std::move(a);
    } else
      age++;
    if (age > 27 * patience)
      break;
  }
  if (left)
    *left = best;

  return empty;
}
