"""Best half-turn (double) lattice density of every piece type, 1 mm gap included.
Estimate only: infinite plane, one type at a time, contact found by sliding rows."""
import csv, json, math, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, shapely as sh
sys.path.insert(0, str(Path.cwd()))
from engine.geometry import TRAIN, Problem

def mink(a, b):
    ta, tb = ([np.asarray(t.exterior.coords)[:3] for t in sh.constrained_delaunay_triangles(s).geoms] for s in (a, b))
    pts = np.array([(x[:, None] + y[None]).reshape(-1, 2) for x in ta for y in tb])
    return sh.unary_union(sh.convex_hull(sh.multipoints(pts))).simplify(.15)

def tops(poly, c, s):
    q = np.asarray(max(getattr(poly, "geoms", [poly]), key=lambda g: g.area).exterior.coords)
    x, y = q[:, 0] * c + q[:, 1] * s, -q[:, 0] * s + q[:, 1] * c
    g = np.linspace(x.min(), x.max(), 260)
    x0, x1, y0, y1 = x[:-1], x[1:], y[:-1], y[1:]
    lo, hi = np.minimum(x0, x1), np.maximum(x0, x1)
    m = (g[:, None] >= lo - 1e-7) & (g[:, None] <= hi + 1e-7)
    d = np.where(np.abs(x1 - x0) < 1e-9, 1e-9, x1 - x0)
    yy = np.clip(y0 + (g[:, None] - x0) * (y1 - y0) / d, np.minimum(y0, y1), np.maximum(y0, y1))
    return g, np.where(m, yy, -1e9).max(1), np.where(m, yy, 1e9).min(1)

def env(g, v, u, xs, sign):
    k = np.arange(math.floor((xs.min() - g[-1]) / u) , math.ceil((xs.max() - g[0]) / u) + 1)
    z = xs[:, None] - k * u
    r = np.interp(z.ravel(), g, sign * v, left=-1e9, right=-1e9).reshape(z.shape)
    return r.max(1)

def density(v):
    P = sh.Polygon(v).buffer(.5, join_style="mitre", mitre_limit=2).simplify(.4)
    P = max(getattr(P, "geoms", [P]), key=lambda g: g.area); P = sh.Polygon(P.exterior)
    A = sh.Polygon(v).area
    N = sh.affinity.scale(P, -1, -1, origin=(0, 0))
    M1, M2 = mink(P, N), mink(P, P)
    best = 0
    for f in np.arange(0, math.pi, math.pi / 72):
        c, s = math.cos(f), math.sin(f)
        ray = sh.LineString([(0, 0), (5000 * c, 5000 * s)])
        hit = M1.boundary.intersection(ray)
        if hit.is_empty: continue
        u0 = max(math.hypot(*xy) for xy in sh.get_coordinates(hit))
        g2, t2, b2 = tops(M2, c, s); g1, t1, _ = tops(M1, c, s)
        for m in (1, 1.04, 1.1, 1.2, 1.35, 1.55, 1.8, 2):
            u = u0 * m
            if 2 * u0 < u: continue
            xs = np.linspace(0, u, 160, endpoint=False)
            up, dn = env(g2, t2, u, xs, 1), env(g2, b2, u, xs, -1)
            i, j = up.argmin(), dn.argmin()
            h = up[i] + dn[j]
            h = max(h, env(g1, t1, u, np.array([xs[i] - xs[j]]), 1)[0])
            if h > 0: best = max(best, 2 * A / (u * h))
    return best

def job(name):
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text()))
    d = [density(x["vertices"]) for x in p.ps]
    q = [x["quantity"] for x in p.ps]
    return name, p.area, d, [a * k for a, k in zip(p.areas, q)], list(p.areas)

if __name__ == "__main__":
    cnt = int(sys.argv[1]); w = int(sys.argv[2])
    rows = list(csv.DictReader(open("models/benchmarks/grid-110.csv")))[:cnt]
    n = {r["file"]: int(r["n"]) for r in rows}
    out = []
    with ProcessPoolExecutor(w) as ex:
        for name, area, d, share, a1 in ex.map(job, list(n)):
            each = area / sum(s / x for s, x in zip(share, d))
            big = [s / x for s, x, a in zip(share, d, a1) if a > .12 * max(a1)]
            mix = area / sum(big)
            now = n[name] * area / 9e6
            out.append(dict(file=name, n=n[name], now=now, each=each, mix=min(1, mix), need=(n[name] + 1) * area / 9e6, area=area, d=d, share=share))
    Path(".cache/lattice.json").write_text(json.dumps(out))
    k = len(out)
    print("sheets", k, "now %.4f" % (sum(o["now"] for o in out) / k), "per-type lattice mean %.4f" % (sum(o["each"] for o in out) / k),
          "small pieces free in voids %.4f" % (sum(o["mix"] for o in out) / k))
    print("n+1 below per-type lattice:", sum(o["need"] <= o["each"] for o in out), " below lattice with free small pieces:", sum(o["need"] <= o["mix"] for o in out))
    fl = lambda key: sum(math.floor(o[key] * 9e6 / o["area"]) * o["area"] / 9e6 for o in out) / k
    print("whole-kit utilization at that density: per-type %.4f, free-small %.4f" % (fl("each"), fl("mix")))
    for o in sorted(out, key=lambda o: o["now"])[:12]:
        print(o["file"], o["n"], *("%s %.3f" % (x, o[x]) for x in ("now", "need", "each", "mix")))
