// Local repair of one draft on the strip raster, inside Solver after LaneSearch. A wall stands
// 10 mm before the end of the draft and the pieces beyond it wait outside. Each step takes the
// pieces out of a small window and puts them back together with the waiting ones. Nothing else
// moves, so a gain of a few mm is not lost in the noise of a complete new fill.
struct Patch {
  // One rotation of a type with an order of its strips that finds a collision early, and the
  // first and last strip of the piece in some columns.
  struct Turn {
    static constexpr int columns = 8;
    Profile f;
    vector<int> seq;
    short low[columns], high[columns];
    explicit Turn(const Profile &p) : f(p) {
      const int k = f.size();
      for (int c = 0; c < columns; ++c) {
        const double x = f.w * (c + .5) / columns;
        auto covers = [&](int j) { return f.l[j] <= x && f.r[j] >= x; };
        int a = 0, b = k - 1;
        while (a < k && !covers(a))
          ++a;
        while (b > a && !covers(b))
          --b;
        low[c] = short(a < k ? a : 0), high[c] = short(a < k ? b : k - 1);
      }
      int widest = 0;
      for (int j = 0; j < k; ++j)
        if (f.r[j] - f.l[j] > f.r[widest] - f.l[widest])
          widest = j;
      vector<char> seen(k);
      auto add = [&](int j) {
        if (!seen[j])
          seen[j] = 1, seq.push_back(j);
      };
      add(widest), add(0), add(k - 1);
      for (int gap = max(1, k / 3); gap; gap /= 2)
        for (int j = gap / 2; j < k; j += gap)
          add(j);
    }
  };
  // Shared by all drafts of a search.
  struct Stock {
    vector<vector<Turn>> plain, tilted;
    vector<double> area;
    explicit Stock(const LaneSearch &z) {
      for (size_t i = 0; i < z.s.shapes.size(); ++i) {
        plain.emplace_back(), tilted.emplace_back();
        for (auto &q : z.s.singles[i])
          plain[i].emplace_back(q.p);
        for (auto &q : z.extra[i])
          tilted[i].emplace_back(q.p);
        area.push_back(z.s.shapes[i].area);
      }
    }
  };
  struct Interval {
    double l, r;
    int who;
  };
  struct Gap {
    double l, r;
  };
  struct Piece {
    int id = 0;
    const Profile *f = nullptr;
    int row = 0;
    double x = 0;
    bool in = false, lane = false;
  };
  struct Spot {
    const Profile *f = nullptr;
    int row = 0;
    double x = 0, score = inf;
  };
  static constexpr double advance = 10; // mm to win per attempt
  static constexpr int patience = 4000; // steps per attempt
  const Stock &stock;
  mt19937 rng;
  double wall = 0;
  vector<vector<Interval>> strip; // pieces per strip
  vector<vector<Gap>> room;       // free parts of the strips around the window
  vector<Piece> all, last;        // now, and at the last complete state
  deque<Profile> own;             // lane pieces that start between two strips
  vector<vector<Turn>> lattice;   // rotations that the lanes of this draft use, with both ends
  int age = 0;

  Patch(LaneSearch &z, const Stock &types, const Branch &b, unsigned seed)
      : stock(types), rng(seed), strip(H), room(H), lattice(types.area.size()) {
    for (size_t i = 0; i < b.laid; ++i)
      for (double turn : {0., pi}) {
        const Pose &p = b.plan.poses[i];
        auto same = [&](const Turn &t) { return abs(remainder(t.f.a - p.a - turn, 2 * pi)) < .004; };
        auto &set = lattice[p.id];
        auto &plain = stock.plain[p.id];
        if (any_of(set.begin(), set.end(), same) || any_of(plain.begin(), plain.end(), same))
          continue;
        Profile f(p.id, z.s.shapes[p.id], p.a + turn, false, 0, false, true);
        if (!f.size() || f.size() > H)
          continue;
        z.s.sampleChords(f, z.s.shapes[p.id], z.slack);
        set.emplace_back(f);
      }
    for (auto &p : b.plan.poses) {
      Piece q;
      q.id = p.id;
      const Profile base(p.id, z.s.shapes[p.id], p.a, false);
      const double at = (p.y + R - base.y) / dy;
      int row = int(floor(at + 1e-4)), sub = int(lround(8 * (at - row)));
      if (sub == 8)
        ++row, sub = 0;
      if (!sub)
        for (auto *set : {&stock.plain[p.id], &stock.tilted[p.id]})
          for (auto &t : *set)
            if (abs(t.f.a - p.a) < 1e-9)
              q.f = &t.f;
      if (!q.f) {
        own.push_back(z.marks(p.id, p.a, sub));
        q.f = &own.back(), q.lane = true;
      }
      q.row = clamp(row, 0, max(0, H - q.f->size())), q.x = p.x + R - q.f->x;
      all.push_back(q);
    }
    for (size_t i = 0; i < all.size(); ++i)
      put(i);
    begin();
  }
  Patch(const Patch &) = delete; // pieces point into own

  double far() const {
    double x = 0;
    for (auto &q : all)
      if (q.in)
        x = max(x, q.x + q.f->w);
    return x;
  }
  double outside() const {
    double v = 0;
    for (auto &q : all)
      if (!q.in)
        v += stock.area[q.id];
    return v;
  }
  void put(int i) {
    auto &q = all[i];
    q.in = true;
    for (int j = 0; j < q.f->size(); ++j) {
      auto &v = strip[q.row + j];
      const Interval n{q.x + q.f->l[j], q.x + q.f->r[j], i};
      v.insert(upper_bound(v.begin(), v.end(), n, [](auto &a, auto &b) { return a.l < b.l; }), n);
    }
  }
  void take(int i) {
    auto &q = all[i];
    q.in = false;
    for (int j = 0; j < q.f->size(); ++j) {
      auto &v = strip[q.row + j];
      v.erase(find_if(v.begin(), v.end(), [&](auto &a) { return a.who == i; }));
    }
  }
  // First interval that ends after x, v.size() if none does.
  static size_t after(const vector<Interval> &v, double x) {
    size_t i = partition_point(v.begin(), v.end(), [&](auto &a) { return a.r <= x; }) - v.begin();
    // Neighbours may overlap by the rounding, so the ends are only almost sorted.
    return i && v[i - 1].r > x ? i - 1 : i;
  }
  // List the free parts between lo and hi with their true ends.
  void open(int from, int to, double lo, double hi) {
    for (int j = max(0, from); j < min(H, to); ++j) {
      auto &out = room[j];
      const auto &v = strip[j];
      out.clear();
      size_t i = after(v, lo);
      double end = i ? v[i - 1].r : 0;
      while (end < hi) {
        const double l = i < v.size() ? v[i].l : wall;
        if (l > end + .5)
          out.push_back({end, l});
        if (i == v.size())
          break;
        end = max(end, v[i++].r);
      }
    }
  }
  void close(const Piece &q) {
    for (int j = 0; j < q.f->size(); ++j) {
      auto &v = room[q.row + j];
      const double l = q.x + q.f->l[j], r = q.x + q.f->r[j];
      for (size_t i = 0; i < v.size(); ++i) {
        const Gap g = v[i];
        if (g.r <= l || g.l >= r)
          continue;
        const bool before = l > g.l + .5, behind = g.r > r + .5;
        if (before)
          v[i].r = l;
        if (before && behind)
          v.insert(v.begin() + ++i, {r, g.r});
        else if (behind)
          v[i].l = r;
        else if (!before)
          v.erase(v.begin() + i--);
      }
    }
  }
  // Move x to the right until the piece is free. False beyond the limit.
  bool slide(const Turn &q, int y, double &x, double limit) const {
    const Profile &f = q.f;
    const int k = f.size();
    if (x > limit)
      return false;
    for (int t = 0, good = 0; good < k; t = t + 1 == k ? 0 : t + 1) {
      const int j = q.seq[t];
      const double r = x + f.r[j] - 1e-6, need = f.r[j] - f.l[j] - 1e-6;
      const auto &v = room[y + j];
      auto g = find_if(v.begin(), v.end(), [&](auto &a) { return a.r >= r && a.r - a.l >= need; });
      if (g == v.end())
        return false;
      if (g->l > x + f.l[j] + 1e-6) {
        x = g->l - f.l[j], good = 1;
        if (x > limit)
          return false;
      } else
        ++good;
    }
    return true;
  }
  // Mean empty length on both sides of a free piece, and how far it can still go right.
  double loose(const Profile &f, int y, double x, double &right) const {
    double sum = 0;
    right = wall - f.w - x;
    for (int j = 0; j < f.size(); ++j) {
      const double l = x + f.l[j], r = x + f.r[j];
      const auto &v = room[y + j];
      auto g = find_if(v.begin(), v.end(), [&](auto &a) { return a.r >= r - 1e-5; });
      if (g == v.end())
        continue;
      sum += clamp(l - g->l, 0., 40.) + clamp(g->r - r, 0., 40.);
      right = min(right, g->r - r);
    }
    return sum / f.size();
  }
  // Mean empty height above and below a free piece, at most 40 mm each.
  double tall(const Turn &q, int y, double x) const {
    const int most = max(1, int(40 / dy));
    int sum = 0;
    for (int c = 0; c < Turn::columns; ++c) {
      const double at = x + q.f.w * (c + .5) / Turn::columns;
      auto empty = [&](int j) {
        if (j < 0 || j >= H)
          return false;
        const auto g = find_if(room[j].begin(), room[j].end(), [&](auto &a) { return a.r > at; });
        return g != room[j].end() && g->l < at;
      };
      for (int k = 0; k < most && empty(y + q.high[c] + 1 + k); ++k)
        ++sum;
      for (int k = 0; k < most && empty(y + q.low[c] - 1 - k); ++k)
        ++sum;
    }
    return sum * dy / Turn::columns;
  }
  // Tightest place for a type with its left side in the given box.
  Spot search(int id, double x0, double x1, int y0, int y1, bool leftmost) {
    Spot best;
    auto look = [&](const Turn &q) {
      const Profile &f = q.f;
      const double limit = min(x1, wall - f.w);
      auto rate = [&](int y, double x, double &right, double bonus) {
        double v = loose(f, y, x, right);
        if (leftmost)
          v = .3 * v + .1 * x;
        v -= bonus;
        if (v < best.score)
          v += (leftmost ? .3 : 1) * tall(q, y, x);
        if (v < best.score)
          best = {&f, y, x, v};
      };
      for (int y = max(0, y0); y <= min(y1, H - f.size()); ++y) {
        double x = max(0., x0), right = 0, none = 0;
        for (int turn = 0; turn < 4 && slide(q, y, x, limit); ++turn) {
          rate(y, x, right, !y || y + f.size() == H ? 4 : 0);
          if (right > 1 && x + right <= limit)
            rate(y, x + right, none, 0);
          x += max(0., right) + 1;
        }
      }
    };
    for (auto &q : stock.plain[id])
      look(q);
    auto some = [&](const vector<Turn> &set, int most) {
      for (int t = 0; t < most; ++t)
        look(set[rng() % set.size()]);
    };
    if (auto &set = stock.tilted[id]; !set.empty())
      some(set, 3);
    // A piece from a lane fits best beside that lane with the same rotation.
    if (auto &set = lattice[id]; set.size() > 4)
      some(set, 4);
    else
      for (auto &q : set)
        look(q);
    return best;
  }
  // One joint void is worth more than many slivers.
  double voids(int from, int to) const {
    double v = 0;
    for (int j = max(0, from); j < min(H, to); ++j) {
      double end = 0;
      auto count = [&](double l) {
        const double g = clamp(l - end, 0., 120.);
        v += g * g;
      };
      for (auto &i : strip[j])
        count(i.l), end = max(end, i.r);
      count(wall);
    }
    return v * dy / 120;
  }
  // Refill one window. Returns true when no piece waits outside any more.
  bool step(double heat) {
    vector<int> out, gone;
    for (size_t i = 0; i < all.size(); ++i)
      if (!all[i].in)
        out.push_back(i);
    if (out.empty())
      return true;
    // The window goes to a void, more often to a large one.
    double cx = 0, widest = -1;
    int cy = 0;
    for (int t = 0; t < 6; ++t) {
      const int j = rng() % H;
      const auto &v = strip[j];
      const size_t k = rng() % (v.size() + 1);
      const double l = k ? v[k - 1].r : 0, r = k < v.size() ? v[k].l : wall;
      if (r - l > widest)
        widest = r - l, cx = (l + r) / 2, cy = j;
    }
    const double wx = 40 + rng() % 220, wy = (40 + rng() % 220) / dy;
    const bool lanes = rng() % 10 < 3; // pieces of a lattice rarely find a better place
    for (size_t i = 0; i < all.size(); ++i) {
      auto &q = all[i];
      if (q.in && (lanes || !q.lane) && abs(q.x + q.f->w / 2 - cx) < wx &&
          abs(q.row + q.f->size() / 2 - cy) < wy)
        gone.push_back(i);
    }
    if (gone.empty())
      return false;
    if (gone.size() > 14) {
      shuffle(gone.begin(), gone.end(), rng);
      gone.resize(14);
    }
    double x0 = inf, x1 = 0, longest = 0, gain = 0;
    int y0 = H, y1 = 0, tallest = 0;
    vector<Piece> old;
    for (int i : gone) {
      auto &q = all[i];
      old.push_back(q);
      x0 = min(x0, q.x), x1 = max(x1, q.x + q.f->w);
      y0 = min(y0, q.row), y1 = max(y1, q.row + q.f->size());
      gain -= stock.area[q.id];
    }
    const double before = voids(y0 - 60, y1 + 60);
    for (int i : gone)
      take(i);
    vector<int> todo = gone;
    todo.insert(todo.end(), out.begin(), out.end());
    // Large pieces first, with more or less noise.
    const double noise = (rng() % 3) * .35;
    vector<pair<double, int>> turns;
    for (int i : todo) {
      const int id = all[i].id;
      turns.push_back({-stock.area[id] * exp(noise * (rng() % 2001) / 1000.), i});
      for (auto *set : initializer_list<const vector<Turn> *>{&stock.plain[id], &stock.tilted[id], &lattice[id]})
        for (auto &t : *set)
          longest = max(longest, t.f.w), tallest = max(tallest, t.f.size());
    }
    sort(turns.begin(), turns.end());
    open(y0 - 27, y1 + tallest + 12, x0 - 60, x1 + longest);
    const bool leftmost = rng() % 3 == 0;
    vector<char> hopeless(stock.area.size());
    vector<int> added;
    for (auto &[key, i] : turns) {
      auto &q = all[i];
      if (hopeless[q.id])
        continue;
      const Spot p = search(q.id, x0 - 60, x1 - 10, y0 - 15, y1 - 2, leftmost);
      if (!p.f) {
        hopeless[q.id] = 1;
        continue;
      }
      q.f = p.f, q.row = p.row, q.x = p.x, q.lane = false;
      put(i), close(q);
      added.push_back(i);
      gain += stock.area[q.id];
    }
    const double worse = -gain - .3 * (voids(y0 - 60, y1 + 60) - before);
    if (worse <= 0 || exp(-worse / heat) > (rng() % 100000) / 100000.)
      return outside() == 0;
    for (int i : added)
      take(i);
    for (size_t k = 0; k < gone.size(); ++k)
      all[gone[k]] = old[k], put(gone[k]);
    return false;
  }
  // Move the wall in from a complete state.
  void begin() {
    last = all, age = 0;
    wall = far() - advance;
    for (size_t i = 0; i < all.size(); ++i)
      if (all[i].in && all[i].x + all[i].f->w > wall + 1e-6)
        take(i);
  }
  void restore() {
    for (auto &v : strip)
      v.clear();
    all = last;
    for (size_t i = 0; i < all.size(); ++i)
      put(i);
  }
  // Some steps of the current attempt. An attempt cools down and then starts again.
  bool work(int steps) {
    for (int k = 0; k < steps; ++k) {
      if (step(100 * (1 - double(age) / patience)))
        return true;
      if (++age >= patience)
        restore(), begin();
    }
    return false;
  }
  Branch branch(int target) const {
    Branch b;
    b.rows.resize(H);
    b.starts.assign(H + 1, -1), b.ends.assign(H + 1, -1);
    b.plan.n = target;
    for (int j = 0; j < H; ++j)
      for (auto &i : strip[j])
        b.rows[j].mark(i.l, i.r);
    for (auto &q : all) {
      if (!q.in)
        continue;
      b.starts[q.row] = b.ends[q.row + q.f->size()] = q.id;
      b.plan.poses.push_back({q.id, q.f->a, q.x + q.f->x - R, q.row * dy + q.f->y - R});
      b.plan.used = max(b.plan.used, q.x + q.f->w);
    }
    return b;
  }
};
