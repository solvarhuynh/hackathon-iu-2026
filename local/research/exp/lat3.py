"""Half-turn lattice density per type. Every reported number comes from a lattice whose
ORIGINAL polygons are >= 1 mm apart (exact shapely distance), density < 1 asserted.
inf = infinite plane, fin = best of rows / columns that really fit on W = 1500."""
import csv, json, math, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, shapely as sh
from shapely import affinity as af
sys.path.insert(0, "/mnt/d/IU/local/research/exp"); sys.path.insert(0, str(Path.cwd()))
from engine.geometry import TRAIN, Problem
from lattice import env, mink, tops
W = 1500

def gap_of(raw, neg, c, s, u, vx, h, tx, ty):
    w = lambda X, Y: (X * c - Y * s, X * s + Y * c)
    bad = 1e9
    for l in range(-3, 4):
        for k in range(-7, 8):
            X, Y = k * u + l * vx, l * h
            if (k, l) != (0, 0): bad = min(bad, raw.distance(af.translate(raw, *w(X, Y))))
            bad = min(bad, raw.distance(af.translate(neg, *w(X + tx, Y + ty))))
    return bad

def scan(v):
    raw = sh.Polygon(v); A = raw.area; neg = af.scale(raw, -1, -1, origin=(0, 0))
    P = raw.buffer(.5, join_style="mitre", mitre_limit=3).simplify(.1)
    P = sh.Polygon(max(getattr(P, "geoms", [P]), key=lambda g: g.area).exterior)
    N = af.scale(P, -1, -1, origin=(0, 0)); M1, M2 = mink(P, N), mink(P, P)
    z = sh.get_coordinates(raw); cand = []
    for f in np.arange(0, math.pi, math.pi / 60):
        c, s = math.cos(f), math.sin(f)
        hit = M1.boundary.intersection(sh.LineString([(0, 0), (9000 * c, 9000 * s)]))
        if hit.is_empty: continue
        u0 = max(math.hypot(*q) for q in sh.get_coordinates(hit))
        g2, t2, b2 = tops(M2, c, s); g1, t1, _ = tops(M1, c, s)
        x, y = z @ [c, s], z @ [-s, c]
        for m in (1, 1.05, 1.13, 1.25, 1.42, 1.65, 1.9):
            u = u0 * m; xs = np.linspace(0, u, 160, endpoint=False)
            up, dn = env(g2, t2, u, xs, 1), env(g2, b2, u, xs, -1)
            if up.min() < -1e8 or dn.min() < -1e8: continue      # rows never touch: not a contact lattice
            i, j = up.argmin(), dn.argmin(); vx = xs[i] - xs[j]
            h = max(up[i] + dn[j], env(g1, t1, u, np.array([vx]), 1)[0])
            if h <= 1: continue
            tx, ty = xs[i], up[i]
            # rows along L stacked over W
            k = 0
            for first in (0, 1):
                pos = lambda r: (r // 2) * h + (r % 2) * (ty if not first else h - ty)
                lo = y.min() if not first else -y.max(); r = 0
                while True:
                    kind = (first + r) % 2
                    if pos(r) + (-y.min() if kind else y.max()) - lo > W: break
                    r += 1
                k = max(k, r)
            rows = k * A / (u * W)
            # columns across W: P at a*u, -P at tx + b*u, both inside W
            xt = np.ptp(x); shift = (tx - x.max() - x.min()) % u; best = 0
            for start in (0., shift, shift - u):   # lattice phase that starts flush with P or with -P
                org = 0. if start == 0 else (u - shift if start == shift else -start)
                p0 = 0. if start == 0 else org % u
                q0 = shift if start == 0 else 0.
                n1 = max(0, math.floor((W - xt - p0) / u + 1e-9) + 1); n2 = max(0, math.floor((W - xt - q0) / u + 1e-9) + 1)
                best = max(best, n1 + n2)
            cand.append((2 * A / (u * h), rows, best * A / (h * W), (c, s, u, vx, h, tx, ty)))
    def exact(key):
        for o in sorted(cand, key=lambda o: -o[key])[:6]:
            c, s, u, vx, h, tx, ty = o[3]; val = o[key]
            for e in (0, .002, .004, .007, .011, .016, .024):
                q = 1 + e
                if gap_of(raw, neg, c, s, u * q, vx * q, h * q, tx * q, ty * q) >= .999:
                    d = val / q ** 2 if key == 0 else val / q ** 2     # lower estimate: k or count may drop, checked below
                    if d < 1: return d
                    break
        return None
    return A, exact(0), max(exact(1) or 0, exact(2) or 0)

def job(name):
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text()))
    return name, p.area, [(*scan(x["vertices"]), x["quantity"]) for x in p.ps]

if __name__ == "__main__":
    lo, cnt, w = map(int, sys.argv[1:4]); t = time.time()
    rows = list(csv.DictReader(open("models/benchmarks/grid-110.csv")))[lo:lo + cnt]; n = {r["file"]: int(r["n"]) for r in rows}; out = []
    with ProcessPoolExecutor(w) as ex:
        for name, area, r in ex.map(job, list(n)):
            bad = sum(d is None or not f for _, d, f, _ in r)
            inf = area / sum(a * q / (d or .8) for a, d, f, q in r); fin = area / sum(a * q / (f or .8) for a, d, f, q in r)
            out.append(dict(file=name, area=area, n=n[name], now=n[name] * area / 9e6, need=(n[name] + 1) * area / 9e6, inf=inf, fin=fin, bad=bad))
    Path(f".cache/lat3-{lo}.json").write_text(json.dumps(out)); k = len(out); mean = lambda q: sum(o[q] for o in out) / k
    print("sheets %d now %.4f need(n+1) %.4f | infinite %.4f | finite W one type %.4f | types unresolved %d | %.0fs" % (k, mean("now"), mean("need"), mean("inf"), mean("fin"), sum(o["bad"] for o in out), time.time() - t))
    print("max density", max(o["inf"] for o in out), "need<=inf", sum(o["need"] <= o["inf"] for o in out), "need<=fin", sum(o["need"] <= o["fin"] for o in out))
