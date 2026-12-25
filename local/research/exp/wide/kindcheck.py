"""kindcheck.py sheet dump.txt [every] : exact gap and height of the planner's lanes, by family"""
import json, sys, collections
import numpy as np, shapely
P = json.load(open(f"data/iu/train/{sys.argv[1]}.json"))["pieces"]; every = int(sys.argv[3]) if len(sys.argv) > 3 else 7; K = []
for l in open(sys.argv[2]):
    q = l.split()
    if q[0] == "K": K.append((int(q[1]), q[2], int(q[3]), int(q[4]), float(q[5]), []))
    else: K[-1][5].append(tuple(map(float, q)))
out = collections.defaultdict(lambda: [0, 9e9, 9e9, 0])
for i, kind, r, h, rate, b in K[::every]:
    v = np.array(P[i]["vertices"], float); g = []
    for a, x, y in b:
        c, s = np.cos(a), np.sin(a); w = np.c_[c*v[:, 0]-s*v[:, 1], s*v[:, 0]+c*v[:, 1]]; w += np.array([x + .505, y + .505]) - w.min(0); g.append(shapely.Polygon(w))
    g = np.array(g); t = shapely.STRtree(g); u, w = t.query(g, "dwithin", 6); m = u < w
    gap = shapely.distance(g[u[m]], g[w[m]]).min() if m.any() else 9e9; b = shapely.total_bounds(g); o = out[kind + ("" if r == 1 else "+")]
    o[0] += 1; o[1] = min(o[1], gap); o[2] = min(o[2], h - .5 - b[3], b[1] - .5); o[3] += gap
for k, o in out.items(): print(k, "lanes", o[0], "least gap %.3f" % o[1], "mean gap %.3f" % (o[3] / o[0]), "least room to the lane edge %.3f" % o[2])
