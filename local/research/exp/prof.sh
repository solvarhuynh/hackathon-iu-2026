cd ~/seamnest; mkdir -p .cache/prof; cd .cache/prof
g++ -std=c++17 -O2 -ffast-math -pg -fno-inline-functions ../../engine/nest.cpp -o nest-pg 2>/dev/null
cat > in.py <<'P'
import sys, json; sys.path.insert(0, "/home/solvarh/seamnest")
from engine import core; from engine.geometry import TRAIN, Problem
p = Problem(json.loads((TRAIN / f"{sys.argv[1]}.json").read_text())); open("in-%s.txt" % sys.argv[1], "w").write(core.encode(p, 40, 1.0, 2.0, (), 1, 15, (), int(sys.argv[2]))[0]); print(sys.argv[1], p.m, [(q["quantity"], round(a), len(q["vertices"])) for q, a in zip(p.ps, p.areas)])
P
for t in "set_000589 31" "set_000709 30"; do set -- $t
 (cd ~/seamnest && cd .cache/prof && ../../.venv/bin/python in.py $1 $2 && mkdir -p d-$1 && cd d-$1 && SEAMNEST_LANE_DEBUG=1 ../nest-pg < ../in-$1.txt 2>&1 | grep -E "^(plan|start|eval)" ; gprof ../nest-pg gmon.out 2>/dev/null | head -14 | cut -c1-150) &
done; wait
