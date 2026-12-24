// Included inside Solver after alns.hpp. One job contains an exact number
// of copies, which may be just a fraction of one type's full demand.
struct Portion {
  int id, count;
};
struct WeaveState {
  vector<Portion> jobs;
  vector<shared_ptr<const Branch>> path;
  double score = inf;
};

// Choose a different interleaving at each restart. Split near a column
// boundary, but deliberately try some incomplete columns to leave openings.
vector<Portion> divideRuns(const vector<int> &need, const BatchRuns &runs,
                           int arm, int iter, mt19937 &rng) const {
  vector<int> ids = order;
  if (iter % 3 == 1)
    stable_sort(ids.begin(), ids.end(), [&](int i, int j) {
      return shapes[i].area * need[i] > shapes[j].area * need[j];
    });
  if (iter > 2 && iter % 3 == 2)
    shuffle(ids.begin(), ids.begin() + min(size_t(4), ids.size()), rng);
  vector<Portion> plan;
  vector<int> remaining = need;
  int width = min(int(ids.size()), arm == 0 ? 2 : 3 + int(rng() % 2));
  int layers = arm == 0 ? 2 : (2 + int(rng() % 3));
  for (int layer = 0; layer < layers; ++layer) {
    if (layer && iter > 1 && (rng() % 2))
      shuffle(ids.begin(), ids.begin() + width, rng);
    for (int k = 0; k < width; ++k) {
      int id = ids[k], n = remaining[id];
      if (!n)
        continue;
      int split = n;
      if (layer + 1 < layers && n > 3) {
        int unit = !runs[id].empty() && (iter < 2 || rng() % 4)
                       ? runs[id][0].copies
                       : 1;
        double ratio =
            (iter < 2 ? 1. : .45 + .01 * (rng() % 116)) / (layers - layer);
        split = min(n, unit * max(1, int(round(n * ratio / unit))));
      }
      plan.push_back({id, split});
      remaining[id] -= split;
    }
  }
  for (int id : ids)
    if (remaining[id])
      plan.push_back({id, remaining[id]});
  return plan;
}

// Restart from an unchanged prefix. Alternatives in each beam consume
// exactly the same multiset of copies, so their fronts are comparable.
void rebuildPortions(WeaveState &s, const Branch &seed, int target, int iter,
                     double small, BatchRuns &runs, mt19937 &rng) {
  vector<WeaveState> pool{std::move(s)};
  int width = iter % 4 == 1 ? 2 : 1;
  for (int k = pool.front().path.size(); k < int(pool.front().jobs.size());
       ++k) {
    vector<WeaveState> children;
    for (auto &parent : pool) {
      const Branch &prev = k ? *parent.path.back() : seed;
      auto [id, count] = parent.jobs[k];
      auto &cols = runs[id];
      int full = cols.empty() ? 0 : count / cols[0].copies;
      int tries = iter < 2 ? 4 : 2;
      for (int t = 0; t < tries + (full >= 2) && !expired(); ++t) {
        Branch b = prev;
        Policy p{{id}};
        int missing = count;
        if (t == tries) {
          auto &c = cols.front();
          if (!c.solve(prev))
            continue;
          int n = min(full, c.lengths.front());
          missing -= c.place(b, target, n);
        } else if (t || iter > 1) {
          p.cavity = 50 + rng() % 250;
          p.join = (rng() % 65) * .01;
          p.width = .18 + (rng() % 130) * .01;
          p.bias = iter < 2 ? (t == 3 ? 2 : t + 4) : rng() % 7;
        }
        if (missing < 0 || missing > target * shapes[id].count)
          continue;
        if (missing)
          b.plan = attempt(target, {}, 0, &p, nullptr, &b,
                           target * shapes[id].count - missing);
        if (!b.plan.n || b.plan.poses.size() != prev.plan.poses.size() + count)
          continue;
        b.rank = skyline(b, small);
        auto child = parent;
        child.score = k + 1 == int(parent.jobs.size()) ? b.plan.used : b.rank;
        child.path.push_back(make_shared<Branch>(std::move(b)));
        children.push_back(std::move(child));
      }
    }
    if (children.empty())
      break;
    sort(children.begin(), children.end(),
         [](const auto &a, const auto &b) { return a.score < b.score; });
    pool.clear();
    for (auto &c : children) {
      if (!pool.empty() && c.score - pool[0].score < .05)
        continue;
      pool.push_back(std::move(c));
      if (int(pool.size()) == width)
        break;
    }
  }
  s = std::move(pool.front());
  if (s.path.size() != s.jobs.size())
    s.score = 1.09 * L + (s.jobs.size() - s.path.size()) * 20.;
}

// Periodic two-piece cells. Compute the horizontal pitch of both contacts
// over the entire repeated stack, including the seam between adjacent rows.
// Both members keep their true shape. Offsets are only a draft for smooth().
struct Cell {
  int a, b, ia, ib, rows, stride, offset;
  double ab, pitch, score;
};

vector<Cell> cells(const vector<int> &demand) const {
  vector<Cell> all;
  auto ids = order;
  stable_sort(ids.begin(), ids.end(), [&](int a, int b) {
    return shapes[a].area * demand[a] > shapes[b].area * demand[b];
  });
  ids.resize(min(size_t(4), ids.size()));
  for (int a : ids)
    for (int b : ids) {
      if (b < a || min(shapes[a].area, shapes[b].area) < 6000.)
        continue;
      int cap = a == b ? demand[a] / 2 : min(demand[a], demand[b]);
      for (int ia = 0; ia < int(singles[a].size()); ++ia) {
        const auto &p = singles[a][ia].p;
        for (int ib = 0; ib < int(singles[b].size()); ++ib) {
          const auto &q = singles[b][ib].p;
          int h = max(p.size(), q.size());
          int top = min({H / h, cap / 2, 18});
          if (top < 2 || min(p.size(), q.size()) * 2 < h)
            continue;
          Cell best{};
          best.score = inf;
          for (int m = top; m >= max(2, top - 1); --m) {
            for (int stride : {h, H / m}) {
              int slack = H - (m - 1) * stride;
              for (int d = max(q.size() - slack, -stride);
                   d <= min(slack - p.size(), stride); ++d) {
                if (expired())
                  return {};
                // d is the offset of A relative to B. Each row need only
                // check its two neighbours since stride >= both heights.
                double ab = -inf, ba = -inf;
                for (int z : {d, d - stride, d + stride}) {
                  int stop = min(p.size(), q.size() - z);
                  for (int y = max(0, -z); y < stop; ++y) {
                    ab = max(ab, p.r[y] - q.l[y + z]);
                    ba = max(ba, q.r[y + z] - p.l[y]);
                  }
                }
                ab = max(0., ab);
                double step = max({ab + max(0., ba), p.w, q.w});
                double edge = max(p.w, ab + q.w);
                int height = (m - 1) * stride +
                             max(p.size() + max(0, d), q.size() + max(0, -d));
                double score = (step + (edge - step) / (cap / m)) *
                               (.65 * H + .35 * height) /
                               (m * (shapes[a].area + shapes[b].area));
                if (score < best.score)
                  best = {a, b, ia, ib, m, stride, d, ab, step, score};
              }
            }
          }
          if (best.score < inf)
            all.push_back(best);
        }
      }
    }
  stable_sort(all.begin(), all.end(),
              [](auto &x, auto &y) { return x.score < y.score; });
  // Keep different types in the shortlist even if their predicted
  // packing density is lower than several rotations of the same pair.
  vector<Cell> picked;
  for (auto &x : all) {
    int count = 0;
    for (auto &c : picked)
      if (x.a == c.a && x.b == c.b)
        count++;
    if (count < 2)
      picked.push_back(x);
  }
  return picked;
}

bool tile(const Cell &c, Branch &s, vector<int> &need, int target, int reserve,
          bool reverse) const {
  int a = c.a, b = c.b;
  int cap = a == b ? need[a] / 2 : min(need[a], need[b]);
  int cols = cap / c.rows - reserve;
  if (cols < 2)
    return false;
  const Profile &p = singles[a][c.ia].p, &q = singles[b][c.ib].p;
  double left = s.plan.used;
  if (left + (cols - 1) * c.pitch + max(p.w, c.ab + q.w) > 1.06 * L)
    return false;
  if (!s.plan.n) {
    s.rows.resize(H);
    s.starts.assign(H + 1, -1);
    s.ends.assign(H + 1, -1);
    s.plan.n = target;
  }
  int y0 = reverse ? H - (c.rows - 1) * c.stride -
                         max(p.size() + max(0, c.offset),
                             q.size() + max(0, -c.offset))
                   : 0;
  auto add = [&](const Profile &f, double x, int y) {
    for (int j = 0; j < f.size(); ++j)
      s.rows[y + j].mark(x + f.l[j], x + f.r[j]);
    s.starts[y] = s.ends[y + f.size()] = f.id;
    s.plan.poses.push_back({f.id, f.a, x + f.x - R, y * dy + f.y - R});
    s.plan.used = max(s.plan.used, x + f.w);
    need[f.id]--;
  };
  for (int i = 0; i < cols; ++i)
    for (int j = 0; j < c.rows; ++j) {
      double x = left + i * c.pitch;
      int y = y0 + j * c.stride;
      add(p, x, y + max(0, c.offset));
      add(q, x + c.ab, y + max(0, -c.offset));
    }
  return true;
}

// Upper-confidence bandit. Each arm learns only from this order. A shorter
// draft is preferable even when the binary reward (a complete kit) is rare.
struct Bandit {
  int visits[4]{};
  double rewards[4]{};
  int pick(int step, int size) const {
    int arm = 0;
    double best = -inf;
    for (int a = 0; a < size; ++a) {
      if (!visits[a])
        return a;
      double value =
          rewards[a] / visits[a] + .52 * sqrt(log(step + 1.) / visits[a]);
      if (value > best)
        best = value, arm = a;
    }
    return arm;
  }
  void observe(int arm, double used) {
    visits[arm]++;
    rewards[arm] += clamp((1.08 - used / L) / .08, 0., 1.);
  }
};

Layout weave(int target, int rounds, int variant) {
  if (!targetOnly || !locked.empty() || !warm.empty() || shapes.size() < 2 ||
      shapes.size() > 30 || target < 1 || rounds < 1 || H > 1000)
    return {};
  vector<int> demand;
  double area = 0;
  int total = 0;
  for (auto &sh : shapes) {
    if (sh.radius || sh.v.size() < 3)
      return {};
    demand.push_back(target * sh.count);
    total += demand.back();
    area += sh.area * demand.back();
  }
  if (total > 1800 || area > (L - 2 * R) * (W - 2 * R))
    return {};
  mode = 23;
  prepare();
  chords(.32);
  double small = inf;
  BatchRuns runs(order.size());
  for (int id : order) {
    if (expired() || singles[id].empty())
      return {};
    for (auto &s : singles[id])
      small = min(small, min(s.p.w, s.p.h));
    runs[id] = columnRuns(id, target, 0);
  }
  mt19937 rng(89253 + H);
  vector<Layout> archive;
  Layout failed;
  double shortest = inf;
  WeaveState best;
  Bandit model;
  auto tiles = variant == 36 ? vector<Cell>{} : cells(demand);
  if (variant == 37 && tiles.empty())
    return {};
  int proposals = 0;
  for (int i = 0; i < min(rounds, 256) && !expired(); ++i) {
    WeaveState q;
    int arm = variant == 38 ? model.pick(i, tiles.empty() ? 2 : 4)
                            : (variant == 37 ? 2 + i % 2 : (i / 3) % 2);
    Branch seed;
    if (arm >= 2) {
      vector<int> need = demand;
      int pos = proposals++ % tiles.size();
      if (!tile(tiles[pos], seed, need, target,
                proposals > int(tiles.size()) && rng() % 2, rng() % 2)) {
        model.observe(arm, inf);
        continue;
      }
      if (arm == 3)
        for (const auto &tile2 : tiles)
          if (tile(tile2, seed, need, target, 0, rng() % 2))
            break;
      if (i % 3 == 2)
        q.jobs = divideRuns(need, runs, 0, i, rng);
      else
        for (int id : order)
          if (need[id])
            q.jobs.push_back({id, need[id]});
    } else if (i % 3 != 2 || best.jobs.empty() || best.jobs.size() < 2) {
      q.jobs = divideRuns(demand, runs, arm, i, rng);
    } else {
      q = best;
      int k = rng() % min(q.jobs.size() - 1, q.path.size() + 1);
      q.path.resize(k);
      int len = min(4, int(q.jobs.size()) - k);
      int j = k + 1 + rng() % (len - 1);
      swap(q.jobs[k], q.jobs[j]);
    }
    if (!q.jobs.empty())
      rebuildPortions(q, seed, target, i, small, runs, rng);
    else
      q.score = seed.plan.used;
    model.observe(arm, q.score);
    if (expired())
      break;
    failed.repairs++;
    if (arm < 2 && q.score < best.score)
      best = q;
    if (q.path.size() != q.jobs.size() ||
        q.score > min(L + 135., max(L, shortest) + 22.))
      continue;
    Layout v = q.path.empty() ? seed.plan : q.path.back()->plan;
    if (int(v.poses.size()) != total || duplicateDraft(v, archive))
      continue;
    archive.push_back(v);
    shortest = min(shortest, q.score);
    auto fit = startFit(v);
    double loss = smooth(fit, v, 18);
    if (loss > 0 && loss < 120) {
      v = untangle(fit, v, loss, 22);
      if (v.n)
        loss = 0;
    }
    if (!loss) {
      v.repairs = failed.repairs;
      return v;
    }
  }
  return failed;
}
// Find compact half-turn pairs by their actual touching contours rather than
// their bounding-box areas. Use different candidate angles per shape. Only
// propose on the strip grid, then fit the original continuous geometry.
void contactAngles(int target, double slack) {
  for (int id : order) {
    auto &s = shapes[id];
    if (s.area < 10000)
      continue;
    for (int axis : {0, 1}) {
      double base = s.angle + axis * pi / 2;
      double best = inf, angle = base;
      for (int i = -10; i <= 10; ++i) {
        if (expired())
          return;
        double a = base + i * .012;
        Profile p(id, s, a, false), q(id, s, a + pi, false);
        if (!p.size() || !q.size())
          continue;
        sampleChords(p, s, slack);
        sampleChords(q, s, slack);
        if (p.size() != q.size() || p.size() > H)
          continue;
        int m = min(H / p.size(), target * s.count / 2);
        if (!m)
          continue;
        int h = p.size(), tail = H - m * h;
        int maxShift = min({tail, h / 3, 24});
        double step = inf;
        for (int y = -maxShift; y <= maxShift; ++y) {
          double ab = 0, ba = 0;
          for (int t = 0; t < h; ++t) {
            int j = t + y;
            if (j < 0 || j >= h) {
              if (m == 1)
                continue;
              j += j < 0 ? h : -h;
            }
            ab = max(ab, p.r[t] - q.l[j]);
            ba = max(ba, q.r[j] - p.l[t]);
          }
          step = min(step, max(ab + ba, p.w));
        }
        // Long columns amortise the last overhang. Discount slack where
        // a smaller type may use the free space.
        double cost = (step + .1 * p.w) * (h + .53 * tail / m);
        if (cost < best)
          best = cost, angle = a;
      }
      if (abs(angle - base) < .005)
        continue;
      for (int j = 0; j < 2; ++j) {
        Profile f(id, s, angle + j * pi, false, 0, false, true);
        if (f.size() && f.size() <= H)
          singles[id].push_back({f, {{id, f.a, f.x, f.y}}});
      }
    }
  }
}
