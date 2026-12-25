cd ~/seam-next
one() { f=$1; n=$2
 .venv/bin/python - $f $n > /tmp/in-$f.txt <<'P'
import sys,json
from pathlib import Path
from engine import core
from engine.geometry import Problem
f,n=sys.argv[1:]; p=Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text()))
print(core.encode(p,40,1.0,2.0,(),1,14.0,(),int(n))[0])
P
 SEAMNEST_LANE_DEBUG=1 .cache/nest-d < /tmp/in-$f.txt 2>&1 >/dev/null | awk -v f=$f '/^LP/{lp=$2;sm=$4} /^plan kinds/{k=$3;c=$7} /^floor plans/{fl=$5} /^start/{st=$5} /best/{b=$NF} END{printf "%s LP %.0f small %.0f | section plan %.0f floor %.0f | first draft %.0f best %.0f\n",f,lp,sm,c,fl,st,b}'
}
export -f one
xargs -P 8 -n 2 bash -c 'one $0 $1' < <(head -32 /mnt/d/IU/local/research/exp/wide/all.txt) | sort
