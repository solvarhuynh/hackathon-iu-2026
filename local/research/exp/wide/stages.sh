# stages.sh BINARY SECONDS FROM TO [ENV=VAL ...] : mean length after each stage of the lane search
cd ~/seam-next; B=$1; S=$2; A=$3; Z=$4; shift 4
bash run/probe.sh $B $S $A $Z STAGE SEAMNEST_LANE_DEBUG=1 "$@" > run/stage.txt
.venv/bin/python - <<'P'
import collections
R = collections.defaultdict(dict)
for l in open("run/stage.txt"):
    q = l.split(); d = R[q[0]]; s = q[2]
    d[s] = float(q[3])
    for a, b in zip(q[4::2], q[5::2]): d[s + "." + a] = float(b)
keys = ["plan", "tuned", "tuned.front", "tuned.top", "tuned.laid", "tuned.leftLarge", "tuned.leftSmall", "first", "first.builds", "first.t", "draft"]
g = [f for f in R if all(k in R[f] for k in keys) and R[f]["plan"] > 0 and R[f]["draft"] < 7000]
print(len(R), "sheets,", len(g), "without a layout and with all stages"); print("  ".join(f"{k} {sum(R[f][k] for f in g)/len(g):.0f}" for k in keys))
P
