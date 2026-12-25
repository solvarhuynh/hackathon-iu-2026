// Inside Solver. Choose the orientations and vertical offsets of a run of
// repeated columns together. Chords and adjacent-column distances are only
// proposals. relocate() still fits and checks *all* original polygons.
struct ColumnSearch {
  int id, copies, rows, stride, height, slack;
  Pose origin[2];
  double width, score;
  vector<int> lengths;
  // Nested columns list their copies. An empty list repeats origin.
  struct Part {
    Pose pose;
    int top, rows;
  };
  vector<Part> parts[2];
  using Pitch = vector<double>[2][2];
  vector<double> left[2], right[2];
  Pitch pitch;
  vector<vector<double>> x;
  vector<vector<int>> parent;

  bool prepare(const Profile &a, const Profile &b, int total, int spacing,
               bool tilt) {
    id = a.id;
    width = a.w;
    copies = H / a.size();
    rows = a.size();
    stride = rows + spacing;
    height = copies * stride - spacing;
    slack = H - height;
    if (slack < 0)
      return false;
    for (int t = 0; t < 2; ++t) {
      const auto &p = t ? b : a;
      origin[t] = {id, p.a, p.x, p.y};
      for (int k = 0; k < height; ++k) {
        int r = k % stride;
        left[t].push_back(r < p.size() ? p.l[r] : inf);
        right[t].push_back(r < p.size() ? p.r[r] : -inf);
      }
    }
    if (!transitions(*this, pitch))
      return false;
    // Rank by pitch of a repeating pair, discounting leftover width that
    // may fit smaller types. Reject any impossible spacing before ranking.
    double best = pitch[0][0][slack];
    for (int k = -slack; k <= slack; ++k)
      best = min(best, .5 * (pitch[0][1][slack + k] + pitch[1][0][slack - k]));
    double tail = (slack * dy < 70 ? .75 : .34) * slack;
    score = best * (height + tail) / copies + .02 * width * height / copies;
    // Leave some copies for the regular beam to place across the ends.
    int full = total / copies;
    for (double reserve : {0., .8, 1.25}) {
      if (tilt && reserve > 1)
        break;
      int n = max(2, int(round(full * (1 - reserve * slack / H))));
      if (lengths.empty() || n != lengths.back())
        lengths.push_back(n);
    }
    return true;
  }

  // Offset d ranges from -this->slack to next.slack. Index with the
  // incoming slack even when the two columns have different heights.
  bool transitions(const ColumnSearch &next, Pitch &out) const {
    // Minimum horizontal displacement when the next column starts d
    // strips lower. Two columns always have a non-empty common y range.
    for (int a = 0; a < 2; ++a)
      for (int b = 0; b < 2; ++b)
        for (int d = -slack; d <= next.slack; ++d) {
          if (expired())
            return false;
          double dx = -inf;
          for (int k = max(0, d); k < min(height, next.height + d); ++k)
            dx = max(dx, right[a][k] - next.left[b][k - d]);
          if (dx <= -inf / 2)
            return false;
          out[a][b].push_back(dx);
        }

    return true;
  }

  // Each step uses its own state count and the transition table from
  // the preceding column. An empty sequence repeats this profile.
  struct Step {
    const ColumnSearch *profile;
    const Pitch *incoming;
  };
  bool solve(const Branch &prefix, const vector<Step> &sequence = {}) {
    if (lengths.empty())
      return false;
    int count = sequence.empty() ? lengths.front() : int(sequence.size());
    x.resize(count);
    parent.resize(count);
    const auto &first = sequence.empty() ? *this : *sequence.front().profile;
    int m = first.slack + 1;
    x[0].assign(2 * m, 0);
    for (int a = 0; a < 2 * m; ++a)
      for (int y = 0; y < first.height; ++y) {
        double edge = prefix.plan.n ? prefix.rows[y + a % m].end : 0;
        x[0][a] = max(x[0][a], edge - first.left[a / m][y]);
      }
    for (int j = 1; j < count; ++j) {
      if (expired())
        return false;
      const auto &table = sequence.empty() ? pitch : *sequence[j].incoming;
      int n = sequence.empty() ? m : sequence[j].profile->slack + 1;
      x[j].resize(2 * n);
      parent[j].resize(2 * n);
      for (int b = 0; b < 2 * n; ++b) {
        double best = inf;
        int state = -1;
        for (int t = 0; t < 2; ++t) {
          const auto &cost = table[t][b / n];
          for (int y = 0; y < m; ++y) {
            double next = x[j - 1][t * m + y] + cost[m - 1 + b % n - y];
            if (next < best) {
              best = next;
              state = t * m + y;
            }
          }
        }
        if (state < 0)
          return false;
        x[j][b] = best;
        parent[j][b] = state;
      }
      m = n;
    }
    return true;
  }

  int place(Branch &child, int target, int n,
            const vector<Step> &sequence = {}) const {
    const auto &last = x[n - 1];
    vector<int> path(n);
    path.back() = min_element(last.begin(), last.end()) - last.begin();
    for (int j = n - 1; j > 0; --j)
      path[j - 1] = parent[j][path[j]];
    if (!child.plan.n) {
      child.rows.resize(H);
      child.starts.assign(H + 1, -1);
      child.ends.assign(H + 1, -1);
      child.plan.n = target;
    }
    int placed = 0;
    for (int j = 0; j < n; ++j) {
      const auto &column = sequence.empty() ? *this : *sequence[j].profile;
      column.append(child, path[j], x[j][path[j]]);
      placed += column.copies;
    }
    return placed;
  }

  void append(Branch &child, int state, double dx) const {
    int m = slack + 1, t = state / m, y = state % m;
    const auto &p = origin[t];
    for (int k = 0; k < height; ++k)
      if (left[t][k] < inf)
        child.rows[y + k].mark(dx + left[t][k], dx + right[t][k]);
    for (const auto &q : parts[t]) {
      child.starts[y + q.top] = child.ends[y + q.top + q.rows] = id;
      child.plan.poses.push_back({id, q.pose.a, q.pose.x + dx - R,
                                  q.pose.y + (y + q.top) * dy - R});
    }
    for (int k = 0; k < copies && parts[t].empty(); ++k) {
      int top = y + k * stride;
      child.starts[top] = child.ends[top + rows] = id;
      child.plan.poses.push_back({id, p.a, p.x + dx - R, p.y + top * dy - R});
    }
    child.plan.used = max(child.plan.used, dx + width);
  }
};

// Explore one upright pair or two pairs selected from tilted profiles.
// Keep the ordinary singles unchanged so that fillers use the old angles.
vector<ColumnSearch> columnRuns(int id, int target, double tiltSpan) const {
  const auto &s = shapes[id];
  int total = target * s.count;
  vector<ColumnSearch> runs;
  // For two or more repeats the slack is at most one third of H.
  if (H > 1000 || total > 1800 || s.area <= 14000)
    return runs;
  auto consider = [&](const Profile &a, const Profile &b) {
    if (!a.size() || a.size() != b.size() || (!ONE && (a.h < 1.25 * a.w ||
        abs(cos(a.a - b.a) + 1) > 1e-8)))
      return;
    int copies = H / a.size();
    if (copies < 2 || copies > 20 || total < 2 * copies)
      return;
    for (int gap = 0; gap <= (tiltSpan ? 6 : 0) && !expired(); gap += 3) {
      ColumnSearch run;
      if (run.prepare(a, b, total, gap, tiltSpan > 0))
        runs.push_back(std::move(run));
    }
  };
  const auto &group = singles[id];
  for (int k = 0; k + 1 < int(group.size()); k += 2)
    consider(group[k].p, group[k + 1].p);
  if (ONE && !group.empty())
    consider(group[0].p, group[0].p);
  if (tiltSpan && !ONE) {
    for (double delta : {.03, -.03, .06, -.06, .09, -.09})
      for (int j = 0; j < 2 && !expired(); ++j) {
        double angle = s.angle + delta + j * pi / 2;
        Profile a(id, s, angle, false, 0, false, true);
        if (!a.size() || a.size() > H || a.h < 1.25 * a.w)
          continue;
        Profile b(id, s, angle + pi, false, 0, false, true);
        if (!b.size() || b.size() > H)
          continue;
        sampleChords(a, s, tiltSpan);
        sampleChords(b, s, tiltSpan);
        consider(a, b);
      }
    stable_sort(runs.begin(), runs.end(),
                [](const auto &a, const auto &b) { return a.score < b.score; });
    if (runs.size() > 2)
      runs.resize(2);
  }
  return runs;
}

// One batch may contain columns from two different types. The regular
// placement step finishes the unused copies of both types before scoring.
struct MixedColumns {
  ColumnSearch col[2];
  ColumnSearch::Pitch cross[2];
  vector<vector<int>> orders;

  int length(int t, int variant) const {
    const auto &sizes = col[t].lengths;
    return sizes[min(int(sizes.size()) - 1, variant)];
  }

  bool prepare(const Solver &s, vector<int> &ids, int target, int &at,
               bool optimizeOrder) {
    int found = 0;
    for (int i = 0; i < int(ids.size()); i++) {
      if (expired())
        return false;
      auto options = s.columnRuns(ids[i], target, 0);
      if (options.empty())
        continue;
      col[found] = std::move(options.front());
      if (!found) {
        at = i;
        found++;
        continue;
      }
      swap(ids[at + 1], ids[i]);
      if (!col[0].transitions(col[1], cross[0]) ||
          !col[1].transitions(col[0], cross[1]))
        return false;
      if (optimizeOrder)
        return true;
      for (int j = 0; j < 8; j++) {
        int variant = (j / 2) % 3, first = j % 2;
        int n[] = {length(0, variant), length(1, variant)};
        vector<int> seq;
        if (j < 6) {
          // Put unmatched columns before or after the alternating run.
          int excess = abs(n[0] - n[1]), more = n[1] > n[0];
          if (!first)
            seq.insert(seq.end(), excess, more);
          for (int k = 0; k < min(n[0], n[1]); k++) {
            seq.push_back(first);
            seq.push_back(1 - first);
          }
          if (first)
            seq.insert(seq.end(), excess, more);
        } else {
          // Distribute copies proportionally, even for unequal quantities.
          int sum = n[0] + n[1];
          for (int k = 0; k < sum; ++k)
            seq.push_back((k + 1) * n[first] / sum != k * n[first] / sum
                              ? first
                              : 1 - first);
        }
        if (find(orders.begin(), orders.end(), seq) == orders.end())
          orders.push_back(std::move(seq));
      }
      return true;
    }
    return false;
  }

  // Search over counts of A and B, last type, orientation and a sample of
  // offsets. One table gives paths to all three pairs of target counts.
  // Only the type sequence is retained. place() solves the full offset DP.
  bool chooseOrders(const Branch &prefix) {
    orders.clear();
    const int na = length(0, 0), nb = length(1, 0);
    if (na * nb > 2500)
      return false;
    constexpr int samples = 13, states = 2 * samples;
    auto base = [nb](int i, int j, int t) {
      return ((i * (nb + 1) + j) * 2 + t) * states;
    };
    int y[2][states];
    for (int t = 0; t < 2; ++t)
      for (int v = 0; v < states; ++v)
        y[t][v] = int(round((v % samples) * col[t].slack / double(samples - 1)));

    vector<double> cost(base(na, nb, 1) + states);
    vector<int> parent(cost.size());
    vector<vector<int>> paths(6);
    for (int diversify = 0; diversify < 2; ++diversify) {
      std::fill(cost.begin(), cost.end(), inf);
      for (int i = 0; i <= na; ++i)
        for (int j = 0; j <= nb; ++j) {
          if (expired())
            return false;
          for (int t = 0; t < 2; ++t) {
            if ((t ? j : i) == 0)
              continue;
            const auto &current = col[t];
            for (int v = 0; v < states; ++v) {
              int row = y[t][v], dir = v / samples;
              int dst = base(i, j, t) + v;
              parent[dst] = -1;
              if (i + j == 1) {
                cost[dst] = 0;
                if (prefix.plan.n)
                  for (int k = 0; k < current.height; ++k)
                    cost[dst] = max(cost[dst], prefix.rows[row + k].end -
                                                   current.left[dir][k]);
                continue;
              }
              for (int u = 0; u < 2; ++u) {
                int src = base(i - (t == 0), j - (t == 1), u);
                const auto &table = u == t ? col[u].pitch : cross[u];
                // A second proposal discourages long single-type runs.
                double penalty = diversify && u == t ? .038 * current.width : 0;
                for (int k = 0; k < states; ++k) {
                  if (cost[src + k] >= inf)
                    continue;
                  int d = col[u].slack + row - y[u][k];
                  double x = cost[src + k] + table[k / samples][dir][d] + penalty;
                  if (x < cost[dst]) {
                    cost[dst] = x;
                    parent[dst] = src + k;
                  }
                }
              }
            }
          }
        }
      for (int r = 0; r < 3; ++r) {
        int a = length(0, r), b = length(1, r);
        double best = inf;
        int last = -1;
        for (int t = 0; t < 2; ++t)
          for (int v = 0; v < states; ++v) {
            int idx = base(a, b, t) + v;
            if (cost[idx] + col[t].width < best) {
              best = cost[idx] + col[t].width;
              last = idx;
            }
          }
        auto &path = paths[2 * r + diversify];
        for (; last >= 0; last = parent[last])
          path.push_back((last / states) % 2);
        if (int(path.size()) != a + b)
          return false;
        reverse(path.begin(), path.end());
      }
    }
    for (auto &path : paths)
      if (find(orders.begin(), orders.end(), path) == orders.end())
        orders.push_back(std::move(path));
    return true;
  }

  bool place(Branch &child, int target, int choice, int &a, int &b) {
    const auto &seq = orders[choice];
    vector<ColumnSearch::Step> path;
    int prev = seq.front();
    a = b = 0;
    for (int t : seq) {
      path.push_back({&col[t], prev == t ? &col[t].pitch : &cross[prev]});
      (t ? b : a) += col[t].copies;
      prev = t;
    }
    if (!col[0].solve(child, path))
      return false;
    child.plan.mixed = col[0].place(child, target, int(path.size()), path);
    return child.plan.mixed == a + b;
  }
};
