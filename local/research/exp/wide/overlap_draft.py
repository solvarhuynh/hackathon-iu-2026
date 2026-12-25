"""overlap_draft.py target sheet dump.txt : true overlap of a draft, by pair of types"""
import json, math, sys, collections
import numpy as np, shapely
n, f, d = int(sys.argv[1]), sys.argv[2], sys.argv[3]
P = json.load(open(f"data/iu/train/{f}.json"))["pieces"]; pl = []; poly = []
for l in open(d):
    q = l.split()
    if q and q[0] not in "DN":
        i, t, x, y = int(q[0]), *map(float, q[1:]); v = np.array(P[i]["vertices"], float); c, s = math.cos(t), math.sin(t)
        pl.append(i); poly.append(shapely.make_valid(shapely.Polygon(np.c_[c*v[:, 0]-s*v[:, 1]+x, s*v[:, 0]+c*v[:, 1]+y])))
have = collections.Counter(pl); print("pieces", len(pl), "missing", {i: n*p["quantity"]-have[i] for i, p in enumerate(P) if have[i] != n*p["quantity"]})
a, b = shapely.STRtree(poly).query(poly, "intersects"); m = a < b; a, b = a[m], b[m]; ar = shapely.area(shapely.intersection(np.array(poly)[a], np.array(poly)[b]))
o = collections.Counter(); 
for i, j, x in zip(a, b, ar): o[tuple(sorted((pl[i], pl[j])))] += x
print("overlap area mm of length %.1f" % (ar.sum() / 1500), "worst pairs", [(k, round(v)) for k, v in o.most_common(6)]); print("areas", {i: round(shapely.Polygon(p["vertices"]).area) for i, p in enumerate(P)}); print("length", max(p.bounds[2] for p in poly))
