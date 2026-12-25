// Inside Solver, before lanes.hpp. Plan lanes along the roll: every lane repeats one
// type as a half-turn lattice. Column generation (knapsack over the width) proposes
// stacks of lanes. A small exact LP sizes sections of one to four different stacks.
// Contacts use strip bounds of the polygon swept by the half gap.
struct LaneKind {
  int id = 0, h = 0, k = 0, u = 0, i = 0, vx = 0, r = 1;
  char kind = 'r';
  double cell = 1.25;
  double rate = 0, lost = 0, a = 0, y1 = 0, per = 0, inset = 0, bx = 0, by = 0;
  // Kind 't' is a pair of tied lanes, `more` holds the second type.
  struct Part {
    int id;
    double rate, lost;
  };
  vector<Part> more;
  bool only = false; // ragged edges, of use in a tie only
};
double cell = 1.25; // width of a strip in the lane planner
mutable double relaxed = 0; // length of the stacks without a limit on their number
using Vec = vector<double>;

static Vec contact(const Vec &yt, const Vec &xb) {
  // out[k + n - 1]: height at which X rests on Y when X is shifted by k cells
  int n = yt.size();
  Vec out(2 * n - 1, -inf);
  for (int i = 0; i < n; ++i)
    for (int j = 0; j < n; ++j)
      out[i - j + n - 1] = max(out[i - j + n - 1], yt[i] - xb[j]);
  return out;
}
static double wrapped(const Vec &c, int off, int u, int shift) {
  double best = -inf;
  int t = shift + off;
  t -= t / u * u;
  for (; t < int(c.size()); t += u)
    if (t >= 0)
      best = max(best, c[t]);
  return best;
}

vector<LaneKind> laneKinds(int id, double degrees) const {
  const int width = int(floor(W + 1e-6));
  vector<LaneKind> best(width + 1), ragged(width + 1);
  const double fit = knob("ROUGH", 0);
  auto put = [&](LaneKind v, double h, double rate) {
    int q = int(ceil(h - 1e-6));
    if (q < 1 || q > width || rate <= best[q].rate)
      return;
    v.id = id;
    v.cell = cell;
    v.h = q;
    v.rate = rate;
    best[q] = v;
  };
  // The height that counts for a tie: part of the hollow edge is filled by the neighbour.
  auto offer = [&](LaneKind v, double h, double rate, const Vec &B, const Vec &BN, const Vec &T, const Vec &TN) {
    const int n = B.size(), u = v.u;
    if (h > width)
      return;
    Vec low(u, inf), top(u, -inf);
    const bool turned = v.a >= pi - 1e-9; // the first row is the turned piece
    auto row = [&](int q) {
      const bool t = (q % 2) != turned;
      const Vec &b = t ? BN : B, &a = t ? TN : T;
      const int dx = ((q / 2) * v.vx + (q % 2) * v.i) % u;
      const double y = (q / 2) * v.per + (q % 2) * v.y1;
      for (int j = 0; j < n; ++j) {
        const int x = (dx + j) % u;
        low[x] = min(low[x], y + b[j]), top[x] = max(top[x], y + a[j]);
      }
    };
    for (int q = 0; q < v.r; ++q)
      if (q < 3 || q >= v.r - 3)
        row(q);
    double below = 0, above = 0;
    for (int x = 0; x < u; ++x)
      below += low[x] < inf ? min(low[x], h) : h, above += top[x] > -inf ? min(h - top[x], h) : h;
    const int q = int(ceil(h - fit * max(below, above) / u - 1e-6));
    if (q < 1 || q > width || rate <= ragged[q].rate)
      return;
    v.id = id, v.cell = cell, v.h = int(ceil(h - 1e-6)), v.rate = rate, v.only = true;
    ragged[q] = v;
  };
  const double oldL = L, oldW = W, oldDy = dy;
  L = W = 1e6;
  dy = cell;
  for (double deg = 0; deg < 180 && !expired(); deg += degrees) {
    Profile f(id, shapes[id], deg * pi / 180 + pi / 2, false, 0, false, true);
    // Frame: X is the strip axis of f, Y = f.w - x. It is f turned by -90 degrees.
    int n = f.size(), off = n - 1;
    Vec T(n), B(n), TN(n), BN(n);
    for (int j = 0; j < n; ++j) {
      T[j] = f.w - f.l[j];
      B[j] = f.w - f.r[j];
    }
    for (int j = 0; j < n; ++j) {
      TN[j] = f.w - B[n - 1 - j];
      BN[j] = f.w - T[n - 1 - j];
    }
    Vec NP = contact(T, BN), PN = contact(TN, B), PP = contact(T, B);
    LaneKind v;
    v.a = deg * pi / 180;
    v.inset = n * cell - f.h;
    v.bx = f.h;
    v.by = f.w;
    int reach = min(off, int(120 / cell));
    for (int k = -reach; k <= reach; ++k) {
      double pitch = max(NP[k + off] + PN[off - k], PP[off]);
      if (pitch <= 0 || NP[k + off] <= 0)
        continue;
      v.kind = 'a';
      v.k = k;
      v.y1 = NP[k + off];
      v.per = pitch;
      put(v, n * cell + abs(k) * cell, 2 / pitch);
    }
    v.kind = 's';
    v.k = 0;
    v.per = PP[off];
    put(v, n * cell, 1 / PP[off]);
    v.kind = 'r';
    int u0 = 1;
    for (int k = 1; k <= off; ++k)
      if (PP[k + off] > 1e-9)
        u0 = k + 1;
    int previous = 0;
    for (int m = 0; m < 14; ++m) {
      int u = int(lround(u0 * (1 + m * 1.15 / 13)));
      if (u == previous)
        continue;
      previous = u;
      v.u = u;
      double up = inf, dn = inf, two = inf, other = inf;
      int ui = 0, di = 0, ti = 0, oi = 0;
      for (int s = 0; s < u; ++s) {
        double a = wrapped(NP, off, u, s), b = wrapped(PN, off, u, s);
        if (a < up)
          up = a, ui = s;
        if (b < dn)
          dn = b, di = s;
        if (max(a, 0.) < two)
          two = max(a, 0.), ti = s;
        if (max(b, 0.) < other)
          other = max(b, 0.), oi = s;
      }
      // An even number of rows can also start with the turned piece. The lattice inside is
      // the same, but the outer edges are other sides of the piece and often much flatter.
      auto flipped = [&](int i, double y1) {
        LaneKind o = v;
        o.a += pi, o.inset = -v.inset, o.i = i, o.y1 = y1;
        return o;
      };
      v.i = v.vx = 0;
      v.y1 = v.per = 0;
      v.r = 1;
      put(v, f.w, 1 / (u * cell));
      if (fit > 0)
        offer(v, f.w, 1 / (u * cell), B, BN, T, TN);
      v.i = ti;
      v.y1 = two;
      v.r = 2;
      put(v, f.w + two, 2 / (u * cell));
      put(flipped(oi, other), f.w + other, 2 / (u * cell));
      if (fit > 0) {
        offer(v, f.w + two, 2 / (u * cell), B, BN, T, TN);
        offer(flipped(oi, other), f.w + other, 2 / (u * cell), B, BN, T, TN);
      }
      if (up < 0 || dn < 0 || up >= inf || dn >= inf)
        continue;
      int vx = (ui + di) % u;
      double h = max(up + dn, wrapped(PP, off, u, vx));
      if (h < 2 || h < up)
        continue;
      v.i = ui;
      v.vx = vx;
      v.y1 = up;
      v.per = h;
      for (v.r = 2; v.r < 60; ++v.r) {
        double total = f.w + (v.r % 2 ? v.r / 2 * h : (v.r / 2 - 1) * h + up);
        if (total > width)
          break;
        put(v, total, v.r / (u * cell));
        if (fit > 0)
          offer(v, total, v.r / (u * cell), B, BN, T, TN);
      }
      for (v.r = 2; dn < up && f.w + (v.r / 2 - 1) * h + dn <= width; v.r += 2)
      {
        put(flipped(di, dn), f.w + (v.r / 2 - 1) * h + dn, v.r / (u * cell));
        if (fit > 0)
          offer(flipped(di, dn), f.w + (v.r / 2 - 1) * h + dn, v.r / (u * cell), B, BN, T, TN);
      }
    }
  }
  L = oldL;
  W = oldW;
  dy = oldDy;
  vector<LaneKind> keep;
  double top = 0;
  const size_t plain = best.size();
  best.insert(best.end(), ragged.begin(), ragged.end());
  for (size_t w = 0; w < best.size(); ++w) {
    auto &v = best[w];
    if (w == plain)
      top = 0;
    if (v.rate > top * 1.0005) {
      top = v.rate;
      // Pieces missing at the two ragged ends, compared with an endless lane.
      if (v.kind != 'r') {
        double half = v.per / (v.kind == 'a' ? 2 : 1);
        v.lost = v.bx > 0 ? v.by / half - 1 + .25 : 0;
      } else {
        double period = v.u * cell, least = inf;
        Vec ph;
        for (int q = 0; q < v.r; ++q)
          ph.push_back(((q / 2) * v.vx + (q % 2) * v.i) % v.u * cell);
        for (double p : ph) {
          double sum = 0;
          for (double q : ph)
            sum += fmod(q - p + period, period);
          least = min(least, sum);
        }
        v.lost = least / period + v.r * (v.bx / period - .75);
      }
      keep.push_back(v);
    }
  }
  return keep;
}

// Poses of one lane, long enough for local search to add pieces later.
vector<Pose> laneSequence(const LaneKind &v, double length) const {
  vector<Pose> out;
  const double cell = v.cell;
  if (v.kind != 'r') {
    double low = max(0, v.k) * cell;
    for (int t = 0; t * v.per + v.by <= length && t < 3000; ++t) {
      out.push_back({v.id, v.a - pi / 2, t * v.per, low + v.inset});
      if (v.kind == 'a')
        out.push_back({v.id, v.a + pi / 2, t * v.per + v.y1, low - v.k * cell});
    }
  } else {
    // Start at the row that leaves the least empty cloth at the ragged ends.
    int start = 0;
    long least = LONG_MAX;
    for (int p = 0; p < v.r; ++p) {
      int from = ((p / 2) * v.vx + (p % 2) * v.i) % v.u;
      long sum = 0;
      for (int q = 0; q < v.r; ++q)
        sum += (((q / 2) * v.vx + (q % 2) * v.i) % v.u - from + v.u) % v.u;
      if (sum < least)
        least = sum, start = from;
    }
    for (int t = 0; t * v.u * cell <= length && t < 3000; ++t)
      for (int q = 0; q < v.r; ++q) {
        int dx = (((q / 2) * v.vx + (q % 2) * v.i) % v.u - start + v.u) % v.u;
        out.push_back({v.id, v.a + (q % 2) * pi, (dx + t * v.u) * cell + (q % 2) * v.inset,
                       (q / 2) * v.per + (q % 2) * v.y1});
      }
  }
  sort(out.begin(), out.end(), [](auto &a, auto &b) { return a.x < b.x; });
  return out;
}

// max b.y, A y <= c, 0 <= y <= cap. The slack prices of A are the section lengths.
static double sizeSections(const vector<const Vec *> &A, const Vec &b, const Vec &cap,
                           Vec &length, Vec *price = nullptr) {
  int k = A.size(), m = b.size(), rows = k + m, cols = m + rows + 1;
  static thread_local vector<Vec> t;
  t.assign(rows + 1, Vec(cols, 0.));
  vector<int> base(rows);
  for (int i = 0; i < rows; ++i) {
    for (int j = 0; j < m; ++j)
      t[i][j] = i < k ? (*A[i])[j] : (i - k == j);
    t[i][m + i] = 1;
    t[i][cols - 1] = i < k ? 1 : cap[i - k];
    base[i] = m + i;
  }
  for (int j = 0; j < m; ++j)
    t[rows][j] = -b[j];
  for (int iter = 0; iter < 200; ++iter) {
    int e = -1;
    double low = -1e-9;
    for (int j = 0; j < cols - 1; ++j)
      if (t[rows][j] < low)
        low = t[rows][j], e = j;
    if (e < 0)
      break;
    int out = -1;
    double ratio = inf;
    for (int i = 0; i < rows; ++i)
      if (t[i][e] > 1e-11 && t[i][cols - 1] / t[i][e] < ratio)
        ratio = t[i][cols - 1] / t[i][e], out = i;
    if (out < 0)
      return inf;
    double z = 1 / t[out][e];
    for (auto &x : t[out])
      x *= z;
    for (int i = 0; i <= rows; ++i)
      if (i != out && t[i][e] != 0) {
        double w = t[i][e];
        for (int j = 0; j < cols; ++j)
          t[i][j] -= w * t[out][j];
      }
    base[out] = e;
  }
  length.assign(k, 0);
  for (int i = 0; i < k; ++i)
    length[i] = t[rows][m + i];
  if (price) {
    price->assign(m, 0);
    for (int i = 0; i < rows; ++i)
      if (base[i] < m)
        (*price)[base[i]] = t[i][cols - 1];
  }
  return t[rows][cols - 1];
}

struct Stack {
  vector<pair<int, int>> lanes; // lane kind, copies
  Vec make, lost;
  double reduced = 0;
};
struct Section {
  const Stack *stack;
  double length;
};
struct Proposal {
  double cost, reuse;
  vector<Section> parts;
};

vector<Stack> laneStacks(const vector<LaneKind> &all, const vector<int> &use,
                         const Vec &demand, double typical, double reuse, Vec *price = nullptr) const {
  const int width = int(floor(W + 1e-6)), m = use.size();
  vector<int> slot(shapes.size(), -1);
  for (int i = 0; i < m; ++i)
    slot[use[i]] = i;
  struct Lane {
    int k, h, t;
    double rate;
    const LaneKind *more = nullptr;
  };
  vector<Lane> lanes;
  auto useful = [&](const LaneKind &v) {
    return max(v.rate - reuse * v.lost / typical, .3 * v.rate);
  };
  auto known = [&](const LaneKind &v) {
    return !v.only && slot[v.id] >= 0 && all_of(v.more.begin(), v.more.end(), [&](auto &p) { return slot[p.id] >= 0; });
  };
  for (int k = 0; k < int(all.size()); ++k)
    if (known(all[k]))
      lanes.push_back({k, all[k].h, slot[all[k].id], useful(all[k]), all[k].more.empty() ? nullptr : &all[k]});
  sort(lanes.begin(), lanes.end(), [](auto &a, auto &b) { return a.h < b.h; });
  vector<Stack> out;
  auto finish = [&](map<int, int> &x) {
    Stack s;
    s.make.assign(m, 0);
    s.lost.assign(m, 0);
    for (auto [k, c] : x) {
      s.lanes.push_back({k, c});
      s.make[slot[all[k].id]] += c * all[k].rate;
      s.lost[slot[all[k].id]] += c * all[k].lost * reuse;
      for (auto &p : all[k].more) {
        s.make[slot[p.id]] += c * p.rate;
        s.lost[slot[p.id]] += c * p.lost * reuse;
      }
    }
    for (auto &o : out)
      if (o.lanes == s.lanes)
        return -1;
    out.push_back(std::move(s));
    return int(out.size()) - 1;
  };
  auto value = [&](const Stack &s) {
    Vec v(m, 0.);
    for (auto [k, c] : s.lanes) {
      v[slot[all[k].id]] += c * useful(all[k]);
      for (auto &p : all[k].more)
        v[slot[p.id]] += c * max(p.rate - reuse * p.lost / typical, .3 * p.rate);
    }
    return v;
  };
  // Dense basis inverse for min sum x, M x >= demand, columns generated on demand.
  vector<Vec> inv(m, Vec(m, 0.));
  Vec level(m), cost(m, 1.);
  for (int i = 0; i < m; ++i) {
    const Lane *pick = nullptr;
    for (auto &l : lanes)
      if (l.t == i && !l.more && (!pick || l.rate * (width / l.h) > pick->rate * (width / pick->h)))
        pick = &l;
    if (!pick)
      return {};
    map<int, int> x{{pick->k, width / pick->h}};
    int at = finish(x);
    if (at < 0)
      return {};
    double r = value(out[at])[i];
    inv[i][i] = 1 / r;
    level[i] = demand[i] / r;
  }
  Vec y(m);
  for (int iter = 0; iter < 220 && !expired(); ++iter) {
    for (int i = 0; i < m; ++i) {
      y[i] = 0;
      for (int j = 0; j < m; ++j)
        y[i] += cost[j] * inv[j][i];
    }
    Vec col(m, 0.);
    double entering = 0;
    int bad = -1;
    for (int i = 0; i < m; ++i)
      if (y[i] < -1e-9 && (bad < 0 || y[i] < y[bad]))
        bad = i;
    if (bad >= 0)
      col[bad] = -1; // surplus
    else {
      Vec best(width + 1, 0.);
      vector<int> arg(width + 1, -1);
      // At the current prices only the best lane of each height matters.
      vector<pair<int, double>> offer;
      vector<int> lane;
      double seen = 0;
      for (int q = 0; q < int(lanes.size()); ++q) {
        double v = lanes[q].rate * y[lanes[q].t];
        if (lanes[q].more)
          for (auto &p : lanes[q].more->more)
            v += max(p.rate - reuse * p.lost / typical, .3 * p.rate) * y[slot[p.id]];
        if (v <= seen + 1e-12)
          continue;
        seen = v;
        if (!offer.empty() && offer.back().first == lanes[q].h)
          offer.back().second = v, lane.back() = q;
        else
          offer.push_back({lanes[q].h, v}), lane.push_back(q);
      }
      for (int h = 1; h <= width; ++h) {
        best[h] = best[h - 1];
        for (int q = 0; q < int(offer.size()) && offer[q].first <= h; ++q) {
          double v = best[h - offer[q].first] + offer[q].second;
          if (v > best[h] + 1e-12)
            best[h] = v, arg[h] = lane[q];
        }
      }
      if (best[width] < 1 + 1e-6)
        break;
      // Slightly narrower stacks are useful alternatives for the final choice.
      for (int start : {width, width - 7, width - 19, width - 40}) {
        map<int, int> x;
        for (int h = start; h > 0;)
          if (arg[h] < 0)
            --h;
          else {
            x[lanes[arg[h]].k]++;
            h -= lanes[arg[h]].h;
          }
        if (x.empty())
          continue;
        if (start == width) {
          Stack tmp;
          for (auto &e : x)
            tmp.lanes.push_back(e);
          col = value(tmp);
          entering = 1;
        }
        finish(x);
      }
    }
    Vec d(m, 0.);
    for (int i = 0; i < m; ++i)
      for (int j = 0; j < m; ++j)
        d[i] += inv[i][j] * col[j];
    int leave = -1;
    double ratio = inf;
    for (int i = 0; i < m; ++i)
      if (d[i] > 1e-11 && level[i] / d[i] < ratio)
        ratio = level[i] / d[i], leave = i;
    if (leave < 0)
      break;
    double z = 1 / d[leave];
    for (auto &x : inv[leave])
      x *= z;
    level[leave] *= z;
    for (int i = 0; i < m; ++i)
      if (i != leave && d[i] != 0) {
        for (int j = 0; j < m; ++j)
          inv[i][j] -= d[i] * inv[leave][j];
        level[i] = max(0., level[i] - d[i] * level[leave]);
      }
    cost[leave] = entering;
  }
  if (price) {
    price->assign(shapes.size(), 0.);
    for (int i = 0; i < m; ++i)
      (*price)[use[i]] = max(0., y[i]);
  }
  relaxed = 0;
  for (int i = 0; i < m; ++i)
    relaxed += cost[i] * level[i];
  for (auto &s : out) {
    auto v = value(s);
    s.reduced = 1;
    for (int i = 0; i < m; ++i)
      s.reduced -= max(0., y[i]) * v[i];
  }
  stable_sort(out.begin(), out.end(), [](auto &a, auto &b) { return a.reduced < b.reduced; });
  return out;
}

// Lanes that run on from one section into the next have no seam there. `through` run
// along the whole sheet, link[j] joins sections j and j + 1.
struct LaneLinks {
  map<int, int> through;
  vector<map<int, int>> link;
};
LaneLinks linkLanes(const vector<const Stack *> &parts) const {
  LaneLinks out;
  const int n = parts.size();
  if (n < 2)
    return out;
  vector<map<int, int>> left(n);
  for (int j = 0; j < n; ++j)
    for (auto [k, c] : parts[j]->lanes)
      left[j][k] += c;
  for (auto [k, c] : map<int, int>(left[0])) {
    int common = c;
    for (int j = 1; j < n; ++j) {
      auto it = left[j].find(k);
      common = min(common, it == left[j].end() ? 0 : it->second);
    }
    if (common) {
      out.through[k] = common;
      for (auto &m : left)
        m[k] -= common;
    }
  }
  out.link.resize(n - 1);
  for (int j = 0; j + 1 < n; ++j)
    for (auto &[k, c] : left[j]) {
      auto it = left[j + 1].find(k);
      int common = min(c, it == left[j + 1].end() ? 0 : it->second);
      if (common) {
        out.link[j][k] = common;
        it->second -= common; // a lane joins one neighbour only, or all of them
      }
    }
  return out;
}
// Order the sections for the most joined lanes. Returns the pieces saved per type.
Vec joinSections(vector<Section> &parts, const vector<LaneKind> &all,
                 const vector<int> &slot, int m, double reuse, bool join) const {
  Vec best(m, 0.);
  const int n = parts.size();
  if (n < 2 || !join)
    return best;
  bool common = false;
  for (int i = 0; i < n && !common; ++i)
    for (int j = 0; j < i && !common; ++j)
      for (auto &a : parts[i].stack->lanes)
        for (auto &b : parts[j].stack->lanes)
          common |= a.first == b.first;
  if (!common)
    return best;
  vector<int> order(n), pick;
  iota(order.begin(), order.end(), 0);
  double top = 0;
  do {
    if (order[0] > order[n - 1])
      continue; // the mirrored order joins the same lanes
    vector<const Stack *> view;
    for (int i : order)
      view.push_back(parts[i].stack);
    auto links = linkLanes(view);
    Vec saved(m, 0.);
    double worth = 0;
    auto add = [&](int k, double c) {
      auto &v = all[k];
      saved[slot[v.id]] += c * v.lost * reuse;
      worth += c * v.lost * reuse * shapes[v.id].area;
      for (auto &p : v.more) {
        saved[slot[p.id]] += c * p.lost * reuse;
        worth += c * p.lost * reuse * shapes[p.id].area;
      }
    };
    for (auto [k, c] : links.through)
      add(k, c * (n - 1));
    for (auto &l : links.link)
      for (auto [k, c] : l)
        add(k, c);
    if (worth > top + 1e-9)
      top = worth, best = saved, pick = order;
  } while (next_permutation(order.begin(), order.end()));
  if (!pick.empty()) {
    vector<Section> sorted;
    for (int i : pick)
      sorted.push_back(parts[i]);
    parts = std::move(sorted);
  }
  return best;
}

// The most valuable stack at the given prices, for a section of this length.
Stack bestStack(const vector<LaneKind> &all, const vector<int> &slot, const Vec &price,
                double length, double reuse, int width,
                const vector<char> &running) const {
  vector<pair<double, int>> value(width + 1, {0, -1});
  for (int k = 0; k < int(all.size()); ++k) {
    const auto &v = all[k];
    if (v.only || slot[v.id] < 0 || v.h > width ||
        any_of(v.more.begin(), v.more.end(), [&](auto &p) { return slot[p.id] < 0; }))
      continue;
    double worth = price[slot[v.id]] * max(v.rate - (running[k] ? .1 : 1.) * reuse * v.lost / length, .3 * v.rate);
    for (auto &p : v.more)
      worth += price[slot[p.id]] * max(p.rate - (running[k] ? .1 : 1.) * reuse * p.lost / length, .3 * p.rate);
    if (worth > value[v.h].first)
      value[v.h] = {worth, k};
  }
  vector<pair<int, double>> offer;
  double top = 0;
  for (int h = 1; h <= width; ++h)
    if (value[h].first > top + 1e-12)
      top = value[h].first, offer.push_back({h, top});
  Vec best(width + 1, 0.);
  vector<int> arg(width + 1, -1);
  for (int h = 1; h <= width; ++h) {
    best[h] = best[h - 1];
    for (auto &[q, w] : offer) {
      if (q > h)
        break;
      if (best[h - q] + w > best[h] + 1e-12)
        best[h] = best[h - q] + w, arg[h] = q;
    }
  }
  map<int, int> x;
  for (int h = width; h > 0;)
    if (arg[h] < 0)
      --h;
    else {
      x[value[arg[h]].second]++;
      h -= arg[h];
    }
  Stack s;
  s.make.assign(price.size(), 0);
  s.lost.assign(price.size(), 0);
  for (auto [k, c] : x) {
    const auto &v = all[k];
    s.lanes.push_back({k, c});
    s.make[slot[v.id]] += c * v.rate;
    s.lost[slot[v.id]] += c * v.lost * reuse;
    for (auto &p : v.more) {
      s.make[slot[p.id]] += c * p.rate;
      s.lost[slot[p.id]] += c * p.lost * reuse;
    }
  }
  return s;
}

vector<Proposal> laneProposals(const vector<Stack> &stacks, const vector<int> &use,
                               const Vec &demand, double spill, double until,
                               const vector<LaneKind> &all, double reuse,
                               deque<Stack> &fresh, int polish, bool join) const {
  const int m = use.size(), n = min(size_t(64), stacks.size());
  Vec cap(m), length, b(m);
  double area = 0;
  for (int i = 0; i < m; ++i) {
    cap[i] = shapes[use[i]].area / ((W - 2 * R) * spill);
    area += shapes[use[i]].area * demand[i];
  }
  vector<Proposal> out;
  vector<int> slot(shapes.size(), -1);
  for (int i = 0; i < m; ++i)
    slot[use[i]] = i;
  auto test = [&](const vector<int> &ids) {
    vector<Section> parts;
    for (int k : ids)
      parts.push_back({&stacks[k], 0});
    const Vec saved = joinSections(parts, all, slot, m, reuse, join);
    vector<const Vec *> A;
    for (int i = 0; i < m; ++i)
      b[i] = demand[i] - saved[i];
    for (auto &q : parts) {
      A.push_back(&q.stack->make);
      for (int i = 0; i < m; ++i)
        b[i] += q.stack->lost[i];
    }
    double cost = sizeSections(A, b, cap, length);
    if (cost >= 1.12 * L)
      return cost;
    double left = 0;
    for (int i = 0; i < m; ++i) {
      double made = saved[i];
      for (size_t j = 0; j < parts.size(); ++j)
        made += parts[j].stack->make[i] * length[j] - parts[j].stack->lost[i];
      left += shapes[use[i]].area * clamp(demand[i] - made, 0., demand[i]);
    }
    for (size_t j = 0; j < parts.size(); ++j) {
      if (length[j] < 120)
        return cost;
      parts[j].length = length[j];
    }
    if (left < .2 * area)
      out.push_back({cost + 14. * ids.size(), reuse, std::move(parts)});
    return cost;
  };
  auto late = [&] {
    return expired() || chrono::duration<double>(deadline - Clock::now()).count() < until;
  };
  vector<pair<double, pair<int, int>>> two;
  for (int i = 0; i < n; ++i) {
    test({i});
    for (int j = i + 1; j < n && !late(); ++j)
      two.push_back({test({i, j}), {i, j}});
  }
  sort(two.begin(), two.end());
  if (two.size() > 500)
    two.resize(500);
  vector<pair<double, vector<int>>> three;
  for (auto &[c, ij] : two)
    for (int k = 0; k < n && !late(); ++k)
      if (k != ij.first && k != ij.second)
        three.push_back({test({ij.first, ij.second, k}), {ij.first, ij.second, k}});
  sort(three.begin(), three.end());
  for (size_t q = 0; q < min(size_t(80), three.size()); ++q)
    for (int k = 0; k < n && !late(); ++k)
      if (find(three[q].second.begin(), three[q].second.end(), k) == three[q].second.end()) {
        auto ids = three[q].second;
        ids.push_back(k);
        test(ids);
      }
  sort(out.begin(), out.end(), [](auto &a, auto &b) { return a.cost < b.cost; });
  // Improve the best plans one section at a time. The dual prices of the plan say which
  // types are still expensive, the knapsack answers with a stack that makes more of them.
  auto size = [&](Proposal &p, Vec &price) {
    vector<const Vec *> A;
    const Vec saved = joinSections(p.parts, all, slot, m, reuse, join);
    for (int i = 0; i < m; ++i)
      b[i] = demand[i] - saved[i];
    for (auto &q : p.parts) {
      A.push_back(&q.stack->make);
      for (int i = 0; i < m; ++i)
        b[i] += q.stack->lost[i];
    }
    double cost = sizeSections(A, b, cap, length, &price);
    if (cost >= 1.12 * L)
      return false;
    for (size_t j = 0; j < p.parts.size(); ++j) {
      if (length[j] < 120)
        return false;
      p.parts[j].length = length[j];
    }
    p.cost = cost + 14. * p.parts.size();
    return true;
  };
  const int width = int(floor(W + 1e-6));
  vector<Proposal> better;
  double lastCost = -1;
  int done = 0;
  for (size_t q = 0; q < out.size() && done < polish && !late(); ++q) {
    if (abs(out[q].cost - lastCost) < .5)
      continue;
    lastCost = out[q].cost;
    ++done;
    Proposal p = out[q];
    Vec price;
    if (!size(p, price))
      continue;
    for (int round = 0, idle = 0; round < 40 && idle < int(p.parts.size()) && !late(); ++round) {
      int j = round % p.parts.size();
      bool gained = false;
      vector<char> running(all.size());
      for (size_t t = 0; t < p.parts.size(); ++t)
        if (join && int(t) != j)
          for (auto &l : p.parts[t].stack->lanes)
            running[l.first] = 1;
      for (int w : {width, width - 5}) {
        Stack s = bestStack(all, slot, price, p.parts[j].length, reuse, w, running);
        if (s.lanes.empty() || s.lanes == p.parts[j].stack->lanes)
          continue;
        fresh.push_back(std::move(s));
        Proposal c = p;
        c.parts[j].stack = &fresh.back();
        Vec next;
        if (size(c, next) && c.cost < p.cost - .05) {
          p = std::move(c), price = next, gained = true;
          better.push_back(p);
          break;
        }
        fresh.pop_back();
      }
      idle = gained ? 0 : idle + 1;
    }
  }
  out.insert(out.end(), better.begin(), better.end());
  sort(out.begin(), out.end(), [](auto &a, auto &b) { return a.cost < b.cost; });
  vector<Proposal> unique;
  for (auto &p : out) {
    if (!unique.empty() && abs(unique.back().cost - p.cost) < 1e-4)
      continue;
    unique.push_back(std::move(p));
    if (unique.size() >= 60)
      break;
  }
  return unique;
}
