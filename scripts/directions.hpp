// Included inside Solver only for the standalone research executable.
// Mode numbers 24..30 are never interpreted as a production schedule.
int probe = 0;

// On a short construction the strip can touch a wall. If strict contact
// verification fails, take one or more steps towards a slightly shorter
// goal, then check again against the real sheet.
bool tighten(Layout &plan) {
  if (plan.used <= L) {
    if (compaction::relax(shapes, plan, 0, false, -1, true, -1, true))
      return true;
    if (plan.used <= 2 * R + .05 ||
        !compaction::relax(shapes, plan, 0, false, plan.used - 2 * R - .05))
      return false;
  }
  return compaction::relax(shapes, plan, 0, false, -1, true, -1, true);
}

// D1. Insert one set, then release only members bordering a ragged front.
// Switching all previous pieces to mobile after insertion is safe because
// caller rejects operator locks. Do not emit any partial state.
Layout patch(int target, int reps) {
  int m = 0;
  for (auto &s : shapes)
    m += s.count;
  if (target < 2 || (int)warm.size() != m * (target - 1))
    return {};
  if (reps < 1 || reps > 32)
    return {};
  prepare();
  vector<double> priority;
  for (auto &b : warm) {
    compaction::Body p(shapes[b.id], b);
    p.position();
    // Small endings on deep concavities are cheap to reinsert.
    priority.push_back(p.high.x - .35 * sqrt(shapes[b.id].area));
  }
  vector<int> ids(warm.size());
  iota(ids.begin(), ids.end(), 0);
  stable_sort(ids.begin(), ids.end(),
              [&](int a, int b) { return priority[a] > priority[b]; });
  Layout empty;
  mt19937 rng(45212);
  vector<Layout> best;
  for (int i = 0; i < reps * 4 && !expired(); ++i) {
    Policy policy{order};
    int stage = i / reps;
    over = stage == 0 ? .03 : .065;
    vector<Pose> fixed;
    if (stage == 0)
      fixed = warm;
    else {
      vector<bool> mask(warm.size());
      int k = min(int(ids.size()), max(3, m * stage / 2));
      for (int j = 0; j < k; ++j)
        mask[ids[j]] = true;
      for (size_t j = 0; j < warm.size(); ++j)
        if (!mask[j])
          fixed.push_back(warm[j]);
    }
    if (i) {
      policy.cavity = 75 + rng() % 130;
      policy.width = .35 + (rng() % 90) * .01;
      policy.join = .1 + (rng() % 35) * .01;
    }
    auto v = attempt(target, fixed, i, &policy);
    ++empty.repairs;
    if (!v.n)
      continue;
    if (v.used <= L && tighten(v))
      return v;
    best.push_back(std::move(v));
  }
  sort(best.begin(), best.end(),
       [](auto &a, auto &b) { return a.used < b.used; });
  for (int i = 0; i < min(4, (int)best.size()) && !expired(); ++i) {
    auto &v = best[i];
    if (tighten(v))
      return v;
    double t = chrono::duration<double>(deadline - Clock::now()).count();
    if (i == 0 && t > .1) {
      Layout trial = v;
      if (separation::solve(shapes, trial, 0, false, L - 2 * R, W - 2 * R,
                            min(1.5, t * .6)) &&
          compaction::relax(shapes, trial, 0, false, -1, true, -1, true))
        return trial;
    }
  }
  return empty;
}

// D2. Optimise an integer number of complete kits. Each tile is an actual
// packing of 1..3 kits. Its per-row interval can overlap the bounding box
// of another tile. Giving an empty row zero span at the tile centre keeps
// left-to-right order transitive even across tiles that skip that row.
Layout tiles(int target, int samples) {
  struct Tile {
    Layout layout;
    vector<double> lo, hi;
  };
  vector<Tile> cells;
  mt19937 rng(139);
  for (int i = 0; i < samples && !expired(); ++i) {
    Policy p{order};
    if (i) {
      p.bias = rng() % 7;
      p.width = .22 + (rng() % 115) * .01;
      p.join = .06 + (rng() % 40) * .01;
      p.cavity = 65 + rng() % 150;
    }
    for (int k = 1; k <= min(3, target); ++k) {
      // A normal beam child resets only its first type. A tile needs them all.
      for (auto &group : singles)
        for (auto &item : group)
          item.reset();
      Branch b;
      auto plan = attempt(k, {}, i, &p, nullptr, &b);
      if (!plan.n)
        continue;
      Tile tile{std::move(plan), {}, {}};
      double w = tile.layout.used;
      for (auto &row : b.rows) {
        double a = 0;
        if (!row.holes.empty() && row.holes.front().first == 0)
          a = row.holes.front().second;
        tile.lo.push_back(row.end ? a : w * .5);
        tile.hi.push_back(row.end ? row.end : w * .5);
      }
      cells.push_back(tile);
      reverse(tile.lo.begin(), tile.lo.end());
      reverse(tile.hi.begin(), tile.hi.end());
      for (int y = 0; y < H; ++y) {
        double edge = w - tile.lo[y];
        tile.lo[y] = w - tile.hi[y];
        tile.hi[y] = edge;
      }
      for (auto &pose : tile.layout.poses) {
        pose.a += pi;
        pose.x = w - 2 * R - pose.x;
        pose.y = W - 2 * R - pose.y;
      }
      cells.push_back(std::move(tile));
    }
  }
  int m = cells.size();
  if (!m || expired())
    return {};
  vector<vector<double>> pitch(m, vector<double>(m));
  for (int i = 0; i < m; ++i) {
    if (expired())
      return {};
    for (int j = 0; j < m; ++j) {
      double dx = max(0., cells[i].layout.used - cells[j].layout.used);
      for (int y = 0; y < H; ++y)
        dx = max(dx, cells[i].hi[y] - cells[j].lo[y]);
      pitch[i][j] = dx;
    }
  }
  // dp[k][j] is the leftmost origin for the last tile j after k sets.
  vector<vector<double>> dp(target + 1, vector<double>(m, inf));
  vector<vector<int>> parent(target + 1, vector<int>(m, -1));
  for (int k = 1; k <= target; ++k) {
    if (expired())
      return {};
    for (int j = 0; j < m; ++j) {
      int t = k - cells[j].layout.n;
      if (!t)
        dp[k][j] = 0;
      if (t <= 0)
        continue;
      for (int i = 0; i < m; ++i) {
        double dx = dp[t][i] + pitch[i][j];
        if (dx < dp[k][j]) {
          dp[k][j] = dx;
          parent[k][j] = i;
        }
      }
    }
  }
  vector<pair<double, int>> ends;
  for (int i = 0; i < m; ++i)
    ends.push_back({dp[target][i] + cells[i].layout.used, i});
  sort(ends.begin(), ends.end());
  Layout empty;
  double last = -inf;
  for (auto [end, id] : ends) {
    if (expired() || end > 1.08 * L || empty.repairs >= 5)
      break;
    if (end - last < .05)
      continue;
    last = end;
    Layout plan;
    plan.used = end;
    plan.n = target;
    int k = target;
    while (k > 0) {
      auto &part = cells[id].layout;
      for (auto pose : part.poses) {
        pose.x += dp[k][id];
        plan.poses.push_back(pose);
      }
      id = parent[k][id];
      k -= part.n;
    }
    ++empty.repairs;
    if (compaction::squeeze(shapes, plan, 0, false))
      return plan;
  }
  return empty;
}

// D3. For two bodies at fixed y and angle, first contact when moving a
// from the right occurs at an endpoint cap or a tangent to a swept edge.
// Evaluate both vertex/edge directions. Direction -1 reflects the x axis
// in the calculation only. The original shapes always undergo rigid motion.
using Body = compaction::Body;
static double touch(const Body &a, const Body &b, double gap) {
  double shift = -inf, r = a.rad + b.rad + gap;
  auto sweep = [&](const Body &points, const Body &edges, double sign) {
    auto u = edges.pts.back();
    for (auto v : edges.pts) {
      auto e = v - u;
      double len = sqrt(compaction::norm2(e));
      double ty = len && e.y ? r * sign * e.x * (e.y > 0 ? 1 : -1) / len : 0;
      double tx = len ? r * abs(e.y) / len : 0;
      for (auto p : points.pts) {
        if (p.y < min(u.y, v.y) - r || p.y > max(u.y, v.y) + r)
          continue;
        double y = p.y - v.y;
        if (abs(y) <= r)
          shift = max(shift, sign * (v.x - p.x) + sqrt(max(0., r * r - y * y)));
        if (e.y) {
          double t = (p.y + ty - u.y) / e.y;
          if (t >= 0 && t <= 1)
            shift = max(shift, sign * (u.x + e.x * t - p.x) + tx);
        }
      }
      u = v;
    }
  };
  sweep(a, b, 1);
  sweep(b, a, -1);
  return shift;
}
// Start from a discrete skeleton. Tighten one piece at a time, keeping
// both the left and right neighbours in place. Then release all poses.
bool direct(Layout &plan) {
  vector<Body> v;
  for (auto p : plan.poses) {
    v.emplace_back(shapes[p.id], p);
    v.back().position();
  }
  vector<int> ids(v.size());
  iota(ids.begin(), ids.end(), 0);
  stable_sort(ids.begin(), ids.end(),
              [&](int i, int j) { return v[i].low.x < v[j].low.x; });
  const double gap = 2 * R;
  for (int i : ids) {
    if (expired())
      return false;
    auto &a = v[i];
    auto start = a.c;
    auto dir = a.a;
    vector<int> near;
    for (int j : ids) {
      auto &b = v[j];
      if (i != j && b.high.x + gap + 60 >= a.low.x &&
          b.low.x <= a.high.x + gap + 60 && b.high.y + gap + 60 >= a.low.y &&
          b.low.y <= a.high.y + gap + 60)
        near.push_back(j);
    }
    double cost = a.high.x + .5 * a.c.x;
    for (double scale : {6., 2., .6}) {
      auto c = a.c;
      double angle = a.a;
      for (int k = 0; k < (a.rad ? 3 : 7); ++k) {
        Body t = a;
        t.c = c;
        t.c.y += scale * (k == 1 || k == 5 ? 1 : k == 2 || k == 6 ? -1 : 0);
        t.a = angle + scale * (k < 3 ? 0 : k % 2 ? 1 : -1) / a.scale;
        if (abs(t.a - dir) * t.scale > 10. || abs(t.c.y - start.y) > 10.)
          continue;
        t.position();
        if (t.low.y < 0 || t.high.y > W - gap)
          continue;
        double left = max(-t.low.x, start.x - t.c.x - 35),
               right = start.x - t.c.x;
        for (int j : near) {
          auto &b = v[j];
          if (b.high.y + gap < t.low.y || t.high.y + gap < b.low.y ||
              b.high.x + gap < t.low.x + left ||
              t.high.x + right + gap < b.low.x)
            continue;
          double lo = touch(t, b, gap);
          if (lo <= right)
            left = max(left, lo);
          else
            right = min(right, -touch(b, t, gap));
          if (right + 1e-8 < left)
            break;
        }
        double val =
            t.high.x + .5 * t.c.x + 1.5 * left + .06 * abs(t.c.y - start.y);
        if (right + 1e-8 < left || val >= cost - 1e-7)
          continue;
        t.c.x += left;
        t.position();
        cost = val;
        a = std::move(t);
      }
    }
  }
  plan.used = 0;
  for (size_t i = 0; i < v.size(); ++i) {
    auto &a = v[i];
    auto p = a.c - a.rotate(a.off);
    plan.used = max(plan.used, a.high.x + gap);
    plan.poses[i] = {a.id, a.a, p.x, p.y};
  }
  return tighten(plan);
}

// D5. Select a connected neighbourhood of a failed compression. Score on
// the jammed geometry, release the same indices in the original feasible strip.
Layout unjam(const Layout &full, const vector<compaction::Contact> &jam,
             int &tries) {
  int n = full.poses.size();
  vector<double> loss(n);
  vector<vector<int>> adj(n);
  for (auto &c : jam) {
    int i = c.i / 3, j = c.j / 3;
    if (c.depth > 0) {
      loss[i] += c.depth * c.depth;
      if (j >= 0)
        loss[j] += c.depth * c.depth;
    }
    if (j >= 0 && c.depth > -2.) {
      adj[i].push_back(j);
      adj[j].push_back(i);
    }
  }
  vector<int> orderByLoss(n);
  iota(orderByLoss.begin(), orderByLoss.end(), 0);
  stable_sort(orderByLoss.begin(), orderByLoss.end(),
              [&](int i, int j) { return loss[i] > loss[j]; });
  for (int r = 0; r < 3 && !expired(); ++r) {
    vector<bool> remove(n), queued(n);
    vector<int> frontier{orderByLoss[min(n - 1, r == 2 ? 1 : 0)]};
    queued[frontier.front()] = true;
    for (int k = 0; k < (4 << r) && !frontier.empty(); ++k) {
      auto pos = max_element(frontier.begin(), frontier.end(),
                             [&](int i, int j) { return loss[i] < loss[j]; });
      int x = *pos;
      frontier.erase(pos);
      remove[x] = true;
      for (int j : adj[x])
        if (!queued[j]) {
          queued[j] = true;
          frontier.push_back(j);
        }
    }
    vector<Pose> fixed;
    for (int i = 0; i < n; ++i)
      if (!remove[i])
        fixed.push_back(full.poses[i]);
    Policy p{order};
    p.bias = r == 0 ? 2 : 5;
    p.cavity = 180;
    over = .09;
    ++tries;
    auto candidate = attempt(full.n, fixed, r, &p);
    if (candidate.n && compaction::squeeze(shapes, candidate, 0, false))
      return candidate;
  }
  return {};
}

Layout testContacts(vector<Branch> &pool) {
  int attempts = 0;
  for (auto &b : pool) {
    if (expired())
      break;
    if (probe == 26) {
      ++attempts;
      if (direct(b.plan)) {
        b.plan.repairs = attempts;
        return std::move(b.plan);
      }
      continue;
    }
    vector<compaction::Contact> jam;
    if (compaction::relax(shapes, b.plan, 0, false, -1, true, -1, false, -1,
                          &jam)) {
      b.plan.repairs = attempts;
      return std::move(b.plan);
    }
    if (!jam.empty() && !expired()) {
      auto v = unjam(b.plan, jam, attempts);
      if (v.n) {
        v.repairs = attempts;
        return v;
      }
    }
  }
  Layout empty;
  empty.repairs = attempts;
  return empty;
}

// Common deterministic proposals. Keep geometry in the original coordinate
// frame.
Layout construction(int target, double step, int variant, int width) {
  if (variant < 0 || variant >= 8)
    return {};
  int oldH = H;
  double oldDy = dy;
  bool cross = variant >= 6;
  double x = L, y = W;
  if (cross)
    swap(L, W);
  double origL = L, origW = W;
  double offsets[] = {0, -.015, .0075, .025, .045, -.03, 0, .012};
  W += (W - 2 * R) * offsets[variant];
  H = max(1, int(ceil(W / step)));
  dy = W / H;
  Solver t;
  t.shapes = shapes;
  t.mode = probe == 27 ? 21 : 23;
  t.probe = probe;
  t.prepare();
  Layout plan;
  if (width) {
    plan = t.beam(target, width, origW - 2 * R);
  } else {
    Policy pol{t.order};
    t.over = .35;
    plan = t.attempt(target, {}, 0, &pol);
  }
  if (width && plan.n && cross) {
    plan.used = 0;
    for (auto &p : plan.poses) {
      double px = p.x;
      p.x = x - 2 * R - p.y;
      p.y = px;
      p.a += pi / 2;
      compaction::Body b(shapes[p.id], p);
      b.position();
      plan.used = max(plan.used, b.high.x + 2 * R);
    }
  }
  L = x;
  W = y;
  H = oldH;
  dy = oldDy;
  if (!width)
    plan.used /= origL;
  return plan;
}

// Training uses a separate output protocol, eight normalised lengths and
// the timeout flag. The diagnostic never exports these as placements.
int measureStarts(int target) {
  cout << setprecision(12);
  for (int i = 0; i < 8; i++) {
    auto trial = construction(target, i >= 6 ? 6. : 3.3, i, 0);
    cout << (trial.n ? trial.used : 1.35) << " ";
  }
  cout << expired() << "\n";
  return 0;
}
Layout experiment(int target, int rounds, double step) {
  if (!locked.empty())
    return {};
  probe = mode;
  switch (probe) {
  case 24:
    return patch(target, rounds);
  case 25:
    mode = 21;
    prepare();
    return tiles(target, clamp(rounds, 1, 48));
  case 26:
  case 28:
    mode = 23;
    prepare();
    return beam(target, rounds);
  case 27:
  case 29:
    return construction(target, step, rounds, 4);
  default:
    return {};
  }
}
