set -e
cd ~/seamnest
cp /mnt/d/IU/local/research/exp/lanes.hpp /mnt/d/IU/local/research/exp/laneplan.hpp engine/
grep -q laneplan.hpp engine/nest.cpp || sed -i 's/#include "lanes.hpp"/#include "laneplan.hpp"\n#include "lanes.hpp"/' engine/nest.cpp
grep -q '"lanes.hpp"' engine/nest.cpp || sed -i 's/#include "weave.hpp"/#include "weave.hpp"\n#include "lanes.hpp"/; s/^    if (mode == 36 || mode == 37 || mode == 38)$/    if (mode == 40)\n      return lower <= upper ? laneDrafts(lower, rounds) : Layout{};\n    if (mode == 36 || mode == 37 || mode == 38)/' engine/nest.cpp
grep -q '<map>' engine/nest.cpp || sed -i 's/#include <limits>/#include <limits>\n#include <map>\n#include <tuple>/' engine/nest.cpp
sed -i 's/Layout untangle(RepairFit \&opt, Layout \&sol, double best, int steps = 180) {/Layout untangle(RepairFit \&opt, Layout \&sol, double best, int steps = 180,\n                unsigned shake = 731) {/; s/mt19937 randoms{731};/mt19937 randoms{shake};/' engine/relocate.hpp
.venv/bin/python - <<'P'
from pathlib import Path
f = Path("engine/relocate.hpp"); s = f.read_text()
if "denseShapes" not in s:
    s = s.replace("RepairFit startFit(const Layout &pl) {", """// Contacts are measured at vertices. A long thin strip can lie across another piece
// with all of its corners outside, so the loss would read zero. Add collinear points
// on the long edges of thin types. The outline itself does not change.
vector<Shape> denseShapes;
void densify() {
  denseShapes = shapes;
  auto thickness = [](const Shape &s) {
    double around = 0;
    Point p = s.v.back();
    for (auto q : s.v) {
      around += hypot(q.x - p.x, q.y - p.y);
      p = q;
    }
    return 2 * s.area / around;
  };
  double thin = inf;
  for (auto &s : shapes)
    if (s.v.size() > 2)
      thin = min(thin, thickness(s));
  for (auto &s : denseShapes) {
    if (s.v.size() < 3 || thickness(s) > 45)
      continue;
    double step = max(9., .8 * thin), around = 0;
    Point p = s.v.back();
    for (auto q : s.v) {
      around += hypot(q.x - p.x, q.y - p.y);
      p = q;
    }
    step = max(step, around / 80);
    vector<Point> fine;
    p = s.v.back();
    for (auto q : s.v) {
      int parts = max(1, int(ceil(hypot(q.x - p.x, q.y - p.y) / step)));
      for (int k = 1; k < parts; ++k)
        fine.push_back({p.x + (q.x - p.x) * k / parts, p.y + (q.y - p.y) * k / parts});
      fine.push_back(q);
      p = q;
    }
    s.v = std::move(fine);
  }
}
RepairFit startFit(const Layout &pl) {
  auto &source = denseShapes.empty() ? shapes : denseShapes;""", 1)
    s = s.replace("  for (auto p : pl.poses)\n    a.v.emplace_back(shapes[p.id], p);\n  return a;", "  for (auto p : pl.poses)\n    a.v.emplace_back(source[p.id], p);\n  return a;", 1)
    assert "source[p.id]" in s
    f.write_text(s)
P
grep -q '<fstream>' engine/nest.cpp || sed -i 's/#include <iomanip>/#include <fstream>\n#include <iomanip>/' engine/nest.cpp
grep -q SEAMNEST_DENSE engine/nest.cpp || sed -i '0,/^  void prepare() {$/s//  void prepare() {\n    if (getenv("SEAMNEST_DENSE"))\n      densify();/' engine/nest.cpp
g++ -std=c++17 -O3 -ffast-math -Wall -Wextra engine/nest.cpp -o .cache/nest-new && mv .cache/nest-new ${OUT:-.cache/nest}
git diff --stat
