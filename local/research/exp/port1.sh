cd ~/seam-base
cp ~/seamnest/engine/{lanes.hpp,laneplan.hpp,race.py} engine/
cp ~/seamnest/engine/{nest.cpp,relocate.hpp} engine/
cp ~/seamnest/tests/test_lanes.py tests/
~/seamnest/.venv/bin/python - <<'P'
from pathlib import Path
s = Path.home().joinpath("seamnest/engine/core.py").read_text().split("\n")
s = [x for x in s if "SEAMNEST_STEP_SCALE" not in x]
a = next(i for i, x in enumerate(s) if "# Research option: after the whole schedule" in x)
b = next(i for i, x in enumerate(s) if i > a and "# Repetition with the same seed and target" in x)
c = next(i for i, x in enumerate(s) if i > b and "# The schedule usually ends early" in x)
body = [x[4:] if x.startswith("            ") else x for x in s[b:c]]
Path("engine/core.py").write_text("\n".join(s[:a] + body + s[c:]))
P
R=~/seamnest/.venv/bin/ruff
$R format engine/core.py engine/race.py tests/test_lanes.py; $R check engine tests
git diff -w --stat; git diff -w engine/core.py engine/relocate.hpp
cat engine/race.py | sed -n 28,100p
tail -2 ~/seamnest/.cache/race152.log | cut -c1-120; wc -l ~/seamnest/.cache/race152.log
