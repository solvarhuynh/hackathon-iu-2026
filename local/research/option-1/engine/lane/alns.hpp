// Inside Solver. A neighbourhood is a sequence of batches, one per type.
// Keep a persistent prefix of the draft (including its cavities). Removing
// a suffix restores exactly the strip state before those pieces were placed.
// The verified incumbent lives outside this search, in core.solve.
struct BatchRoute {
  vector<int> ids;
  vector<shared_ptr<const Branch>> path;
  double score = inf;
};
struct OperatorWeights {
  vector<double> w;
  explicit OperatorWeights(int n) : w(n, 1.) {}
  int sample(mt19937 &rng) const {
    return discrete_distribution<int>(w.begin(), w.end())(rng);
  }
  void update(int op, double reward) { w[op] = .78 * w[op] + .22 * reward; }
};

double skyline(const Branch &b, double smallest) const {
  double sum = 0, rough = 0;
  for (int t = 0; t < H; ++t) {
    auto &row = b.rows[t];
    sum += row.end;
    if (row.widest > smallest)
      for (auto [l, r] : row.holes)
        sum -= .55 * max(0., r - l - .6 * smallest);
    if (t)
      rough += abs(row.end - b.rows[t - 1].end);
  }
  return sum / H + b.plan.used * .08 + .004 * rough;
}

// Release batches at a conflict, a wasteful front, a high-volume batch,
// or an arbitrary position. Keep a nonzero exploration probability.
int cutBatch(const BatchRoute &r, int op, int target,
             const vector<double> &pressure, mt19937 &rng) const {
  int n = r.path.size();
  if (!n)
    return 0;
  int end = min(n, int(order.size()) - 1);
  if (op == 0)
    return rng() % (end + 1);
  size_t cluster = op == 4 ? rng() % r.path.back()->plan.poses.size() : 0;
  vector<double> weights(end + 1, 1.);
  for (int k = 0; k <= end && k < n; k++) {
    int id = r.ids[k];
    double area = shapes[id].area * shapes[id].count * target;
    if (op == 1) {
      double before = k ? r.path[k - 1]->rank : 0;
      weights[k] += max(0., r.path[k]->rank - before - 1.08 * area / W);
    } else if (op == 2)
      weights[k] += pressure[id];
    else if (op == 3)
      weights[k] += area / W;
    else {
      // Group nearby pattern origins around a randomly chosen copy.
      auto &poses = r.path.back()->plan.poses;
      const auto &anchor = poses[cluster];
      int first = k ? r.path[k - 1]->plan.poses.size() : 0;
      for (int j = first; j < int(r.path[k]->plan.poses.size()); ++j) {
        auto &b = poses[j];
        if (hypot(b.x - anchor.x, b.y - anchor.y) < 450.)
          weights[k] += 1.;
      }
    }
  }
  return discrete_distribution<int>(weights.begin(), weights.end())(rng);
}

// Equal extent does not imply equal contacts. Only skip an identical draft.
bool duplicateDraft(const Layout &q, const vector<Layout> &archive) const {
  for (auto &p : archive)
    if (p.used == q.used && p.poses.size() == q.poses.size() &&
        equal(q.poses.begin(), q.poses.end(), p.poses.begin(),
              [](const Pose &a, const Pose &b) {
                return a.id == b.id && a.x == b.x && a.y == b.y && a.a == b.a;
              }))
      return true;
  return false;
}

// Try distinct strip costs and a dynamic-programming column placement.
// Finish all unplaced copies, including any remainder of a partial column.
using BatchRuns = vector<vector<ColumnSearch>>;
vector<BatchRoute> insertBatch(const BatchRoute &parent, const Branch &prefix,
                               int k, int j, int target, int iter,
                               bool diversify, double smallest, BatchRuns &runs,
                               mt19937 &rng) {
  int id = parent.ids[j];
  auto &cols = runs[id];
  vector<BatchRoute> choices;
  int count = iter < 2 ? 4 : 2;
  int extra = cols.empty() ? 0 : 1;
  for (int t = 0; t < count + extra && !expired(); ++t) {
    Branch child = prefix;
    Policy pol{{id}};
    int placed = 0;
    if (t == count) {
      auto &run = cols.front();
      if (!run.solve(prefix))
        break;
      int length = run.lengths[rng() % run.lengths.size()];
      placed = run.place(child, target, length);
    } else if (t || iter > 1) {
      pol.width = .18 + (rng() % 130) * .01;
      pol.cavity = 50 + rng() % 250;
      pol.join = (rng() % 60) * .01;
      pol.bias = iter < 2 ? (t == 3 ? 2 : t + 4) : rng() % 7;
    }
    child.plan = attempt(target, {}, 0, &pol, nullptr, &child, placed);
    if (!child.plan.n)
      continue;
    child.rank = skyline(child, smallest);
    double cost = k + 1 == int(order.size()) ? child.plan.used : child.rank;
    if (iter >= 2 && diversify)
      cost += double(rng() % 31);
    BatchRoute branch = parent;
    swap(branch.ids[k], branch.ids[j]);
    branch.path.push_back(make_shared<Branch>(std::move(child)));
    branch.score = cost;
    choices.push_back(std::move(branch));
  }
  return choices;
}

BatchRoute repairSuffix(const BatchRoute &next, int cut, int target, int iter,
                        int op, double smallest, BatchRuns &runs,
                        mt19937 &rng) {
  // Regret-2 compares the cost of losing the best placement for each
  // of up to three batches, on the very same frozen prefix.
  bool regret = iter >= 2 && op == 3;
  int beamWidth = op == 4 ? 2 : 1;
  vector<BatchRoute> pool{next};
  for (int k = cut; k < int(next.ids.size()) && !expired(); ++k) {
    vector<BatchRoute> children;
    for (auto &parent : pool) {
      Branch blank;
      const Branch &prefix = k ? *parent.path.back() : blank;
      double regretBest = -1;
      vector<BatchRoute> selected;
      int window = regret && k == cut ? min(3, int(order.size()) - k) : 1;
      for (int j = k; j < k + window; ++j) {
        auto choices = insertBatch(parent, prefix, k, j, target, iter,
                                   k == cut && !regret, smallest, runs, rng);
        if (choices.empty())
          continue;
        sort(choices.begin(), choices.end(),
             [](const BatchRoute &a, const BatchRoute &b) {
               return a.score < b.score;
             });
        double gap = 1000;
        for (auto &q : choices)
          if (q.score - choices[0].score > .1) {
            gap = q.score - choices[0].score;
            break;
          }
        if (gap > regretBest) {
          regretBest = gap;
          selected = std::move(choices);
        }
      }
      for (auto &child : selected)
        children.push_back(std::move(child));
    }
    if (children.empty())
      break;
    sort(children.begin(), children.end(),
         [](const BatchRoute &a, const BatchRoute &b) {
           return a.score < b.score;
         });
    pool.clear();
    for (auto &v : children) {
      if (!pool.empty() &&
          abs(v.path.back()->rank - pool.front().path.back()->rank) < .05)
        continue;
      pool.push_back(std::move(v));
      if (int(pool.size()) == beamWidth)
        break;
    }
  }
  return std::move(pool.front());
}

Layout alns(int target, int rounds) {
  if (!targetOnly || !locked.empty() || !warm.empty() || target < 1 ||
      rounds < 1 || shapes.size() < 2 || shapes.size() > 30 || H > 1000)
    return {};
  double area = 0, small = 0;
  int pieces = 0;
  for (const auto &s : shapes) {
    if (s.radius || s.v.size() < 3)
      return {};
    pieces += s.count;
    area += s.count * s.area;
    if (s.area < 5000)
      small += s.count * s.area;
  }
  if (target * pieces > 1800 || target * area > (L - 2 * R) * (W - 2 * R))
    return {};
  bool byContact = mode == 39;
  mode = 23;
  prepare();
  // Chords only rank provisional placements. smooth/untangle validate
  // the original boundaries and actual clearance before returning a layout.
  double slack = small > .08 * area ? .12 : .32;
  if (byContact) contactAngles(target, slack);
  chords(slack);
  double smallest = inf;
  vector<double> span(order.size());
  BatchRuns runs(order.size());
  for (int i : order) {
    if (singles[i].empty() || expired())
      return {};
    for (auto &item : singles[i]) {
      auto &p = item.p;
      smallest = min(smallest, min(p.w, p.h));
      span[i] = max(span[i], max(p.w, p.h));
    }
    runs[i] = columnRuns(i, target, 0);
    if (byContact && runs[i].size() > 1)
      stable_sort(runs[i].begin(), runs[i].end(),
                  [](const auto &a, const auto &b) { return a.score < b.score; });
  }

  mt19937 rng(9371 + H);
  OperatorWeights destroy(4), repair(3);
  vector<double> pressure(order.size());
  BatchRoute current{order, {}}, best = current;
  Layout empty;
  int stale = 0;
  vector<Layout> compressed;
  double shortest = inf, residual = inf;
  for (int iter = 0; iter < min(rounds, 256) && !expired(); ++iter) {
    // Start with the cheap, single-path operators. Expand the operator
    // pool once a variety of prefixes have been explored.
    if (iter == 36) {
      repair.w.resize(5, 1.);
      destroy.w.push_back(1.);
    }
    int d = destroy.sample(rng), op = repair.sample(rng);
    BatchRoute next = current;
    int cut = iter < 2 ? 0 : cutBatch(next, d, target, pressure, rng);
    next.path.resize(cut);
    auto first = next.ids.begin() + cut;
    if (iter == 1) {
      stable_sort(first, next.ids.end(),
                  [&](int i, int j) { return span[i] > span[j]; });
    } else if (iter > 1) {
      int len = min(4, int(next.ids.size()) - cut);
      if (op == 0) {
        // Move one batch to the front of the released suffix.
        int j = rng() % len;
        rotate(first, first + j, first + j + 1);
      } else if (op == 1)
        shuffle(first, first + len, rng);
      else
        stable_sort(first, next.ids.end(), [&](int i, int j) {
          return shapes[i].area > shapes[j].area;
        });
    }
    next = repairSuffix(next, cut, target, iter, op, smallest, runs, rng);
    if (expired())
      break;
    empty.repairs++;
    bool full = next.path.size() == order.size();
    next.score = full ? next.path.back()->plan.used
                      : L * 1.1 + 100. * (order.size() - next.path.size());
    double reward = .3;
    // Save expensive relaxation for near fits. Retain alternatives even
    // when the shortest draft so far violates the clearance constraints.
    if (full && next.score < min(max(shortest, L) + 20., L + 115.) &&
        !duplicateDraft(next.path.back()->plan, compressed)) {
      Layout trial = next.path.back()->plan;
      compressed.push_back(trial);
      auto fit = startFit(trial);
      double loss = smooth(fit, trial, 17);

      shortest = min(shortest, next.score);
      if (!loss) {
        trial.repairs = empty.repairs;
        return trial;
      }
      if (loss < residual) {
        if (loss < 150) {
          auto result = untangle(fit, trial, loss, 24);
          if (result.n) {
            result.repairs = empty.repairs;
            return result;
          }
        }
        residual = loss;
        reward = 4.;
        std::fill(pressure.begin(), pressure.end(), 0.);
        for (auto &c : fit.constraints)
          if (c.depth > 0) {
            pressure[fit.v[c.i / 3].id] += c.depth * c.depth;
            if (c.j >= 0)
              pressure[fit.v[c.j / 3].id] += c.depth * c.depth;
          }
      }
    }
    // Occasionally accept a longer draft to change the contact pattern.
    // Never send a draft (not even "best") back to the Python incumbent.
    if (next.score < best.score) {
      best = current = next;
      reward = 6.;
      stale = 0;
    } else {
      ++stale;
      if (next.score < current.score + 5. + rng() % 42) {
        reward = max(reward, next.score < current.score ? 2. : .8);
        current = next;
      }
      if (stale % 7 == 0)
        current = best;
    }
    if (iter >= 2) {
      destroy.update(d, reward);
      repair.update(op, reward);
    }
  }
  return empty;
}
