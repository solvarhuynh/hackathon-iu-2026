// SeamNest. Internal coordinates include a half-gap border around the fabric.
// A strip stores outer bounds, never samples at its centre. This makes all
// accepted contacts conservative even on narrow tips and concave edges.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <numeric>
#include <queue>
#include <random>
#include <vector>
using namespace std;
using Clock = chrono::steady_clock;
static bool ONE = false; // fixed directions: angle 0, or 0 and 180 with TWO
static bool TWO = false;
constexpr double pi = 3.14159265358979323846, inf = 1.e25;
double L, W, R, dy;
int H;
Clock::time_point deadline;
bool expired() { return Clock::now() >= deadline; }
struct Point {
  double x, y;
};
struct Shape {
  int count;
  double area, angle, radius;
  vector<Point> v;
};
struct Pose {
  int id;
  double a, x, y;
};
struct Profile {
  int id;
  double a, x, y, w, h;
  vector<double> l, r;
  double sum = 0;
  int size() const { return (int)l.size(); }
  // A pinned piece can begin anywhere inside a strip.
  Profile(int i, const Shape &s, double angle, bool box, double sub = 0,
          bool edgeBoxes = false, bool euclidean = false)
      : id(i), a(angle) {
    vector<Point> v;
    double x0 = inf, y0 = inf, x1 = -inf, y1 = -inf;
    if (s.radius > 0) {
      x0 = y0 = -s.radius;
      x1 = y1 = s.radius;
    }
    for (auto p : s.v) {
      Point q{p.x * cos(a) - p.y * sin(a), p.x * sin(a) + p.y * cos(a)};
      v.push_back(q);
      x0 = min(x0, q.x);
      x1 = max(x1, q.x);
      y0 = min(y0, q.y);
      y1 = max(y1, q.y);
    }
    x = R - x0;
    y = R - y0 + sub;
    w = x1 - x0 + 2 * R;
    h = y1 - y0 + 2 * R + sub;
    if (w > L + 1e-7 || h > W + dy + 1e-7)
      return;
    for (auto &p : v) {
      p.x += x;
      p.y += y;
    }
    int rows = max(1, (int)ceil(h / dy - 1e-10));
    for (int j = 0; j < rows; ++j) {
      double low = j * dy - R, high = (j + 1) * dy + R;
      double lo = inf, hi = -inf;
      auto take = [&](double t) {
        lo = min(lo, t - R);
        hi = max(hi, t + R);
      };
      if (euclidean) {
        const double bottom = j * dy, top = (j + 1) * dy;
        auto roundEnd = [&](Point q, double radius) {
          double d = max({0., bottom - q.y, q.y - top});
          if (d > radius)
            return;
          double dx = sqrt(max(0., radius * radius - d * d));
          lo = min(lo, q.x - dx);
          hi = max(hi, q.x + dx);
        };
        if (s.radius > 0)
          roundEnd({x, y}, s.radius + R);
        else {
          // The boundary of a segment swept by a disk consists of two
          // parallel lines and two semicircles. Clip each to the strip.
          auto prev = v.back();
          for (auto q : v) {
            roundEnd(q, R);
            if (min(prev.y, q.y) <= high && max(prev.y, q.y) >= low &&
                prev.y != q.y) {
              double dx = q.x - prev.x, sy = q.y - prev.y,
                     t = R / hypot(dx, sy);
              for (double sign : {t, -t}) {
                double px = prev.x - sign * sy, py = prev.y + sign * dx;
                for (double cut : {bottom, top}) {
                  double alpha = (cut - py) / sy;
                  if (alpha >= 0 && alpha <= 1) {
                    lo = min(lo, px + alpha * dx);
                    hi = max(hi, px + alpha * dx);
                  }
                }
              }
            }
            prev = q;
          }
        }
      } else if (s.radius > 0) {
        double dist = max({0., low - y, y - high});
        double b = sqrt(max(0., s.radius * s.radius - dist * dist));
        take(x - b);
        take(x + b);
      } else if (!box) {
        Point prev = v.back();
        for (auto q : v) {
          // In the orthogonal preview, reserve each entire edge's box
          // in every strip it touches. This also separates the projections
          // of long parallel edges for conservative CAD viewers.
          if (edgeBoxes) {
            if (min(q.y, prev.y) <= high && max(q.y, prev.y) >= low) {
              take(q.x);
              take(prev.x);
            }
            prev = q;
            continue;
          }
          if (q.y >= low && q.y <= high)
            take(q.x);
          for (double cut : {low, high})
            if ((q.y > cut) != (prev.y > cut))
              take(prev.x + (q.x - prev.x) * (cut - prev.y) / (q.y - prev.y));
          prev = q;
        }
      }
      if (lo > hi) {
        lo = 0;
        hi = w;
      }
      l.push_back(lo);
      r.push_back(hi);
      sum += lo;
    }
  }
};
struct Item {
  Profile p;
  vector<Pose> parts;
  // If a hole search fails, new empty space can only appear at or beyond
  // a former row end. Keep a conservative lower bound for the next search.
  vector<double> floor{};
  int anchor = 0;
  void reset() {
    floor.assign(H - p.size() + 1, 0.);
    for (int t = 1; t < p.size(); t++)
      if (p.r[t] - p.l[t] > p.r[anchor] - p.l[anchor])
        anchor = t;
  }
};
struct Layout {
  vector<Pose> poses;
  double used = 0;
  int n = 0, pairs = 0, filled = 0, repairs = 0, mixed = 0;
};
struct Row {
  double end = 0, widest = 0;
  vector<pair<double, double>> holes;
  // Subtract one occupied interval. Handles arbitrary fixed pieces too.
  void mark(double a, double b) {
    if (a >= end - 1e-8) {
      if (a > end + .05) {
        holes.push_back({end, a});
        widest = max(widest, a - end);
      }
    } else {
      for (int i = (int)holes.size() - 1; i >= 0; --i) {
        auto [left, right] = holes[i];
        if (right <= a)
          break;
        if (left >= b)
          continue;
        holes.erase(holes.begin() + i);
        if (right > b + .05)
          holes.insert(holes.begin() + i, {b, right});
        if (left < a - .05)
          holes.insert(holes.begin() + i, {left, a});
      }
      widest = 0;
      for (auto [u, v] : holes)
        widest = max(widest, v - u);
    }
    end = max(end, b);
  }
};
#include "compact.hpp"
#include "separate.hpp"

// A directional no-fit boundary. For a fixed strip offset, the largest
// right-minus-left difference is the first safe displacement from the right.
Item interlock(const Item &first, const Item &second) {
  const auto &p = first.p, &q = second.p;
  int k = p.size(), m = q.size(), shift = 0;
  double score = inf, dx = p.w;
  for (int s = -m / 2; s <= k / 2; ++s) {
    double x = -inf;
    for (int t = max(0, -s); t < min(m, k - s); ++t)
      x = max(x, p.r[t + s] - q.l[t]);
    double w = max(p.w, x + q.w) - min(0., x);
    int rows = max(k, s + m) - min(0, s);
    double area = w * rows;
    if (rows <= H && w <= L && area < score) {
      score = area;
      dx = x;
      shift = s;
    }
  }
  int ya = max(0, -shift), yb = ya + shift;
  double xa = max(0., -dx), xb = xa + dx;
  Item ret = first;
  auto &v = ret.p;
  v.w = max(xa + p.w, xb + q.w);
  int rows = max(ya + k, yb + m);
  v.l.assign(rows, inf);
  v.r.assign(rows, -inf);
  auto put = [&](const Profile &f, double tx, int ty) {
    for (int j = 0; j < f.size(); ++j) {
      v.l[j + ty] = min(v.l[j + ty], tx + f.l[j]);
      v.r[j + ty] = max(v.r[j + ty], tx + f.r[j]);
    }
  };
  put(p, xa, ya);
  put(q, xb, yb);
  v.sum = accumulate(v.l.begin(), v.l.end(), 0.);
  ret.parts = {{p.id, p.a, p.x + xa, p.y + dy * ya},
               {q.id, q.a, q.x + xb, q.y + dy * yb}};
  return ret;
}
// A policy is small enough to mutate many times inside a single deadline.
// Keep feasibility independent of the weights used to rank valid contacts.
struct Policy {
  vector<int> ids;
  double cavity = 135., width = .66, join = .25;
  int bias = 0;
};
// Local continuous repair while a construction is still growing. After a
// batch, the pieces near the front may translate and rotate; everything
// behind them stays frozen. every == 0 disables the pass.
struct Settle {
  int every = 0;
  double window = 600., delta = .006;
};
struct Solver {
  vector<Shape> shapes;
  vector<vector<Item>> singles, pairs;
  vector<int> order;
  vector<Pose> locked, warm;
  int mode;
  bool fill, paired, targetOnly = false;
  double over = 0;
  // Scale the reward at the fabric edge by the straightness of that side.
  double edgeBias = 0, chordSlack = 1.2;
  Settle settle;
  void prepare() {
    paired = (mode == 3 || mode == 5 || mode == 16);
    fill = mode >= 4 || !locked.empty();
    singles.resize(shapes.size());
    pairs.resize(shapes.size());
    for (int i = 0; i < (int)shapes.size(); i++) {
      auto &s = shapes[i];
      order.push_back(i);
      vector<double> angles = {ONE || mode == 10 ? 0. : s.angle};
      if ((mode == 4 || mode == 5 || mode == 12 || mode == 13) && !s.radius) {
        double longest = 0, edge = 0;
        Point prev = s.v.back();
        for (auto p : s.v) {
          double len = hypot(p.x - prev.x, p.y - prev.y);
          if (len > longest) {
            edge = -atan2(p.y - prev.y, p.x - prev.x);
            longest = len;
          }
          prev = p;
        }
        if (abs(sin(2 * (edge - s.angle))) > .015)
          angles.push_back(edge);
        if (mode != 12) {
          const double delta = mode == 13 ? pi / 120 : pi / 60;
          angles.push_back(s.angle + delta);
          angles.push_back(s.angle - delta);
        }
      }
#ifdef SEAMNEST_RESEARCH
      if (probe == 27 && !s.radius && s.area > .001 * L * W) {
        angles.push_back(s.angle + .04);
        angles.push_back(s.angle - .04);
      }
#endif
      for (double a : angles) {
        for (int j = 0; j < (ONE || s.radius ? 1 : 2); j++) {
          int start = singles[i].size();
          for (int t = 0; t < ((ONE && !TWO) || s.radius || mode == 0 ? 1 : 2); t++) {
            Profile f(i, s, a + j * pi / 2 + t * pi, mode == 0, 0, mode == 10,
                      mode >= 17);
            if (f.size() && f.size() <= H && f.w <= L + 1e-8)
              singles[i].push_back({f, {{i, f.a, f.x, f.y}}});
          }
          if (paired && (mode != 16 || s.area > .002 * W * W) &&
              singles[i].size() == size_t(start + 2)) {
            for (int t = 0; t < 2; t++) {
              auto duo =
                  interlock(singles[i][start + t], singles[i][start + 1 - t]);
              auto &one = singles[i][start].p;
              if (duo.p.w <= L && duo.p.size() <= H &&
                  duo.p.w * duo.p.size() < 1.965 * one.w * one.size())
                pairs[i].push_back(std::move(duo));
            }
          }
        }
      }
    }
    stable_sort(order.begin(), order.end(),
                [&](int a, int b) { return shapes[a].area > shapes[b].area; });
  }
  struct Branch {
    Layout plan;
    vector<Row> rows;
    vector<int> starts, ends;
    double rank = 0;
  };
  // Pull the pieces near the front toward the left while the rest of the
  // layout is frozen. The contact model and acceptance rules are the ones
  // that squeeze a finished trial, so only verified states are kept.
  bool settleFront(Layout &ans, vector<Row> &rows, size_t pinned) {
    if (!settle.every || expired())
      return false;
    const double front = ans.used;
    if (front <= 2 * R)
      return false;
    vector<Pose> kept, moved;
    vector<size_t> from;
    for (size_t i = 0; i < ans.poses.size(); i++) {
      const Pose &b = ans.poses[i];
      bool loose = i >= pinned;
      if (loose) {
        Profile base(b.id, shapes[b.id], b.a, false);
        if (!base.size())
          return false;
        loose = b.x + R - base.x + base.w >= front - settle.window;
      }
      if (loose) {
        from.push_back(i);
        moved.push_back(b);
      } else
        kept.push_back(b);
    }
    if (moved.size() < 2)
      return false;
    const double goal = front * (1 - settle.delta) - 2 * R;
    if (goal <= 0)
      return false;
    Layout tmp;
    tmp.n = ans.n;
    tmp.used = ans.used;
    tmp.poses = kept;
    tmp.poses.insert(tmp.poses.end(), moved.begin(), moved.end());
    if (!compaction::relax(shapes, tmp, kept.size(), dy < 1.4, goal))
      return false;
    if (tmp.used >= front - 1e-6)
      return false;
    vector<Pose> next = ans.poses;
    for (size_t j = 0; j < moved.size(); j++)
      next[from[j]] = tmp.poses[kept.size() + j];
    vector<Row> fresh(H);
    for (const Pose &b : next) {
      const Shape &s = shapes[b.id];
      Profile base(b.id, s, b.a, false);
      if (!base.size())
        return false;
      double x = b.x + R - base.x, y = b.y + R - base.y;
      int row = max(0, int(floor(y / dy)));
      Profile f(b.id, s, b.a, false, max(0., y - row * dy));
      if (!f.size() || row + f.size() > H)
        return false;
      for (int t = 0; t < f.size(); t++)
        fresh[row + t].mark(x + f.l[t], x + f.r[t]);
    }
    ans.poses = std::move(next);
    rows = std::move(fresh);
    ans.used = tmp.used;
    // Cached hole floors were measured against the previous front.
    for (auto &group : singles)
      for (auto &item : group)
        item.reset();
    for (auto &group : pairs)
      for (auto &item : group)
        item.reset();
    ans.repairs++;
    return true;
  }
  Layout attempt(int n, const vector<Pose> &fixed, int seed,
                 const Policy *policy = nullptr, double *progress = nullptr,
                 Branch *branch = nullptr, int preplaced = 0) {
    Layout ans;
    ans.n = n;
    const double limit =
        branch ? L * (mode == 23 ? 1.08 : 1.045) : L * (1 + over);
    vector<Row> rows;
    vector<double> prefix(H + 1), edge(H);
    vector<int> qty;
    for (auto &s : shapes)
      qty.push_back(s.count * n);
    vector<int> starts, ends;
    const bool bands =
        mode == 15 || mode == 17 || mode == 18 || mode == 20 || mode == 21 ||
        mode == 23;
    if (branch && branch->plan.n) {
      ans = std::move(branch->plan);
      rows = std::move(branch->rows);
      starts = std::move(branch->starts);
      ends = std::move(branch->ends);
    } else {
      rows.resize(H);
      if (bands) {
        starts.assign(H + 1, -1);
        ends.assign(H + 1, -1);
      }
    }
    for (auto b : fixed) {
      if (--qty[b.id] < 0)
        return {};
      Profile base(b.id, shapes[b.id], b.a, false);
      double x = b.x + R - base.x, y = b.y + R - base.y;
      int row = max(0, int(floor(y / dy)));
      Profile f(b.id, shapes[b.id], b.a, false, max(0., y - row * dy));
      if (!f.size() || row + f.size() > H)
        return {};
      for (int t = 0; t < f.size(); t++)
        rows[row + t].mark(x + f.l[t], x + f.r[t]);
      ans.poses.push_back(b);
      ans.used = max(ans.used, x + f.w);
    }
    if (branch) {
      int id = policy->ids.front();
      if (preplaced > qty[id])
        return {};
      qty[id] -= preplaced;
      // Each child only needs the profiles of the next type.
      for (auto &item : singles[id])
        item.reset();
    } else if (fill) {
      for (auto &group : singles)
        for (auto &item : group)
          item.reset();
      for (auto &group : pairs)
        for (auto &item : group)
          item.reset();
    }
    vector<int> seq, ids = policy ? policy->ids : order;
    mt19937 rng(seed);
    if (seed > 0)
      for (int j = 0; j < (int)ids.size() / 3 + 1; j++) {
        int i = rng() % ids.size();
        swap(ids[i], ids[min((int)ids.size() - 1, i + 1 + (int)(rng() % 3))]);
      }
    bool batch = mode == 1 || (seed > 0 && seed % 3 == 0);
    for (int run = 0; run < (batch ? n : 1); ++run)
      for (int i : ids) {
        int count = batch ? min(qty[i], shapes[i].count) : qty[i];
        qty[i] -= count;
        bool duo = paired && !pairs[i].empty() && (seed == 0 || rng() % 5 != 0);
        while (duo && count >= 2) {
          seq.push_back(-1 - i);
          count -= 2;
        }
        seq.insert(seq.end(), count, i);
      }
    const double penalty =
        policy ? policy->cavity : (seed ? 70. + rng() % 330 : 185.);
    const double width = policy ? policy->width : .34;
    // A placement flush with a fabric edge only has one exposed junction.
    // Also try lining up copies of the same pattern in horizontal bands.
    const double border = mode == 14                   ? .06 * (W - 2 * R)
                          : (mode == 16 || mode == 19) ? .12 * (W - 2 * R)
                                                       : 0.;
    int planted = 0;
    for (int code : seq) {
      if (expired())
        return {};
      int id = code >= 0 ? code : -1 - code;
      auto &options = code >= 0 ? singles[id] : pairs[id];
      double best = inf, bx = 0;
      int by = 0;
      const Item *chosen = nullptr;
      bool filled = false;
      for (int j = 0; j < H; j++)
        prefix[j + 1] = prefix[j] + (edge[j] = rows[j].end);
      for (auto &item : options) {
        if (filled)
          break;
        const Profile &f = item.p;
        int k = f.size();
        double area = 0;
        for (auto &pt : item.parts)
          area += shapes[pt.id].area;
        const int anchor = item.anchor;

        const double scale = penalty * dy / area;
        const double reward = bands ? .6 * sqrt(area) : border;
        double flush[2] = {1, 1};
        if (edgeBias > 0) {
          const int in = min(k - 1, int(8 / dy));
          flush[0] = edgeBias * (f.r[in] - f.l[in]) / f.w;
          flush[1] = edgeBias * (f.r[k - 1 - in] - f.l[k - 1 - in]) / f.w;
        }
        for (int y = 0; y + k <= H; y++) {
          if ((y & 255) == 0 && expired())
            return {};
          if (fill && rows[y + anchor].end >= item.floor[y] + f.r[anchor] &&
              rows[y + anchor].widest >= f.r[anchor] - f.l[anchor] &&
              rows[y].widest >= f.r[0] - f.l[0] &&
              rows[y + k - 1].widest >= f.r[k - 1] - f.l[k - 1]) {
            const double holeFloor = item.floor[y] + f.r[anchor];
            const auto &slots = rows[y + anchor].holes;
            // Every old slot rejected by an occupied interval stays
            // infeasible. A new slot can only start at a previous row end.
            double nextFloor = rows[y + anchor].end - f.l[anchor];
            auto first = lower_bound(
                slots.begin(), slots.end(), holeFloor,
                [](const auto &h, double x) { return h.second < x; });
            bool exhausted = false;
            for (auto slot = first; slot != slots.end() && !exhausted; ++slot) {
              const auto [l, r] = *slot;
              if (r - l < f.r[anchor] - f.l[anchor])
                continue;
              double x = max(item.floor[y], l - f.l[anchor]),
                     limit = r - f.r[anchor];
              // Every scanned row accepts [x, safeUntil]. Moving right only
              // invalidates that prefix when the first of its slots ends.
              double safeUntil = inf;
              int t = 0;
              while (t < k && x <= limit) {
                // Scan the ends first, alternating towards the middle.
                const int j = t % 2 ? k - 1 - t / 2 : t / 2;
                const auto &holes = rows[y + j].holes;
                auto it = lower_bound(
                    holes.begin(), holes.end(), x + f.r[j],
                    [](auto h, double right) { return h.second < right; });
                if (it == holes.end()) {
                  // Later anchor slots are farther right. This row has no
                  // slot left for any of them until its skyline grows.
                  exhausted = true;
                  nextFloor = min(nextFloor, max(x, rows[y + j].end - f.l[j]));
                  break;
                }
                if (it->first <= x + f.l[j] + 1e-9) {
                  safeUntil = min(safeUntil, it->second - f.r[j]);
                  t++;
                  continue;
                }
                x = it->first - f.l[j] + 1e-8;
                if (x > safeUntil) {
                  t = 0;
                  safeUntil = inf;
                }
              }
              if (t == k) {
                filled = true;
                bx = x;
                by = y;
                chosen = &item;
                break;
              }
            }
            if (!filled)
              item.floor[y] = max(item.floor[y], nextFloor - 1e-6);
          }
          if (filled)
            break;
          // Maximum over a subset of strips is a lower bound for x.
          // The cost is monotone in x. Avoid a full scan if it cannot win.
          const double *surface = edge.data() + y, *left = f.l.data();
          double x = max(
              {0., surface[0] - left[0], surface[k - 1] - left[k - 1],
               surface[k / 2] - left[k / 2], surface[anchor] - left[anchor]});
          if (policy && x + f.w > limit + 1e-8)
            continue;
          double bonus = 0;
          if (!y || y + k == H)
            bonus = reward * (y ? flush[1] : flush[0]);
          else if (bands) {
            const double alignment = (W - 2 * R) * (65. / 1500.);
            if (starts[y] == id || ends[y + k] == id)
              bonus = alignment;
            else if (starts[y + k] == id || ends[y] == id)
              bonus = .8 * alignment;
            else if (starts[y] >= 0 || ends[y + k] >= 0 || starts[y + k] >= 0 ||
                     ends[y] >= 0)
              bonus = .4 * alignment;
          }
          // The same bonus must be included in the pruning bound.
          if (x + width * f.w +
                  scale * (x * k + f.sum - prefix[y + k] + prefix[y]) >
              best + bonus + 1e-7)
            continue;
          for (int j = 0; j < k; j++)
            x = max(x, surface[j] - left[j]);
          double loss = (x * k + f.sum - prefix[y + k] + prefix[y]) * dy;
          double cost = x + width * f.w + penalty * loss / area +
                        .08 * max(0., x + f.w - ans.used);
          if (policy) {
            if (x + f.w > limit + 1e-8)
              continue;
            // A steep step at either end of a placement can leave a narrow
            // unusable canyon. Price both junctions with the existing front.
            if (y)
              cost += policy->join * abs(x + f.r[0] - edge[y - 1]);
            if (y + k < H)
              cost += policy->join * abs(x + f.r[k - 1] - edge[y + k]);
          }
          // A second policy favours long edges parallel to the roll. Keep
          // the other orientations available wherever they close a gap.
          if (mode == 18 && f.h > f.w && area > W * W / 150.0)
            cost += (W - 2 * R) / 12.;
          // Vary the front before compacting. These terms are nonnegative,
          // so they preserve the lower bound used to prune a strip.
          if (policy && policy->bias) {
            const double growth = max(0., x + f.w - ans.used);
            switch (policy->bias) {
            case 1:
              cost += .75 * growth;
              break;
            case 2:
              cost += 2 * growth;
              break;
            case 3:
              cost += 2 * growth * (f.w > f.h ? 2. : .5);
              break;
            case 4:
              if (y && y + k != H)
                cost += .1 * abs(y + k / 2. - H * .5) * dy;
              break;
            case 5:
              if (area > .008 * W * W)
                cost += W / 30. * max(f.w / f.h, 1.);
              break;
            case 6:
              if (area > .008 * W * W)
                cost += W / 30. * max(f.h / f.w, 1.);
              break;
            }
          }
          cost -= bonus;
          if (cost < best) {
            best = cost;
            bx = x;
            by = y;
            chosen = &item;
          }
        }
      }
      if (!chosen || bx + chosen->p.w > limit + 1e-8)
        return {};
      auto &f = chosen->p;
      for (int t = 0; t < f.size(); t++)
        rows[by + t].mark(bx + f.l[t], bx + f.r[t]);
      for (auto b : chosen->parts)
        ans.poses.push_back({b.id, b.a, b.x + bx - R, b.y + by * dy - R});
      if (bands)
        starts[by] = ends[by + f.size()] = id;
      ans.used = max(ans.used, bx + f.w);
      if (progress)
        *progress += shapes[id].area * chosen->parts.size();
      ans.pairs += code < 0;
      ans.filled += filled;
      // A partial build can tighten its own front before asking for the next
      // batch. Only the pieces near the front are free to move.
      if (mode == 22 && settle.every && !branch && ++planted % settle.every == 0)
        settleFront(ans, rows, fixed.size());
    }
    if (branch) {
      branch->rows = std::move(rows);
      branch->starts = std::move(starts);
      branch->ends = std::move(ends);
    }
    return ans;
  }
  void improve(Layout &champion, int upper, int lower, int rounds) {
    // Use the same sequence of order changes when comparing edge policies.
    mt19937 rng(1237 + (mode >= 14 ? 11 : mode) + H);
    Policy best{order};
    double bestProgress = -1;
    int stalled = 0;
    const auto ranked = [&](int key) {
      vector<int> sorted = order;
      auto score = [&](int id) {
        const auto &shape = shapes[id];
        if (singles[id].empty())
          return 0.;
        const auto &f = singles[id][0].p;
        const double shortEdge = min(f.w, f.h);
        switch (key) {
        case 1:
          return shape.area * shape.count;
        case 2:
          return shape.area * shortEdge;
        case 3:
          return max(f.w, f.h);
        case 4:
          return shortEdge;
        default:
          return shape.area;
        }
      };
      stable_sort(sorted.begin(), sorted.end(),
                  [&](int i, int j) { return score(i) > score(j); });
      return sorted;
    };
    for (int iter = 0; iter < rounds && champion.n < upper && !expired();
         ++iter) {
      Policy current = best;
      if (iter == 0)
        current = Policy{order};
      else if (iter == 1)
        current = Policy{ranked(1), 130., .34, .25};
      else if (iter == 2)
        current = Policy{ranked(2), 165., 1.25, .30};
      else if (iter == 3)
        current = Policy{ranked(3), 110., .70, .18};
      else {
        // Restart from a new geometrical ordering when progress stalls.
        if (iter % 5 == 0 || stalled >= 6) {
          current.ids = ranked(rng() % 5);
          current.cavity = 65. + rng() % 165;
          current.width = .32 + (rng() % 100) * .01;
          current.join = .12 + (rng() % 36) * .01;
          stalled = 0;
        } else {
          const int size = current.ids.size();
          const int i = rng() % size;
          const int j = (i + 1 + rng() % min(4, size)) % size;
          swap(current.ids[i], current.ids[j]);
          current.cavity =
              clamp(current.cavity + int(rng() % 75) - 37, 40., 260.);
          current.join =
              clamp(current.join + .01 * (int(rng() % 17) - 8), .05, .6);
        }
      }
      // Only complete feasible kits can displace the incumbent. Placed area
      // is a tie-break for choosing the next ordering, never for the output.
      double area = 0;
      int target = max(lower, champion.n + 1);
      while (target <= upper && !expired()) {
        area = 0;
        auto candidate = attempt(target, locked, 0, &current, &area);
        if (!candidate.n)
          break;
        champion = std::move(candidate);
        bestProgress = -1;
        best = current;
        target++;
      }
      if (area > bestProgress) {
        best = current;
        bestProgress = area;
        stalled = 0;
      } else {
        stalled++;
      }
      champion.repairs = iter + 1;
    }
  }
  // Construct full sets on a temporarily longer sheet. Retain only the
  // shortest alternatives, then jointly translate and rotate the pieces.
  Layout compact(int target, int rounds) {
    const double original = L;
    const bool fine = dy < 1.4;
    const size_t capacity = 6;
    mt19937 gen(45212);
    vector<Layout> candidates;
    int tried = 0;
    L = original * 1.15;
    for (; tried < rounds && !expired(); ++tried) {
      Policy pol{order};
      if (tried > 0) {
        for (int z = 0; z < tried % 5; z++) {
          int j = gen() % order.size();
          swap(pol.ids[j], pol.ids[(j + 1 + gen() % 4) % order.size()]);
        }
        pol.width = .35 + (gen() % 90) * .01;
        pol.join = .10 + (gen() % 35) * .01;
        pol.cavity = 75 + gen() % 130;
      }
      if (fine)
        mode = tried % 7 == 5 ? 18 : tried % 7 == 6 ? 19 : 17;
      else
        pol.bias = tried % 7;
      auto plan = attempt(target, locked, 0, &pol);
      if (!plan.n || plan.used > original * 1.15)
        continue;
      auto pos =
          upper_bound(candidates.begin(), candidates.end(), plan.used,
                      [](double len, const Layout &v) { return len < v.used; });
      if (pos != candidates.end() || candidates.size() < capacity)
        candidates.insert(pos, std::move(plan));
      if (candidates.size() > capacity)
        candidates.pop_back();
      if (candidates.front().used <= original)
        break;
    }
    L = original;
    mode = 20;
    // Sampling-based separation is the fallback when gradient descent cannot
    // untangle a candidate that is up to a tenth longer than the sheet.
    int rescued = 0;
    for (auto &plan : candidates) {
      if (expired() || plan.used > candidates.front().used + 600)
        break;
      if (compaction::squeeze(shapes, plan, locked.size(), fine)) {
        plan.repairs = tried;
        return plan;
      }
      // Sampling repair stays available but is off by default: on this data a
      // tenth of extra length needs tens of seconds to untangle, which the
      // fifteen second budget does not have. See docs/NGHIEN-CUU.md.
      if (!getenv("SEAMNEST_SEPARATE"))
        continue;
      const double left = chrono::duration<double>(deadline - Clock::now()).count();
      if (rescued++ >= 1 || left < 1.0)
        continue;
      Layout trial = plan;
      if (separation::solve(shapes, trial, locked.size(), fine, original - 2 * R,
                            W - 2 * R, min(left * .5, 2.5))) {
        trial.repairs = tried;
        return trial;
      }
    }
    Layout empty;
    empty.repairs = tried;
    return empty;
  }
#include "columns.hpp"
#include "lattice.hpp"
  // Beam search over complete batches. Siblings share a prefix but pay
  // different costs for orientation, joins and growth of the front. Keep
  // the best few distinct scores, not every alternative in the tree.
  Layout beam(int target, int width, double fitWidth = -1,
              vector<Layout> *collect = nullptr, unsigned seed = 841,
              bool columns = false, double tiltSpan = 0, bool mixed = false,
              bool optimizeOrder = false) {
    Layout empty;
    if (!locked.empty() || width < 1)
      return empty;
    const size_t capacity = min(width, 8);
    const bool fine = dy < 1.8;
    mt19937 rng(seed);
    // A wide cavity can be reused by a smaller type. Discount only a
    // fraction of its span for the proposals passed to the ranker.
    double smallest = inf;
    if (collect)
      for (auto &group : singles)
        for (auto &v : group)
          smallest = min(smallest, min(v.p.w, v.p.h));
    vector<Branch> pool(1);
    auto ids = order;
    MixedColumns duo;
    int at = -1;
    if (mixed && !duo.prepare(*this, ids, target, at, optimizeOrder))
      return empty;
    for (int stage = 0; stage < int(ids.size()); ++stage) {
      int id = ids[stage];
      const bool joint = stage == at;
      if (joint)
        ++stage;
      vector<Branch> next;
      vector<ColumnSearch> runs;
      if (columns && !joint)
        runs = columnRuns(id, target, tiltSpan);
      if (lattice && !joint)
        latticeRuns(id, target, chordSlack, runs);
      vector<pair<int, int>> choices;
      for (int i = 0; i < int(runs.size()); ++i)
        for (int length : runs[i].lengths)
          choices.emplace_back(i, length);
      next.reserve(capacity + 1);
      for (const auto &parent : pool) {
        if (joint && optimizeOrder && !duo.chooseOrders(parent))
          return empty;
        int trials = joint ? int(duo.orders.size()) : 5 + int(choices.size());
        for (auto &run : runs)
          if (!run.solve(parent))
            return empty;
        for (int j = 0; j < trials; ++j) {
          if (expired())
            return empty;
          Policy pol{{id}};
          if (!joint && j && j < 5) {
            pol.width = .24 + (rng() % 115) * .01;
            pol.cavity = 65 + rng() % 180;
            pol.join = .08 + (rng() % 42) * .01;
            pol.bias = j < 3 ? j + 4 : j == 3 ? 2 : rng() % 7;
          }
          Branch child = parent;
          ++empty.repairs;
          int placed = 0;
          if (joint) {
            int first;
            if (!duo.place(child, target, j, first, placed))
              return empty;
            child.plan = attempt(target, {}, 0, &pol, nullptr, &child, first);
            if (!child.plan.n)
              continue;
            pol.ids[0] = ids[stage];
          } else if (j >= 5) {
            auto [index, length] = choices[j - 5];
            placed = runs[index].place(child, target, length);
          }
          child.plan = attempt(target, {}, 0, &pol, nullptr, &child, placed);
          if (!child.plan.n)
            continue;
          double sum = 0, rough = 0;
          for (int t = 0; t < H; ++t) {
            sum += child.rows[t].end;
            if (collect && child.rows[t].widest > smallest)
              for (auto [a, b] : child.rows[t].holes)
                sum -= .55 * max(0., b - a - .6 * smallest);
            if (t)
              rough += abs(child.rows[t].end - child.rows[t - 1].end);
          }
          // The finer pass tolerates valleys that smaller pieces can fill.
          child.rank = stage + 1 == int(ids.size())
                           ? child.plan.used
                           : sum / H + child.plan.used * (fine ? .05 : .22) +
                                 rough * (fine ? .003 : .012);
          if (any_of(next.begin(), next.end(), [&](const Branch &other) {
                return abs(other.rank - child.rank) < .05;
              }))
            continue;
          auto pos = lower_bound(next.begin(), next.end(), child.rank,
                                 [](const Branch &other, double rank) {
                                   return other.rank < rank;
                                 });
          if (pos != next.end() || next.size() < capacity)
            next.insert(pos, std::move(child));
          if (next.size() > capacity)
            next.pop_back();
        }
      }
      if (next.empty())
        return empty;
      pool = std::move(next);
    }
    // Discard the strip data before solving the continuous problem.
    for (auto &b : pool)
      b.rows.clear();
    if (collect) {
      for (auto &b : pool)
        collect->push_back(std::move(b.plan));
      return empty;
    }
#ifdef SEAMNEST_RESEARCH
    if (probe == 26 || probe == 28)
      return testContacts(pool);
#endif
    for (auto &b : pool) {
      if (expired())
        break;
      if (compaction::relax(shapes, b.plan, 0, false, -1, true, -1, false,
                            fitWidth)) {
        b.plan.repairs = empty.repairs;
        return std::move(b.plan);
      }
    }
    return empty;
  }
  // Slightly widen the trial sheet so repeated pieces can align differently.
  // Each pass needs fresh strip profiles. Only a layout compressed all the
  // way back to the input dimensions may leave the solver.
  Layout biaxial(int target, int width, double step) {
    Layout result;
    if (!locked.empty() || width < 1)
      return result;
    const double original = W, originalDy = dy, fitWidth = W - 2 * R;
    const int originalH = H;
    for (double extra : {.01, .02}) {
      if (expired())
        break;
      W = original + fitWidth * extra;
      H = max(1, int(ceil(W / step)));
      dy = W / H;
      Solver trial;
      trial.mode = 23;
      trial.shapes = shapes;
      trial.prepare();
      auto plan = trial.beam(target, width, fitWidth);
      plan.repairs += result.repairs;
      result = std::move(plan);
      if (result.n)
        break;
    }
    W = original;
    H = originalH;
    dy = originalDy;
    return result;
  }
#ifdef SEAMNEST_RESEARCH
#include "directions.hpp"
#endif
#include "ranked.hpp"
#include "relocate.hpp"
#include "alns.hpp"
#include "weave.hpp"
#include "infill.hpp"
  Layout search(int upper, int lower, int rounds, double step) {
    lattice = mode >= 45 && mode <= 49;
    reserve = mode == 46;
    persist = mode == 47 || mode == 49;
    crossAware = mode == 48 || mode == 49;
    if (mode >= 44 && mode <= 49)
      return lower <= upper ? infill(lower, rounds) : Layout{};
    if (mode == 36 || mode == 37 || mode == 38)
      return lower <= upper ? weave(lower, rounds, mode) : Layout{};
    if (mode == 35 || mode == 39)
      return lower <= upper ? alns(lower, rounds) : Layout{};
    if (mode == 32 || mode == 33 || mode == 34)
      return lower <= upper ? relocate(lower, rounds, mode != 32, mode == 34)
                            : Layout{};
    if (mode == 31)
      return lower <= upper ? ranked(lower, rounds, step) : Layout{};
    if (mode == 23)
      return lower <= upper ? biaxial(lower, rounds, step) : Layout{};
    prepare();
    // The settle pass reuses rounds as the number of batches between two
    // local compactions. Its strip width stays in the ordinary schedule.
    if (mode == 22)
      settle.every = max(2, rounds);
    if (mode == 21)
      return lower <= upper ? beam(lower, rounds) : Layout{};
    if (mode == 20)
      return lower <= upper ? compact(lower, rounds) : Layout{};
    Layout champion;
    int lo = lower - 1, hi = upper + 1;
    if (!warm.empty()) {
      int m = 0;
      for (const auto &p : shapes)
        m += p.count;
      champion.poses = warm;
      champion.n = warm.size() / m;
      for (auto p : warm) {
        Profile f(p.id, shapes[p.id], p.a, false);
        champion.used = max(champion.used, p.x + R - f.x + f.w);
      }
      lo = champion.n;
    }
    if ((mode >= 11 && mode <= 19) || mode == 22) {
      // A cold run needs a useful initial scale for very small pieces.
      if (!champion.n && !targetOnly) {
        const Policy initial{order};
        while (hi > lo + 1 && !expired()) {
          const int n = lo + (hi - lo) / 2;
          auto v = attempt(n, locked, 0, &initial);
          if (v.n) {
            champion = std::move(v);
            lo = n;
          } else {
            hi = n;
          }
        }
      }
      improve(champion, upper, lower, rounds);
      return champion;
    }
    // Find a feasible seed first, then probe larger targets. A failed
    // construction is not a mathematical upper bound.
    while (hi > lo + 1 && !expired()) {
      int n = (lo + hi) / 2;
      if (!warm.empty())
        n = lo + 1;
      if (lower > 1 && lo == lower - 1)
        n = lower;
      auto v = attempt(n, locked, 0);
      if (v.n) {
        champion = std::move(v);
        lo = n;
      } else
        hi = n;
    }
    if (mode == 5 || mode == 7) {
      for (int iter = 1; iter <= rounds && !expired() && champion.n < upper;
           iter++) {
        vector<Pose> frozen = locked;
        // Ruin a vertical band and the tail. Reinsert the displaced
        // pieces plus the missing set, retaining all operator locks.
        if (iter % 3 != 1 && champion.n) {
          double start = L * (.07 + .13 * (iter % 5));
          for (size_t i = locked.size(); i < champion.poses.size(); i++) {
            auto b = champion.poses[i];
            Profile f(b.id, shapes[b.id], b.a, false);
            double mid = b.x + R - f.x + f.w / 2;
            if (mid < L * .75 && (mid < start || mid > start + .26 * L))
              frozen.push_back(b);
          }
        }
        auto v = attempt(max(lower, champion.n + 1), frozen, iter);
        if (v.n)
          champion = std::move(v);
        champion.repairs = iter;
      }
    }
    return champion;
  }
};
int main(int argc, char **argv) {
  ONE = argc > 1;
  TWO = argc > 1 && string(argv[1]) == "--two-way";
  ios::sync_with_stdio(false);
  cin.tie(nullptr);
  int k, upper, lower, rounds, ms;
  double step, gap;
  Solver s;
  if (!(cin >> L >> W >> gap >> step >> k >> s.mode >> upper >> lower >>
        rounds >> ms))
    return 1;
  const bool reportMixed = s.mode == 34;
  deadline = Clock::now() + chrono::milliseconds(ms);
  R = gap / 2.;
  L += gap;
  W += gap;
  H = max(1, int(ceil(W / step)));
  dy = W / H;
  s.shapes.resize(k);
  for (auto &p : s.shapes) {
    int m;
    cin >> p.count >> p.area >> p.angle >> p.radius >> m;
    p.v.resize(m);
    for (auto &q : p.v)
      cin >> q.x >> q.y;
  }
  int pins;
  cin >> pins;
  s.locked.resize(pins);
  for (auto &b : s.locked)
    cin >> b.id >> b.a >> b.x >> b.y;
  int size = 0;
  if (cin >> size) {
    s.warm.resize(size);
    for (auto &b : s.warm)
      cin >> b.id >> b.a >> b.x >> b.y;
    if (!cin)
      return 2;
  }
  cin >> s.targetOnly;
#ifdef SEAMNEST_LABELS
  if (!cin || s.mode != 31 || !s.targetOnly || pins || lower > upper)
    return 4;
  return s.record(lower, step, rounds);
#endif
#ifdef SEAMNEST_MEASURE_INSERT
  // G0 is a construction probe only. Its output is not a solver response:
  // report each attempt and only the newly inserted poses, before compression.
  if (!cin || s.mode != 24 || !s.targetOnly || pins || s.warm.empty())
    return 3;
  s.prepare();
  s.over = .03;
  mt19937 rng(45212);
  cout << setprecision(17);
  for (int r = 0; r < rounds && !expired(); ++r) {
    Policy policy{s.order};
    if (r) {
      policy.cavity = 75 + rng() % 130;
      policy.width = .35 + (rng() % 90) * .01;
      policy.join = .10 + (rng() % 35) * .01;
    }
    double progress = 0;
    auto plan = s.attempt(lower, s.warm, r, &policy, &progress);
    cout << r << " " << plan.n << " " << plan.used << " " << progress << " "
         << expired() << "\n";
    for (size_t i = s.warm.size(); i < plan.poses.size(); ++i) {
      const auto &p = plan.poses[i];
      cout << p.id << " " << p.a << " " << p.x << " " << p.y << "\n";
    }
  }
#else
#ifdef SEAMNEST_RESEARCH
  if (!cin || !s.targetOnly || s.mode < 24 || s.mode > 30)
    return 3;
  if (s.mode == 30)
    return s.measureStarts(lower);
  auto res = lower <= upper ? s.experiment(lower, rounds, step) : Layout{};
#else
  auto res = s.search(upper, lower, rounds, step);
#endif
  cout << setprecision(17) << res.n << " " << res.used << " " << res.pairs
       << " " << res.filled << " " << res.repairs << " " << expired();
  if (reportMixed)
    cout << " " << res.mixed;
  cout << "\n";
  for (auto &p : res.poses)
    cout << p.id << " " << p.a << " " << p.x << " " << p.y << "\n";
#endif
}
