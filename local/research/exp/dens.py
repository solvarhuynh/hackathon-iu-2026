# void map: share of empty area by 250 mm slices and lanes; plus the biggest empty pockets
import json, sys, numpy as np, shapely as sh
for f in sys.argv[1:]:
    pl = json.load(open(f))["placements"]; P = [sh.Polygon(b["vertices"]).buffer(.5) for b in pl]
    U = max(q[0] for b in pl for q in b["vertices"]); free = sh.box(0, 0, U, 1500).difference(sh.unary_union(P))
    a = lambda b: free.intersection(b).area / b.area
    print(f, "len %.0f void %.3f" % (U, free.area / U / 1500)); print("  along L:", " ".join("%.2f" % a(sh.box(x, 0, min(U, x + 500), 1500)) for x in np.arange(0, U - 100, 500)))
    core = free.buffer(-10).buffer(10)
    print("  along W:", " ".join("%.2f" % a(sh.box(0, y, U, y + 150)) for y in range(0, 1500, 150)), "| void wider than 20mm %.3f, 40mm %.3f, 60mm %.3f" % tuple(free.buffer(-r).buffer(r).area / U / 1500 for r in (10, 20, 30)))
