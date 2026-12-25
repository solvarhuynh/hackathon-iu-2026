# dr.sh LIST SECONDS SEEDS "NAME BIN ENV=VAL,.." .. : draft length per setting on this machine, paired with the first one
L=$1; S=$2; K=$3; shift 3; cd ~/seam-next/run/wt; D=~/seam-next/run/dr; mkdir -p $D
cat > $D/one.py <<'P'
import json, os, pathlib, subprocess, sys
sys.path.insert(0, ".")
from engine import core
from engine.geometry import Problem
name, b, env, q, n, s, sec = sys.argv[1:]; p = Problem(json.loads(pathlib.Path(f"data/iu/train/{q}.json").read_text()))
t = core.encode(p, 40, 1.0, 4.0, (), int(s), float(sec), (), int(n))[0]
e = dict(os.environ, SEAMNEST_LANE_DEBUG="1", **dict(x.split("=") for x in env.split(",") if "=" in x))
r = subprocess.run([str(pathlib.Path.home() / "seam-next/.cache" / b)], input=t, capture_output=True, text=True, env=e); o = r.stdout.split("\n")[0].split()
best = [float(l.split()[-1]) for l in r.stderr.split("\n") if l.startswith("evals ")]
print(name, q, s, int(int(o[0]) >= int(n)), min(best[-1], 6600) if best else 6600)
P
for c in "$@"; do set -- $c; for s in $(seq 1 $K); do tr -d '\r' < $L | while read q n; do echo $1 $2 ${3:--} $q $n $s $S; done; done; done | shuf --random-source=<(yes) | xargs -P 15 -L 1 .venv/bin/python $D/one.py > $D/out
.venv/bin/python - "$D/out" "$1" <<'P'
import sys, collections, math
R = collections.defaultdict(dict)
for l in open(sys.argv[1]): c, q, s, ok, u = l.split(); R[c][q, s] = (int(ok), float(u))
o = sorted(R, key=lambda c: c != "base"); b = R[o[0]]
k = [x for x in b if all(x in R[c] and not R[c][x][0] for c in o)]
for c in o:
    d = [R[c][x][1] - b[x][1] for x in k]; m = sum(d) / max(1, len(d)); sd = math.sqrt(sum((x - m) ** 2 for x in d)) / max(1, len(d))
    print(f"{c:12s} solved {sum(v[0] for v in R[c].values())}/{len(R[c])}  draft on {len(k)} runs unsolved by all {sum(R[c][x][1] for x in k)/max(1,len(k)):.1f}  change {m:+.1f} +- {sd:.1f}")
P
