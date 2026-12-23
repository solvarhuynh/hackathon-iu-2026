"""Which geometric features explain low utilisation? (200 holdout, grid-110)."""
import csv
import json
import math
import statistics as st
import sys
from pathlib import Path

import numpy as np

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from engine.geometry import TRAIN, Problem  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402

S = 9e6
ev = {r["file"]: r for r in csv.DictReader(open(ROOT / "models/benchmarks/evaluation.csv"))}
rows = []
for r in csv.DictReader(open(ROOT / "models/benchmarks/grid-110.csv")):
    d = json.loads((TRAIN / f"{r['file']}.json").read_text())
    p = Problem(d)
    n, A = int(r["n"]), p.area
    polys = [(Polygon(v["vertices"]), v["quantity"]) for v in d["pieces"]]
    longest = max(max(pg.minimum_rotated_rectangle.exterior.coords.xy[0]) for pg, _ in polys)
    # side lengths of min rotated rectangle per piece
    dims = []
    for pg, q in polys:
        x, y = pg.minimum_rotated_rectangle.exterior.coords.xy
        e = sorted({round(math.hypot(x[i + 1] - x[i], y[i + 1] - y[i]), 3) for i in range(4)})
        dims.append((max(e), min(e), pg.area, pg.convex_hull.area, q))
    big = max(dims, key=lambda t: t[2])
    m = sum(q for *_, q in dims)
    rows.append(dict(
        file=r["file"], util=n * A / S, n=n, upper=int(ev[r["file"]]["upper"]),
        share=A / S,                                  # one kit / sheet
        frac=(0.95 * S / A) % 1,                       # rounding position at 95% density
        pieces=m, types=len(d["pieces"]),
        maxlen=max(t[0] for t in dims),               # longest piece side
        bigarea=big[2] / A,                           # largest piece share of kit
        convex=sum(t[2] * t[4] for t in dims) / sum(t[3] * t[4] for t in dims),
        rect=sum(t[2] * t[4] for t in dims) / sum(t[0] * t[1] * t[4] for t in dims),
        long_frac=sum(t[2] * t[4] for t in dims if t[0] > 1000) / A,
    ))
rows.sort(key=lambda r: r["util"])
keys = ["share", "frac", "pieces", "types", "maxlen", "bigarea", "convex", "rect", "long_frac", "n"]
u = np.array([r["util"] for r in rows])
print("feature        corr(util)   low-40 mean   high-40 mean")
for k in keys:
    x = np.array([r[k] for r in rows], float)
    c = np.corrcoef(x, u)[0, 1]
    print(f"{k:12s} {c:+.3f}   {x[:40].mean():10.3f}   {x[-40:].mean():10.3f}")
print("\nlowest 15 sheets:")
for r in rows[:15]:
    print(f"{r['file']} util {r['util']:.3f} n {r['n']} up {r['upper']} share {r['share']:.3f} "
          f"pieces {r['pieces']} maxlen {r['maxlen']:.0f} rect {r['rect']:.3f} convex {r['convex']:.3f}")
# what util would each sheet have at n+1 and how much does the bottom group matter
gap90 = sum(max(0, 0.9 - r["util"]) for r in rows)
low = rows[:50]
print(f"\nbottom 50 mean util {st.mean(r['util'] for r in low):.4f}; "
      f"lifting ALL bottom-50 by +1 kit -> overall {st.mean([r['util'] + (r['share'] if i < 50 else 0) for i, r in enumerate(rows)]):.4f}")
print(f"lifting all 200 by +1 kit -> {st.mean(r['util'] + r['share'] for r in rows):.4f}")
json.dump(rows, open(ROOT / ".cache/features200.json", "w"))
