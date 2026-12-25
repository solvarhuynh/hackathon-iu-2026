"""left.py [LIMIT] : sheets of the confirmation half whose next kit needs at most LIMIT percent and is still missing"""
import json, math, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon
R = Path("local/research/results"); lim = float(sys.argv[1]) if len(sys.argv) > 1 else 88.5
rows = lambda f, v: {r["file"]: r for r in map(json.loads, open(R / f)) if r["ver"] == v}
new = rows("2026-12-24-khop-moi-noi/full-train.jsonl", "new"); edge = rows("2026-12-25-mep-lan/full-1000.jsonl", "edge")
up = [q for q in edge if q in new and edge[q]["n"] > new[q]["n"]]; dn = [q for q in edge if q in new and edge[q]["n"] < new[q]["n"]]
print("up", len(up), "down", dn, "kits", sum(edge[q]["n"] - new[q]["n"] for q in edge if q in new))
o = []
for q, r in edge.items():
    nxt = (r["n"] + 1) * r["area"] / 9e4
    if nxt > lim: continue
    d = json.loads(Path(f"data/iu/train/{q}.json").read_text()); ps = d.get("pieces") or d["items"]; s = []
    for p in ps:
        g = Polygon(p["vertices"]) if p.get("vertices") else None
        if g is None: continue
        s.append((g.area * p.get("quantity", 1) / r["area"], g.area / g.convex_hull.area, math.sqrt(g.area), p.get("quantity", 1)))
    s.sort(reverse=True); big = [x for x in s if x[0] > .1]
    o.append((nxt, q, r["n"], len(s), len(big), sum(x[0] * x[1] for x in s), " ".join(f"{x[0]*100:.0f}%/{x[1]:.2f}/{x[2]:.0f}x{x[3]}" for x in s[:7])))
for x in sorted(o): print(f"{x[0]:.2f} {x[1]} n={x[2]} types {x[3]} big {x[4]} solidity {x[5]:.3f} | {x[6]}")
