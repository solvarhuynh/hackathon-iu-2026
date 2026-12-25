// Local repair (engine/patch.hpp) on a loose draft: it has to get shorter, keep every piece,
// never let two pieces share a strip, and give the last complete state back on demand.
#define main nest_main
#include "../engine/nest.cpp"
#undef main

int fail(const char *why) {
  cerr << why << "\n";
  return 1;
}

int main() {
  L = 3001, W = 1001, R = .5, H = 251, dy = W / H;
  deadline = Clock::now() + chrono::seconds(60);
  Solver s;
  s.shapes.resize(2);
  s.shapes[0].v = {{0, 0}, {240, 0}, {240, 90}, {90, 90}, {90, 260}, {0, 260}};
  s.shapes[1].v = {{0, 0}, {120, 0}, {60, 100}};
  const double area[]{240 * 90 + 90 * 170, 6000};
  for (int i = 0; i < 2; ++i)
    s.shapes[i].area = area[i], s.shapes[i].count = 1;
  s.mode = 23;
  s.targetOnly = true;
  s.prepare();
  s.densify();
  Solver::LaneSearch z{s, 12};
  z.extra.resize(2);

  // The outline the engine itself uses for a rotation.
  auto outline = [&](int id, double a) -> const Profile & {
    for (auto &q : s.singles[id])
      if (abs(q.p.a - a) < 1e-9)
        return q.p;
    throw runtime_error("unknown rotation");
  };

  // Four columns of three pairs with wide gaps.
  Solver::Branch draft;
  for (int i = 0; i < 24; ++i) {
    const int id = i % 2, pair = i / 2;
    const Profile &f = outline(id, 0);
    draft.plan.poses.push_back({id, 0, (pair / 3) * 460. + 280 * id + f.x - R, (pair % 3) * 80 * dy + f.y - R});
  }

  const Solver::Patch::Stock stock(z, z.slack);
  Solver::Patch patch(z, stock, draft, 7);
  const double before = patch.wall + Solver::Patch::advance;
  int wins = 0;
  double low = before;
  for (int k = 0; k < 8000; ++k)
    if (patch.work(1)) {
      if (patch.outside() != 0)
        return fail("a win with a piece outside");
      if (patch.far() > low - Solver::Patch::advance + 1e-3)
        return fail("a win that is not shorter");
      low = patch.far(), ++wins;
      const auto b = patch.branch(12);
      vector<int> count(2);
      vector<vector<pair<double, double>>> rows(H);
      for (auto &p : b.plan.poses) {
        ++count[p.id];
        const Profile &f = outline(p.id, p.a);
        const int row = int(lround((p.y + R - f.y) / dy));
        if (row < 0 || row + f.size() > H || p.x + R - f.x < -1e-6)
          return fail("a piece beyond the cloth");
        for (int j = 0; j < f.size(); ++j)
          rows[row + j].push_back({p.x + R - f.x + f.l[j], p.x + R - f.x + f.r[j]});
      }
      if (count != vector<int>{12, 12})
        return fail("a piece was lost");
      for (auto &r : rows) {
        sort(r.begin(), r.end());
        for (size_t i = 1; i < r.size(); ++i)
          if (r[i].first < r[i - 1].second - 1e-3)
            return fail("two pieces overlap");
      }
      patch.begin();
    }
  if (wins < 5)
    return fail("the draft did not get shorter");
  patch.restore();
  if (patch.outside() != 0 || abs(patch.far() - low) > 1e-9)
    return fail("the last complete state is lost");
  cout << before << " " << low << " " << wins << "\n";
}
