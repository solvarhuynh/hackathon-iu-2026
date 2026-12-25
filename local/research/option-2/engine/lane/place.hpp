// Inside Solver. Same placement rule as attempt() for many copies of one type on top
// of a branch. One placement changes only a few strips, so holes and front costs are
// kept per rotation and offset and refreshed where a changed strip can matter.
struct PlaceCache {
  vector<double> cost, right;
  vector<unsigned char> exact, hole;
  double narrow = 0; // smallest chord, no thinner void can ever hold the piece
};
vector<PlaceCache> placeCache;
// stage 0 fills the voids and then the front. The voids do not depend on the policy:
// stage 1 stops once no void is left, stage 2 continues such a branch at the front.
vector<vector<double>> voidFloor;
Layout place(int n, int id, const Policy &policy, Branch &branch, int preplaced,
             int stage = 0) {
  Layout ans = std::move(branch.plan);
  auto &rows = branch.rows;
  auto &starts = branch.starts, &ends = branch.ends;
  auto &options = singles[id];
  const int count = shapes[id].count * n - preplaced;
  if (count < 0)
    return {};
  const double limit = L * (mode == 23 ? 1.08 : 1.045), area = shapes[id].area;
  const double scale = policy.cavity * dy / area, reward = .6 * sqrt(area);
  const double alignment = (W - 2 * R) * (65. / 1500.);
  const bool large = area > .008 * W * W;
  vector<double> prefix(H + 1), edge(H);
  for (int j = 0; j < H; ++j)
    prefix[j + 1] = prefix[j] + (edge[j] = rows[j].end);
  if (placeCache.size() < options.size())
    placeCache.resize(options.size());
  auto bonus = [&](int y, int k) {
    if (!y || y + k == H)
      return reward;
    if (starts[y] == id || ends[y + k] == id)
      return alignment;
    if (starts[y + k] == id || ends[y] == id)
      return .8 * alignment;
    if (starts[y] >= 0 || ends[y + k] >= 0 || starts[y + k] >= 0 || ends[y] >= 0)
      return .4 * alignment;
    return 0.;
  };
  auto rough = [&](const Item &item, PlaceCache &c, int y) {
    const Profile &f = item.p;
    const int k = f.size(), m = item.anchor;
    const double *e = edge.data() + y, *l = f.l.data();
    double x = max({0., e[0] - l[0], e[k - 1] - l[k - 1], e[k / 2] - l[k / 2], e[m] - l[m]});
    c.exact[y] = 0;
    c.right[y] = x + f.w;
    c.cost[y] = x + f.w > limit + 1e-8
                    ? inf
                    : x + policy.width * f.w +
                          scale * (x * k + f.sum - prefix[y + k] + prefix[y]) - bonus(y, k);
  };
  auto refine = [&](const Item &item, PlaceCache &c, int y) {
    const Profile &f = item.p;
    const int k = f.size();
    const double *e = edge.data() + y, *l = f.l.data();
    double x = 0;
    for (int j = 0; j < k; ++j)
      x = max(x, e[j] - l[j]);
    c.exact[y] = 1;
    c.right[y] = x + f.w;
    if (x + f.w > limit + 1e-8) {
      c.cost[y] = inf;
      return;
    }
    double v = x + policy.width * f.w +
               scale * (x * k + f.sum - prefix[y + k] + prefix[y]) - bonus(y, k);
    if (y)
      v += policy.join * abs(x + f.r[0] - edge[y - 1]);
    if (y + k < H)
      v += policy.join * abs(x + f.r[k - 1] - edge[y + k]);
    if (policy.bias == 4 && y && y + k != H)
      v += .1 * abs(y + k / 2. - H * .5) * dy;
    else if (policy.bias == 5 && large)
      v += W / 30. * max(f.w / f.h, 1.);
    else if (policy.bias == 6 && large)
      v += W / 30. * max(f.h / f.w, 1.);
    c.cost[y] = v;
  };
  for (size_t q = 0; q < options.size(); ++q) {
    auto &item = options[q];
    if (stage == 2)
      item.floor = voidFloor[q];
    else
      item.reset();
    auto &c = placeCache[q];
    const int m = H - item.p.size() + 1;
    c.cost.resize(m), c.right.resize(m), c.exact.resize(m);
    c.hole.assign(m, stage != 2);
    c.narrow = inf;
    for (int j = 0; j < item.p.size(); ++j)
      c.narrow = min(c.narrow, item.p.r[j] - item.p.l[j]);
    for (int y = 0; y < m && stage != 1; ++y)
      rough(item, c, y);
  }
  vector<double> opened(H);
  for (int copy = 0; copy < count; ++copy) {
    if (expired())
      return {};
    const Item *chosen = nullptr;
    double bx = 0;
    int by = 0;
    bool filled = false;
    for (size_t q = 0; q < options.size() && !filled; ++q) {
      auto &item = options[q];
      auto &c = placeCache[q];
      const Profile &f = item.p;
      const int k = f.size(), m = H - k + 1, anchor = item.anchor;
      for (int y = 0; y < m; ++y) {
        const void *next = memchr(c.hole.data() + y, 1, m - y);
        if (!next)
          break;
        y = int(static_cast<const unsigned char *>(next) - c.hole.data());
        c.hole[y] = 0;
        if (!(rows[y + anchor].end >= item.floor[y] + f.r[anchor] &&
              rows[y + anchor].widest >= f.r[anchor] - f.l[anchor] &&
              rows[y].widest >= f.r[0] - f.l[0] &&
              rows[y + k - 1].widest >= f.r[k - 1] - f.l[k - 1]))
          continue;
        const double holeFloor = item.floor[y] + f.r[anchor];
        const auto &slots = rows[y + anchor].holes;
        double nextFloor = rows[y + anchor].end - f.l[anchor];
        auto first = lower_bound(slots.begin(), slots.end(), holeFloor,
                                 [](const auto &h, double x) { return h.second < x; });
        bool exhausted = false;
        for (auto slot = first; slot != slots.end() && !exhausted; ++slot) {
          const auto [l, r] = *slot;
          if (r - l < f.r[anchor] - f.l[anchor])
            continue;
          double x = max(item.floor[y], l - f.l[anchor]), last = r - f.r[anchor];
          double safeUntil = inf;
          int t = 0;
          while (t < k && x <= last) {
            const int j = t % 2 ? k - 1 - t / 2 : t / 2;
            const auto &holes = rows[y + j].holes;
            auto it = lower_bound(holes.begin(), holes.end(), x + f.r[j],
                                  [](auto h, double right) { return h.second < right; });
            if (it == holes.end()) {
              exhausted = true;
              nextFloor = min(nextFloor, max(x, rows[y + j].end - f.l[j]));
              break;
            }
            if (it->first <= x + f.l[j] + 1e-9) {
              safeUntil = min(safeUntil, it->second - f.r[j]);
              t++;
              continue;
            }
            x = it->first - f.l[j] + 1e-8;
            if (x > safeUntil) {
              t = 0;
              safeUntil = inf;
            }
          }
          if (t == k) {
            filled = true;
            bx = x, by = y, chosen = &item;
            break;
          }
        }
        if (filled)
          break;
        item.floor[y] = max(item.floor[y], nextFloor - 1e-6);
      }
    }
    if (!filled && stage == 1) {
      if (voidFloor.size() < options.size())
        voidFloor.resize(options.size());
      for (size_t q = 0; q < options.size(); ++q)
        voidFloor[q] = options[q].floor;
      break;
    }
    if (!filled) {
      double best = inf;
      for (size_t q = 0; q < options.size(); ++q) {
        auto &item = options[q];
        auto &c = placeCache[q];
        const Profile &f = item.p;
        const int m = H - f.size() + 1;
        for (int y = 0; y < m; ++y) {
          if (c.cost[y] >= best)
            continue;
          if (!c.exact[y]) {
            refine(item, c, y);
            if (c.cost[y] >= best)
              continue;
          }
          const double growth = max(0., c.right[y] - ans.used);
          double v = c.cost[y] + .08 * growth;
          if (policy.bias == 1)
            v += .75 * growth;
          else if (policy.bias == 2)
            v += 2 * growth;
          else if (policy.bias == 3)
            v += 2 * growth * (f.w > f.h ? 2. : .5);
          if (v < best)
            best = v, bx = c.right[y] - f.w, by = y, chosen = &item;
        }
      }
    }
    if (!chosen || bx + chosen->p.w > limit + 1e-8)
      return {};
    const auto &f = chosen->p;
    const int size = f.size();
    // Filling a void never creates a new one. Only a void left behind a piece on the
    // front can accept a type that was rejected before.
    double widest = 0;
    for (int t = 0; t < size; ++t) {
      double gap = filled ? 0 : bx + f.l[t] - rows[by + t].end;
      opened[t] = gap > .05 ? gap : 0;
      widest = max(widest, opened[t]);
      rows[by + t].mark(bx + f.l[t], bx + f.r[t]);
    }
    for (auto b : chosen->parts)
      ans.poses.push_back({b.id, b.a, b.x + bx - R, b.y + by * dy - R});
    starts[by] = ends[by + size] = id;
    ans.used = max(ans.used, bx + f.w);
    ans.filled += filled;
    for (int j = by; j < by + size; ++j)
      edge[j] = rows[j].end;
    for (int j = by; j < H; ++j)
      prefix[j + 1] = prefix[j] + edge[j];
    if (copy + 1 < count)
      for (size_t q = 0; q < options.size(); ++q) {
        auto &item = options[q];
        auto &c = placeCache[q];
        const int k = item.p.size(), m = H - k + 1;
        const int from = max(0, by - k), to = min(m - 1, by + size);
        for (int y = from; y <= to && stage != 1; ++y)
          rough(item, c, y);
        if (filled && &item == chosen)
          c.hole[by] = 1;
        if (widest >= c.narrow)
          for (int t = 0, done = 0; t < size; ++t)
            if (opened[t] >= c.narrow) {
              int a = max({done, by + t - k + 1, 0}), b = min(by + t + 1, m);
              if (a < b)
                memset(c.hole.data() + a, 1, b - a);
              done = max(done, b);
            }
      }
  }
  return ans;
}
