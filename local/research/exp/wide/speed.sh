# speed.sh old new : time the exact repair on fixed inputs (mode 32, fixed seed, 25 s cap)
cd ~/seam-next
.venv/bin/python - <<'P'
import json
from pathlib import Path
from engine import core
from engine.geometry import Problem
for f,n in (("set_000902",15),("set_000117",18),("set_000317",33)):
    p=Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text()))
    Path(f"run/r-{f}.txt").write_text(core.encode(p,32,1.0,2.4,(),2,25.0,(),n)[0])
P
one() { s=$(date +%s%N); .cache/$2 < run/r-$1.txt > run/o-$2-$1.txt; e=$(date +%s%N); echo $1 $2 $(( (e-s)/1000000 )) ms, $(head -1 run/o-$2-$1.txt); }
for f in set_000902 set_000117 set_000317; do for b in $*; do one $f $b & done; done; wait
