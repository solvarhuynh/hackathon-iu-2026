"""Compile debug output out of the contest build and register the new sources."""
from pathlib import Path
P = Path(r"D:/IU/local/research/port")

def edit(name, pairs):
    f = P / name; s = f.read_bytes().decode().replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (name, s.count(a), a[:70])
        s = s.replace(a, b)
    f.write_bytes(s.encode())

edit("engine/lanes.hpp", [
 ("""#include""", """#include""") ] if False else [
 ("""  const bool debug = getenv("SEAMNEST_LANE_DEBUG");
""", """#ifdef SEAMNEST_RESEARCH
  const bool debug = getenv("SEAMNEST_LANE_DEBUG");
#else
  constexpr bool debug = false;
#endif
"""),
 ("""    if (const char *path = getenv("SEAMNEST_LANE_DUMP"); path && it->loss < .05) {
      ofstream file(path + to_string(int(1)));
      file << setprecision(12);
      for (auto &b : it->fit.v) {
        auto p = b.c - b.rotate(b.off);
        file << b.id << " " << b.a << " " << p.x << " " << p.y << "\\n";
      }
    }
""", ""),
 ("""      if (const char *path = getenv("SEAMNEST_LANE_DUMP")) {
        ofstream file(path + to_string(int(d.used * 10)));
        file << setprecision(12);
        for (auto &b : v.poses)
          file << b.id << " " << b.a << " " << b.x << " " << b.y << "\\n";
      }
""", ""),
 ("""    int pick = r < int(found.size()) && r < 60 ? r : min(int(found.size()) - 1, int(-6. * log((rng() % 9999 + 1) / 1e4)));
""", """    int pick = r;
    if (r >= min(60, int(found.size())))
      pick = min(int(found.size()) - 1, int(-6. * log((rng() % 9999 + 1) / 1e4)));
"""),
])
edit("engine/nest.cpp", [
 ("#include <fstream>\n", ""),
 ("#include <map>\n#include <tuple>\n#include <memory>\n", "#include <map>\n#include <memory>\n"),
 ("""    if (getenv("SEAMNEST_DENSE"))
      densify();
""", ""),
])
s = (P / "engine/nest.cpp").read_text(encoding="utf-8")
print([l for l in s.split("\n") if l.startswith("#include")])
edit("scripts/run.mjs", [
 ("""    "engine/weave.hpp",
""", """    "engine/weave.hpp",
    "engine/laneplan.hpp",
    "engine/lanes.hpp",
"""),
 ("""      process.env.SEAMNEST_SPRINT ??= "1";
""", """      process.env.SEAMNEST_SPRINT ??= "1";
      process.env.SEAMNEST_LANES ??= "auto";
"""),
])
edit("deploy/modal_app.py", [
 ("""    "weave.hpp",
""", """    "weave.hpp",
    "laneplan.hpp",
    "lanes.hpp",
"""),
 ("""    "engine/core.py",
""", """    "engine/core.py",
    "engine/race.py",
"""),
])
