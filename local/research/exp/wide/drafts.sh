# drafts.sh BINARY SECONDS FROM TO CONF... : real drafts per setting, paired with the first one. A solved sheet counts as 6000 mm.
cd ~/seam-next; B=$1; S=$2; A=$3; Z=$4; shift 4; i=0
for c in "$@"; do bash run/probe.sh $B $S $A $Z "STAGE draft\|kinds t" SEAMNEST_LANE_DEBUG=1 $(echo $c | tr , " ") > run/dr-$i.txt; echo "$c" > run/dr-$i.name; i=$((i+1)); done
.venv/bin/python - $i <<'P'
import sys, math
R = []
for i in range(int(sys.argv[1])):
    d = {}
    for l in open(f"run/dr-{i}.txt"):
        q = l.split(); d.setdefault(q[0], 6000.)
        if "draft" in q: d[q[0]] = min(6500., float(q[-1]))
    R.append((open(f"run/dr-{i}.name").read().strip(), d))
b = R[0][1]
for n, d in R:
    q = sorted(d.keys() & b.keys()); x = [d[f] - b[f] for f in q]; m = sum(x) / len(x); sd = math.sqrt(sum((v - m) ** 2 for v in x) / len(x) / len(x))
    print(f"{n:30s} solved {sum(v == 6000 for v in d.values())}/{len(d)}  under 6100: {sum(v < 6100 for v in d.values())}  mean {sum(d.values())/len(d):.1f}  change {m:+.1f} +- {sd:.1f}  shorter {sum(v < -1 for v in x)} longer {sum(v > 1 for v in x)}")
P
