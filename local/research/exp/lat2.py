"""Verify lattice.py on real polygons, then measure lanes on the finite width.
A lane = stack of k half-turn rows spanning W. angle free, exact shapely check."""
import json, math, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, shapely as sh
sys.path.insert(0, "/mnt/d/IU/local/research/exp"); sys.path.insert(0, str(Path.cwd()))
from engine.geometry import TRAIN, Problem
from lattice import env, mink, tops

W = 1500
def scan(v):
    """infinite best with an exact overlap check, and best finite-width density
    for rows running along x (stack across W) and along y (columns across W)."""
    raw = sh.Polygon(v); A = raw.area
    P = raw.buffer(.5, join_style="mitre", mitre_limit=2).simplify(.4)
    P = sh.Polygon(max(getattr(P, "geoms", [P]), key=lambda g: g.area).exterior)
    N = sh.affinity.scale(P, -1, -1, origin=(0, 0)); Nr = sh.affinity.scale(raw, -1, -1, origin=(0, 0))
    M1, M2 = mink(P, N), mink(P, P)
    z = sh.get_coordinates(raw)
    out = []
    for f in np.arange(0, math.pi, math.pi / 90):
        c, s = math.cos(f), math.sin(f)
        hit = M1.boundary.intersection(sh.LineString([(0, 0), (5000 * c, 5000 * s)]))
        if hit.is_empty: continue
        u0 = max(math.hypot(*xy) for xy in sh.get_coordinates(hit))
        g2, t2, b2 = tops(M2, c, s); g1, t1, _ = tops(M1, c, s)
        x, y = z @ [c, s], z @ [-s, c]
        for m in (1, 1.03, 1.07, 1.12, 1.2, 1.3, 1.45, 1.6, 1.8, 2):
            u = u0 * m
            xs = np.linspace(0, u, 200, endpoint=False)
            up, dn = env(g2, t2, u, xs, 1), env(g2, b2, u, xs, -1)
            i, j = up.argmin(), dn.argmin()
            h = max(up[i] + dn[j], env(g1, t1, u, np.array([xs[i] - xs[j]]), 1)[0])
            if h <= 0: continue
            # rows parallel to x: row r at height, P even, -P odd
            hp, hn = y.max() - y.min(), 0
            a, b = up[i], h - up[i]
            best = 0
            for first in (0, 1):
                ys = [0.]; steps = (a, b) if first == 0 else (b, a)
                lo = (y.min() if first == 0 else -y.max())
                k = 0
                while True:
                    kind = (first + k) % 2
                    top = (y.max() if kind == 0 else -y.min()) + ys[-1]
                    if top - lo > W: break
                    k += 1; ys.append(ys[-1] + steps[(k - 1) % 2])
                best = max(best, k)
            rows = best * A / (u * W)
            # rows parallel to y (columns): k copies across W, u is free to stretch
            ext = y.max() - y.min(); xt = x.max() - x.min()
            k2 = int((W - xt + 1e-9) // u) + 1 if xt <= W else 0
            # half-pitch offset row may need xt + offset; count both rows honestly
            off = (xs[i] % u); span = min(off, u - off)
            tot = 2 * k2 if (k2 - 1) * u + xt + span <= W else 2 * k2 - 1 if k2 else 0
            cols = tot * A / (h * W)
            out.append((2 * A / (u * h), rows, cols, f, u, xs[i], a, xs[i] - xs[j], h))
    top = max(out); f, u, tx, ty, vx, h = top[3:]
    c, s = math.cos(f), math.sin(f)
    w = lambda X, Y: (X * c - Y * s, X * s + Y * c)
    P0, Q0 = raw, sh.affinity.translate(Nr, *w(tx, ty))
    bad = 9
    for k in range(-6, 7):
        for l in range(-3, 4):
            d = w(k * u + l * vx, l * h)
            if (k, l) != (0, 0): bad = min(bad, P0.distance(sh.affinity.translate(P0, *d)))
            bad = min(bad, P0.distance(sh.affinity.translate(Q0, *d)))
    return A, top[0], max(o[1] for o in out), max(o[2] for o in out), bad

def job(name):
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text()))
    return name, p.area, [(scan(x["vertices"]), x["quantity"]) for x in p.ps]

if __name__ == "__main__":
    data = {o["file"]: o for o in json.loads(Path(".cache/lattice.json").read_text())}
    pick = sorted(data, key=lambda k: data[k]["now"])[:12] + sorted(data, key=lambda k: -data[k]["now"])[:4]
    with ProcessPoolExecutor(int(sys.argv[1])) as ex:
        for name, area, r in ex.map(job, pick):
            o = data[name]
            inf = area / sum(a * q / d for (a, d, *_), q in r)
            fin = area / sum(a * q / max(x, y) for (a, _, x, y, _), q in r)
            print(name, "now %.3f need %.3f | infinite %.3f finite-width one-type %.3f | min gap %.2f" % (o["now"], o["need"], inf, fin, min(t[0][4] for t in r)),
                  " ".join("%d*%d:%.2f/%.2f/%.2f" % (q, a / 100, d, x, y) for (a, d, x, y, _), q in sorted(r, key=lambda t: -t[0][0])[:6]))
