"""loss.py binary seconds seed file:target ... : where the cloth goes in the shortest draft.
Every empty cell belongs to the nearest piece. A piece should need area / density of its own best lattice; the rest is
excess, sorted by what the piece touches. Also stores the drafts for plotdraft.py."""
import json, math, os, subprocess, sys, collections, concurrent.futures as cf
from pathlib import Path
import numpy as np
sys.path.insert(0, os.getcwd())
from engine import core
from engine.geometry import Problem
S = 2.0
def raster(polys, L):
    g = np.zeros((int(1500 / S), int(L / S)), np.int32)
    for k, v in enumerate(polys):
        w = np.roll(v, -1, 0)
        for j in range(max(0, int(v[:, 1].min() / S)), min(len(g), int(v[:, 1].max() / S) + 1)):
            y = (j + .5) * S; m = (v[:, 1] > y) != (w[:, 1] > y)
            x = np.sort(v[m, 0] + (y - v[m, 1]) / (w[m, 1] - v[m, 1]) * (w[m, 0] - v[m, 0]))
            for u, t in zip(x[::2], x[1::2]): g[j, max(0, int(round(u / S - .5)) ) : max(0, int(round(t / S)))] = k + 1
    return g
def go(a):
    f, n, binary, sec, seed = a; p = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text()))
    data, _ = core.encode(p, 40, 1.0, 4.0, (), seed, sec, (), n); d = f"run/loss-{f}-{seed}.txt"; h = Path(d + ".head")
    if sec > 0:
        Path(d).unlink(missing_ok=True); r = subprocess.run([binary], input=data, capture_output=True, text=True, env={**os.environ, "LANE_DUMP": d}); h.write_text(r.stdout.split("\n", 1)[0])
    head = h.read_text() # seconds 0 reuses the last drafts
    if head.split()[0] != "0" or not Path(d).exists(): return f, n, head, None
    dens = {}; pl = []
    for l in Path(d).read_text().split("\n"):
        q = l.split()
        if q and q[0] == "D": dens[int(q[1])] = float(q[2])
        elif q and q[0] == "N": laid = int(q[1])
        elif q: pl.append((int(q[0]), *map(float, q[1:])))
    if not pl: return f, n, head + " no draft", None
    from scipy.ndimage import distance_transform_edt as edt
    poly = []
    for i, t, x, y in pl:
        v = np.array(p.ps[i]["vertices"], float); c, s = math.cos(t), math.sin(t); poly.append(np.c_[c*v[:, 0]-s*v[:, 1]+x, s*v[:, 0]+c*v[:, 1]+y])
    L = max(v[:, 0].max() for v in poly); g = raster(poly, L); near = g[tuple(edt(g == 0, return_distances=False, return_indices=True))]
    own = np.bincount(near.ravel(), minlength=len(pl) + 1)[1:] * S * S
    nb = [set() for _ in pl]
    for a_, b_ in ((near[:, 1:], near[:, :-1]), (near[1:], near[:-1])):
        m = a_ != b_
        for u, w in set(zip(a_[m].tolist(), b_[m].tolist())): nb[u-1].add(w-1); nb[w-1].add(u-1)
    big = max(p.areas); out = collections.Counter(); base = collections.Counter()
    for k, (i, *_ ) in enumerate(pl):
        A = p.areas[i]; rho = dens.get(i, 0) or .8; ex = (own[k] - A / rho) / 1500; v = poly[k]; size = "large" if A > .3 * big else "medium" if A > .06 * big else "small"
        base[size] += A / rho / 1500; base["area"] += A / 1500
        who = "lane" if k < laid else "filled in"; out[f"[{who}] excess {size}"] += ex; out[f"[{who}] lattice need {size}"] += A / rho / 1500
        x = v[:, 0].mean(); out["(x) excess " + ("first 1000" if x < 1000 else "last 1000" if x > L - 1000 else "middle, per 1000")] += ex / (1 if x < 1000 or x > L - 1000 else (L - 2000) / 1000)
        if size != "large": out[size] += ex; continue
        other = {pl[q][0] for q in nb[k] if p.areas[pl[q][0]] > .3 * big} - {i}
        filled = any(p.areas[pl[q][0]] <= .3 * big for q in nb[k])
        edge = "x end" if v[:, 0].min() < 15 or v[:, 0].max() > L - 60 else "y edge" if v[:, 1].min() < 8 or v[:, 1].max() > 1492 else ""
        if edge: key = "large, " + edge
        elif other: key = "large, other large type beside"
        elif filled: key = "large, smaller piece beside"
        else: key = "large, inside own lattice"
        out[key] += ex
    miss = sum(p.areas[i] * n * q["quantity"] for i, q in enumerate(p.ps)) / 1500 - base["area"]
    json.dump(dict(file=f, n=n, need=float(p.area)*n/9e4, head=head, pieces=pl, shapes=[q["vertices"] for q in p.ps]), open(f"run/loss-{f}-{seed}.json", "w"))
    return f, n, head, dict(need=p.area*n/9e4, L=L, lattice=base["large"]+base["medium"]+base["small"], area=base["area"], miss=miss, **out)
if __name__ == "__main__":
    b, sec, seed = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
    jobs = [(a.split(":")[0], int(a.split(":")[1]), b, sec, seed) for a in sys.argv[4:]]
    with cf.ProcessPoolExecutor(14) as ex: res = list(ex.map(go, jobs))
    ok = [r for r in res if r[3]]; keys = sorted({k for r in ok for k in r[3]})
    for f, n, h, d in res: print(f, n, h if not d else "need %.1f L %.0f own lattices %.0f area %.0f missing %.0f" % (d["need"], d["L"], d["lattice"], d["area"], d["miss"]))
    print("mean over", len(ok))
    for k in keys: print("  %-32s %7.1f" % (k, sum(r[3].get(k, 0) for r in ok) / len(ok)))
