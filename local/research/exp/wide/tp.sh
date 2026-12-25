# tp.sh LIST SEEDS "NAME BIN ENV=VAL,.." .. : best plan by outlines per setting (section plan, tuned plan, floor plan), paired with the first. No drafts, about 15 s per run
L=$1; K=$2; shift 2; cd ~/seam-next/run/wt; D=~/seam-next/run/tp; mkdir -p $D
cat > $D/one.py <<'P'
import json, os, pathlib, subprocess, sys
sys.path.insert(0, ".")
from engine import core
from engine.geometry import Problem
name, b, env, q, n, s = sys.argv[1:]; p = Problem(json.loads(pathlib.Path(f"data/iu/train/{q}.json").read_text()))
t = core.encode(p, 40, 1.0, 4.0, (), int(s), 40.0, (), int(n))[0]
e = dict(os.environ, TUNE_ONLY="1", **dict(x.split("=") for x in env.split(",") if "=" in x))
for l in subprocess.run([str(pathlib.Path.home() / "seam-next/.cache" / b)], input=t, capture_output=True, text=True, env=e).stderr.split("\n"):
    if l.startswith("PLAN "): print(name, q, s, l)
P
for c in "$@"; do set -- $c; for s in $(seq 1 $K); do tr -d '\r' < $L | while read q n; do echo $1 $2 ${3:--} $q $n $s; done; done; done | shuf --random-source=<(yes) | xargs -P 15 -L 1 .venv/bin/python $D/one.py > $D/out
.venv/bin/python - "$D/out" <<'P'
import sys, collections, math
R = collections.defaultdict(dict)
for l in open(sys.argv[1]): c, q, s, _, a, b, f, k, t = l.split(); R[c][q, s] = [float(a), float(b), float(f), min(float(b), float(f)), float(k), float(t)]
o = sorted(R, key=lambda c: c != "base"); b = R[o[0]]
for c in o:
    k = R[c].keys() & b.keys(); out = f"{c:10s} {len(k)} runs"
    for j, n in enumerate(("sections", "tuned", "floor", "best")):
        d = [R[c][x][j] - b[x][j] for x in k if max(R[c][x][j], b[x][j]) < 1e6 and min(R[c][x][j], b[x][j]) > 0]; m = sum(d) / max(1, len(d)); out += f"  {n} {m:+.1f} +- {math.sqrt(sum((x - m) ** 2 for x in d)) / max(1, len(d)):.1f}"
    print(out, " kinds %.0f time %.1f" % tuple(sum(v[j] for v in R[c].values()) / len(R[c]) for j in (4, 5)))
P
