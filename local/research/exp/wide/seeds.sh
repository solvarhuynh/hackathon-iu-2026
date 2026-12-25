# seeds.sh SECONDS SEEDS "BIN BIN.." SHEET:TARGET .. : how often each engine reaches the target, one core per run
S=$1; K=$2; B=$3; shift 3; cd ~/seam-next/run/wt; D=~/seam-next/run/seeds; rm -rf $D; mkdir -p $D
cat > $D/one.py <<'P'
import json, pathlib, subprocess, sys, time
sys.path.insert(0, ".")
from engine import core
from engine.geometry import Problem
b, q, n, s, sec = sys.argv[1:]; p = Problem(json.loads(pathlib.Path(f"data/iu/train/{q}.json").read_text()))
t = core.encode(p, 40, 1.0, 4.0, (), int(s), float(sec), (), int(n))[0]; a = time.time()
o = subprocess.run([str(pathlib.Path.home() / "seam-next/.cache" / b)], input=t, capture_output=True, text=True).stdout.split("\n")[0].split()
print(b, q, s, "ok" if int(o[0]) >= int(n) else "no", o[1] if int(o[0]) < int(n) else "-", round(time.time() - a, 1))
P
for x in "$@"; do for s in $(seq 1 $K); do for b in $B; do echo $b ${x%:*} ${x#*:} $s $S; done; done; done | xargs -P 14 -L 1 .venv/bin/python $D/one.py | sort > $D/out
awk '{k=$1" "$2; t[k]++; if($4=="ok"){w[k]++; z[k]+=$6} else {l[k]+=$5; m[k]++}} END{for(k in t) printf "%s solved %d/%d mean time %.0f  other drafts %.0f mm\n", k, w[k], t[k], w[k]?z[k]/w[k]:0, m[k]?l[k]/m[k]:0}' $D/out | sort -k2
