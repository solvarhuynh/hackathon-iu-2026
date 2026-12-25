// Inside Solver. Columns made of nested copies. The copies of a column
// zigzag, so that a bulge enters the recess of the copy above it. The usual
// dynamic program in ColumnSearch then joins neighbouring columns.
bool lattice = false, nested = false;
mutable vector<vector<ColumnSearch>> latticeCache;

// With two directions, SEAMNEST_KIND restricts a column to copies of the same
// direction ("same") or to alternating ones ("turn", the default). "both" compares them.
static bool allowed(bool turned) {
  static const char *kind = getenv("SEAMNEST_KIND");
  return !TWO || (kind && string(kind) == "both") ||
         (kind ? string(kind) : "turn") == (turned ? "turn" : "same");
}

// Horizontal displacement of q, raised by s strips, to the right of p.
static double clearRight(const Profile &p, const Profile &q, int s) {
  double x = -inf;
  for (int k = s; k < min(p.size(), q.size() + s); ++k)
    x = max(x, p.r[k] - q.l[k - s]);
  return x;
}

bool chain(ColumnSearch &c, const Profile &a, const Profile &b, double offset,
           int up, int down, int total) const {
  // Copy j uses profile a (even) or b (odd). b is displaced by offset.
  const int na = a.size(), nb = b.size();
  int copies = 1, top = 0;
  while (true) {
    int next = top + (copies % 2 ? up : down);
    if (next + (copies % 2 ? nb : na) > H)
      break;
    top = next;
    ++copies;
  }
  if (copies < 2 || total < copies)
    return false;
  c.id = a.id;
  c.copies = copies;
  c.stride = up;
  c.rows = na;
  vector<int> at{0};
  for (int j = 1; j < copies; ++j)
    at.push_back(at.back() + (j % 2 ? up : down));
  c.height = 0;
  double low = min(0., offset);
  for (int j = 0; j < copies; ++j)
    c.height = max(c.height, at[j] + (j % 2 ? nb : na));
  c.width = max(a.w - low, offset - low + b.w);
  c.slack = H - c.height;
  if (c.slack < 0)
    return false;
  for (int t = 0; t < 2; ++t) {
    c.left[t].assign(c.height, inf);
    c.right[t].assign(c.height, -inf);
    c.parts[t].clear();
  }
  for (int j = 0; j < copies; ++j) {
    const auto &f = j % 2 ? b : a;
    const double dx = (j % 2 ? offset : 0) - low;
    for (int k = 0; k < f.size(); ++k) {
      c.left[0][at[j] + k] = min(c.left[0][at[j] + k], dx + f.l[k]);
      c.right[0][at[j] + k] = max(c.right[0][at[j] + k], dx + f.r[k]);
    }
    c.parts[0].push_back({{a.id, f.a, f.x + dx, f.y}, at[j], f.size()});
  }
  if (ONE && !TWO) {
    c.left[1] = c.left[0];
    c.right[1] = c.right[0];
    c.parts[1] = c.parts[0];
    return true;
  }
  // The second state is the whole column turned by 180 degrees.
  for (int k = 0; k < c.height; ++k)
    if (c.left[0][k] < inf) {
      c.left[1][c.height - 1 - k] = c.width - c.right[0][k];
      c.right[1][c.height - 1 - k] = c.width - c.left[0][k];
    }
  for (auto &q : c.parts[0]) {
    // y is stored relative to the first strip of the copy.
    Pose p = q.pose;
    double y = p.y + q.top * dy;
    c.parts[1].push_back({{p.id, p.a + pi, c.width - p.x,
                           c.height * dy - y - (c.height - q.top - q.rows) * dy},
                          c.height - q.top - q.rows,
                          q.rows});
  }
  return true;
}

// Average pitch of a run, on a sample of offsets.
double meanPitch(const ColumnSearch &c) const {
  const int jump = max(1, c.slack / 12);
  auto pitch = [&](int a, int b, int d) {
    double x = -inf;
    for (int k = max(0, d); k < min(c.height, c.height + d); ++k)
      x = max(x, c.right[a][k] - c.left[b][k - d]);
    return x;
  };
  double best = pitch(0, 0, 0);
  for (int d = -c.slack; d <= c.slack; d += jump)
    best = min(best, .5 * (pitch(0, 1, d) + pitch(1, 0, -d)));
  return best;
}

// One direction only. need[k] is the smallest rise, in strips, that clears a
// copy displaced by (k - m) * 2 mm from the copy below it. The copy may rest
// in the recess below, or pass beside it.
struct Rise {
  vector<int> need;
  int m = 0;
  int at(double shift) const {
    int k = m + int(round(shift / 2));
    return k < 0 || k >= int(need.size()) ? 0 : need[k];
  }
};
Rise rises(const Profile &a, const Profile &b, const Shape &s,
           double slack) const {
  Rise out;
  const int m = max(1, int(ceil(a.w / 2)));
  vector<double> low(m, inf), high(m, -inf);
  // Top of the lower copy and bottom of the upper one, in 2 mm slabs.
  for (const Profile *f : {&a, &b}) {
    const double c = cos(f->a), sn = sin(f->a);
    auto rot = [&](Point v) {
      return Point{c * v.x - sn * v.y + f->x, sn * v.x + c * v.y + f->y};
    };
    Point p = rot(s.v.back());
    for (auto w : s.v) {
      const Point q = rot(w);
      const Point u = p.x <= q.x ? p : q, v = p.x <= q.x ? q : p;
      const bool steep = v.x - u.x < 1e-9;
      for (int k = max(0, int(u.x / 2)); k <= min(m - 1, int(v.x / 2)); ++k)
        for (double x : {max(u.x, 2. * k), min(v.x, 2. * k + 2)}) {
          const double y = steep ? u.y : u.y + (v.y - u.y) * (x - u.x) / (v.x - u.x);
          if (f == &a)
            high[k] = max({high[k], y, steep ? v.y : y});
          else
            low[k] = min({low[k], y, steep ? v.y : y});
        }
      p = q;
    }
  }
  const int n = a.size();
  vector<double> side(n + 1, -inf), back(n + 1, -inf);
  for (int j = 1; j < n; ++j) {
    side[j] = clearRight(a, b, j);
    for (int r = j; r < min(n, b.size() + j); ++r)
      back[j] = max(back[j], b.r[r - j] - a.l[r]);
  }
  out.m = m;
  out.need.assign(2 * m + 1, 0);
  for (int k = -m; k <= m; ++k) {
    double top = -inf;
    for (int x = max(0, k); x < min(m, m + k); ++x)
      if (high[x] > -inf && low[x - k] < inf)
        top = max(top, high[x] - low[x - k]);
    int rise = top > -inf ? int(ceil((top + 2 * R - slack) / dy)) : 0;
    int u = n;
    const auto &pass = k >= 0 ? side : back;
    while (u > 1 && pass[u - 1] <= abs(k) * 2.)
      --u;
    out.need[k + m] = max(1, min(rise, u));
  }
  return out;
}

// Copies follow shifts[j]. With a period, the neighbours of the same row are
// taken into account and the shifts wrap around it.
bool stack(ColumnSearch &c, const Profile (&f)[2], const Rise (&rise)[2][2],
           bool flip, double shift, double period, int total) const {
  const Profile &a = f[0];
  vector<double> x{0};
  vector<int> y{0};
  while (int(x.size()) < total) {
    const int j = x.size();
    double next = period ? fmod(j * shift, period) : (j % 2) * shift;
    int top = 0;
    for (int i = max(0, j - 4); i < j; ++i)
      for (int k = period ? -2 : 0; k <= (period ? 2 : 0); ++k)
        top = max(top, y[i] + rise[flip && i % 2][flip && j % 2].at(next - x[i] + k * period));
    top = max(top, y.back() + 1);
    if (top + a.size() > H)
      break;
    x.push_back(next);
    y.push_back(top);
  }
  if (x.size() < 2)
    return false;
  c.id = a.id;
  c.copies = x.size();
  c.rows = c.stride = a.size();
  c.height = y.back() + a.size();
  c.slack = H - c.height;
  c.width = *max_element(x.begin(), x.end()) + a.w;
  for (int t = 0; t < 2; ++t) {
    // With two directions the second state is the whole column turned round.
    const bool round = t && TWO;
    c.left[t].assign(c.height, inf);
    c.right[t].assign(c.height, -inf);
    c.parts[t].clear();
    for (size_t j = 0; j < x.size(); ++j) {
      const Profile &p = f[(flip && j % 2) != round];
      const double dx = round ? c.width - a.w - x[j] : x[j];
      const int top = round ? c.height - y[j] - a.size() : y[j];
      for (int k = 0; k < p.size(); ++k) {
        c.left[t][top + k] = min(c.left[t][top + k], dx + p.l[k]);
        c.right[t][top + k] = max(c.right[t][top + k], dx + p.r[k]);
      }
      c.parts[t].push_back({{p.id, p.a, p.x + dx, p.y}, top, p.size()});
    }
  }
  return true;
}

void upright(int id, int total, double slack, vector<ColumnSearch> &found) const {
  const auto &s = shapes[id];
  Profile a(id, s, 0, false, 0, false, true);
  if (!a.size() || a.size() > H / 2)
    return;
  sampleChords(a, s, slack);
  Profile b = a;
  if (TWO) {
    b = Profile(id, s, pi, false, 0, false, true);
    if (b.size() == 0)
      return;
    sampleChords(b, s, slack);
    if (b.size() != a.size())
      return;
  }
  const Profile f[2] = {a, b};
  const Rise rise[2][2] = {{rises(a, a, s, slack), rises(a, b, s, slack)},
                           {rises(b, a, s, slack), rises(b, b, s, slack)}};
  double pitch = 0;
  for (int k = 0; k < a.size(); ++k)
    pitch = max(pitch, a.r[k] - a.l[k]);
  vector<pair<double, ColumnSearch>> all;
  for (int flip = 0; flip < (TWO ? 2 : 1); ++flip)
  for (double period : {0., pitch})
    for (int q = 0; q < 24 && allowed(flip); ++q) {
      if (expired())
        return;
      ColumnSearch c;
      if (!stack(c, f, rise, flip, (period ? pitch : a.w) * q / 24, period, total))
        continue;
      const double tail = (c.slack * dy < 70 ? .9 : .5) * c.slack;
      c.score = meanPitch(c) * (c.height + tail) / c.copies;
      all.push_back({c.score, std::move(c)});
    }
  stable_sort(all.begin(), all.end(),
              [](auto &p, auto &q) { return p.first < q.first; });
  for (auto &[score, c] : all) {
    if (found.size() == 3 || score > all[0].first * 1.05)
      break;
    if (any_of(found.begin(), found.end(), [&](const ColumnSearch &o) {
          return o.copies == c.copies && abs(o.width - c.width) < .04 * a.w;
        }) || !c.transitions(c, c.pitch))
      continue;
    const int full = total / c.copies;
    for (double part : {1., .75, .5}) {
      int n = int(floor(full * part + 1e-9));
      if (n >= 1 && (c.lengths.empty() || n < c.lengths.back()))
        c.lengths.push_back(n);
    }
    if (!c.lengths.empty())
      found.push_back(std::move(c));
  }
}

void latticeRuns(int id, int target, double slack,
                 vector<ColumnSearch> &runs) const {
  const auto &s = shapes[id];
  const int total = target * s.count;
  if (latticeCache.size() != shapes.size())
    latticeCache.assign(shapes.size(), {});
  auto &found = latticeCache[id];
  if (found.empty()) {
    if (H > 1000 || total > 1800 || s.area < 5000 || s.radius)
      return;
    if (ONE && nested) {
      upright(id, total, slack, found);
      runs.insert(runs.end(), found.begin(), found.end());
      return;
    }
    struct Option {
      double score, angle, offset;
      int up, down, copies;
      bool turned;
    };
    vector<Option> options;
    for (int k = 0; k < 36; ++k) {
      if (expired())
        return;
      // Dense near the bounding box, sparse elsewhere.
      const int j = k / 2 % 9;
      const double delta = (double[]){0, .035, -.035, .08, -.08, .16, -.16, .32, -.32}[j];
      const double angle = ONE ? 0. : s.angle + (k % 2) * pi / 2 + (k >= 18 ? pi : 0) + delta;
      if (k >= (ONE ? 1 : 18))
        break;
      Profile a(id, s, angle, false, 0, false, true),
          back(id, s, angle + pi, false, 0, false, true);
      if (!a.size() || a.size() > H / 2 || !back.size() || back.size() > H / 2)
        continue;
      sampleChords(a, s, slack);
      sampleChords(back, s, slack);
      for (int turned = 0; turned < (ONE && !TWO ? 1 : 2); ++turned) {
        if (!allowed(turned))
          continue;
        const Profile &b = turned ? back : a;
        const int na = a.size(), nb = b.size();
        // need[k]: offset at which the copy above is clear when it starts
        // k strips higher. It may pass on the right only, then return left.
        vector<double> up(na + 1, -inf), down(nb + 1, -inf);
        for (int t = 1; t < na; ++t)
          up[t] = clearRight(a, b, t);
        for (int t = 1; t < nb; ++t) {
          double x = -inf;
          for (int r = t; r < min(nb, na + t); ++r)
            x = max(x, a.r[r - t] - b.l[r]);
          down[t] = x;
        }
        int lastUp = -1, lastDown = -1;
        for (int q = 0; q <= 14; ++q) {
          const double offset = a.w * .05 * q;
          int u = na, d = nb;
          while (u > 1 && up[u - 1] <= offset)
            --u;
          while (d > 1 && down[d - 1] <= offset)
            --d;
          // Copies j and j + 2 share the same x and must not meet.
          const int spare = max(na, nb) - u - d;
          if (spare > 0) {
            u += spare / 2;
            d += spare - spare / 2;
          }
          if (u == lastUp && d == lastDown)
            continue;
          lastUp = u;
          lastDown = d;
          ColumnSearch c;
          if (!chain(c, a, b, offset, u, d, total))
            continue;
          double tail = (c.slack * dy < 70 ? .9 : .5) * c.slack;
          double score = meanPitch(c) * (c.height + tail) / c.copies;
          options.push_back({score, angle, offset, u, d, c.copies, turned > 0});
        }
      }
    }
    sort(options.begin(), options.end(),
         [](const Option &a, const Option &b) { return a.score < b.score; });
    vector<Option> chosen;
    for (auto &o : options) {
      if (chosen.size() == 3 || o.score > options[0].score * 1.05)
        break;
      if (any_of(chosen.begin(), chosen.end(), [&](const Option &q) {
            return q.copies == o.copies && (ONE ? q.offset == o.offset && q.turned == o.turned : abs(q.angle - o.angle) < .05);
          }))
        continue;
      chosen.push_back(o);
    }
    for (auto &o : chosen) {
      Profile a(id, s, o.angle, false, 0, false, true),
          b(id, s, o.angle + (o.turned ? pi : 0), false, 0, false, true);
      sampleChords(a, s, slack);
      sampleChords(b, s, slack);
      ColumnSearch c;
      if (!chain(c, a, b, o.offset, o.up, o.down, total) ||
          !c.transitions(c, c.pitch))
        continue;
      c.score = o.score;
      const int full = total / c.copies;
      for (double part : {1., .75, .5}) {
        int n = int(floor(full * part + 1e-9));
        if (n >= 1 && (c.lengths.empty() || n < c.lengths.back()))
          c.lengths.push_back(n);
      }
      if (!c.lengths.empty())
        found.push_back(std::move(c));
    }
  }
  runs.insert(runs.end(), found.begin(), found.end());
}
