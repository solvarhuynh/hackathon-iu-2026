# one.sh <bin tag> <sec> <seed> name:target ...  prints full debug log per sheet, in parallel
cd ~/seamnest; B=$1; S=$2; SEED=$3; shift 3; mkdir -p .cache/one
cat > .cache/one/in.py <<'P'
import sys, json; sys.path.insert(0, "/home/solvarh/seamnest")
from engine import core; from engine.geometry import TRAIN, Problem
n, t, s, seed = sys.argv[1:]; p = Problem(json.loads((TRAIN / f"set_{n}.json").read_text())); print(core.encode(p, 40, 1.0, 2.0, (), int(seed), int(s), (), int(t))[0], end="")
P
for t in "$@"; do n=${t%%:*}; k=${t##*:}; (.venv/bin/python .cache/one/in.py $n $k $S $SEED > .cache/one/$n.in; SEAMNEST_LANE_DEBUG=1 .cache/nest-$B < .cache/one/$n.in > .cache/one/$n.out 2> .cache/one/$n.err; { echo "== $n -> $k: $(head -1 .cache/one/$n.out)"; tail -${TAIL:-9} .cache/one/$n.err; } > .cache/one/$n.txt) & done; wait
for t in "$@"; do cat .cache/one/${t%%:*}.txt; done
