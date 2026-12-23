// Mode 40, inside Solver. Python supplies lane drafts in s.warm, one after the other,
// separated by a pose with id -1. Every pose carries an angle and the lower edge of its
// lane (fabric incl. the half-gap border). x is only the order. Slide each piece to the
// left on the strip skyline, let the regular beam fill voids and the front with the rest
// of the kits, then repair the exact polygons. Nothing leaves without saveFit().
Layout laneDrafts(int target, int rounds) {
  if (!targetOnly || !locked.empty() || warm.empty() || target < 1)
    return {};
  vector<vector<Pose>> drafts(1);
  for (auto &p : warm)
    if (p.id == -1)
      drafts.emplace_back();
    else
      drafts.back().push_back(p);
  vector<int> demand;
  int total = 0;
  for (auto &sh : shapes) {
    if (sh.radius || sh.v.size() < 3)
      return {};
    demand.push_back(target * sh.count);
    total += demand.back();
  }
  mode = 23;
  prepare();
  const double slack = rounds > 1000 ? .4 : .32;
  chords(slack);
  double small = inf;
  BatchRuns runs(order.size());
  for (int id : order) {
    if (singles[id].empty())
      return {};
    for (auto &s : singles[id])
      small = min(small, min(s.p.w, s.p.h));
    runs[id] = columnRuns(id, target, 0);
  }
  mt19937 rng(4051 + H);
  struct Draft {
    double used;
    Layout v;
  };
  vector<Draft> pool;
  Layout failed;
  const bool debug = getenv("SEAMNEST_LANE_DEBUG");
  for (size_t d = 0; d < drafts.size() && !expired(); ++d) {
    Branch seed;
    seed.rows.resize(H);
    seed.starts.assign(H + 1, -1);
    seed.ends.assign(H + 1, -1);
    seed.plan.n = target;
    vector<int> need = demand;
    // id -2 closes a lane, id -3 closes a section. A lane moves as one rigid block, so
    // the interlocked lattice inside it keeps its exact offsets. It only has to clear
    // the skyline of the earlier sections, lanes of one section are disjoint in y.
    vector<double> front(H, 0.);
    size_t from = 0;
    auto &list = drafts[d];
    for (size_t to = 0; to < list.size(); ++to) {
      if (list[to].id >= 0)
        continue;
      vector<Pose> lane;
      double shift = -inf;
      for (size_t k = from; k < to; ++k) {
        const Pose &b = list[k];
        if (b.id >= int(shapes.size()) || need[b.id] <= int(count_if(lane.begin(), lane.end(), [&](auto &t) { return t.id == b.id; })))
          continue;
        Profile f(b.id, shapes[b.id], b.a, false, 0, false, true);
        if (!f.size())
          continue;
        const double lower = f.y;
        sampleChords(f, shapes[b.id], slack);
        int n = f.size(), row = int(lround((b.y + lower - f.y) / dy));
        int skip = n > 8 ? 1 : 0;
        for (int j = skip; j < n - skip; ++j)
          if (row + j >= 0 && row + j < H)
            shift = max(shift, front[row + j] - f.l[j] - b.x);
        lane.push_back(b);
      }
      from = to + 1;
      for (auto &b : lane) {
        double x = b.x + max(shift, -1e6), y = clamp(b.y, 0., W);
        int row = max(0, int(floor(y / dy)));
        Profile f(b.id, shapes[b.id], b.a, false, max(0., y - row * dy), false, true);
        if (!f.size() || x + f.w > 1.03 * L)
          continue;
        if (row + f.size() > H) {
          // Rounding can push the last lane over the edge by a fraction of a strip.
          y = max(0., W - (f.h - (y - row * dy)) - 1e-6);
          row = int(floor(y / dy));
          Profile g(b.id, shapes[b.id], b.a, false, max(0., y - row * dy), false, true);
          if (!g.size() || row + g.size() > H)
            continue;
          f = g;
        }
        for (int j = 0; j < f.size(); ++j)
          seed.rows[row + j].mark(x + f.l[j], x + f.r[j]);
        seed.starts[row] = seed.ends[row + f.size()] = b.id;
        seed.plan.poses.push_back({b.id, f.a, x + f.x - R, row * dy + f.y - R});
        seed.plan.used = max(seed.plan.used, x + f.w);
        need[b.id]--;
      }
      if (list[to].id == -3)
        for (int j = 0; j < H; ++j)
          front[j] = seed.rows[j].end;
    }
    double frame = seed.plan.used;
    const auto stop = deadline - chrono::milliseconds(6000);
    if (Clock::now() > stop)
      break;
    for (int v = 0; v < 2 && !expired(); ++v) {
      WeaveState q;
      for (int id : order)
        if (need[id])
          q.jobs.push_back({id, need[id]});
      if (q.jobs.empty())
        q.score = seed.plan.used;
      else
        rebuildPortions(q, seed, target, v ? 5 + int(d) * 4 : 0, small, runs, rng);
      failed.repairs++;
      if (debug)
        cerr << "draft " << d << " frame " << frame << " placed "
             << seed.plan.poses.size() << "/" << total << " full " << q.score << "\n";
      if (q.path.size() != q.jobs.size())
        continue;
      Layout out = q.path.empty() ? seed.plan : q.path.back()->plan;
      if (int(out.poses.size()) == total)
        pool.push_back({q.score, std::move(out)});
    }
  }
  sort(pool.begin(), pool.end(),
       [](auto &a, auto &b) { return a.used < b.used; });
  double shortest = pool.empty() ? 0 : pool[0].used;
  int tried = 0;
  for (auto &c : pool) {
    if (expired() || c.used > L + 170 || c.used > shortest + 45 || tried++ > 24)
      break;
    auto fit = startFit(c.v);
    double loss = smooth(fit, c.v, 18), first = loss;
    if (loss > 0 && loss < 1500) {
      Layout r = untangle(fit, c.v, loss, 40);
      if (r.n)
        c.v = r, loss = 0;
    }
    if (debug)
      cerr << "fit used " << c.used << " loss " << first << " -> " << (loss ? "no" : "OK")
           << "\n";
    if (!loss) {
      c.v.n = target;
      c.v.repairs = failed.repairs;
      return c.v;
    }
  }
  failed.used = shortest;
  return failed;
}
