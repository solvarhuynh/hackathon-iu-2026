# plans.sh BINARY SHEETS CONF... : best section plan per setting, paired with the first setting. CONF is ENV=VAL[,ENV=VAL]
cd ~/seam-next; B=$1; N=$2; shift 2; i=0
for c in "$@"; do bash run/probe.sh $B 40 1 $N "plan ${WHAT:-kinds}\|kinds t" SEAMNEST_LANE_DEBUG=1 ${STOP:-PLAN_ONLY}=1 $(echo $c | tr , " ") > run/plan-$i.txt; echo "$c" > run/plan-$i.name; i=$((i+1)); done
.venv/bin/python - $i <<'P'
import sys
R = []
for i in range(int(sys.argv[1])):
    d = {}; k = []
    for l in open(f"run/plan-{i}.txt"):
        q = l.split()
        if "best" in q: d[q[0]] = (float(q[q.index("best")+1]), float(q[-1]))
        elif q[1] == "kinds": k.append(float(q[3]))
    R.append((open(f"run/plan-{i}.name").read().strip(), d, k))
b = R[0][1]
for n, d, k in R:
    q = [f for f in d if d[f][0] > 0 and b.get(f, (0,))[0] > 0]; x = [d[f][0] - b[f][0] for f in q]
    print(f"{n:28s} plans {sum(v[0] > 0 for v in d.values())}/{len(d)}  change {sum(x)/len(x):+7.1f} mm  shorter {sum(v < -1 for v in x)} longer {sum(v > 1 for v in x)}  kinds {sum(k)/len(k):.2f} s  planner {sum(v[1] for v in d.values())/len(d):.2f} s")
P
