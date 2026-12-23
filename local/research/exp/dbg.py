import sys, json, math
sys.path.insert(0, "/mnt/d/IU/local/research/exp")
from lane_plan import *
name, N0 = sys.argv[1], int(sys.argv[2]); p = Problem(json.loads((TRAIN / f"{name}.json").read_text())); L = pool(name)
seqs, ln = drafts(p, L, N0 + 1, count=6, tmax=6)
q = [x["quantity"] * (N0 + 1) for x in p.ps]
for k, s in enumerate(seqs[:3]):
    cnt = [0] * len(q); pl = []
    for x, i, a, y in s:
        if i < 0: continue
        cnt[i] += 1; c, t = math.cos(a), math.sin(a); v = [(X * c - Y * t, X * t + Y * c) for X, Y in p.ps[i]["vertices"]]; mx, my = min(z[0] for z in v), min(z[1] for z in v)
        pl.append(dict(piece_id=str(i).zfill(2), vertices=[[X - mx + x, Y - my + y] for X, Y in v]))
    json.dump({"placements": pl}, open(f"/mnt/d/IU/local/research/exp/img/plan{k}.json", "w"))
    print(k, "missing", {i: (q[i] - cnt[i], round(p.areas[i])) for i in range(len(q)) if q[i] > cnt[i]}, "right edge", round(max(max(v[0] for v in b["vertices"]) for b in pl)))
plan, used, err = run(p, N0 + 1, seqs, 10, debug=True); print(err[:1500])
