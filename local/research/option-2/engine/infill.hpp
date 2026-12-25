// Inside Solver. Place the large pieces of all target kits first, then look
// for real cavities for every small copy at any angle. Proposals may overlap
// slightly. smooth/untangle move the neighbours apart, and only saveFit can
// promote a draft to a complete layout.
struct Cavities : Map {
  Cavities(double width, double height, double grid) : Map(width, height, grid) {}
  // Distances only decrease when a piece is added. Refresh a window around it
  // and append the new local maxima. Stale maxima are re-read when used.
  void add(const B &b, double reach) {
    mark(b);
    int x0 = max(1, int((b.low.x - reach) / step)),
        x1 = min(nx - 2, int((b.high.x + reach) / step)),
        y0 = max(1, int((b.low.y - reach) / step)),
        y1 = min(ny - 2, int((b.high.y + reach) / step));
    for (int y = y0; y <= y1; y++)
      for (int x = x0; x <= x1; x++) {
        auto *p = val.data() + nx * y + x;
        if (*p)
          *p = min(*p, min(min(p[-1], p[-nx]) + 1.f,
                           min(p[-nx - 1], p[-nx + 1]) + 1.4142f));
      }
    for (int y = y1; y >= y0; y--)
      for (int x = x1; x >= x0; x--) {
        auto *p = val.data() + nx * y + x;
        if (*p)
          *p = min(*p, min(min(p[1], p[nx]) + 1.f,
                           min(p[nx - 1], p[nx + 1]) + 1.4142f));
      }
    for (int y = y0; y <= y1; y++)
      for (int x = x0; x <= x1; x++) {
        auto *p = val.data() + nx * y + x;
        if (*p >= 1.f && *p >= p[-1] && *p >= p[1] && *p >= p[nx] &&
            *p >= p[-nx])
          spots.push_back({*p * step, V{x * step, y * step}});
      }
  }
};

// Find the tightest cavity that holds the piece. If none does, return the
// pose with the smallest estimated overlap.
Move nestle(const Cavities &map, int id, const Field &f, mt19937 &rng) const {
  Move win{id, {}, 0, -inf};
  if (f.poles.empty())
    return win;
  const double r = f.poles[0].r, gap = max(1., 2 * R - .01);
  auto test = [&](V p, double a, double floor) {
    double ca = cos(a), sa = sin(a), sc = 1e6;
    for (auto &h : f.poles) {
      V q{p.x + h.p.x * ca - h.p.y * sa, p.y + h.p.x * sa + h.p.y * ca};
      sc = min(sc, map.get(q) - h.r - gap);
      if (sc < floor)
        break;
    }
    return sc;
  };
  vector<pair<double, V>> spots;
  for (auto &s : map.spots) {
    double w = map.get(s.second);
    if (w >= .55 * r)
      spots.push_back({w, s.second});
  }
  // Tight voids first. Wide ones remain available for larger pieces.
  sort(spots.begin(), spots.end(),
       [](auto &a, auto &b) { return a.first < b.first; });
  for (auto &[w, c] : spots) {
    if (expired())
      break;
    Move local{id, {}, 0, -inf};
    for (int j = 0; j < 24; j += ONE ? (TWO ? 12 : 24) : 1) {
      double a = j * pi / 12;
      V h = f.poles[0].p;
      V o = c - V{h.x * cos(a) - h.y * sin(a), h.x * sin(a) + h.y * cos(a)};
      double sc = test(o, a, local.score);
      if (sc > local.score)
        local = {id, o, a, sc};
    }
    if (local.score < max(-12., win.score - 5))
      continue;
    for (int k = 0; k < 60 && local.score < .3; k++) {
      double jump = k < 25 ? 8. : k < 45 ? 3. : 1.;
      auto ran = [&]() { return (int(rng() % 201) - 100) * .01 * jump; };
      V p = local.p + V{ran(), ran()};
      double a = local.a + ran() * (ONE ? 0. : .04);
      double sc = test(p, a, local.score);
      if (sc > local.score)
        local = {id, p, a, sc};
    }
    if (local.score > win.score)
      win = local;
    if (win.score >= 0)
      break;
  }
  return win;
}

// Outline samples locate a piece in the distance map more precisely than
// interior disks, whose union misses the corners of small rectangles.
struct Outline {
  vector<V> pts;
  double reach = 0;
  Outline(const B &b, double every) {
    V p = b.pts.back();
    for (V q : b.pts) {
      int n = max(1, int(ceil(sqrt(compaction::norm2(q - p)) / every)));
      for (int k = 0; k < n; k++)
        pts.push_back(p + (q - p) * (double(k) / n) - b.c);
      p = q;
    }
    for (V v : pts)
      reach = max(reach, sqrt(compaction::norm2(v)));
    // Distant points reject an infeasible pose earliest.
    stable_sort(pts.begin(), pts.end(), [](V a, V b) {
      return compaction::norm2(a) > compaction::norm2(b);
    });
  }
};
struct Seat {
  double cost;
  V p;
  double a;
  bool operator<(const Seat &o) const { return cost > o.cost; }
};
// Mean clearance around the outline, or a negative value on a collision.
static double snug(const Cavities &map, const Outline &o, V p, double a) {
  const double c = cos(a), s = sin(a);
  double sum = 0;
  for (V v : o.pts) {
    double d = map.get({p.x + v.x * c - v.y * s, p.y + v.x * s + v.y * c});
    if (d < 1.)
      return -1;
    sum += min(d, 16.);
  }
  return sum / o.pts.size();
}
// Propose poses whose largest interior disk touches the side of a cavity.
void seats(const Cavities &map, const Outline &o, const Pole &core,
           const vector<double> &angles, V low, V high,
           priority_queue<Seat> &heap) const {
  int x0 = max(1, int(low.x / map.step)),
      x1 = min(map.nx - 2, int(high.x / map.step));
  int y0 = max(1, int(low.y / map.step)),
      y1 = min(map.ny - 2, int(high.y / map.step));
  const double least = core.r / map.step, most = least + 2.6;
  for (int y = y0; y <= y1; y++) {
    if (expired())
      return;
    for (int x = x0; x <= x1; x++) {
      const float *q = map.val.data() + map.nx * y + x;
      const double d = *q;
      if (d < least)
        continue;
      // Keep the contour, plus the ridges of voids that are barely wider.
      if (d > most && !(d < least + 9 && d >= q[1] && d >= q[-1] &&
                        d >= q[map.nx] && d >= q[-map.nx]))
        continue;
      Seat best{inf, {}, 0};
      for (double a : angles) {
        double c = cos(a), s = sin(a);
        V p{x * map.step - core.p.x * c + core.p.y * s,
            y * map.step - core.p.x * s - core.p.y * c};
        double cost = snug(map, o, p, a);
        if (cost >= 0 && cost < best.cost)
          best = {cost, p, a};
      }
      if (best.cost < inf)
        heap.push(best);
    }
  }
}

// Return the number of copies seated without a collision on the map.
// stuck names the type that lacks room, or stays negative.
int insertSmall(RepairFit &fit, Layout &plan, const vector<int> &small,
                mt19937 &rng, double &missingArea, int &stuck) {
  Cavities map(fit.len, fit.width, 2);
  for (auto &b : fit.v) {
    b.position();
    map.mark(b);
  }
  map.distances();
  auto put = [&](int id, V p, double a) {
    B b(shapes[id], Pose{id, 0, 0, 0});
    b.c = p;
    b.a = a;
    b.position();
    map.add(b, 60);
    auto q = b.c - b.rotate(b.off);
    plan.poses.push_back({id, b.a, q.x, q.y});
    fit.v.push_back(b);
  };
  vector<int> missing;
  int seated = 0;
  double worst = 0;
  for (int id : small) {
    if (fields[id].poles.empty())
      return -1;
    B home(shapes[id], Pose{id, 0, 0, 0});
    home.position();
    const Outline outline(home, 5);
    const Pole core = fields[id].poles[0];
    vector<double> angles;
    for (int k = 0; k < 24; k += ONE ? (TWO ? 12 : 24) : 1)
      angles.push_back((ONE ? 0. : shapes[id].angle) + k * pi / 12);
    priority_queue<Seat> heap;
    seats(map, outline, core, angles, {0, 0}, {fit.len, fit.width}, heap);
    int left = shapes[id].count * plan.n;
    while (left && !heap.empty()) {
      if (expired())
        return -1;
      Seat s = heap.top();
      heap.pop();
      // Later copies make old seats infeasible or tighter.
      double cost = snug(map, outline, s.p, s.a);
      if (cost < 0)
        continue;
      if (cost < s.cost - .3) {
        s.cost = cost;
        heap.push(s);
        continue;
      }
      put(id, s.p, s.a);
      seated++;
      left--;
      double r = 2 * outline.reach + 6;
      if (left)
        seats(map, outline, core, angles, s.p - V{r, r}, s.p + V{r, r}, heap);
    }
    missing.insert(missing.end(), left, id);
    missingArea += left * shapes[id].area;
    if (left * shapes[id].area > worst) {
      worst = left * shapes[id].area;
      stuck = id;
    }
  }
  // The rest starts with a small overlap. The neighbours have to make room.
  for (int id : missing) {
    if (expired())
      return -1;
    auto pos = nestle(map, id, fields[id], rng);
    if (pos.score < -60) {
      if (!expired())
        stuck = id;
      return -1;
    }
    put(id, pos.p, pos.a);
  }
  return seated;
}

bool reserve = false, persist = false;
Layout infill(int target, int config) {
  Layout empty;
  if (!targetOnly || !locked.empty() || !warm.empty() || target < 1 ||
      shapes.size() < 2 || config < 1 || config > 2)
    return empty;
  double area = 0;
  int count = 0;
  for (const auto &s : shapes) {
    if (s.radius || s.v.size() < 3)
      return empty;
    area += s.area * s.count;
    count += s.count;
  }
  if (count * target > 1800 || area * target > (L - 2 * R) * (W - 2 * R))
    return empty;
  // The two kinds of columns win on different inputs.
  nested = ONE && config == 2;
  mode = 23;
  for (int k = 0; k < int(shapes.size()); k++) {
    B temp(shapes[k], Pose{k, 0, 0, 0});
    temp.position();
    // Field stores offsets from the centroid at angle zero.
    fields.emplace_back(temp);
  }
  const bool trace = getenv("SEAMNEST_TRACE") != nullptr;
  mt19937 rng(4177 + H + 97 * (config - 1));
  const double cuts[] = {.08, .15, .04, lattice ? 0. : .24};
  double left[] = {inf, inf, inf, inf};
  int usable = 0;
  // Mode 46 lays the types that found no room together with the large ones.
  vector<int> lacking(shapes.size());
  struct Draft {
    double missing, loss;
    int tries;
    RepairFit fit;
    Layout plan;
    int shakes = 0;
  };
  vector<Draft> pool;
  const auto repairFrom = Clock::now() + (deadline - Clock::now()) / 10;
  for (int it = 0; it < 400 && !expired(); it++) {
    // Compare all four splits, then favour the one that leaves least outside.
    int pick = it % 4;
    if (it >= 8 && it % 4)
      pick = min_element(left, left + 4) - left;
    singles.clear();
    pairs.clear();
    order.clear();
    prepare();
    const double envelope = it / 4 % 2 ? .4 : 1.2;
    if (envelope != chordSlack)
      latticeCache.clear();
    chordSlack = envelope;
    chords(envelope);
    const auto all = order;
    vector<int> small, early;
    // Keep every other round of four as in mode 45. Promote one type at first,
    // then up to three when several types keep failing.
    if (reserve && it >= 4 && it / 4 % 2) {
      for (int id : all)
        if (lacking[id])
          early.push_back(id);
      stable_sort(early.begin(), early.end(),
                  [&](int a, int b) { return lacking[a] > lacking[b]; });
      early.resize(min(int(early.size()), 1 + it / 8 % 3));
    }
    double sum = 0;
    for (int at = int(order.size()) - 1; at > 0; --at) {
      int id = order[at];
      if (find(early.begin(), early.end(), id) != early.end())
        continue;
      sum += shapes[id].area * shapes[id].count;
      if (sum > cuts[pick] * area)
        break;
      small.insert(small.begin(), id);
      order.erase(order.begin() + at);
    }
    if (small.empty() && !lattice) {
      if (it >= 4 && !usable)
        break;
      continue;
    }
    usable++;
    // Exchange neighbours in the order of the large types.
    if (it >= 8 && order.size() > 1)
      for (int k = 0; k < 1 + int(rng() % 2); k++) {
        int i = rng() % (order.size() - 1);
        swap(order[i], order[i + 1]);
      }
    // Every other round of four rewards straight sides on the fabric edges.
    // The second configuration starts with those rounds.
    const int lane = it / 4 + config - 1;
    edgeBias = lane % 2 ? (lane % 4 == 1 ? 1.8 : 3.) : 0;
    vector<Layout> drafts;
    beam(target, 5, -1, &drafts, 841 + it + 1000 * (config - 1), it / 4 % 3 != 1, 0);
    edgeBias = 0;
    order = all;
    int kept = 0;
    if (trace) {
      double shortest = inf;
      for (auto &v : drafts)
        shortest = min(shortest, v.used);
      cerr << "beam " << count * target << " it " << it << " cut " << cuts[pick]
           << " drafts " << drafts.size() << " used " << shortest << " t "
           << chrono::duration<double>(deadline - Clock::now()).count() << "\n";
      for (size_t id = 0; id < latticeCache.size(); ++id)
        for (auto &c : latticeCache[id])
          if (it == 0)
            cerr << "  type " << id << " copies " << c.copies << " slack "
                 << c.slack << " pitch " << meanPitch(c) << " density "
                 << c.copies * shapes[id].area / (meanPitch(c) * W) << "\n";
    }
    for (auto &v : drafts) {
      if (expired() || kept == 2)
        break;
      if (v.used > L * 1.03)
        continue;
      auto a = startFit(v);
      double large = smooth(a, v, 17);
      if (trace)
        cerr << "large " << count * target << " " << it << " cut " << cuts[pick]
             << " used " << v.used << " loss " << large << "\n";
      // A complete draft has nothing left to insert and may go to repair.
      if (large > (small.empty() ? 1500 : 60))
        continue;
      kept++;
      Layout plan = v;
      double missing = 0;
      int stuck = -1;
      int seated = insertSmall(a, plan, small, rng, missing, stuck);
      if (stuck >= 0)
        lacking[stuck]++;
      if (trace)
        cerr << "seat " << count * target << " " << config << " " << it
             << " cut " << cuts[pick] << " used " << v.used << " large "
             << large << " seated " << seated << "/"
             << count * target - int(v.poses.size()) << " missing "
             << 100 * missing / (L * W) << " stuck " << stuck << " early "
             << early.size() << "\n";
      // Rank complete drafts by their residual on the scale of a small gap.
      if (small.empty())
        missing = .01 * L * W * large / 1500;
      left[pick] = min(left[pick], missing);
      if (seated < 0)
        continue;
      empty.repairs++;
      pool.push_back({missing, inf, 0, std::move(a), std::move(plan)});
    }
    sort(pool.begin(), pool.end(), [](const Draft &a, const Draft &b) {
      return a.missing < b.missing;
    });
    if (pool.size() > 8)
      pool.resize(8);
    // Mode 47 spends most of the time on the few drafts closest to a fit.
    // Each turn continues from the best poses found so far for that draft.
    if (persist && it % 4 == 3) {
      for (auto &d : pool)
        if (d.loss == inf && !expired())
          d.loss = smooth(d.fit, d.plan, 17);
      for (int turn = 0; !expired(); turn++) {
        stable_sort(pool.begin(), pool.end(), [](const Draft &a, const Draft &b) {
          return a.loss < b.loss;
        });
        while (!pool.empty() && pool.back().loss > 1500)
          pool.pop_back();
        if (pool.empty() || Clock::now() < repairFrom)
          break;
        Draft &d = pool[turn % 4 == 3 ? min<size_t>(1 + turn / 4 % 2, pool.size() - 1) : 0];
        if (!d.loss)
          return d.plan;
        shake = 731 + 59 * d.shakes;
        Layout plan = d.plan;
        const double before = d.loss;
        auto result = untangle(d.fit, plan, d.loss, 60, &d.loss, 3);
        if (trace)
          cerr << "repair " << it << " draft " << before << " -> " << d.loss
               << " try " << d.tries << "\n";
        if (result.n)
          return result;
        // Give a draft up once many turns in a row brought no real progress.
        d.tries = d.loss < before * .97 ? 0 : d.tries + 1;
        d.shakes++;
        if (d.tries >= 10)
          d.loss = inf;
      }
      continue;
    }
    // Repair costs far more than a draft. Spend it on the best one only.
    if (it % 4 != 3 || pool.empty())
      continue;
    // Retry a near fit from the same contacts with other random moves.
    for (int turn = 0; turn < 3 && !pool.empty() && !expired(); turn++) {
      Draft &d = pool.front();
      if (!d.tries)
        d.loss = smooth(d.fit, d.plan, 17);
      if (trace)
        cerr << "fit " << count * target << " " << config << " " << it
             << " missing " << 100 * d.missing / (L * W) << " loss " << d.loss
             << " try " << d.tries << "\n";
      if (!d.loss)
        return d.plan;
      shake = 731 + 59 * d.tries;
      Layout plan = d.plan;
      auto result = d.loss < 1500 ? untangle(d.fit, plan, d.loss, 60) : empty;
      if (result.n)
        return result;
      if (d.loss > 200 || ++d.tries >= 4)
        pool.erase(pool.begin());
      if (turn == 0 && (pool.empty() || pool.front().missing > .004 * L * W))
        break;
    }
  }
  return empty;
}
