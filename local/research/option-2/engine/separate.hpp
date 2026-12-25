// Sampling-based overlap elimination, following the feasibility sequence of
// Gardeyn, Vanden Berghe and Wauters (2025): the sheet is shortened a little,
// the pieces that no longer fit are pushed together, and the resulting
// collisions are removed by moving items to sampled poses. Guided local
// search weights let an item jump out of a jam, which gradient descent alone
// cannot do.
//
// The search runs on a simplified outline so that one evaluation stays cheap;
// the exact contact model in compact.hpp accepts or rejects the result.
#pragma once

#include <cstdlib>

namespace separation {
using compaction::Vector2;
static const bool dbg = getenv("SEAMNEST_SEP_DEBUG") != nullptr;

// Douglas-Peucker on a closed outline, capped at `most` vertices.
inline void keep(const vector<Point> &v, size_t a, size_t b, double tol,
                 vector<char> &mark) {
  double worst = 0;
  size_t at = a;
  Vector2 p{v[a].x, v[a].y}, q{v[b].x, v[b].y};
  for (size_t i = a + 1; i < b; i++) {
    Vector2 z{v[i].x - p.x, v[i].y - p.y}, e{q.x - p.x, q.y - p.y};
    double d = norm2(e) < 1e-12 ? norm2(z)
                                : abs(turn(e, z)) * abs(turn(e, z)) / norm2(e);
    if (d > worst)
      worst = d, at = i;
  }
  if (worst <= tol * tol || b - a < 2)
    return;
  mark[at] = 1;
  keep(v, a, at, tol, mark);
  keep(v, at, b, tol, mark);
}

struct Outline {
  vector<Vector2> p;
};

inline Outline simplify(const Shape &s) {
  Outline out;
  if (s.radius > 0 || s.v.size() < 3)
    return out;
  // Loosen the tolerance until the outline fits the vertex budget. Taking
  // every n-th vertex instead would drop whole features of the pattern.
  for (double tol : {.25, .5, 1.0, 2.0, 4.0}) {
    vector<char> mark(s.v.size(), 0);
    mark[0] = 1;
    keep(s.v, 0, s.v.size() - 1, tol, mark);
    size_t got = 0;
    for (char m : mark)
      got += m != 0;
    if (got > 24)
      continue;
    for (size_t i = 0; i < s.v.size(); i++)
      if (mark[i])
        out.p.push_back({s.v[i].x, s.v[i].y});
    return out;
  }
  for (auto q : s.v)
    out.p.push_back({q.x, q.y});
  return out;
}

// One placed item. Vertices are the rotated shape translated by (x, y).
struct Body {
  int id = 0;
  double a = 0, x = 0, y = 0, rad = 0;
  const Outline *o = nullptr;
  vector<Vector2> wv;
  Vector2 lo, hi, mid;
  double circ = 0;
  void pose() {
    const double c = cos(a), z = sin(a);
    wv.resize(o->p.size());
    lo = {inf, inf};
    hi = {-inf, -inf};
    for (size_t i = 0; i < o->p.size(); i++) {
      Vector2 q{o->p[i].x * c - o->p[i].y * z + x, o->p[i].x * z + o->p[i].y * c + y};
      wv[i] = q;
      lo.x = min(lo.x, q.x), lo.y = min(lo.y, q.y);
      hi.x = max(hi.x, q.x), hi.y = max(hi.y, q.y);
    }
    if (wv.empty())
      lo = {x - rad, y - rad}, hi = {x + rad, y + rad};
    else
      lo.x -= rad, lo.y -= rad, hi.x += rad, hi.y += rad;
    mid = {(lo.x + hi.x) * .5, (lo.y + hi.y) * .5};
    circ = max(hi.x - mid.x, hi.y - mid.y);
    if (wv.empty())
      circ = rad;
  }
};

inline bool insidePoly(const vector<Vector2> &v, Vector2 q) {
  bool in = false;
  for (size_t i = 0, j = v.size() - 1; i < v.size(); j = i++)
    if ((v[i].y > q.y) != (v[j].y > q.y) &&
        q.x < v[i].x + (v[j].x - v[i].x) * (q.y - v[i].y) / (v[j].y - v[i].y))
      in = !in;
  return in;
}

inline double segDist(Vector2 p, Vector2 a, Vector2 b) {
  Vector2 e = b - a;
  double t = clamp(dot(p - a, e) / max(1e-12, norm2(e)), 0., 1.);
  return norm2(p - (a + e * t));
}

// Separation of two items; negative values mean they touch or intersect and
// the magnitude is how deep the inner one sits.
inline double gap(const Body &p, const Body &q) {
  if (p.rad > 0 && q.rad > 0)
    return hypot(p.x - q.x, p.y - q.y) - p.rad - q.rad;
  if (p.rad > 0 || q.rad > 0) {
    const Body &c = p.rad > 0 ? p : q;
    const Body &o = p.rad > 0 ? q : p;
    if (o.wv.empty())
      return inf;
    double best = inf;
    for (size_t i = 0, j = o.wv.size() - 1; i < o.wv.size(); j = i++)
      best = min(best, segDist({c.x, c.y}, o.wv[j], o.wv[i]));
    return sqrt(best) - c.rad;
  }
  const auto &A = p.wv, &B = q.wv;
  if (A.empty() || B.empty())
    return inf;
  double best = inf;
  for (auto v : A)
    for (size_t i = 0, j = B.size() - 1; i < B.size(); j = i++)
      best = min(best, segDist(v, B[j], B[i]));
  for (auto v : B)
    for (size_t i = 0, j = A.size() - 1; i < A.size(); j = i++)
      best = min(best, segDist(v, A[j], A[i]));
  bool contained = false;
  for (auto v : A)
    if (insidePoly(B, v)) {
      contained = true;
      break;
    }
  if (!contained)
    for (auto v : B)
      if (insidePoly(A, v)) {
        contained = true;
        break;
      }
  if (!contained && best > 0.04)
    return sqrt(best);
  if (!contained)
    return 0;
  // One item sits inside the other. Penalise by how deep, so the search has a
  // gradient: a buried piece must cost far more than a touching one.
  double pen = 0;
  auto depth = [&](const vector<Vector2> &in, const vector<Vector2> &out) {
    for (auto v : in) {
      if (!insidePoly(out, v))
        continue;
      double near = inf;
      for (size_t i = 0, j = out.size() - 1; i < out.size(); j = i++)
        near = min(near, segDist(v, out[j], out[i]));
      pen = max(pen, sqrt(max(near, 0.)));
    }
  };
  depth(A, B);
  depth(B, A);
  return -max(pen, .05);
}

struct Space {
  static constexpr double cell = 160.;
  int nx = 0, ny = 0;
  vector<vector<int>> at;
  void build(const vector<Body> &b, double w, double h) {
    nx = max(1, int(w / cell) + 1);
    ny = max(1, int(h / cell) + 1);
    at.assign(nx * ny, {});
    for (size_t i = 0; i < b.size(); i++)
      for (int y = max(0, int(b[i].lo.y / cell));
           y <= min(ny - 1, int(b[i].hi.y / cell)); y++)
        for (int x = max(0, int(b[i].lo.x / cell));
             x <= min(nx - 1, int(b[i].hi.x / cell)); x++)
          at[y * nx + x].push_back(i);
  }
};

struct Score {
  double v = 0;
  vector<pair<int, double>> hits;
};

// Penalty of one candidate pose against its neighbourhood and the walls.
inline Score score(const Body &cand, const vector<Body> &bodies,
                   const Space &space, const vector<float> &w, int skip,
                   double limit, double height, double need, double margin) {
  Score out;
  out.v = max(0., margin - cand.lo.x) + max(0., cand.hi.x + margin - limit) +
          max(0., margin - cand.lo.y) + max(0., cand.hi.y + margin - height);
  const int x0 = max(0, int((cand.lo.x - need) / Space::cell));
  const int x1 = min(space.nx - 1, int((cand.hi.x + need) / Space::cell));
  const int y0 = max(0, int((cand.lo.y - need) / Space::cell));
  const int y1 = min(space.ny - 1, int((cand.hi.y + need) / Space::cell));
  for (int y = y0; y <= y1; y++)
    for (int x = x0; x <= x1; x++)
      for (int j : space.at[y * space.nx + x]) {
        if (j == skip)
          continue;
        const Body &o = bodies[j];
        if (cand.lo.x > o.hi.x + need || o.lo.x > cand.hi.x + need ||
            cand.lo.y > o.hi.y + need || o.lo.y > cand.hi.y + need)
          continue;
        if (hypot(cand.mid.x - o.mid.x, cand.mid.y - o.mid.y) >
            cand.circ + o.circ + need)
          continue;
        const double g = gap(cand, o);
        if (g < need) {
          const double d = need - g;
          out.v += w[size_t(skip) * bodies.size() + j] * d;
          out.hits.push_back({j, d});
        }
      }
  return out;
}

struct Run {
  const vector<Shape> *shapes = nullptr;
  const vector<Outline> *fast = nullptr;
  vector<Body> body;
  Space space;
  double limit = 0, height = 0, need = 0, margin = .05;
  int locks = 0;
  vector<float> w;
  mt19937 rng{90210};
  double uni() { return (rng() % 1000003) / 1000003.; }

  Score at(int i, const Body &cand) {
    return score(cand, body, space, w, i, limit, height, need, margin);
  }
  double worst() {
    space.build(body, limit, height);
    double e = 0;
    for (size_t i = locks; i < body.size(); i++)
      e = max(e, at(i, body[i]).v);
    return e;
  }
  // Move the worst offenders to sampled poses until nothing collides.
  bool clean(int rounds, double stopAt) {
    int stalled = 0;
    double bestErr = inf;
    vector<Body> best = body;
    for (int round = 0; round < rounds; round++) {
      if (Clock::now() >= deadlineStop || expired())
        return false;
      space.build(body, limit, height);
      vector<pair<double, int>> hot;
      for (size_t i = locks; i < body.size(); i++) {
        double e = at(i, body[i]).v;
        if (e > stopAt)
          hot.push_back({-e, i});
      }
      if (dbg && round % 10 == 0)
        cerr << "[clean] r" << round << " hot=" << hot.size() << " worst="
             << -hot.front().first << " best=" << bestErr << "\n";
      if (hot.empty())
        return true;
      partial_sort(hot.begin(), hot.begin() + min<size_t>(hot.size(), 6),
                   hot.end());
      if (hot.size() > 6)
        hot.resize(6);
      const double now = -hot.front().first;
      if (now < bestErr) {
        bestErr = now;
        best = body;
        stalled = 0;
      } else if (++stalled > 14) {
        body = best;
        stalled = 0;
      }
      for (auto &ranked : hot) {
        const int i = ranked.second;
        Body pick = body[i];
        double pickScore = at(i, pick).v;
        for (int k = 0; k < 8; k++) {
          Body cand = body[i];
          if (k < 3) {
            cand.x = uni() * limit;
            cand.y = uni() * height;
            cand.a += (uni() - .5) * 1.4;
          } else if (k < 6) {
            cand.x += (uni() - .5) * 90;
            cand.y += (uni() - .5) * 90;
            cand.a += (uni() - .5) * .4;
          } else {
            const Body &o = body[hot[size_t(uni() * hot.size()) % hot.size()].second];
            if (o.wv.empty() || cand.wv.empty())
              continue;
            Vector2 anchor = o.wv[rng() % o.wv.size()];
            Vector2 self = cand.wv[rng() % cand.wv.size()];
            const double ang = uni() * 2 * pi;
            const double d = need + cand.rad + o.rad + (uni() < .5 ? 0. : 25.);
            cand.x += anchor.x + d * cos(ang) - self.x;
            cand.y += anchor.y + d * sin(ang) - self.y;
          }
          cand.pose();
          const double e = at(i, cand).v;
          if (e < pickScore) {
            pickScore = e;
            pick = cand;
          }
        }
        for (int dim = 0; dim < 3; dim++)
          for (double step : {10., 2.5})
            for (double sign : {1., -1.}) {
              Body cand = pick;
              if (dim == 0)
                cand.x += sign * step;
              else if (dim == 1)
                cand.y += sign * step;
              else
                cand.a += sign * step * .01;
              cand.pose();
              const double e = at(i, cand).v;
              if (e < pickScore) {
                pickScore = e;
                pick = cand;
              }
            }
        body[i] = pick;
        space.build(body, limit, height);
      }
      // Guided local search: pairs that keep colliding become more expensive.
      for (size_t i = locks; i < body.size(); i++) {
        for (auto &hit : at(i, body[i]).hits)
          w[i * body.size() + hit.first] = min(8.f, w[i * body.size() + hit.first] * 1.3f);
      }
      for (size_t i = locks; i < body.size(); i++)
        for (size_t j = 0; j < body.size(); j++) {
          float &wt = w[i * body.size() + j];
          if (wt <= 1.f)
            continue;
          if (gap(body[i], body[j]) >= need)
            wt = max(1.f, wt * .94f);
        }
    }
    return false;
  }
  static inline Clock::time_point deadlineStop;

  // Write the state back and let the exact model accept it.
  bool commit(Layout &layout, bool fine) {
    for (size_t i = 0; i < body.size(); i++)
      layout.poses[i] = {body[i].id, body[i].a, body[i].x, body[i].y};
    double mx = 0;
    for (auto &b : body)
      mx = max(mx, b.hi.x);
    for (double slack : {0.05, 1.0, 3.0}) {
      const double goal = min(limit, mx) - slack;
      if (goal < 1)
        continue;
      layout.used = mx + 2 * R;
      if (compaction::relax(*shapes, layout, locks, fine, goal, true, -1, true))
        return true;
    }
    return false;
  }
};

// Shorten the sheet in small steps until the layout fits, then hand the state
// to the exact solver. Returns true only for a verified layout.
inline bool solve(const vector<Shape> &shapes, Layout &layout, int locks,
                  bool fine, double limit, double height, double seconds) {
  const int n = layout.poses.size();
  if (n < 2)
    return false;
  Run run;
  run.shapes = &shapes;
  run.locks = locks;
  run.limit = limit;
  run.height = height;
  // The outline loses at most half a millimetre at a corner, so the search
  // keeps a guard band that the exact model then hands back.
  run.need = 2 * R;
  run.rng.seed(90210 + n);
  static vector<Outline> fast;
  if (fast.size() != shapes.size()) {
    fast.clear();
    for (auto &s : shapes)
      fast.push_back(simplify(s));
  }
  run.body.resize(n);
  for (int i = 0; i < n; i++) {
    run.body[i].id = layout.poses[i].id;
    run.body[i].a = layout.poses[i].a;
    run.body[i].x = layout.poses[i].x;
    run.body[i].y = layout.poses[i].y;
    run.body[i].rad = shapes[run.body[i].id].radius;
    run.body[i].o = &fast[run.body[i].id];
    run.body[i].pose();
  }
  run.w.assign(size_t(n) * n, 1.f);
  Run::deadlineStop =
      Clock::now() + chrono::milliseconds(int(seconds * 1000));
  double cur = 0;
  for (auto &b : run.body)
    cur = max(cur, b.hi.x);
  vector<Body> base = run.body;
  // Sparrow shifts the pieces right of a vertical axis instead of scaling the
  // whole layout: the jam stays local and a short repair can clear it.
  double step = max(6.0, .006 * limit);
  int fails = 0;
  while (cur > limit + .05 && Clock::now() < Run::deadlineStop && !expired()) {
    const double cut = limit * (.35 + .5 * run.uni());
    run.body = base;
    for (auto &b : run.body) {
      if (b.mid.x > cut) {
        b.x -= step;
        b.pose();
      }
    }
    if (run.clean(45, 1e-9)) {
      cur = 0;
      for (auto &b : run.body)
        cur = max(cur, b.hi.x);
      base = run.body;
      fails = 0;
      if (dbg)
        cerr << "[sep] shortened to " << cur << " (limit " << limit << ")\n";
    } else if (++fails > 3) {
      step *= .6;
      fails = 0;
      if (step < 3.0)
        break;
      if (dbg)
        cerr << "[sep] step fell back to " << step << "\n";
    }
  }
  run.body = base;
  const bool ok = run.commit(layout, fine);
  if (dbg)
    cerr << "[sep] commit=" << ok << "\n";
  return ok;
}
} // namespace separation
