// Approximate the difficulty of returning a strip to the real sheet.
// All tentative positions live in the contact model and are discarded.
using Features = vector<double>;
Features profile(const Layout &plan, double length, double height) const {
  compaction::Squeeze a;
  a.locked = 0;
  a.width = height;
  a.len = length;
  a.clearance = 2 * R + .025;
  a.margin = .035;
  double area = 0, top = 0, side = 0, perimeter = 0;
  a.v.reserve(plan.poses.size());
  for (auto &p : plan.poses) {
    auto &s = shapes[p.id];
    area += s.area;
    a.v.emplace_back(s, p);
    auto &b = a.v.back();
    b.position();
    top = max(top, b.high.y);
    side = max(side, b.high.x);
    perimeter += b.high.x - b.low.x + b.high.y - b.low.y;
  }
  double dx = max(0., side / length - 1), dy0 = max(0., top / height - 1);
  double n = a.v.size();
  // Global deformations, density and shape size, then two sets of contact
  // statistics.
  Features f{dx, dy0,           dx + dy0,        area / (length * height),
             n,  perimeter / n, plan.filled / n, double(plan.n)};
  double sx = dx / (1 + dx), sy = dy0 / (1 + dy0);
  for (auto &b : a.v) {
    b.c.x *= 1 - sx;
    b.c.y *= 1 - sy;
  }
  for (int iter = 0; iter < 2; ++iter) {
    if (!a.linearize(max(8., a.clearance + 2)))
      return {};
    double positive = 0, vertical = 0, wall = 0;
    for (auto &e : a.constraints)
      if (e.depth > 0) {
        positive += 1;
        vertical += abs(e.y) * e.depth * e.depth;
        if (e.j < 0)
          wall += e.depth * e.depth;
      }
    f.insert(f.end(), {double(a.constraints.size()) / n, positive / n,
                       a.violation, sqrt(a.total / n),
                       vertical / (a.total + 1e-9), wall / (a.total + 1e-9)});
    if (!iter)
      a.descend(14, 0);
  }
  return f;
}
struct Suggestion {
  Layout plan;
  Features f;
  double cost;
};
// The training binary samples greedy layouts. At inference use a small
// beam, then compare layouts across widths on the original sheet.
vector<Suggestion> proposals(int target, double step, int trials, int seed,
                             bool brief = false) {
  const double original = W, oldDy = dy, height = W - 2 * R, length = L - 2 * R;
  const int oldH = H;
  vector<Suggestion> out;
  mt19937 gen(9937 + seed);
  for (double offset : {0., .009, .021, .033}) {
    if (expired() || (brief && offset > .01))
      break;
    if (seed)
      offset += (int(gen() % 101) - 50) * .00013;
    W = original + offset * height;
    H = max(1, int(ceil(W / step)));
    dy = W / H;
    Solver t;
    t.mode = 23;
    t.shapes = shapes;
    t.over = .18;
    t.prepare();
    if (trials < 0) {
      vector<Layout> layouts;
      t.beam(target, -trials, -1, &layouts, gen());
      int take = 0;
      for (auto &v : layouts) {
        if (expired() || take++ >= 2)
          break;
        auto f = profile(v, length, height);
        if (!f.empty())
          out.push_back({std::move(v), f, f[2]});
      }
      continue;
    }
#ifdef SEAMNEST_LABELS
    Layout best;
    for (int i = 0; i < trials && !expired(); ++i) {
      Policy pol{t.order};
      if (i || seed) {
        pol.width = .18 + (gen() % 110) * .01;
        pol.join = .06 + (gen() % 35) * .01;
        pol.cavity = 60 + gen() % 225;
        pol.bias = gen() % 7;
        if (i > 1 || seed) {
          for (int j = 0; j < 1 + i % 3; ++j) {
            int k = gen() % pol.ids.size();
            swap(pol.ids[k],
                 pol.ids[min(k + 1 + int(gen() % 3), int(pol.ids.size()) - 1)]);
          }
        }
      }
      auto v = t.attempt(target, {}, 0, &pol);
      if (v.n && (!best.n || v.used < best.used))
        best = std::move(v);
    }
    if (!best.n || expired())
      continue;
    auto f = profile(best, length, height);
    if (!f.empty())
      out.push_back({std::move(best), f, f[2]});
#endif
  }
  W = original;
  H = oldH;
  dy = oldDy;
  return out;
}
#ifdef SEAMNEST_LABELS
int record(int target, double step, int trials) {
  // Negative trials replay a complete short beam for a paired comparison.
  // Score every candidate before compaction, even if an earlier one wins.
  bool replay = trials < 0;
  if (replay && (!loadRanker() || forest.empty()))
    return 6;
  auto options = proposals(target, step, trials, 0, replay);
  cout << setprecision(17);
  for (auto &v : options) {
    bool ok = compaction::relax(shapes, v.plan, 0, false, -1, true, -1, false,
                                W - 2 * R);
    cout << (ok ? v.plan.poses.size() : 0);
    if (replay)
      cout << " " << loss(v.f);
    for (auto x : v.f)
      cout << " " << x;
    cout << "\n";
    if (ok)
      for (auto &p : v.plan.poses)
        cout << p.id << " " << p.a << " " << p.x << " " << p.y << "\n";
  }
  return expired() ? 5 : 0;
}
#endif
struct Node {
  int feature, left, right;
  double value;
};
vector<Node> forest;
bool loadRanker() {
  int n;
  if (!(cin >> n) || n < 0 || n > 2048)
    return false;
  forest.resize(n);
  for (int i = 0; i < n; ++i) {
    auto &node = forest[i];
    if (!(cin >> node.feature >> node.left >> node.right >> node.value))
      return false;
    if (node.feature == -1)
      continue;
    if (node.feature < 0 || node.feature >= 20 || node.left < 1 ||
        node.right <= node.left || node.right >= n - i)
      return false;
  }
  return true;
}
double loss(const Features &f) const {
  if (forest.empty())
    return f[2];
  // The fitted intercept is shared and all leaves have the same positive
  // learning rate. Dropping both preserves the order, not the probability.
  double y = 0;
  // Tree offsets are relative; when a leaf is selected skip to the next tree.
  for (int root = 0; root < int(forest.size());) {
    int i = root;
    for (;;) {
      if (i < root || i >= int(forest.size()))
        return f[2];
      auto &n = forest[i];
      if (n.feature == -1) {
        y += n.value;
        break;
      }
      if (n.feature < 0 || n.feature >= int(f.size()) ||
          min(n.left, n.right) < 1)
        return f[2];
      i += float(f[n.feature]) <= n.value ? n.left : n.right;
    }
    int last = root;
    while (forest[last].feature != -1) {
      int r = forest[last].right;
      if (r < 1 || r >= int(forest.size()) - last)
        return f[2];
      last += r;
    }
    root = last + 1;
  }
  return -y;
}
Layout ranked(int target, int capacity, double step) {
  if (!targetOnly || !locked.empty() || !loadRanker() || capacity < 1 ||
      capacity > 8)
    return {};
  auto end = deadline;
  const bool brief = chrono::duration<double>(end - Clock::now()).count() <= 3.;
  Layout empty;
  for (int epoch = 0; epoch < (brief ? 1 : 4) && !expired(); ++epoch) {
    auto now = Clock::now();
    if (chrono::duration<double>(end - now).count() < .12)
      break;
    // Avoid spending the entire time slice on proposal generation.
    deadline = now + (end - now) * 7 / 10;
    auto pool = proposals(target, step, -capacity, epoch, brief);
    deadline = end;
    for (auto &v : pool)
      v.cost = loss(v.f);
    stable_sort(pool.begin(), pool.end(),
                [](auto &a, auto &b) { return a.cost < b.cost; });
    int k = 0;
    for (auto &v : pool) {
      if (expired() || k >= 3)
        break;
      ++k;
      ++empty.repairs;
      if (compaction::relax(shapes, v.plan, 0, false, -1, true, -1, false,
                            W - 2 * R)) {
        v.plan.repairs = empty.repairs;
        return std::move(v.plan);
      }
    }
    if (!epoch)
      step *= .78;
    else
      step += .38;
  }
  return empty;
}
