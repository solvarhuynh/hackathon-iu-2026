// Continuous compaction of complete trial layouts from the strip search.
// Pose, Shape, Layout and the search deadline are shared with nest.cpp.
#pragma once

namespace compaction {
struct Vector2 {
  double x, y;
  Vector2 operator+(Vector2 a) const { return {x + a.x, y + a.y}; }
  Vector2 operator-(Vector2 a) const { return {x - a.x, y - a.y}; }
  Vector2 operator*(double t) const { return {x * t, y * t}; }
};
inline double dot(Vector2 a, Vector2 b) { return a.x * b.x + a.y * b.y; }
inline double turn(Vector2 a, Vector2 b) { return a.x * b.y - a.y * b.x; }
inline double norm2(Vector2 a) { return dot(a, a); }
// Rotate about the mean vertex. Scale the angular coordinate so one
// unit of the optimizer corresponds to at most 1 mm at the outermost point.
struct Body {
  vector<Vector2> local, pts;
  Vector2 c, off, low, high;
  double scale, a, rad;
  int id;
  Vector2 rotate(Vector2 p) const {
    return {p.x * cos(a) - p.y * sin(a), p.x * sin(a) + p.y * cos(a)};
  }
  Body(const Shape &s, Pose pose) : a(pose.a), rad(s.radius), id(pose.id) {
    off = {0, 0};
    if (rad)
      local = {{0, 0}};
    else {
      for (auto v : s.v)
        off = off + Vector2{v.x, v.y};
      off = off * (1. / s.v.size());
      for (auto v : s.v)
        local.push_back(Vector2{v.x, v.y} - off);
    }
    c = Vector2{pose.x, pose.y} + rotate(off);
    scale = 1;
    for (auto q : local)
      scale = max(scale, sqrt(norm2(q)));
    pts.resize(local.size());
  }
  void position() {
    low = {inf, inf};
    high = {-inf, -inf};
    for (int i = 0; i < int(local.size()); ++i) {
      Vector2 q = pts[i] = c + rotate(local[i]);
      low.x = min(low.x, q.x - rad);
      low.y = min(low.y, q.y - rad);
      high.x = max(high.x, q.x + rad);
      high.y = max(high.y, q.y + rad);
    }
  }
};
// Signed distance constraint between a vertex and its closest feature.
// A negative second index identifies a wall. The two rotation coefficients
// are the moment arms of the normal, divided by the respective body scales.
struct Contact {
  int i, j;
  double x, y, ra, rb, depth;
};
using Vec = vector<double>;
double dp(const Vec &v, const Vec &w) {
  double sum = 0;
  for (size_t i = 0; i < v.size(); ++i)
    sum += v[i] * w[i];
  return sum;
}
struct Squeeze {
  vector<Body> v;
  vector<Contact> constraints;
  int locked;
  bool spin = true;
  double width, len, clearance, margin;
  double violation = 0, total = 0;
  double weight = 0;
  Vec ref;
  void add(int i, int j, Vector2 p, Vector2 q, Vector2 normal, double depth) {
    if (i < locked && j < locked)
      return;
    constraints.push_back({3 * i, 3 * j, normal.x, normal.y,
                           turn(p - v[i].c, normal) / v[i].scale,
                           j < 0 ? 0 : -turn(q - v[j].c, normal) / v[j].scale,
                           depth});
    violation = max(violation, depth);
    total += max(0., depth) * max(0., depth);
  }
  void contact(int i, int j, double pad) {
    const Body &a = v[i], &b = v[j];
    double range = pad + a.rad;
    for (Vector2 p : a.pts) {
      if (p.x < b.low.x - range || p.x > b.high.x + range ||
          p.y < b.low.y - range || p.y > b.high.y + range)
        continue;
      double dist = inf;
      Vector2 hit = {0, 0};
      bool inside = false;
      if (b.rad) {
        dist = norm2(p - b.c);
        hit = b.c;
      } else {
        Vector2 prev = b.pts.back();
        for (Vector2 q : b.pts) {
          Vector2 edge = q - prev;
          if ((prev.y > p.y) != (q.y > p.y) &&
              p.x < prev.x + (p.y - prev.y) * edge.x / edge.y)
            inside = !inside;
          const double length2 = norm2(edge);
          if (length2 == 0) {
            prev = q;
            continue;
          }
          double t = clamp(dot(p - prev, edge) / length2, 0., 1.);
          Vector2 r = prev + edge * t;
          double d = norm2(p - r);
          if (d < dist) {
            dist = d;
            hit = r;
          }
          prev = q;
        }
      }
      double d = sqrt(dist);
      if (d > range + b.rad && !inside)
        continue;
      if (inside)
        d = -d;
      if (abs(d) < 1e-10)
        d = 1e-10;
      add(i, j, p, hit, (p - hit) * (1. / d), clearance + a.rad + b.rad - d);
    }
  }
  // Two thin polygons may cross even if no vertex is inside the other.
  // Only run this additional check once the distance test has passed.
  bool crosses() const {
    for (size_t i = locked; i < v.size(); i++) {
      if (expired())
        return true;
      const auto &a = v[i];
      if (a.rad)
        continue;
      for (size_t j = 0; j < i; j++) {
        const auto &b = v[j];
        if (b.rad || a.low.x > b.high.x || b.low.x > a.high.x ||
            a.low.y > b.high.y || b.low.y > a.high.y)
          continue;
        auto p = a.pts.back();
        for (auto q : a.pts) {
          auto u = b.pts.back();
          for (auto t : b.pts) {
            if (turn(q - p, u - p) * turn(q - p, t - p) < 0 &&
                turn(t - u, p - u) * turn(t - u, q - u) < 0)
              return true;
            u = t;
          }
          p = q;
        }
      }
    }
    return false;
  }
  // Recompute the contacts at the actual rotated poses. A sweep over the
  // x intervals avoids generating a dense all-pairs constraint matrix.
  template<class ContactFn>
  bool sweep(double pad, ContactFn contactFn) {
    constraints.clear();
    violation = total = 0;
    vector<int> indices;
    for (int i = 0; i < int(v.size()); i++) {
      auto &b = v[i];
      b.position();
      indices.push_back(i);
      for (auto p : b.pts) {
        if (p.x - b.rad < pad)
          add(i, -1, p, {}, Vector2{1, 0}, margin + b.rad - p.x);
        if (p.y - b.rad < pad)
          add(i, -1, p, {}, Vector2{0, 1}, margin + b.rad - p.y);
        if (len - p.x - b.rad < pad)
          add(i, -1, p, {}, Vector2{-1, 0}, margin + b.rad + p.x - len);
        if (width - p.y - b.rad < pad)
          add(i, -1, p, {}, Vector2{0, -1}, margin + b.rad + p.y - width);
      }
    }
    sort(indices.begin(), indices.end(),
         [&](int a, int b) { return v[a].low.x < v[b].low.x; });
    for (size_t l = 0; l < v.size(); l++) {
      if (expired() || constraints.size() > 500000)
        return false;
      int i = indices[l];
      for (size_t r = l + 1; r < v.size(); r++) {
        int j = indices[r];
        if (v[j].low.x > v[i].high.x + pad)
          break;
        if (v[j].low.y > v[i].high.y + pad || v[i].low.y > v[j].high.y + pad)
          continue;
        contactFn(i, j, pad);
        contactFn(j, i, pad);
        if (constraints.size() > 500000)
          return false;
      }
    }
    return true;
  }
  bool linearize(double pad) {
    return sweep(pad, [this](int i, int j, double range) {
      contact(i, j, range);
    });
  }
  // Squared positive parts of the linearized penetration depths. The gradient
  // is for half this sum. A soft penalty on large motions fades at full size.
  double energy(const Vec &u, Vec &g) {
    fill(g.begin(), g.end(), 0.);
    double val = 0;
    for (auto &e : constraints) {
      int i = e.i, j = e.j;
      double d = e.depth - e.x * u[i] - e.y * u[i + 1] - e.ra * u[i + 2];
      if (j >= 0)
        d += e.x * u[j] + e.y * u[j + 1] - e.rb * u[j + 2];
      if (d <= 0)
        continue;
      val += d * d;
      g[i] -= d * e.x;
      g[i + 1] -= d * e.y;
      g[i + 2] -= d * e.ra;
      if (j >= 0) {
        g[j] += d * e.x;
        g[j + 1] += d * e.y;
        g[j + 2] -= d * e.rb;
      }
    }
    if (weight > 0)
      for (size_t j = 3 * locked; j < u.size(); j++) {
        const double t = u[j] - ref[j];
        g[j] += weight * t;
        val += weight * t * t;
      }
    // A translation-only pass keeps the sampled orientation of every piece.
    if (!spin)
      for (size_t i = locked; i < v.size(); i++)
        g[3 * i + 2] = 0;
    fill(g.begin(), g.begin() + 3 * locked, 0.);
    return val;
  }
  // Newton steps on the same contact model. Only the contacts that overlap right now
  // carry curvature, so conjugate gradients on them cost a fraction of a full sweep.
  void newton(int outer, int inner, double strain, double strainY, double damp) {
    const int size = 3 * v.size();
    Vec u(size), g(size), trial(size), gt(size), dir(size), r(size), z(size), q(size), diag(size);
    for (int i = locked; i < (int)v.size(); i++) {
      u[3 * i] = -strain * v[i].c.x;
      u[3 * i + 1] = -strainY * v[i].c.y;
    }
    ref = u;
    double val = energy(u, g);
    vector<Contact> act;
    int slow = 0;
    for (int it = 0; it < outer && val > 1e-7 && !expired(); ++it) {
      act.clear();
      std::fill(diag.begin(), diag.end(), weight + damp);
      for (auto &e : constraints) {
        int i = e.i, j = e.j;
        double d = e.depth - e.x * u[i] - e.y * u[i + 1] - e.ra * u[i + 2];
        if (j >= 0)
          d += e.x * u[j] + e.y * u[j + 1] - e.rb * u[j + 2];
        if (d <= 0)
          continue;
        if (!spin)
          e.ra = e.rb = 0; // no torque, the direction must stay a pure shift
        act.push_back(e);
        diag[i] += e.x * e.x, diag[i + 1] += e.y * e.y, diag[i + 2] += e.ra * e.ra;
        if (j >= 0)
          diag[j] += e.x * e.x, diag[j + 1] += e.y * e.y, diag[j + 2] += e.rb * e.rb;
      }
      for (int k = 0; k < 3 * locked; ++k)
        diag[k] = 1e30;
      std::fill(dir.begin(), dir.end(), 0.);
      double rz = 0;
      for (int k = 0; k < size; ++k)
        r[k] = -g[k], z[k] = r[k] / diag[k], q[k] = z[k], rz += r[k] * z[k];
      const double stop = rz * 1e-4;
      Vec Aq(size);
      for (int c = 0; c < inner && rz > stop && rz > 0; ++c) {
        for (int k = 0; k < size; ++k)
          Aq[k] = (weight + damp) * q[k];
        for (auto &e : act) {
          int i = e.i, j = e.j;
          double t = e.x * q[i] + e.y * q[i + 1] + e.ra * q[i + 2];
          if (j >= 0)
            t -= e.x * q[j] + e.y * q[j + 1] - e.rb * q[j + 2];
          Aq[i] += t * e.x, Aq[i + 1] += t * e.y, Aq[i + 2] += t * e.ra;
          if (j >= 0)
            Aq[j] -= t * e.x, Aq[j + 1] -= t * e.y, Aq[j + 2] += t * e.rb;
        }
        for (int k = 0; k < 3 * locked; ++k)
          Aq[k] = 0;
        double qAq = dp(q, Aq);
        if (qAq <= 0)
          break;
        double alpha = rz / qAq, next = 0;
        for (int k = 0; k < size; ++k) {
          dir[k] += alpha * q[k];
          r[k] -= alpha * Aq[k];
          z[k] = r[k] / diag[k];
          next += r[k] * z[k];
        }
        double beta = next / rz;
        rz = next;
        for (int k = 0; k < size; ++k)
          q[k] = z[k] + beta * q[k];
      }
      double rate = 1, next = val;
      for (int ls = 0; ls < 12 && !expired(); ++ls) {
        for (int k = 0; k < size; ++k)
          trial[k] = u[k] + rate * dir[k];
        next = energy(trial, gt);
        if (next < val)
          break;
        rate *= .5;
      }
      if (next >= val)
        break;
      slow = next > val * .98 ? slow + 1 : 0;
      swap(u, trial);
      swap(g, gt);
      val = next;
      if (slow >= 3)
        break;
    }
    for (int i = locked; i < int(v.size()); i++) {
      v[i].c = v[i].c + Vector2{u[3 * i], u[3 * i + 1]};
      if (spin)
        v[i].a += u[3 * i + 2] / v[i].scale;
    }
  }
  // Limited-memory BFGS, with backtracking on the current contact model.
  // The first 3*locked coordinates have zero gradient and never move.
  void descend(int steps, double strain, double strainY = 0) {
    int size = 3 * v.size();
    Vec u(size), g(size), trial(size), gt(size), dir(size);
    for (int i = locked; i < (int)v.size(); i++) {
      u[3 * i] = -strain * v[i].c.x;
      u[3 * i + 1] = -strainY * v[i].c.y;
    }
    ref = u;
    double val = energy(u, g);
    constexpr int M = 7;
    vector<Vec> S(M, Vec(size)), Y(M, Vec(size));
    double alpha[M], rho[M];
    int t = 0;
    for (int it = 0; it < steps && val > 1e-7 && !expired(); it++) {
      dir = g;
      double scale = .1;
      int from = max(0, t - M);
      for (int h = t - 1; h >= from; --h) {
        int k = h % M;
        double c = alpha[k] = rho[k] * dp(S[k], dir);
        if (h == t - 1)
          scale = 1 / (rho[k] * dp(Y[k], Y[k]));
        for (int j = 0; j < size; j++)
          dir[j] -= c * Y[k][j];
      }
      for (auto &a : dir)
        a *= scale;
      for (int h = from; h < t; h++) {
        int k = h % M;
        double c = alpha[k] - rho[k] * dp(Y[k], dir);
        for (int j = 0; j < size; j++)
          dir[j] += c * S[k][j];
      }
      double rate = 1, next = val;
      for (int ls = 0; ls < 20 && !expired(); ls++) {
        for (int j = 0; j < size; j++)
          trial[j] = u[j] - rate * dir[j];
        next = energy(trial, gt);
        if (next < val)
          break;
        rate *= .5;
      }
      if (next >= val)
        break;
      int k = t % M;
      for (int j = 0; j < size; j++) {
        S[k][j] = trial[j] - u[j];
        Y[k][j] = gt[j] - g[j];
      }
      double curvature = dp(S[k], Y[k]);
      if (curvature < 1e-14)
        break;
      rho[k] = 1. / curvature;
      ++t;
      swap(u, trial);
      swap(g, gt);
      val = next;
    }
    for (int i = locked; i < int(v.size()); i++) {
      v[i].c = v[i].c + Vector2{u[3 * i], u[3 * i + 1]};
      if (spin)
        v[i].a += u[3 * i + 2] / v[i].scale;
    }
  }
};
// A trial can touch the walls before compaction. The additional margins
// below are only for the termination tolerance of the nonlinear iteration.
// Vertex distances alone can miss intersecting edges. As with all other
// passes, geometry.check must approve the complete exported layout.
// A negative goal keeps the sheet length. A partial construction passes a
// longer goal so the pass only has to shorten the current front.
bool relax(const vector<Shape> &shapes, Layout &layout, int locks, bool fine,
           double goal = -1, bool turn = true, int steps = -1,
           bool verify = false, double fitWidth = -1
#ifdef SEAMNEST_RESEARCH
           , vector<Contact> *jam = nullptr
#endif
           ) {
  if (goal < 0)
    goal = L - 2 * R;
  double length = layout.used - 2 * R;
  // A short layout can still overhang the temporary sheet across its width.
  // Measure the actual outline, including radii, before any early return.
  const double finalWidth = fitWidth > 0 ? fitWidth : W - 2 * R;
  double height = finalWidth;
  if (fitWidth > 0) {
    for (auto p : layout.poses) {
      if (expired())
        return false;
      Body body(shapes[p.id], p);
      body.position();
      height = max(height, body.high.y);
    }
    length = max(goal, length);
  }
  if (length <= goal && height <= finalWidth && verify) {
    // A layout that already fits still has to pass the exact contact model.
    Squeeze a;
    a.locked = locks;
    a.spin = turn;
    a.width = finalWidth;
    a.clearance = 2 * R + .025;
    a.margin = .035;
    a.len = goal;
    a.v.reserve(layout.poses.size());
    for (auto p : layout.poses)
      a.v.emplace_back(shapes[p.id], p);
    if (!a.linearize(a.clearance + 1.))
      return false;
    return a.violation < .02 && !a.crosses();
  }
  if (length <= goal && height <= finalWidth)
    return true;
  Squeeze a;
  a.locked = locks;
  a.spin = turn;
  a.clearance = 2 * R + .025;
  a.margin = .035;
  a.v.reserve(layout.poses.size());
  for (auto p : layout.poses)
    a.v.emplace_back(shapes[p.id], p);
  double bestLoss = inf;
  int stalled = 0;
  for (int i = 0; i < 50 && !expired(); i++) {
    a.len = max(goal, length * (fine ? .995 : .993));
    a.width = max(finalWidth, height * .990);
    const bool atTarget = a.len == goal && a.width == finalWidth;
    if (!a.linearize(max(a.clearance + 1., i < 2 ? 20. : 10.)))
      return false;
    if (atTarget && a.violation < .02) {
      if (a.crosses())
        return false;
      layout.used = 0;
      for (int j = 0; j < (int)a.v.size(); j++) {
        const auto &b = a.v[j];
        layout.used = max(layout.used, b.high.x + 2 * R);
        if (j < locks)
          continue;
        auto p = b.c - b.rotate(b.off);
        layout.poses[j] = {b.id, b.a, p.x, p.y};
      }
      return true;
    }
    if (atTarget) {
      if (a.total < bestLoss * .95) {
#ifdef SEAMNEST_RESEARCH
        if (jam)
          *jam = a.constraints;
#endif
        bestLoss = a.total;
        stalled = 0;
      } else
        stalled++;
      // Prefer a fresh topology to spending the entire budget in a jam.
      if (stalled >= (fine ? 8 : 5) || (a.total > 1100 && length == goal))
        break;
    }
    a.weight = (length > goal || height > finalWidth) ? .003 : 0;
    a.descend(steps < 0 ? (fine ? 130 : 110) : steps,
              1 - a.len / length, 1 - a.width / height);
    height = a.width;
    length = a.len;
  }
  return false;
}
bool squeeze(const vector<Shape> &shapes, Layout &layout, int locks,
             bool fine) {
  return relax(shapes, layout, locks, fine, -1, !ONE);
}
} // namespace compaction
