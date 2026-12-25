// Bands, inside Solver after laneplan.hpp. The width is cut into 2 to 4 bands that never talk
// to each other. Every band has its own chain of lane stacks, so a change of type costs a seam
// as wide as the band instead of a seam across the whole cloth. Annealing chooses the heights
// of the bands and the stacks. A small LP gives the length of every run and the price of every
// type, and a knapsack at those prices proposes the next stack.
struct BandPlan {
  vector<int> h;
  vector<vector<Stack>> runs;
  vector<Vec> length;
  Vec price;
  double cost = 1e9;
};
struct BandSearch {
  // Share of a ragged lane end that stays empty, and the cloth lost at a change of stacks.
  static constexpr double reuse = .1, seam = 40;
  const Solver &s;
  const vector<LaneKind> &all;
  const vector<int> use;
  const Vec demand;
  const int m, width;
  vector<int> slot;
  Vec cap; // most that a piece may cost, a lower density than any lane
  // One row per lane kind with its types, so the prices only need a dot product.
  struct Row {
    int k, h, a, b;
    float ra, la, rb, lb;
  };
  vector<Row> table;
  BandSearch(const Solver &solver, const vector<LaneKind> &kinds, const vector<int> &types, const Vec &need)
      : s(solver), all(kinds), use(types), demand(need), m(types.size()), width(int(floor(W + 1e-6))), slot(solver.shapes.size(), -1) {
    for (int i = 0; i < m; ++i)
      slot[use[i]] = i, cap.push_back(s.shapes[use[i]].area / ((W - 2 * R) * .74));
    for (int k = 0; k < int(all.size()); ++k) {
      const auto &v = all[k];
      if (v.h > width || slot[v.id] < 0 || v.more.size() > 1 || (!v.more.empty() && slot[v.more[0].id] < 0))
        continue;
      const bool two = !v.more.empty();
      table.push_back({k, v.h, slot[v.id], two ? slot[v.more[0].id] : slot[v.id], float(v.rate), float(v.lost * reuse),
                       two ? float(v.more[0].rate) : 0.f, two ? float(v.more[0].lost * reuse) : 0.f});
    }
    stable_sort(table.begin(), table.end(), [](auto &a, auto &b) { return a.h < b.h; });
  }
  // max c x, A x <= b, x >= 0 with b >= 0. Returns the prices of the rows as well.
  static double solve(const vector<Vec> &A, const Vec &b, const Vec &c, Vec &x, Vec &price) {
    const int r = A.size(), n = c.size(), cols = n + 1;
    vector<Vec> t(r + 1, Vec(cols, 0.));
    vector<int> basic(r), non(n);
    for (int i = 0; i < r; ++i) {
      copy(A[i].begin(), A[i].end(), t[i].begin());
      t[i][n] = b[i], basic[i] = n + i;
    }
    for (int j = 0; j < n; ++j)
      t[r][j] = -c[j], non[j] = j;
    for (int iter = 0; iter < 3000; ++iter) {
      const int e = int(min_element(t[r].begin(), t[r].begin() + n) - t[r].begin());
      if (t[r][e] >= -1e-10)
        break;
      int out = -1;
      double ratio = inf;
      for (int i = 0; i < r; ++i)
        if (t[i][e] > 1e-11 && t[i][n] / t[i][e] < ratio)
          ratio = t[i][n] / t[i][e], out = i;
      if (out < 0)
        return inf;
      const double pivot = 1 / t[out][e];
      for (int j = 0; j < cols; ++j)
        if (j != e)
          t[out][j] *= pivot;
      t[out][e] = pivot;
      for (int i = 0; i <= r; ++i)
        if (i != out && t[i][e] != 0) {
          const double w = t[i][e];
          for (int j = 0; j < cols; ++j)
            if (j != e)
              t[i][j] -= w * t[out][j];
          t[i][e] = -w * pivot;
        }
      swap(basic[out], non[e]);
    }
    x.assign(n, 0.), price.assign(r, 0.);
    for (int i = 0; i < r; ++i)
      if (basic[i] < n)
        x[basic[i]] = t[i][n];
    for (int j = 0; j < n; ++j)
      if (non[j] >= n)
        price[non[j] - n] = t[r][j];
    return t[r][n];
  }
  Stack stack(const map<int, int> &x) const {
    Stack q;
    q.make.assign(m, 0.), q.lost.assign(m, 0.);
    for (auto [k, c] : x) {
      const auto &v = all[k];
      q.lanes.push_back({k, c});
      q.make[slot[v.id]] += c * v.rate, q.lost[slot[v.id]] += c * v.lost * reuse;
      for (auto &p : v.more)
        q.make[slot[p.id]] += c * p.rate, q.lost[slot[p.id]] += c * p.lost * reuse;
    }
    return q;
  }
  // The most valuable stack for a band of this height and a run of this length.
  Stack best(const Vec &y, int height, double length) const {
    struct Offer {
      int h, k;
      float w;
    };
    static thread_local vector<Offer> offer;
    static thread_local vector<float> value;
    offer.clear();
    float top = 0;
    const float part = float(1 / length);
    for (auto &v : table) {
      if (v.h > height)
        break;
      const float w = float(y[v.a]) * max(v.ra - v.la * part, .3f * v.ra) + (v.rb > 0 ? float(y[v.b]) * max(v.rb - v.lb * part, .3f * v.rb) : 0.f);
      if (w <= top * 1.00001f)
        continue;
      top = w;
      if (!offer.empty() && offer.back().h == v.h)
        offer.back() = {v.h, v.k, w};
      else
        offer.push_back({v.h, v.k, w});
    }
    value.assign(height + 1, 0.f);
    float *worth = value.data();
    for (auto &o : offer) {
      const int n = height + 1 - o.h;
      const float w = o.w, *from = worth;
      float *to = worth + o.h;
      if (o.h >= 16) { // wide enough to vectorise
#pragma GCC ivdep
        for (int i = 0; i < n; ++i)
          to[i] = max(to[i], from[i] + w);
      } else
        for (int i = 0; i < n; ++i)
          to[i] = max(to[i], from[i] + w);
    }
    map<int, int> x;
    for (int h = int(max_element(value.begin(), value.end()) - value.begin()); h > 0;) {
      auto o = find_if(offer.begin(), offer.end(), [&](auto &q) { return q.h <= h && worth[h - q.h] + q.w >= worth[h] - 1e-6f * top; });
      if (o == offer.end())
        break;
      x[o->k]++, h -= o->h;
    }
    return stack(x);
  }
  // Best lengths for these stacks. Short runs cost extra.
  void rate(BandPlan &z) const {
    const int p = z.h.size(), n = m + p;
    vector<Vec> A{Vec(n, 0.)};
    Vec b{1.}, c(n, 0.), x, length;
    for (int j = 0; j < p; ++j)
      A[0][m + j] = 1;
    for (int i = 0; i < m; ++i) {
      c[i] = demand[i];
      Vec row(n, 0.);
      row[i] = 1;
      A.push_back(row), b.push_back(cap[i]);
    }
    double seams = 0;
    int at = 0;
    for (int j = 0; j < p; ++j)
      for (auto &q : z.runs[j]) {
        Vec row(n, 0.);
        for (int i = 0; i < m; ++i)
          row[i] = q.make[i], c[i] += q.lost[i];
        row[m + j] = -1;
        A.push_back(row), b.push_back(1e-9 * (1 + ++at * 37 % 101)); // breaks ties
        seams += z.h[j] / W;
      }
    const double total = solve(A, b, c, x, length);
    if (total >= 1e8) {
      z.cost = 1e9;
      return;
    }
    z.cost = total + seam * seams;
    z.price.assign(x.begin(), x.begin() + m);
    z.length.assign(p, {});
    size_t r = 1 + m;
    for (int j = 0; j < p; ++j)
      for (size_t q = 0; q < z.runs[j].size(); ++q, ++r) {
        z.length[j].push_back(length[r]);
        z.cost += .5 * max(0., 120 - length[r]);
      }
  }
  void clean(BandPlan &z) const {
    bool gone = false;
    for (size_t j = 0; j < z.runs.size(); ++j)
      for (size_t q = z.runs[j].size(); q-- > 0;)
        if (z.length[j][q] < 1 && z.runs[j].size() > 1)
          z.runs[j].erase(z.runs[j].begin() + q), z.length[j].erase(z.length[j].begin() + q), gone = true;
    if (gone)
      rate(z);
  }
  int used(const Stack &q) const {
    int h = 0;
    for (auto [k, c] : q.lanes)
      h += c * all[k].h;
    return h;
  }
  // One random change of a plan. False if it changes nothing.
  bool change(BandPlan &q, mt19937 &rng) const {
    auto uni = [&] { return (rng() % 1000003) / 1000003.; };
    auto priced = [&](double noise) {
      Vec y = q.price;
      for (auto &x : y)
        x = max(x, 1e-6) * exp(noise * (uni() - .5));
      return y;
    };
    auto run = [&](int j, size_t r) { return max(250., j < int(q.length.size()) && r < q.length[j].size() ? q.length[j][r] : 900.); };
    const int p = q.h.size(), j = rng() % p, op = rng() % 100;
    const double noise = rng() % 3 ? .06 : .3;
    if (op < 45) {
      const int r = rng() % q.runs[j].size();
      q.runs[j][r] = best(priced(noise), q.h[j] - (rng() % 4 ? 0 : rng() % 12), run(j, r));
    } else if (op < 53) {
      if (q.runs[j].size() < 2)
        return false;
      q.runs[j].erase(q.runs[j].begin() + rng() % q.runs[j].size());
    } else if (op < 60) {
      if (q.runs[j].size() > 4)
        return false;
      q.runs[j].push_back(best(priced(noise), q.h[j], 700));
    } else if (op < 90) {
      // Another border between two bands.
      const int o = (j + 1 + rng() % (p - 1)) % p, by = rng() % 3 ? 1 + rng() % 9 : 1 + rng() % 90;
      if (q.h[j] - by < 45)
        return false;
      q.h[j] -= by, q.h[o] += by;
      const Vec y = priced(noise * .5);
      for (int z : {j, o})
        for (size_t r = 0; r < q.runs[z].size(); ++r)
          if (z == j ? used(q.runs[z][r]) > q.h[z] : rng() % 3 > 0)
            q.runs[z][r] = best(y, q.h[z], run(z, r));
    } else {
      // Another lattice of the same type.
      auto &old = q.runs[j][rng() % q.runs[j].size()];
      if (old.lanes.empty())
        return false;
      map<int, int> x(old.lanes.begin(), old.lanes.end());
      auto it = next(x.begin(), rng() % x.size());
      const int k = it->first, o = clamp(k + int(rng() % 9) - 4, 0, int(all.size()) - 1), c = it->second;
      if (o == k || all[o].id != all[k].id || !all[o].more.empty() || !all[k].more.empty())
        return false;
      x.erase(it), x[o] += c;
      Stack next = stack(x);
      if (used(next) > q.h[j])
        return false;
      old = std::move(next);
    }
    return true;
  }
  vector<BandPlan> anneal(int p, double seconds, mt19937 &rng) const {
    const auto begin = Clock::now();
    auto uni = [&] { return (rng() % 1000003) / 1000003.; };
    Vec start = cap;
    for (auto &x : start)
      x *= .8;
    vector<BandPlan> now;
    for (int t = 0; t < 6; ++t) {
      BandPlan z;
      int left = width;
      for (int j = 0; j < p; ++j) {
        const int h = j + 1 < p ? int(left * (.6 + .8 * uni()) / (p - j)) : left;
        z.h.push_back(h), left -= h;
      }
      z.runs.resize(p);
      for (int j = 0; j < p; ++j)
        for (int q = 0; q < 1 + m / p; ++q) {
          Vec y = start;
          for (auto &x : y)
            x *= exp(uni() - .5);
          z.runs[j].push_back(best(y, z.h[j], 2000));
        }
      rate(z);
      if (z.cost > 1e8)
        z.price = start, z.length.assign(p, Vec(1 + m / p, 800.));
      now.push_back(z);
    }
    vector<BandPlan> tops = now, done;
    auto shorter = [](auto &a, auto &b) { return a.cost < b.cost; };
    for (;;) {
      const double part = chrono::duration<double>(Clock::now() - begin).count() / seconds;
      if (part >= 1 || expired())
        break;
      const size_t live = part < .3 ? 6 : part < .6 ? 3 : 1;
      if (live < now.size()) {
        sort(tops.begin(), tops.end(), shorter);
        done.insert(done.end(), tops.begin() + live, tops.end());
        tops.resize(live), now = tops;
      }
      const double temp = 25 * pow(.02, part);
      for (size_t t = 0; t < now.size(); ++t)
        for (int inner = 0; inner < 20; ++inner) {
          BandPlan q = now[t];
          if (!change(q, rng))
            continue;
          rate(q);
          if (q.cost > 1e8)
            continue;
          clean(q);
          if (q.cost < now[t].cost || uni() < exp((now[t].cost - q.cost) / temp)) {
            now[t] = std::move(q);
            if (now[t].cost < tops[t].cost - 1e-6)
              tops[t] = now[t];
          }
        }
    }
    done.insert(done.end(), tops.begin(), tops.end());
    sort(done.begin(), done.end(), shorter);
    return done;
  }
};
