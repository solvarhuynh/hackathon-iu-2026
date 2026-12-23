"""Lane cutting-stock LP. A lane runs along L and holds a repeating pattern of one type.
Stack lanes of any types over W (knapsack), choose section lengths by LP column generation.
Contacts use conservative 2 mm profiles of polygons grown by 0.5 mm, chosen lanes are
re-verified with exact distances on the original polygons."""
import csv, json, math, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, shapely as sh
from shapely import affinity as af
from scipy.optimize import linprog
sys.path.insert(0, str(Path.cwd()))
from engine.geometry import TRAIN, Problem
D = 2.0; WID = 1501; BIG = 1e7

def profile(q):
    """top and bottom of closed polyline q per D-cell, x starts at 0"""
    x, y = q[:, 0], q[:, 1]; n = max(1, math.ceil((x.max() - 1e-9) / D)); g = np.arange(n + 1) * D
    x0, x1, y0, y1 = x[:-1], x[1:], y[:-1], y[1:]; lo, hi = np.minimum(x0, x1), np.maximum(x0, x1)
    m = (g[:, None] >= lo - 1e-9) & (g[:, None] <= hi + 1e-9); d = np.where(np.abs(x1 - x0) < 1e-9, 1e-9, x1 - x0)
    v = np.clip(y0 + (g[:, None] - x0) * (y1 - y0) / d, np.minimum(y0, y1), np.maximum(y0, y1))
    t, b = np.where(m, v, -BIG).max(1), np.where(m, v, BIG).min(1)
    T, B = np.maximum(t[:-1], t[1:]), np.minimum(b[:-1], b[1:])
    c = np.minimum((x[:-1] / D).astype(int), n - 1); np.maximum.at(T, c, y0); np.minimum.at(B, c, y0)
    return T, B

def corr(a, b):
    """max-plus: out[k] = max_i a[i] + b[k - i]"""
    n, m = len(a), len(b); M = np.full((n, n + m), -BIG)
    for i in range(n): M[i, i:i + m] = a[i] + b
    return M.max(0)[:n + m - 1]

def env(c, off, u, shifts):
    """max over k of c at (shift + k u), c[j] is the contact for shift (j - off) * D, -BIG outside"""
    n = len(c); lo, hi = -off, n - 1 - off; K = np.arange(math.floor((lo - shifts.max()) / u), math.ceil((hi - shifts.min()) / u) + 1)
    j = shifts[:, None] + K * u + off
    return np.where((j >= 0) & (j < n), c[np.clip(j, 0, n - 1)], -BIG).max(1)

def lanes(v):
    raw = sh.Polygon(v); P = raw.buffer(.5, join_style="mitre", mitre_limit=3)
    base = np.asarray(P.exterior.coords); out = {}
    def add(h, rate, spec):
        h = math.ceil(h - 1e-6)
        if h <= WID and rate > out.get(h, (0,))[0]: out[h] = (rate, spec)
    for a in np.arange(0, 180, 2.5):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); q = base @ np.array([[c, s], [-s, c]]); o = q.min(0); q = q - o
        T, B = profile(q); n = len(T); Hh = q[:, 1].max(); w = n * D
        # N = half turn of P inside the same box: top N[i] = Hh - B[n-1-i], bottom = Hh - T[n-1-i]
        TN, BN = Hh - B[::-1], Hh - T[::-1]
        # contact X above Y when X shifted by k cells: max_i Ytop[i] - Xbot[i - k]; index k + n - 1
        above = lambda yt, xb: corr(yt, -xb[::-1])
        NP, PN, PP = above(T, BN), above(TN, B), above(T, B); off = n - 1
        # lane along the vertical axis, alternating P N P N, lateral offset k
        k = np.arange(-min(off, 60), min(off, 60) + 1); pitch = np.maximum(NP[k + off] + PN[off - k], PP[off])
        for kk, pt in zip(k, pitch): add(w + abs(kk) * D, 2 / pt, ("alt", a, int(kk), float(NP[kk + off]), float(pt)))
        add(w, 1 / PP[off], ("same", a, 0, 0., float(PP[off])))
        # lanes along x: r interlocked half-turn rows with pitch u cells
        hor = np.nonzero(PP[off:] <= 1e-9)[0]; u0 = hor[0] if len(hor) else n
        for u in sorted({int(round(u0 * m)) for m in np.linspace(1, 2.15, 13)}):
            if u < 1: continue
            sft = np.arange(u); up, dn = env(NP, off, u, sft), env(PN, off, u, sft)
            y1 = np.maximum(up, 0); i = y1.argmin()                    # two rows only
            add(Hh + y1[i], 2 / (u * D), ("row", a, int(u), int(i), float(y1[i]), 0, 0., 2)); add(Hh, 1 / (u * D), ("row", a, int(u), 0, 0., 0, 0., 1))
            if up.min() < -BIG / 2 or dn.min() < -BIG / 2: continue
            i, j = up.argmin(), dn.argmin(); vx = i + j; h = max(up[i] + dn[j], env(PP, off, u, np.array([vx % u]))[0]); up_i = up[i]
            if h < 2 or up_i < 0 or h - up_i < 0: continue
            for r in range(2, 40):
                H2 = Hh + (r // 2) * h if r % 2 else Hh + (r // 2 - 1) * h + up_i
                if H2 > WID: break
                add(H2, r / (u * D), ("row", a, int(u), int(i), float(up_i), int(vx), float(h), r))
    keep, best = [], 0
    for h in sorted(out):
        if out[h][0] > best * 1.0005: best = out[h][0]; keep.append((h, *out[h]))
    return keep

def build(v, spec, length=2600):
    """original polygons of one lane, lane axis = x"""
    c, s = math.cos(math.radians(spec[1])), math.sin(math.radians(spec[1]))
    g = np.asarray(sh.Polygon(v).buffer(.5, join_style="mitre", mitre_limit=3).exterior.coords) @ np.array([[c, s], [-s, c]]); o = g.min(0); box = np.ptp(g, axis=0)
    p = np.asarray(v, float) @ np.array([[c, s], [-s, c]]) - o; n = math.ceil((box[0] - 1e-9) / D) * D; m = np.array([n, box[1]]) - p; res = []
    if spec[0] in ("alt", "same"):
        for t in range(int(length / spec[4])):
            res.append(p + [0, t * spec[4]])
            if spec[0] == "alt": res.append(m + [spec[2] * D, spec[3] + t * spec[4]])
        return res
    _, _, u, i, y1, vx, h, r = spec
    for t in range(int(length / (u * D))):
        for row in range(r):
            dx = (row // 2) * vx + (i if row % 2 else 0); res.append((m if row % 2 else p) + [((dx % u) + t * u) * D, (row // 2) * h + (y1 if row % 2 else 0)])
    return res

def solve(p, free=()):
    use = [i for i in range(len(p.ps)) if i not in free]; L = {i: lanes(p.ps[i]["vertices"]) for i in use}
    H = np.array([l[0] for i in use for l in L[i]]); R = np.array([l[1] for i in use for l in L[i]]); I = np.array([use.index(i) for i in use for _ in L[i]]); dem = np.array([p.ps[i]["quantity"] for i in use], float)
    pats = [{int(k): int(WID // H[k])} for t in range(len(use)) for k in [max(np.nonzero(I == t)[0], key=lambda k: R[k] * (WID // H[k]))]]
    order = np.argsort(H); Hs = H[order]; first = np.searchsorted(Hs, np.arange(WID + 1), side="right")
    col = lambda pt: np.bincount([I[k] for k in pt], [R[k] * c for k, c in pt.items()], minlength=len(use))
    for it in range(70):
        A = np.array([col(x) for x in pats]).T; sol = linprog(np.ones(len(pats)), A_ub=-A, b_ub=-dem, method="highs"); y = -sol.ineqlin.marginals
        val = (R * y[I])[order]; best = np.zeros(WID + 1); arg = np.full(WID + 1, -1)
        for h in range(Hs[0], WID + 1):
            f = first[h]; t = best[h - Hs[:f]] + val[:f]; k = t.argmax()
            if t[k] > best[h - 1]: best[h] = t[k]; arg[h] = k
            else: best[h] = best[h - 1]
        if best[WID] < 1 + 1e-5: break
        x, h = {}, WID
        while h > 0:
            if arg[h] < 0 or best[h] == best[h - 1]: h -= 1; continue
            k = int(order[arg[h]]); x[k] = x.get(k, 0) + 1; h -= int(Hs[arg[h]])
        pats.append(x)
    spec = [l for i in use for l in L[i]]
    chosen = [(w, [(use[I[k]], c, spec[k]) for k, c in pt.items()]) for w, pt in zip(sol.x, pats) if w > 1e-7]
    return sol.fun, chosen

def job(name):
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text())); t = time.time()
    free = [i for i, a in enumerate(p.areas) if a < .10 * max(p.areas)]
    l0, ch = solve(p); l1, _ = solve(p, free) if free else (l0, 0); worst = 9e9
    for _, pt in ch:
        for i, _, (_, _, spec) in pt:
            z = [sh.Polygon(q) for q in build(p.ps[i]["vertices"], spec)]; tr = sh.STRtree(z); a, b = tr.query(z, predicate="dwithin", distance=3); m = a < b
            if m.any(): worst = min(worst, sh.distance(np.array(z)[a[m]], np.array(z)[b[m]]).min())
    return dict(file=name, area=p.area, all=p.area / (1500 * l0), free=p.area / (1500 * l1), gap=float(worst), pats=len(ch), sec=round(time.time() - t, 1))

if __name__ == "__main__":
    lo, cnt, w = map(int, sys.argv[1:4]); rows = list(csv.DictReader(open("models/benchmarks/grid-110.csv")))[lo:lo + cnt]; n = {r["file"]: int(r["n"]) for r in rows}; out = []
    with ProcessPoolExecutor(w) as ex:
        for r in ex.map(job, n):
            r.update(n=n[r["file"]], now=n[r["file"]] * r["area"] / 9e6, need=(n[r["file"]] + 1) * r["area"] / 9e6); out.append(r); print(r["file"], *("%s %.3f" % (k, r[k]) for k in ("now", "need", "all", "free", "gap")), r["pats"], r["sec"], flush=True)
    k = len(out); m = lambda q: sum(o[q] for o in out) / k; Path(f".cache/lanes-{lo}.json").write_text(json.dumps(out))
    print("MEAN now %.4f need %.4f lanes-all %.4f lanes-small-free %.4f | need<=all %d need<=free %d of %d | worst gap %.3f" % (m("now"), m("need"), m("all"), m("free"), sum(o["need"] <= o["all"] for o in out), sum(o["need"] <= o["free"] for o in out), k, min(o["gap"] for o in out)))
