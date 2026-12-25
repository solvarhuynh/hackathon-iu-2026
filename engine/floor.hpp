// Free floor plans for lanes, inside Solver after the structs of lanes.hpp. The section planner
// needs one to four full-width sections, which cannot match kits with many large types.
// Here every lane run is a block of fixed height whose length follows from its piece count.
// A skyline places the blocks in order with their true ragged ends, annealing changes the
// order, the counts and the lane kinds. The best plans become drafts for the local search.
struct FloorBlock {
  int kind, cnt;
  bool second = false; // take the second best position
  bool turn = false;   // the whole run turned by 180 degrees
};
struct FloorSpot {
  double y, x;
};
// True left and right outline of a lane run, in rows across the width.
struct FloorEdge {
  vector<float> l, r;
};
struct Floor {
  const Solver &s;
  const vector<LaneKind> &all;
  double width;
  static constexpr double step = 12;
  int rows;
  map<tuple<int, int, bool>, FloorEdge> cache;
  vector<vector<Pose>> chain;
  Floor(const Solver &solver, const vector<LaneKind> &kinds)
      : s(solver), all(kinds), width(floor(W + 1e-6)), rows(int(ceil(width / step))), chain(kinds.size()) {}
  // Chords of one piece at the row centres, for a pose inside its lane.
  void stamp(const Pose &b, FloorEdge &e) const {
    const double c = cos(b.a), t = sin(b.a);
    double x0 = inf, y0 = inf;
    static thread_local vector<Point> v;
    v.clear();
    for (auto &q : s.shapes[b.id].v) {
      v.push_back({c * q.x - t * q.y, t * q.x + c * q.y});
      x0 = min(x0, v.back().x), y0 = min(y0, v.back().y);
    }
    for (auto &q : v)
      q.x += b.x - x0 + R, q.y += b.y - y0 + R;
    Point p = v.back();
    for (auto q : v) {
      const double lo = min(p.y, q.y) - R, hi = max(p.y, q.y) + R;
      int j0 = max(0, int(floor(lo / step))), j1 = min(int(e.l.size()) - 1, int(floor(hi / step)));
      for (int j = j0; j <= j1; ++j) {
        // Part of the edge inside this row.
        double u = 0, w = 1;
        if (abs(q.y - p.y) > 1e-9) {
          u = clamp((j * step - p.y) / (q.y - p.y), 0., 1.);
          w = clamp(((j + 1) * step - p.y) / (q.y - p.y), 0., 1.);
        }
        const double a = p.x + u * (q.x - p.x), d = p.x + w * (q.x - p.x);
        e.l[j] = min(e.l[j], float(min(a, d) - R));
        e.r[j] = max(e.r[j], float(max(a, d) + R));
      }
      p = q;
    }
  }
  const FloorEdge &edge(int kind, int cnt, bool turned) {
    auto it = cache.find({kind, cnt, turned});
    if (it != cache.end())
      return it->second;
    if (turned) {
      const FloorEdge &a = edge(kind, cnt, false);
      const int n = a.l.size();
      FloorEdge e;
      e.l.assign(n, 1e9f), e.r.assign(n, -1e9f);
      for (int j = 0; j < n; ++j)
        if (a.r[j] > -1e8f)
          e.l[n - 1 - j] = -a.r[j], e.r[n - 1 - j] = -a.l[j];
      return cache.emplace(make_tuple(kind, cnt, true), std::move(e)).first->second;
    }
    const auto &v = all[kind];
    auto &seq = chain[kind];
    if (int(seq.size()) < cnt)
      seq = s.laneSequence(v, (cnt + 6) * 1.3 / v.rate + 2 * max(v.bx, v.by) + 400);
    FloorEdge e;
    const int have = min(cnt, int(seq.size()));
    const int n = max(1, int(lround(v.h / step)));
    e.l.assign(n, 1e9f), e.r.assign(n, -1e9f);
    // Only the pieces near the two ends shape the outline.
    const double reach = 2.2 * max(v.bx, v.by), last = have ? seq[have - 1].x : 0;
    for (int k = 0; k < have; ++k)
      if (seq[k].x < reach || seq[k].x > last - reach)
        stamp(seq[k], e);
    return cache.emplace(make_tuple(kind, cnt, false), std::move(e)).first->second;
  }
  // Front after each block. A move only changes the plan from its first touched block on.
  struct State {
    vector<float> front;
    vector<double> cuts;
  };
  vector<State> kept, made;
  void put(const FloorBlock &b, const State &before, State &after, FloorSpot &spot, bool &fits) {
    after = before;
    auto &front = after.front;
    auto &cuts = after.cuts;
    const double h = all[b.kind].h;
    const FloorEdge &e = edge(b.kind, b.cnt, b.turn);
    const int n = e.l.size();
    double rank = inf, rank2 = inf;
    FloorSpot at{}, at2{};
    auto test = [&](double y) {
      if (y < -1e-9 || y + h > width + 1e-9)
        return;
      const int from = clamp(int(lround(y / step)), 0, max(0, rows - n));
      const int m = min(n, rows - from);
      const float *f = front.data() + from, *l = e.l.data();
      float x = -1e9f, sum = 0, own = 0;
      for (int j = 0; j < m; ++j) {
        const float left = l[j] < 1e8f ? l[j] : 0.f;
        x = max(x, f[j] - left);
        sum += f[j], own += left;
      }
      // Cloth lost behind the block counts twice.
      double cost = 2 * (x + own / m) - sum / m;
      if (cost < rank - 1e-6)
        rank2 = rank, at2 = at, rank = cost, at = {y, x};
      else if (cost < rank2 && abs(y - at.y) > 1)
        rank2 = cost, at2 = {y, x};
    };
    for (double c : cuts)
      test(c), test(c - h);
    fits = rank < inf;
    if (!fits)
      return;
    if (b.second && rank2 < inf)
      at = at2;
    spot = at;
    const int from = clamp(int(lround(at.y / step)), 0, max(0, rows - n));
    for (int j = 0; j < min(n, rows - from); ++j)
      if (e.r[j] > -1e8f)
        front[from + j] = max(front[from + j], float(at.x) + e.r[j]);
    cuts.erase(remove_if(cuts.begin(), cuts.end(), [&](double c) { return c > at.y - 1 && c < at.y + h + 1 && c > 1 && c < width - 1; }), cuts.end());
    if (at.y > 1)
      cuts.push_back(at.y);
    if (at.y + h < width - 1)
      cuts.push_back(at.y + h);
  }
  // Rate a plan that equals the committed one before block `first`.
  double place(const vector<FloorBlock> &plan, vector<FloorSpot> *spots, int first = 0) {
    const int n = plan.size();
    if (int(made.size()) < n + 1)
      made.resize(n + 1);
    if (!first) {
      made[0].front.assign(rows, 0.f);
      made[0].cuts.assign({0., width});
    }
    for (int i = first; i < n; ++i) {
      FloorSpot at;
      bool fits;
      put(plan[i], i == first && first ? kept[i] : made[i], made[i + 1], at, fits);
      if (!fits)
        return inf;
      if (spots)
        spots->push_back(at);
    }
    double mean = 0, top = 0;
    for (float x : (first < n ? made : kept)[n].front)
      mean += x / rows, top = max(top, double(x));
    return mean + .6 * (top - mean); // small pieces fill only part of a stepped end
  }
  void commit(int size, int first = 0) {
    if (int(kept.size()) < size + 1)
      kept.resize(size + 1);
    for (int i = first ? first + 1 : 0; i <= size; ++i)
      swap(kept[i], made[i]);
  }
};

struct FloorPlan {
  double cost;
  vector<FloorBlock> blocks;
};
vector<FloorPlan> floorPlans(const vector<LaneKind> &all, const vector<int> &demand, double limit,
                             double seconds, mt19937 &rng, bool debug,
                             const vector<vector<FloorBlock>> &seeds) {
  double largest = 0;
  for (auto &s : shapes)
    largest = max(largest, s.area);
  Floor f(*this, all);
  vector<int> use;
  vector<vector<int>> menu(shapes.size());
  for (int i = 0; i < int(shapes.size()); ++i) {
    if (shapes[i].area < limit * largest)
      continue;
    double top = 0;
    for (auto &v : all)
      if (v.id == i && v.more.empty())
        top = max(top, v.rate / v.h);
    for (int k = 0; k < int(all.size()); ++k)
      if (all[k].id == i && all[k].more.empty() && all[k].rate / all[k].h > .86 * top)
        menu[i].push_back(k);
    if (!menu[i].empty())
      use.push_back(i);
  }
  vector<FloorPlan> out;
  if (use.empty())
    return out;
  auto uni = [&] { return (rng() % 1000003) / 1000003.; };
  const auto begin = Clock::now();
  auto spent = [&] { return chrono::duration<double>(Clock::now() - begin).count(); };
  auto draw = [&](int i) {
    // Prefer dense kinds.
    int best = menu[i][rng() % menu[i].size()];
    for (int t = 0; t < 2; ++t) {
      int k = menu[i][rng() % menu[i].size()];
      if (all[k].rate / all[k].h > all[best].rate / all[best].h)
        best = k;
    }
    return best;
  };
  long evals = 0;
  // Section plans are floor plans too. Rate them with the true outlines and improve the
  // best ones, next to fresh random starts.
  vector<pair<double, vector<FloorBlock>>> ready;
  for (auto &seed : seeds) {
    auto left = demand;
    vector<FloorBlock> q;
    vector<int> last(shapes.size(), -1);
    for (auto b : seed) {
      const int id = all[b.kind].id;
      if (shapes[id].area < limit * largest || !all[b.kind].more.empty())
        continue;
      b.cnt = min(b.cnt, left[id]);
      if (b.cnt < 1)
        continue;
      left[id] -= b.cnt;
      last[id] = q.size();
      q.push_back(b);
    }
    for (int i : use)
      if (left[i] > 0) {
        if (last[i] >= 0 && left[i] <= 3)
          q[last[i]].cnt += left[i];
        else
          q.push_back({draw(i), left[i]});
      }
    if (!q.empty())
      ready.push_back({f.place(q, nullptr) + 3 * q.size(), q});
  }
  stable_sort(ready.begin(), ready.end(), [](auto &a, auto &b) { return a.first < b.first; });
  if (debug && !ready.empty())
    cerr << "seeds " << ready.size() << " best " << ready[0].first << "\n";
  if (ready.size() > 5)
    ready.resize(5);
  // Anneal several plans side by side and drop the worst half three times. The cooling
  // goes on, so nearly half of the time belongs to the two best plans.
  struct Chain {
    vector<FloorBlock> cur, top;
    double e, best;
    bool warm;
    vector<FloorPlan> seen;
  };
  vector<Chain> chains;
  for (int r = 0; r < 8; ++r) {
    Chain c;
    c.warm = r < int(ready.size());
    if (c.warm)
      c.cur = ready[r].second;
    else {
      for (int i : use)
        c.cur.push_back({draw(i), demand[i]});
      shuffle(c.cur.begin(), c.cur.end(), rng);
    }
    c.top = c.cur;
    c.e = c.best = f.place(c.cur, nullptr) + 3 * c.cur.size();
    chains.push_back(std::move(c));
  }
  const double from = spent(), length = max(1e-3, seconds - from);
  for (;;) {
    const double part = (spent() - from) / length;
    if (part >= 1 || expired())
      break;
    const size_t live = part < .25 ? 8 : part < .5 ? 4 : part < .75 ? 2 : 1;
    if (live < chains.size()) {
      stable_sort(chains.begin(), chains.end(), [](auto &a, auto &b) { return a.best < b.best; });
      for (size_t j = live; j < chains.size(); ++j)
        out.insert(out.end(), chains[j].seen.begin(), chains[j].seen.end());
      chains.resize(live);
    }
    for (auto &c : chains) {
      const double temp = c.warm ? 30 * pow(.037, part) : 90 * pow(.012, part);
      f.place(c.cur, nullptr);
      f.commit(c.cur.size());
      for (int inner = 0; inner < 400; ++inner) {
        auto q = c.cur;
        const int size = q.size();
        int a = rng() % size, op = rng() % 100, first = a;
        const int id = all[q[a].kind].id;
        if (op < 27) {
          // Another lane kind, often of nearly the same height.
          if (rng() % 2) {
            auto &m = menu[id];
            int at = lower_bound(m.begin(), m.end(), q[a].kind) - m.begin();
            q[a].kind = m[clamp(at + int(rng() % 9) - 4, 0, int(m.size()) - 1)];
          } else
            q[a].kind = draw(id);
        } else if (op < 35)
          q[a].turn = !q[a].turn;
        else if (op < 54) {
          int b = rng() % size;
          swap(q[a], q[b]);
          first = min(a, b);
        } else if (op < 63) {
          auto b = q[a];
          q.erase(q.begin() + a);
          int to = rng() % (q.size() + 1);
          q.insert(q.begin() + to, b);
          first = min(a, to);
        } else if (op < 72) {
          if (q[a].cnt < 4 || q.size() > 3 * use.size() + 4)
            continue;
          FloorBlock b{rng() % 2 ? q[a].kind : draw(id), 1 + int(rng() % (q[a].cnt - 1)), false, rng() % 2 == 0};
          q[a].cnt -= b.cnt;
          int to = rng() % (q.size() + 1);
          q.insert(q.begin() + to, b);
          first = min(a, to);
        } else if (op < 97) {
          int b = -1, seen = 0;
          for (int j = 0; j < size; ++j)
            if (j != a && all[q[j].kind].id == id && rng() % ++seen == 0)
              b = j;
          if (b < 0)
            continue;
          first = min(a, b);
          if (op < 78) {
            q[b].cnt += q[a].cnt;
            q.erase(q.begin() + a);
          } else {
            int by = 1 + rng() % max(1, int(1 + q[a].cnt * .3 * uni()));
            if (by >= q[a].cnt)
              continue;
            q[a].cnt -= by, q[b].cnt += by;
          }
        } else
          q[a].second = !q[a].second;
        double e = f.place(q, nullptr, first) + 3 * q.size();
        ++evals;
        if (e < c.e || uni() < exp((c.e - e) / temp)) {
          f.commit(q.size(), first);
          c.e = e;
          c.cur = std::move(q);
          if (e < c.best - 1e-9) {
            c.best = e, c.top = c.cur;
            if ((part > .5 || c.warm) && e < 1.09 * L)
              c.seen.push_back({e, c.top});
          }
        }
      }
    }
  }
  for (auto &c : chains)
    out.insert(out.end(), c.seen.begin(), c.seen.end());
  // A few different plans per level, the drafts depend on more than the plan length.
  vector<FloorPlan> keep;
  stable_sort(out.begin(), out.end(), [](auto &a, auto &b) { return a.cost < b.cost; });
  for (auto &p : out)
    if (keep.empty() || p.cost > keep.back().cost + .8)
      keep.push_back(std::move(p));
  if (debug)
    cerr << "floor best " << (keep.empty() ? 0 : keep[0].cost) << " evals " << evals << "\n";
  stable_sort(keep.begin(), keep.end(), [](auto &a, auto &b) { return a.cost < b.cost; });
  if (keep.size() > 120)
    keep.resize(120);
  return keep;
}

// Every block becomes a section of its own with an empty lane below it, so the regular
// builder pushes the blocks against the true front one after the other.
TunePlan floorDraft(const vector<LaneKind> &all, const FloorPlan &p) {
  Floor f(*this, all);
  vector<FloorSpot> spots;
  f.place(p.blocks, &spots);
  TunePlan plan;
  for (size_t j = 0; j < p.blocks.size(); ++j) {
    const auto &b = p.blocks[j];
    plan.push_back({{-1, 0, false, true, spots[j].y}, {b.kind, b.cnt, b.turn, false, double(all[b.kind].h)}});
  }
  return plan;
}
