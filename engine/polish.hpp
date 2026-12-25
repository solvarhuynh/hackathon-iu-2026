// The last millimetres, inside Solver after patch.hpp. The layout is complete and stands on the
// true sheet, but some rows are still a little too full. Shaking such a layout mostly leads back to
// the same place. So take a few pieces out of a full row, put them back in another way on a fine
// raster and let the true outlines around them decide. Everything else stays where it is.
struct Polish {
  struct Box {
    double x0, x1, y0, y1;
    bool holds(V p) const { return p.x > x0 && p.x < x1 && p.y > y0 && p.y < y1; }
    bool meets(const B &b) const { return b.high.x > x0 && b.low.x < x1 && b.high.y > y0 && b.low.y < y1; }
    static Box around(const B &b, double pad) { return {b.low.x - pad, b.high.x + pad, b.low.y - pad, b.high.y + pad}; }
  };
  struct Fine : Strips { // 2 mm on the true cloth
    explicit Fine(double height) : Strips(height, max(1, int(ceil(height / 2))), 2) {}
  };
  // All rotations on that raster. A piece is smaller by half the tolerance on every side. An overlap
  // of that size goes away when the pieces around it move.
  struct Kit {
    struct Set {
      double tol;
      Patch::Stock stock;
    };
    const double height;
    deque<Set> sets;
    Kit(const LaneSearch &z, double cloth) : height(cloth) {
      const Fine strips(height);
      for (double tol : {.5, 1., 1.6})
        sets.push_back({tol, Patch::Stock(z, 0, tol / 2)});
    }
  };
  LaneSearch &z;
  const Kit &kit;
  const size_t laid; // the first pieces belong to lanes
  mt19937 rng;
  Polish(LaneSearch &search, const Kit &k, size_t lanes, unsigned seed) : z(search), kit(k), laid(lanes), rng(seed) {}

  static Pose pose(const B &b) {
    const V p = b.c - b.rotate(b.off);
    return {b.id, b.a, p.x, p.y};
  }
  // How far a piece went. A turn counts with the way of its outermost corner.
  static double way(const B &a, const B &b) {
    return sqrt(compaction::norm2(a.c - b.c)) + abs(remainder(a.a - b.a, 2 * pi)) * a.scale;
  }
  // Let the pieces behind the locked ones move until they overlap as little as possible.
  static double relax(RepairFit &a, double before) {
    double best = inf;
    vector<pair<V, double>> keep(a.v.size()), from(a.v.size());
    int stalled = 0;
    for (int t = 0; t < 12 && a.linearize(8); ++t) {
      const double now = a.total;
      stalled = now < .9 * best ? 0 : stalled + 1;
      if (now < best) {
        best = now;
        for (size_t i = a.locked; i < a.v.size(); ++i)
          keep[i] = {a.v[i].c, a.v[i].a};
      }
      if (now < 1e-9 || stalled > 2 || (t > 2 && now > 4 * before + 2))
        break;
      // One update decides most moves. Either the pieces are back where they were, or the new
      // places are clearly worse.
      if (t == 1 && ((now > .99 * before && now < 1.02 * before) || now > 1.5 * before + .01))
        break;
      for (size_t i = a.locked; i < a.v.size(); ++i)
        from[i] = {a.v[i].c, a.v[i].a};
      a.weight = now > 30 ? .001 : 0;
      a.newton(12, 30, 0, 0, .01);
      if (!t || now < .2 || now > 5000)
        continue;
      double most = 0; // go on a little in the same direction
      for (size_t i = a.locked; i < a.v.size(); ++i)
        most = max(most, sqrt(compaction::norm2(a.v[i].c - from[i].first)) + abs(a.v[i].a - from[i].second) * a.v[i].scale);
      const double more = min(1.4, 2. / (most + 1e-6));
      for (size_t i = a.locked; i < a.v.size(); ++i) {
        a.v[i].c = a.v[i].c + (a.v[i].c - from[i].first) * more;
        a.v[i].a += (a.v[i].a - from[i].second) * more;
      }
    }
    for (size_t i = a.locked; i < a.v.size() && best < inf; ++i)
      a.v[i].c = keep[i].first, a.v[i].a = keep[i].second;
    return best;
  }
  // A window beside a contact, in half of the cases also one at a wide gap somewhere else.
  vector<Box> windows(V at, Patch &raster) {
    vector<Box> out;
    auto open = [&](double x, double y) {
      const double wx = 40 + rng() % 161, wy = 40 + rng() % 161;
      out.push_back({x - wx, x + wx, y - wy, y + wy});
    };
    open(at.x + int(rng() % 121) - 60, at.y + int(rng() % 121) - 60);
    if (rng() % 2) {
      const auto [x, row] = raster.gap(8);
      open(x, (row + .5) * dy);
      if (rng() % 2)
        swap(out[0], out[1]);
    }
    return out;
  }
  // Put the pieces into their new places and let those around them give way. If the overlap gets
  // smaller, take the new poses over and return what was won.
  double settle(RepairFit &fit, Patch &raster, const vector<int> &gone, const vector<B> &moved, double wider) {
    const int n = fit.v.size();
    vector<int> place(n, -1), who;
    vector<Box> zones;
    for (size_t k = 0; k < gone.size(); ++k) {
      place[gone[k]] = int(k);
      zones.push_back(Box::around(fit.v[gone[k]], 120)), zones.push_back(Box::around(moved[k], 120));
    }
    vector<char> loose(n);
    for (int i = 0; i < n; ++i)
      loose[i] = place[i] >= 0 || any_of(zones.begin(), zones.end(), [&](auto &q) { return q.meets(fit.v[i]); });
    auto touched = [&](const compaction::Contact &c) { return loose[c.i / 3] || (c.j >= 0 && loose[c.j / 3]); };
    double before = 0;
    for (auto &c : fit.constraints)
      if (c.depth > 0 && touched(c))
        before += c.depth * c.depth;
    // The neighbours of the loose pieces stand still.
    RepairFit local;
    local.width = fit.width, local.len = fit.len, local.clearance = fit.clearance, local.margin = fit.margin;
    for (int i = 0; i < n; ++i) {
      if (loose[i])
        continue;
      const Box near = Box::around(fit.v[i], 15);
      for (int k = 0; k < n; ++k)
        if (loose[k] && near.meets(fit.v[k])) {
          who.push_back(i), local.v.push_back(fit.v[i]);
          break;
        }
    }
    local.locked = who.size();
    for (int i = 0; i < n; ++i)
      if (loose[i])
        who.push_back(i), local.v.push_back(place[i] < 0 ? fit.v[i] : moved[place[i]]);
    const double won = before - relax(local, before);
    if (won <= 0 || !local.linearize(8))
      return 0;
    for (size_t k = local.locked; k < who.size(); ++k) {
      const int i = who[k];
      const bool far = place[i] >= 0 || way(local.v[k], fit.v[i]) > .2;
      fit.v[i] = local.v[k];
      if (far)
        raster.stand(i, z.s.shapes[fit.v[i].id], pose(fit.v[i]), wider);
    }
    auto &all = fit.constraints;
    all.erase(remove_if(all.begin(), all.end(), touched), all.end());
    for (auto c : local.constraints) {
      c.i = 3 * who[c.i / 3];
      if (c.j >= 0)
        c.j = 3 * who[c.j / 3];
      all.push_back(c);
    }
    return won;
  }

  // Improve for some seconds. True when nothing overlaps any more, the layout is in v then. After a
  // change only the pieces around it are updated. The whole sheet settles from time to time, that
  // hands the space won in one place to the rest of the row.
  bool run(RepairFit &fit, Layout &v, double &loss, double seconds) {
    const auto until = min(deadline, Clock::now() + chrono::milliseconds(int(1000 * seconds)));
    auto busy = [&] { return Clock::now() < until; };
    const Fine strips(kit.height);
    const int n = fit.v.size();
    double now = loss;    // overlap of the present state
    RepairFit best = fit; // the state to return
    v.used = L;
    while (busy()) {
      const auto &[tol, stock] = kit.sets[rng() % kit.sets.size()];
      vector<Pose> poses;
      for (auto &b : fit.v)
        poses.push_back(pose(b));
      Patch raster(z, stock, poses, laid, tol, unsigned(rng()));
      const double start = now;
      int changes = 0;
      vector<double> hurt; // overlap of all contacts up to this one
      for (int turn = 0; turn < 600 && busy() && now > .85 * start && changes < 12; ++turn) {
        if (hurt.empty()) {
          double sum = 0;
          for (auto &c : fit.constraints)
            hurt.push_back(sum += max(0., c.depth) * max(0., c.depth));
        }
        if (hurt.empty() || !hurt.back())
          break;
        const size_t k = upper_bound(hurt.begin(), hurt.end(), rng() / 4294967296. * hurt.back()) - hurt.begin();
        const auto &c = fit.constraints[min(k, hurt.size() - 1)];
        const auto boxes = windows(fit.v[c.j >= 0 && rng() % 2 ? c.j / 3 : c.i / 3].c, raster);
        vector<int> gone;
        for (int i = rng() % 2 ? 0 : int(laid); i < n; ++i)
          if (any_of(boxes.begin(), boxes.end(), [&](auto &b) { return b.holds(fit.v[i].c); }))
            gone.push_back(i);
        if (gone.size() < 2)
          continue;
        shuffle(gone.begin(), gone.end(), rng);
        gone.resize(min(size_t(9), gone.size()));
        vector<Patch::Piece> old;
        for (int i : gone)
          old.push_back(raster.all[i]), raster.take(i);
        double won = 0, far = 0;
        if (raster.reseat(boxes, gone, old)) {
          vector<B> moved;
          for (int i : gone) {
            const Pose p = raster.pose(i);
            B b = fit.v[i];
            b.a = p.a, b.c = V{p.x, p.y} + b.rotate(b.off), b.position();
            double least = inf;
            for (int k : gone)
              if (fit.v[k].id == b.id)
                least = min(least, way(fit.v[k], b));
            far = max(far, least);
            moved.push_back(std::move(b));
          }
          if (far > 20) // a small shift would only slide back
            won = settle(fit, raster, gone, moved, R - tol / 2);
        }
        if (won > 0) {
          now -= won, ++changes, hurt.clear();
          continue;
        }
        for (size_t k = 0; k < gone.size(); ++k) {
          if (raster.all[gone[k]].in)
            raster.take(gone[k]);
          raster.all[gone[k]] = old[k], raster.put(gone[k]);
        }
      }
      if (!changes)
        continue;
      RepairFit next = fit;
      now = z.s.smooth(next, v, 10);
      if (!now) {
        loss = 0;
        return true;
      }
      if (now > loss * 1.5) {
        fit = best, now = loss;
        continue;
      }
      fit = std::move(next);
      if (now < loss)
        loss = now, best = fit;
    }
    fit = std::move(best);
    return false;
  }
};
