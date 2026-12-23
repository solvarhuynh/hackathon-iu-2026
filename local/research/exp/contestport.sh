# contest48.sh <out> <files parallel> <lane workers> <offset> <count>   full 110 s contest solver
cd ~/seam-base
~/seamnest/.venv/bin/python /mnt/d/IU/local/research/exp/exp_run.py --out .cache/$1 --offset $4 --count $5 --workers $2 --env SEAMNEST_LANES=$3 > .cache/$1.log 2>&1
tail -1 .cache/$1.log | cut -c1-60
~/seamnest/.venv/bin/python - $1 <<'P'
import csv, json, sys
ref = {r["file"]: r for r in csv.DictReader(open("models/benchmarks/grid-110.csv"))}; up = same = down = 0; a = b = 0; g = []; sec = []
for l in open(f".cache/{sys.argv[1]}.log"):
    if l[0] != "{": continue
    r = json.loads(l); m = int(ref[r["file"]]["n"]); a += m * r["area"] / 9e6; b += r["n"] * r["area"] / 9e6; sec.append(r["seconds"])
    up += r["n"] > m; down += r["n"] < m; same += r["n"] == m
    if r["n"] != m: g.append((r["file"][-3:], m, r["n"]))
n = len(sec); print(f"files {n} M1 {a/n:.4%} now {b/n:.4%} up {up} same {same} down {down} max s {max(sec)}"); print(g)
P
