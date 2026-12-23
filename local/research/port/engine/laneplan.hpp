// Inside Solver, before lanes.hpp. Plan lanes along the roll: every lane repeats one
// type as a half-turn lattice. Column generation (knapsack over the width) proposes
// stacks of lanes. A small exact LP sizes sections of one to four different stacks.
// Contacts use strip bounds of the polygon swept by the half gap.
struct LaneKind {
  int id = 0, h = 0, k = 0, u = 0, i = 0, vx = 0, r = 1;
  char kind = 'r';
  double rate = 0, lost = 0, a = 0, y1 = 0, per = 0, inset = 0, bx = 0, by = 0;
};
static constexpr double cell = 1.25;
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
  vector<LaneKind> best(width + 1);
  auto put = [&](LaneKind v, double h, double rate) {
    int q = int(ceil(h - 1e-6));
    if (q < 1 || q > width || rate <= best[q].rate)
      return;
    v.id = id;
    v.h = q;
    v.rate = rate;
    best[q] = v;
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
      double up = inf, dn = inf, two = inf;
      int ui = 0, di = 0, ti = 0;
      for (int s = 0; s < u; ++s) {
        double a = wrapped(NP, off, u, s), b = wrapped(PN, off, u, s);
        if (a < up)
          up = a, ui = s;
        if (b < dn)
          dn = b, di = s;
        if (max(a, 0.) < two)
          two = max(a, 0.), ti = s;
      }
      v.i = v.vx = 0;
      v.y1 = v.per = 0;
      v.r = 1;
      put(v, f.w, 1 / (u * cell));
      v.i = ti;
      v.y1 = two;
      v.r = 2;
      put(v, f.w + two, 2 / (u * cell));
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
      }
    }
  }
  L = oldL;
  W = oldW;
  dy = oldDy;
  vector<LaneKind> keep;
  double top = 0;
  for (auto &v : best)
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
  return keep;
}

// Poses of one lane, long enough for local search to add pieces later.
vector<Pose> laneSequence(const LaneKind &v, double length) const {
  vector<Pose> out;
  if (v.kind != 'r') {
    double low = max(0, v.k) * cell;
    for (int t = 0; t * v.per + v.by <= length && t < 3000; ++t) {
      out.push_back({v.id, v.a - pi / 2, t * v.per, low + v.inset});
      if (v.kind == 'a')
        out.push_back({v.id, v.a + pi / 2, t * v.per + v.y1, low - v.k * cell});
    }
  } else {
    for (int t = 0; t * v.u * cell <= length && t < 3000; ++t)
      for (int q = 0; q < v.r; ++q) {
        int dx = ((q / 2) * v.vx + (q % 2) * v.i) % v.u;
        out.push_back({v.id, v.a + (q % 2) * pi, (dx + t * v.u) * cell + (q % 2) * v.inset,
                       (q / 2) * v.per + (q % 2) * v.y1});
      }
  }
  sort(out.begin(), out.end(), [](auto &a, auto &b) { return a.x < b.x; });
  return out;
}

// max b.y, A y <= c, 0 <= y <= cap. The slack prices of A are the section lengths.
static double sizeSections(const vector<const Vec *> &A, const Vec &b, const Vec &cap,
                           Vec &length) {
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
  double cost;
  vector<Section> parts;
};

vector<Stack> laneStacks(const vector<LaneKind> &all, const vector<int> &use,
                         const Vec &demand, double typical, double reuse) const {
  const int width = int(floor(W + 1e-6)), m = use.size();
  vector<int> slot(shapes.size(), -1);
  for (int i = 0; i < m; ++i)
    slot[use[i]] = i;
  struct Lane {
    int k, h, t;
    double rate;
  };
  vector<Lane> lanes;
  for (int k = 0; k < int(all.size()); ++k)
    if (slot[all[k].id] >= 0)
      lanes.push_back({k, all[k].h, slot[all[k].id],
                       max(all[k].rate - reuse * all[k].lost / typical, .3 * all[k].rate)});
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
    }
    for (auto &o : out)
      if (o.lanes == s.lanes)
        return -1;
    out.push_back(std::move(s));
    return int(out.size()) - 1;
  };
  auto value = [&](const Stack &s) {
    Vec v(m, 0.);
    for (auto [k, c] : s.lanes)
      v[slot[all[k].id]] +=
          c * max(all[k].rate - reuse * all[k].lost / typical, .3 * all[k].rate);
    return v;
  };
  // Dense basis inverse for min sum x, M x >= demand, columns generated on demand.
  vector<Vec> inv(m, Vec(m, 0.));
  Vec level(m), cost(m, 1.);
  for (int i = 0; i < m; ++i) {
    const Lane *pick = nullptr;
    for (auto &l : lanes)
      if (l.t == i && (!pick || l.rate * (width / l.h) > pick->rate * (width / pick->h)))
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
  for (int iter = 0; iter < 160 && !expired(); ++iter) {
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
      for (int h = 1; h <= width; ++h) {
        best[h] = best[h - 1];
        for (int q = 0; q < int(lanes.size()) && lanes[q].h <= h; ++q) {
          double v = best[h - lanes[q].h] + lanes[q].rate * y[lanes[q].t];
          if (v > best[h] + 1e-12)
            best[h] = v, arg[h] = q;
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
  for (auto &s : out) {
    auto v = value(s);
    s.reduced = 1;
    for (int i = 0; i < m; ++i)
      s.reduced -= max(0., y[i]) * v[i];
  }
  stable_sort(out.begin(), out.end(), [](auto &a, auto &b) { return a.reduced < b.reduced; });
  return out;
}

vector<Proposal> laneProposals(const vector<Stack> &stacks, const vector<int> &use,
                               const Vec &demand, double spill, double until) const {
  const int m = use.size(), n = min(size_t(64), stacks.size());
  Vec cap(m), length, b(m);
  double area = 0;
  for (int i = 0; i < m; ++i) {
    cap[i] = shapes[use[i]].area / ((W - 2 * R) * spill);
    area += shapes[use[i]].area * demand[i];
  }
  vector<Proposal> out;
  auto test = [&](const vector<int> &ids) {
    vector<const Vec *> A;
    b = demand;
    for (int k : ids) {
      A.push_back(&stacks[k].make);
      for (int i = 0; i < m; ++i)
        b[i] += stacks[k].lost[i];
    }
    double cost = sizeSections(A, b, cap, length);
    if (cost >= 1.12 * L)
      return cost;
    Proposal p{cost + 14. * ids.size(), {}};
    for (size_t j = 0; j < ids.size(); ++j) {
      if (length[j] < 120)
        return cost;
      p.parts.push_back({&stacks[ids[j]], length[j]});
    }
    double left = 0;
    for (int i = 0; i < m; ++i) {
      double made = 0;
      for (size_t j = 0; j < ids.size(); ++j)
        made += stacks[ids[j]].make[i] * length[j] - stacks[ids[j]].lost[i];
      left += shapes[use[i]].area * clamp(demand[i] - made, 0., demand[i]);
    }
    if (left < .2 * area)
      out.push_back(std::move(p));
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
