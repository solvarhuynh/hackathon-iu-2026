"""latopt.py sheet ... : how far is the planner's best two-piece lattice from a locally optimal one with exact distances?
For every large type take the densest kinds of the planner and climb on the 6 lattice parameters, gap 1 mm."""
import json, math, sys, os, subprocess, concurrent.futures as cf
from pathlib import Path
import numpy as np, shapely
from shapely import affinity
sys.path.insert(0, os.getcwd())
from engine import core
from engine.geometry import Problem
cell = .6
def climb(poly, u, v, c, rng, tries):
    A = poly; B = affinity.rotate(poly, 180, origin=(0, 0)); N = [(i, j) for i in range(-3, 4) for j in range(-3, 4)]; rad = 2 * math.hypot(*max(((x, y) for x, y in poly.exterior.coords), key=lambda q: math.hypot(*q))) + 2
    def ok(u, v, c):
        T = np.array([(i*u[0]+j*v[0], i*u[1]+j*v[1]) for i, j in N]); a = T[(np.hypot(*T.T) < rad) & (np.hypot(*T.T) > 1e-9)]; a = a[(a[:, 1] > 0) | ((a[:, 1] == 0) & (a[:, 0] > 0))]; b = T + c; b = b[np.hypot(*b.T) < rad]
        def put(co, t): return shapely.polygons(co[None] + t[:, None])
        ca = np.array(A.exterior.coords); cb = np.array(B.exterior.coords); g = np.concatenate([put(ca, a), put(cb, b)])
        return shapely.dwithin(A, g, 1.0).sum() == 0
    det = lambda u, v: abs(u[0]*v[1]-u[1]*v[0])
    f = 1.0
    while not ok(u*f, v*f, c*f) and f < 1.05: f += .002
    u, v, c = u*f, v*f, c*f; best = det(u, v); step = 1.5; x = np.r_[u, v, c]; miss = 0
    for _ in range(tries):
        y = x + rng.normal(size=6) * step * (rng.random(6) < .6); d = det(y[:2], y[2:4])
        if d < best and ok(y[:2], y[2:4], y[4:]): x, best, miss = y, d, 0
        else:
            miss += 1
            if miss > 60: step, miss = step * .6, 0
            if step < .004: break
    return 2 * poly.area / best
def go(a):
    f, i, ks = a; p = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text())); P = shapely.Polygon(p.ps[i]["vertices"]); rng = np.random.default_rng(1); out = []; plan = 0
    for k in ks:
        _, h, rate, kind, r, c, ang, kk, u, off, vx, y1, per, bx, by, inset = k
        v = np.array(P.exterior.coords); cs, s = math.cos(ang), math.sin(ang); q = np.c_[cs*v[:, 0]-s*v[:, 1], s*v[:, 0]+cs*v[:, 1]]; lo, hi = q.min(0), q.max(0); mid = (lo + hi) / 2; poly = shapely.Polygon(q - mid)
        # centre of the turned copy from the centre of the piece: both boxes have the same size
        U = np.array([u*cell, 0]); V = np.array([vx*cell, per]); C = np.array([off*cell + inset, y1])
        plan = max(plan, rate * P.area / h); out.append((2 * P.area / (u*cell*per), climb(poly, U, V, C, rng, 2500)))
    return f, i, p.areas[i] * p.ps[i]["quantity"] / p.area, plan, max(o[0] for o in out), max(o[1] for o in out), [round(o[1], 4) for o in out]
if __name__ == "__main__":
    jobs = []
    for f in sys.argv[1:]:
        p = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text())); big = max(p.areas); K = {}
        data, _ = core.encode(p, 40, 1.0, 4.0, (), 1, 12, (), 9)
        subprocess.run([".cache/nest-d"], input=data, capture_output=True, text=True, env={**os.environ, "LANE_RICH": f"run/rich/{f}.txt"})
        for l in open(f"run/rich/{f}.txt"):
            q = l.split()
            if len(q) == 16 and q[3] == "r" and int(q[4]) > 1: K.setdefault(int(q[0]), []).append((int(q[0]), int(q[1]), float(q[2]), q[3], int(q[4]), int(q[5]), float(q[6]), *map(int, q[7:11]), *map(float, q[11:])))
        for i in K:
            if p.areas[i] < .3 * big: continue
            pick = {}
            for k in sorted(K[i], key=lambda k: k[8]*k[12]): pick.setdefault((round(k[6], 1), k[8] // 12), k)
            jobs.append((f, i, list(pick.values())[:5]))
    with cf.ProcessPoolExecutor(14) as ex: res = list(ex.map(go, jobs))
    w = np.array([r[2] for r in res]); print("sheet type share | lane density | cell density | climbed")
    for r in res: print(r[0], r[1], "%.2f | %.4f | %.4f | %.4f" % r[2:6], r[6])
    for q, name in ((3, "lane"), (4, "cell"), (5, "climbed")): print(name, "%.4f" % (sum(r[q]*r[2] for r in res) / w.sum()))
