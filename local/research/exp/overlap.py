
import sys, json, glob, numpy as np, shapely as sh
from shapely import affinity as af
sys.path.insert(0, "/home/solvarh/seamnest")
from engine.geometry import TRAIN, Problem
import math
name, prefix = sys.argv[1:3]
p = Problem(json.loads((TRAIN / f"set_{name}.json").read_text()))
f = sorted(glob.glob(prefix + "*"), key=lambda x: int(x[len(prefix):]))[0]
P = []; I = []
for l in open(f):
    i, a, x, y = l.split(); i = int(i); a = float(a); c, s = math.cos(a), math.sin(a)
    P.append(sh.Polygon([(X * c - Y * s + float(x), X * s + Y * c + float(y)) for X, Y in p.ps[i]["vertices"]])); I.append(i)
P = np.array(P); a, b = sh.STRtree(P).query(P, predicate="intersects"); m = a < b; a, b = a[m], b[m]
ov = sh.area(sh.intersection(P[a], P[b])); o = np.argsort(-ov)
print(f, "pieces", len(P), "x max", round(max(q.bounds[2] for q in P), 1), "y range", round(min(q.bounds[1] for q in P), 1), round(max(q.bounds[3] for q in P), 1), "overlap pairs", len(ov), "area", round(ov.sum()))
for k in o[:10]:
    z = P[a[k]].intersection(P[b[k]]); w = z.minimum_rotated_rectangle.exterior.coords; e = sorted([math.dist(w[0], w[1]), math.dist(w[1], w[2])]) if z.area > 0 else 0
    print("types", I[a[k]], I[b[k]], "areas", round(p.areas[I[a[k]]]), round(p.areas[I[b[k]]]), "overlap", round(ov[k]), "slab", [round(t, 1) for t in e], "at", [round(t) for t in z.centroid.coords[0]], "idx", a[k], b[k])
json.dump({"placements": [dict(piece_id=str(i).zfill(2), vertices=list(map(list, q.exterior.coords[:-1]))) for i, q in zip(I, P)]}, open(f"/mnt/d/IU/local/research/exp/img/draft-{name}.json", "w"))
