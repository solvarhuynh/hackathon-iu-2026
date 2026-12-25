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
  // Shared by all drafts of a search. A strip may hide the corners of a piece between two chords.
  // How much is right differs from draft to draft, so there are several stocks.
  struct Stock {
    vector<vector<Turn>> plain, tilted;
    vector<double> area;
    double slack;
    static void shrink(Profile &f, double give) {
      for (int j = 0; j < f.size(); ++j) {
        const double d = min(give, .25 * (f.r[j] - f.l[j]));
        f.l[j] += d, f.r[j] -= d;
      }
    }
    Stock(const LaneSearch &z, double hide, double give = 0) : slack(hide) {
      for (size_t i = 0; i < z.s.shapes.size(); ++i) {
        const Shape &s = z.s.shapes[i];
        auto copy = [&](const vector<Item> &from) {
          vector<Turn> to;
          for (auto &q : from) {
            Profile f = q.p;
            if (slack != z.slack && from.size() > 1) {
              f = Profile(int(i), s, q.p.a, false, 0, false, true);
              if (!f.size() || f.size() > H)
                continue;
              sampleChords(f, s, slack);
            }
            shrink(f, give);
            to.emplace_back(f);
          }
          return to;
        };
        plain.push_back(copy(z.s.singles[i])), tilted.push_back(copy(z.extra[i]));
        area.push_back(s.area);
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
  // Free cells of the opened part, one column of bits per 4 mm with 64 empty strips at both ends.
  static constexpr double cell = 4;
  const int words = H / 64 + 3;
  double origin = 0;
  int cells = 0;
  vector<uint64_t> sky;
  // The free part that slide() used last in every strip, and the end of the part before it.
  Vec partL, partR, partP;
  int blocker = 0;    // strip that stopped the piece last time, it often stops the next row too
  int age = 0;

  Patch(LaneSearch &z, const Stock &types, const Branch &b, unsigned seed)
      : stock(types), rng(seed), strip(H), room(H), lattice(types.area.size()), partL(H), partR(H), partP(H) {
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
        sampleChords(f, z.s.shapes[p.id], types.slack);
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
      if (!sub && all.size() >= b.laid)
        for (auto *set : {&stock.plain[p.id], &stock.tilted[p.id]})
          for (auto &t : *set)
            if (abs(t.f.a - p.a) < 1e-9)
              q.f = &t.f;
      if (!q.f) {
        own.push_back(z.marks(p.id, p.a, sub));
        q.f = &own.back();
      }
      q.row = clamp(row, 0, max(0, H - q.f->size())), q.x = p.x + R - q.f->x;
      q.lane = all.size() < b.laid;
      all.push_back(q);
    }
    for (size_t i = 0; i < all.size(); ++i)
      put(i);
    begin();
  }
  // A layout with its true positions. Every piece is smaller by half the tolerance on each side.
  Patch(const LaneSearch &z, const Stock &types, const vector<Pose> &poses, size_t laid, double tol, unsigned seed)
      : stock(types), rng(seed), wall(L), strip(H), room(H), lattice(types.area.size()), partL(H), partR(H), partP(H) {
    for (size_t i = 0; i < min(laid, poses.size()); ++i)
      for (double turn : {0., pi}) {
        const Pose &p = poses[i];
        auto same = [&](const Turn &t) { return abs(remainder(t.f.a - p.a - turn, 2 * pi)) < .02; };
        auto &set = lattice[p.id];
        auto &plain = stock.plain[p.id];
        if (set.size() > 7 || any_of(set.begin(), set.end(), same) || any_of(plain.begin(), plain.end(), same))
          continue;
        Profile f(p.id, z.s.shapes[p.id], p.a + turn, true);
        if (!f.size() || f.size() > H)
          continue;
        sampleChords(f, z.s.shapes[p.id], 0);
        Stock::shrink(f, tol / 2);
        set.emplace_back(f);
      }
    for (size_t i = 0; i < poses.size(); ++i) {
      Piece q;
      q.id = poses[i].id, q.lane = i < laid;
      all.push_back(q);
      stand(int(i), z.s.shapes[q.id], poses[i], R - tol / 2);
    }
  }
  Patch(const Patch &) = delete; // pieces point into own
  // Put a piece where it really stands, cut at the middle of the strips and wider by some mm.
  void stand(int i, const Shape &s, const Pose &p, double wider) {
    auto &q = all[i];
    if (q.in)
      take(i);
    Profile f = slice(q.id, s, p, wider, q.row);
    if (size_t(i) < own.size())
      own[i] = std::move(f);
    else
      own.push_back(std::move(f));
    q.f = &own[i], q.x = p.x + R - q.f->x;
    put(i);
  }
  static Profile slice(int id, const Shape &s, const Pose &p, double wider, int &row) {
    Profile f(id, s, p.a, true);
    const double c = cos(p.a), b = sin(p.a), up = p.y + R;
    auto rot = [&](Point q) { return Point{c * q.x - b * q.y + f.x, b * q.x + c * q.y + up}; };
    double y0 = inf, y1 = -inf;
    for (auto v : s.v) {
      const double y = rot(v).y;
      y0 = min(y0, y), y1 = max(y1, y);
    }
    row = clamp(int(ceil((y0 - wider) / dy - .5)), 0, H - 1);
    const int last = clamp(int(floor((y1 + wider) / dy - .5)), row, H - 1), n = last - row + 1;
    f.l.assign(n, inf), f.r.assign(n, -inf);
    auto prev = rot(s.v.back());
    for (auto v : s.v) {
      auto q = rot(v);
      if (q.y != prev.y) {
        const int a1 = max(row, int(ceil(min(q.y, prev.y) / dy - .5))), a2 = min(last, int(floor(max(q.y, prev.y) / dy - .5)));
        const double slope = (q.x - prev.x) / (q.y - prev.y), t = wider * min(2., sqrt(1 + slope * slope));
        for (int j = a1; j <= a2; ++j) {
          const double x = q.x + slope * ((j + .5) * dy - q.y);
          f.l[j - row] = min(f.l[j - row], x - t), f.r[j - row] = max(f.r[j - row], x + t);
        }
      }
      prev = q;
    }
    // Strips just outside the outline get the width of the next one.
    int good = -1;
    for (int j = 0; j < n && good < 0; ++j)
      if (f.l[j] < f.r[j])
        good = j;
    for (int j = 0; j < n; ++j)
      if (f.l[j] < f.r[j])
        good = j;
      else if (good >= 0)
        f.l[j] = f.l[good], f.r[j] = f.r[good];
      else
        f.l[j] = 0, f.r[j] = f.w;
    f.y = up - row * dy;
    return f;
  }

  Pose pose(int i) const {
    const auto &q = all[i];
    return {q.id, q.f->a, q.x + q.f->x - R, q.row * dy + q.f->y - R};
  }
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
  // Set or clear the cells of a strip with their middle between l and r.
  void paint(int row, double l, double r, bool free) {
    const int a = max(0, int(ceil((l - origin) / cell - .5))), b = min(cells - 1, int(floor((r - origin) / cell - .5)));
    const uint64_t bit = uint64_t(1) << (row & 63);
    uint64_t *at = sky.data() + a * words + (row >> 6) + 1;
    for (int c = a; c <= b; ++c, at += words)
      *at = free ? *at | bit : *at & ~bit;
  }
  // List the free parts between lo and hi with their true ends.
  void open(int from, int to, double lo, double hi) {
    origin = lo, cells = int((hi - lo) / cell) + 2;
    sky.assign(size_t(cells) * words, 0);
    for (int j = max(0, from); j < min(H, to); ++j) {
      auto &out = room[j];
      const auto &v = strip[j];
      out.clear(), partR[j] = -inf;
      size_t i = after(v, lo);
      double end = i ? v[i - 1].r : 0;
      while (end < hi) {
        const double l = i < v.size() ? v[i].l : wall;
        if (l > end + .5)
          out.push_back({end, l}), paint(j, end, l, true);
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
      paint(q.row + j, l, r, false);
      partR[q.row + j] = -inf;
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
  bool slide(const Turn &q, int y, double &x, double limit) {
    const Profile &f = q.f;
    const int k = f.size();
    if (x > limit)
      return false;
    int good = 0;
    auto fits = [&](int j) {
      const double r = x + f.r[j] - 1e-6, need = f.r[j] - f.l[j] - 1e-6;
      double end = -inf;
      for (auto &g : room[y + j]) {
        if (g.r >= r && g.r - g.l >= need) {
          partL[y + j] = g.l, partR[y + j] = g.r, partP[y + j] = end;
          if (g.l > x + f.l[j] + 1e-6)
            x = g.l - f.l[j], good = 0;
          ++good;
          return x <= limit;
        }
        end = g.r;
      }
      return false;
    };
    // Whether every strip still lies in the part that was used last. One pass without branches.
    auto calm = [&] {
      const double *l = partL.data() + y, *r = partR.data() + y, *p = partP.data() + y, *fl = f.l.data(), *fr = f.r.data();
      double worst = -inf;
      for (int j = 0; j < k; ++j)
        worst = max(worst, max(max(x + fr[j] - r[j], l[j] - x - fl[j]), p[j] - x - fr[j] + 2e-6));
      return worst <= 1e-6;
    };
    if (const int j = blocker - y; j >= 0 && j < k && !fits(j))
      return false;
    good = 0;
    for (int t = 0; good < k; t = t + 1 == k ? 0 : t + 1) {
      if (!fits(q.seq[t])) {
        blocker = y + q.seq[t];
        return false;
      }
      if (good == 6 && calm())
        return true;
    }
    return true;
  }
  // Mean empty length on both sides of the piece after slide(), moved on by some mm in the same
  // free parts. Also tells how far it can still go right.
  double loose(const Profile &f, int y, double x, double &right) const {
    double sum = 0, least = wall - f.w - x;
    const int k = f.size();
    const double *from = partL.data() + y, *to = partR.data() + y, *fl = f.l.data(), *fr = f.r.data();
    for (int j = 0; j < k; ++j) {
      const double l = x + fl[j] - from[j], r = to[j] - x - fr[j];
      sum += min(max(l, 0.), 40.) + min(max(r, 0.), 40.);
      least = min(least, r);
    }
    right = least;
    return sum / k;
  }
  // Mean empty height above and below a free piece, at most 40 mm each.
  double tall(const Turn &q, int y, double x) const {
    const int most = clamp(int(40 / dy), 1, 60);
    int sum = 0;
    for (int c = 0; c < Turn::columns; ++c) {
      const int at = clamp(int((x + q.f.w * (c + .5) / Turn::columns - origin) / cell), 0, cells - 1);
      // 64 strips from this one on, bit 0 is strip j. Strips outside the cloth are not free.
      auto strips = [&](int j) {
        const uint64_t *w = sky.data() + at * words + (j >> 6) + 1;
        const int s = j & 63;
        return w[0] >> s | (w[1] << 1) << (63 - s);
      };
      const uint64_t up = ~strips(y + q.high[c] + 1), down = ~strips(y + q.low[c] - 64);
      sum += min(most, up ? __builtin_ctzll(up) : 64) + min(most, down ? __builtin_clzll(down) : 64);
    }
    return sum * dy / Turn::columns;
  }
  // Tightest place for a type with its left side in the given box.
  Spot search(int id, double x0, double x1, int y0, int y1, bool leftmost) {
    Spot best;
    auto look = [&](const Turn &q) {
      const Profile &f = q.f;
      const double limit = min(x1, wall - f.w);
      const double part = leftmost ? .3 : 1;
      auto rate = [&](int y, double x, double &right, double bonus) {
        double v = part * loose(f, y, x, right) - bonus;
        if (leftmost)
          v += .1 * x;
        if (v < best.score)
          v += part * tall(q, y, x);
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
  // One joint void is worth more than many slivers. Counts the gaps between lo and hi.
  double voids(int from, int to, double lo, double hi) const {
    double v = 0;
    for (int j = max(0, from); j < min(H, to); ++j) {
      const auto &row = strip[j];
      size_t i = after(row, lo);
      double end = i ? row[i - 1].r : 0;
      for (;; ++i) {
        const double l = i < row.size() ? row[i].l : wall, g = clamp(l - end, 0., 120.);
        v += g * g;
        if (l >= hi || i >= row.size())
          break;
        end = max(end, row[i].r);
      }
    }
    return v * dy / 120;
  }
  // Middle of the widest of some gaps, and its strip.
  pair<double, int> gap(int tries) {
    double x = 0, widest = -1;
    int row = 0;
    for (int t = 0; t < tries; ++t) {
      const int j = rng() % H;
      const auto &v = strip[j];
      const size_t k = rng() % (v.size() + 1);
      const double l = k ? v[k - 1].r : 0, r = k < v.size() ? v[k].l : wall;
      if (r - l > widest)
        widest = r - l, x = (l + r) / 2, row = j;
    }
    return {x, row};
  }
  // Refill one window. Returns true when no piece waits outside any more.
  bool step(double heat) {
    vector<int> out, gone;
    for (size_t i = 0; i < all.size(); ++i)
      if (!all[i].in)
        out.push_back(i);
    if (out.empty())
      return true;
    const auto [cx, cy] = gap(6); // more often a large void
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
    const double loose0 = voids(y0 - 60, y1 + 60, x0 - 60, x1 + longest);
    for (int i : gone)
      take(i);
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
    const double worse = -gain - .3 * (voids(y0 - 60, y1 + 60, x0 - 60, x1 + longest) - loose0);
    if (worse <= 0 || exp(-worse / heat) > (rng() % 100000) / 100000.)
      return outside() == 0;
    for (int i : added)
      take(i);
    for (size_t k = 0; k < gone.size(); ++k)
      all[gone[k]] = old[k], put(gone[k]);
    return false;
  }
  // Put the pieces back into the boxes, one box after the other. False if one finds no place.
  template <class Box> bool reseat(const vector<Box> &boxes, const vector<int> &gone, const vector<Piece> &old) {
    const double noise = (rng() % 3) * .35;
    vector<pair<double, int>> turns;
    double longest = 0, tallest = 0;
    for (int i : gone) {
      const int id = all[i].id;
      turns.push_back({-stock.area[id] * exp(noise * (rng() % 2001) / 1000.), i});
      for (auto *set : initializer_list<const vector<Turn> *>{&stock.plain[id], &stock.tilted[id], &lattice[id]})
        for (auto &t : *set)
          longest = max(longest, t.f.w), tallest = max(tallest, t.f.size() * dy);
    }
    sort(turns.begin(), turns.end());
    const bool leftmost = rng() % 3 == 0;
    for (auto &b : boxes) {
      double x0 = b.x0 + 30, x1 = b.x1 - 30, y0 = b.y0 + 30, y1 = b.y1 - 30;
      for (auto &q : old) {
        const double cx = q.x + q.f->w / 2, cy = (q.row + q.f->size() / 2.) * dy;
        if (cx < b.x0 - 30 || cx > b.x1 + 30 || cy < b.y0 - 30 || cy > b.y1 + 30)
          continue;
        x0 = min(x0, q.x), x1 = max(x1, q.x + q.f->w);
        y0 = min(y0, q.row * dy), y1 = max(y1, (q.row + q.f->size()) * dy);
      }
      const int r0 = int((y0 - 45) / dy), r1 = int((y1 - 6) / dy);
      open(int((y0 - 100) / dy), int((y1 + tallest + 48) / dy), x0 - 60, x1 + longest);
      vector<char> hopeless(stock.area.size());
      for (auto &[key, i] : turns) {
        auto &q = all[i];
        if (q.in || hopeless[q.id])
          continue;
        const Spot p = search(q.id, x0 - 45, x1 - 10, r0, r1, leftmost);
        if (!p.f) {
          if (&b == &boxes.back())
            return false;
          hopeless[q.id] = 1;
          continue;
        }
        q.f = p.f, q.row = p.row, q.x = p.x;
        put(i), close(q);
      }
    }
    return true;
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
    for (bool lane : {true, false}) { // what is left of the lanes comes first
      for (size_t i = 0; i < all.size(); ++i) {
        const auto &q = all[i];
        if (!q.in || q.lane != lane)
          continue;
        b.starts[q.row] = b.ends[q.row + q.f->size()] = q.id;
        b.plan.poses.push_back(pose(int(i)));
        b.plan.used = max(b.plan.used, q.x + q.f->w);
      }
      if (lane)
        b.laid = b.plan.poses.size();
    }
    return b;
  }
};
