# big.sh LIST SECONDS SEEDS "NAME BIN ENV=VAL,.." .. : solved sheets and draft length per setting, paired with the first setting
L=$1; S=$2; K=$3; shift 3; cd ~/seam-next/run/wt; D=~/seam-next/run/big; mkdir -p $D
cat > $D/one.py <<'P'
import json, os, pathlib, subprocess, sys, time
sys.path.insert(0, ".")
from engine import core
from engine.geometry import Problem
name, b, env, q, n, s, sec = sys.argv[1:]; p = Problem(json.loads(pathlib.Path(f"data/iu/train/{q}.json").read_text()))
t = core.encode(p, 40, 1.0, 4.0, (), int(s), float(sec), (), int(n))[0]; a = time.time()
e = dict(os.environ, **dict(x.split("=") for x in env.split(",") if "=" in x))
o = subprocess.run([str(pathlib.Path.home() / "seam-next/.cache" / b)], input=t, capture_output=True, text=True, env=e).stdout.split("\n")[0].split()
ok = int(o[0]) >= int(n); print(name, q, s, int(ok), 6000. if ok else min(6600., float(o[1]) or 6600.), round(time.time() - a, 1))
P
for c in "$@"; do set -- $c; for s in $(seq 1 $K); do tr -d '\r' < $L | while read q n; do echo $1 $2 ${3:--} $q $n $s $S; done; done; done | shuf --random-source=<(yes) | xargs -P 15 -L 1 .venv/bin/python $D/one.py > $D/out
.venv/bin/python - "$D/out" <<'P'
import sys, collections, math
R = collections.defaultdict(dict)
for l in open(sys.argv[1]): c, q, s, ok, u, t = l.split(); R[c][q, s] = (int(ok), float(u))
o = [l for l in R]; o.sort(key=lambda c: c != "base"); b = R[o[0]]
for c in o:
    r = R[c]; k = r.keys() & b.keys(); d = [r[x][1] - b[x][1] for x in k]; m = sum(d) / len(d); sd = math.sqrt(sum((x - m) ** 2 for x in d)) / len(d)
    print(f"{c:10s} runs {sum(x[0] for x in r.values())}/{len(r)} sheets {len({q for (q, s), x in r.items() if x[0]})} mean {sum(x[1] for x in r.values())/len(r):.1f} change {m:+.1f} +- {sd:.1f}")
P
