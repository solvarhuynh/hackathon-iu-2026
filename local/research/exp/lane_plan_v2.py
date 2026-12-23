"""Lane planner: LP column generation + small MILP (few sections), then many integer
drafts for engine mode 40."""
import json, math, os, random, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, shapely as sh
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
sys.path.insert(0, "/mnt/d/IU/local/research/exp"); sys.path.insert(0, str(Path.cwd()))
import lanes as LN
from engine import core
from engine.geometry import TRAIN, Problem, check, placed
D, WID = LN.D, LN.WID

def fast_corr(a, b):
    n, m = len(a), len(b); A = np.full((n, n + m), -LN.BIG); A[:, :m] = a[:, None] + b
    return A.ravel()[:n * (n + m) - n].reshape(n, n + m - 1).max(0)
LN.corr = fast_corr

def exact_gap(v, spec):
    per = spec[4] if spec[0] in ("alt", "same") else spec[2] * D
    z = np.array([sh.Polygon(q) for q in LN.build(v, spec, per * 5.5)]); a, b = sh.STRtree(z).query(z, predicate="dwithin", distance=1.5); m = a < b
    return sh.distance(z[a[m]], z[b[m]]).min() if m.any() else 2.

def pool(name):
    f = Path(f".cache/lane-pool/{name}.json")
    if f.exists(): return json.loads(f.read_text())
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text()))
    out = [[l for l in LN.lanes(x["vertices"]) if exact_gap(x["vertices"], l[2]) >= .995] for x in p.ps]
    f.parent.mkdir(exist_ok=True); f.write_text(json.dumps(out)); return out

def loss(v, spec):
    """pieces lost at the two ragged ends of a lane, before any reuse of the notch"""
    a = math.radians(spec[1]); c, s = math.cos(a), math.sin(a); z = np.asarray(v, float) @ np.array([[c, s], [-s, c]]); bx, by = np.ptp(z, axis=0) + 1
    if spec[0] in ("alt", "same"):
        half = spec[4] / (2 if spec[0] == "alt" else 1); return by / half - 1 + .25
    _, _, u, i, y1, vx, h, r = spec; ph = np.array([((row // 2) * vx + (i if row % 2 else 0)) % u for row in range(r)]) * D
    best = min(np.sum((ph - q) % (u * D)) for q in ph)
    return best / (u * D) + r * (bx / (u * D) - 1 + .25)

def patterns(L, dem, use, width, F, w0=2500., reuse=.7):
    H = np.array([l[0] for i in use for l in L[i]]); R0 = np.array([l[1] for i in use for l in L[i]]); LS = np.array([F[i][k] for i in use for k in range(len(L[i]))]) * reuse; R = np.maximum(R0 - LS / w0, R0 * .3); I = np.array([k for k, i in enumerate(use) for _ in L[i]]); S = [(i, l) for i in use for l in L[i]]
    d = np.array([dem[i] for i in use], float); pats = []
    for t in range(len(use)):
        k = max(np.nonzero(I == t)[0], key=lambda k: R[k] * (width // H[k])); pats.append({int(k): int(width // H[k])})
    order = np.argsort(H); Hs = H[order]; first = np.searchsorted(Hs, np.arange(width + 1), side="right"); lo = int(Hs[0])
    col = lambda pt: np.bincount([I[k] for k in pt], [R[k] * c for k, c in pt.items()], minlength=len(use))
    for it in range(90):
        A = np.array([col(x) for x in pats]).T; sol = linprog(np.ones(len(pats)), A_ub=-A, b_ub=-d, method="highs"); y = -sol.ineqlin.marginals
        val = (R * y[I])[order]; best = np.zeros(width + 1); arg = np.full(width + 1, -1)
        for h in range(lo, width + 1):
            t = best[h - Hs[:first[h]]] + val[:first[h]]; k = t.argmax()
            if t[k] > best[h - 1]: best[h] = t[k]; arg[h] = k
            else: best[h] = best[h - 1]
        if best[width] < 1 + 1e-5: break
        for w in (width, width - 7, width - 19, width - 40):      # near-optimal alternatives feed the MILP
            x, h = {}, w
            while h > 0:
                if arg[h] < 0 or best[h] == best[h - 1]: h -= 1; continue
                k = int(order[arg[h]]); x[k] = x.get(k, 0) + 1; h -= int(Hs[arg[h]])
            if x and x not in pats: pats.append(x)
    y = -sol.ineqlin.marginals; red = [1 - sum(R[k] * c * y[I[k]] for k, c in x.items()) for x in pats]
    keep = sorted(range(len(pats)), key=lambda j: red[j])[:70]; pats = [pats[j] for j in keep]
    cc = lambda pt, V: np.bincount([I[k] for k in pt], [V[k] * c for k, c in pt.items()], minlength=len(use))
    return pats, np.array([cc(x, R0) for x in pats]).T, np.array([cc(x, LS) for x in pats]).T, d, S, sol.fun

def choose(A, B, d, areas, seam, kmax, ban=(), limit=2.0, spill=.74):
    """min section lengths + seams + area of pieces left to the filler (at density spill)"""
    m, n = A.shape; c = np.r_[np.ones(n), np.full(n, seam), areas / (1500 * spill)]; Z = np.zeros
    cons = [LinearConstraint(np.c_[A, -B, np.eye(m)], d, np.inf), LinearConstraint(np.c_[np.eye(n), -4500 * np.eye(n), Z((n, m))], -np.inf, 0),
            LinearConstraint(np.r_[Z(n), np.ones(n), Z(m)], 1, kmax), LinearConstraint(np.r_[Z(2 * n), areas], 0, .16 * float(areas @ d))]
    for b in ban: cons.append(LinearConstraint(np.r_[Z(n), [1. if k in b else 0. for k in range(n)], Z(m)], -np.inf, len(b) - 1))
    r = milp(c, constraints=cons, integrality=np.r_[Z(n), np.ones(n), Z(m)], bounds=Bounds(Z(2 * n + m), np.r_[np.full(n, 4500), np.ones(n), d]), options=dict(time_limit=limit, mip_rel_gap=.002))
    if r.x is None: return None
    w = {k: r.x[k] for k in range(n) if r.x[k] > 25}
    return w, float(r.x @ np.r_[np.ones(n), Z(n), areas / (1500 * spill)])

def lane_poses(v, spec, x0, x1, budget):
    """(x, dy inside lane, angle) of whole pieces, at most budget, first piece at x0"""
    a = math.radians(spec[1]); kind = spec[0]; out = []
    c, s = math.cos(a), math.sin(a); g = np.asarray(sh.Polygon(v).buffer(.5, join_style="mitre", mitre_limit=3).exterior.coords) @ np.array([[c, s], [-s, c]]); box = np.ptp(g, axis=0)
    if kind in ("alt", "same"):
        # lane axis is the frame's y axis: turn the frame by -90 degrees, (X, Y) -> (Y, -X)
        n = math.ceil((box[0] - 1e-9) / D) * D; k = spec[2] * D; low = max(0, k); t = 0
        while True:
            for e, (dx, dy) in enumerate([(0, 0), (k, spec[3])][:2 if kind == "alt" else 1]):
                x = x0 + t * spec[4] + dy
                if x + box[1] > x1 or len(out) >= budget: return out
                out.append((x, low - dx + (0 if e == 0 else 0), a - math.pi / 2 + e * math.pi))
            t += 1
    _, _, u, i, y1, vx, h, r = spec; res = []
    for t in range(int((x1 - x0) / (u * D)) + 2):
        for row in range(r):
            dx = (row // 2) * vx + (i if row % 2 else 0); x = x0 + ((dx % u) + t * u) * D
            if x + box[0] <= x1: res.append((x, (row // 2) * h + (y1 if row % 2 else 0), a + (row % 2) * math.pi))
    return sorted(res)[:budget]

def drafts(p, L, N, count=400, seed=0, seams=(20,), thresholds=(.10, .04), kmaxs=(3, 2, 4), tmax=14):
    rng = random.Random(seed); t0 = time.time(); q = [x["quantity"] for x in p.ps]; plans = []
    big = max(p.areas); F = [[loss(x["vertices"], l[2]) for l in L[i]] for i, x in enumerate(p.ps)]
    for th in thresholds:
        use = [i for i, a in enumerate(p.areas) if a >= th * big and L[i]]
        P, A, B, d, S, lp = patterns(L, [N * k for k in q], use, WID, F)
        ar = np.array([p.areas[i] for i in use])
        for km in kmaxs:
            ban = []
            for _ in range(3):
                if time.time() - t0 > tmax: break
                ch = choose(A, B, d, ar, seams[0], km, ban, limit=1.5)
                if not ch: break
                w, ln = ch; ban.append(set(w)); plans.append((ln, th, km, [(x, [(S[k], c) for k, c in P[j].items()]) for j, x in w.items()]))
    plans.sort(key=lambda t: t[0]); uniq = []
    for pl in plans:
        if all(abs(pl[0] - o[0]) > 1e-6 for o in uniq): uniq.append(pl)
    res = []
    for r in range(count):
        ln, th, km, sec = uniq[min(int(rng.expovariate(.25)), len(uniq) - 1)] if r >= len(uniq) else uniq[r]
        sec = sec[:]; rng.shuffle(sec)
        if r % 2: sec.sort(key=lambda s: -s[0])
        rank = {i: rng.random() for i in range(len(p.ps))}; need = [N * k for k in q]; x0 = 0; seq = []
        flip = rng.random() < .5
        for w, lanes in sec:
            stack = [(i, l) for (i, l), c in lanes for _ in range(c)]
            stack.sort(key=lambda t: (rank[t[0]], t[1][0])); free = WID - sum(l[0] for _, l in stack); y = 0; part = []
            if flip and rng.random() < .3: stack.reverse()
            stretch = w * rng.uniform(.975, 1.02) + 10
            for j, (i, l) in enumerate(stack):
                ps = lane_poses(p.ps[i]["vertices"], l[2], 0, stretch, need[i]); need[i] -= len(ps)
                seq += [(x0 + x, i, a, y + dy) for x, dy, a in ps] + [(0, -2, 0, 0)]; y += l[0]
            seq[-1] = (0, -3, 0, 0); x0 += w
        res.append(seq)
    return res, (uniq[0][0] if uniq else None)

def run(p, N, seqs, sec=20, step=2.0, debug=False):
    warm = []
    for k, s in enumerate(seqs):
        if k: warm.append("-1 0 0 0")
        warm += [f"{i} {a} {x} {y}" for x, i, a, y in s]
    data, cap = core.encode(p, 40, 1.0, step, (), 1, sec, (), N)
    rows = data.rstrip("\n").split("\n"); assert rows[-2] == "0"; rows[-2:] = [str(len(warm)), *warm, "1"]
    env = {**os.environ, **({"SEAMNEST_LANE_DEBUG": "1"} if debug else {})}
    r = subprocess.run([str(core.BIN)], input="\n".join(rows) + "\n", capture_output=True, text=True, timeout=sec + 5, env=env)
    if r.returncode: raise RuntimeError(f"nest rc={r.returncode} {r.stderr[-300:]}")
    ls = r.stdout.splitlines(); n, used = int(ls[0].split()[0]), float(ls[0].split()[1])
    if not n: return None, used, r.stderr
    cnt = [0] * len(p.ps); plan = []
    for l in ls[1:]:
        i, a, x, y = l.split(); i = int(i); plan.append(placed(p, (i, float(a), float(x), float(y)), 1 + cnt[i] // p.ps[i]["quantity"])); cnt[i] += 1
    return plan, used, r.stderr

def job(t):
    name, n, sec = t; t0 = time.time(); p = Problem(json.loads((TRAIN / f"{name}.json").read_text())); L = pool(name); t1 = time.time(); N = n + 1; best = 9e9
    if N * p.area > .955 * 9e6: return dict(file=name, n=n, note="dense")
    res = dict(file=name, n=n, dens=round(N * p.area / 9e6, 3), pool_s=round(t1 - t0, 1), gain=0)
    seqs, ln = drafts(p, L, N); res.update(plan_mm=ln and round(ln), plan_s=round(time.time() - t1, 1))
    plan, used, err = run(p, N, seqs, sec, debug=True)
    fr = [float(l.split()[-1]) for l in err.splitlines() if l.startswith("draft")]
    res.update(best_draft=round(min(fr), 1) if fr else None, tries=len(fr), fits=[l[9:] for l in err.splitlines() if l.startswith("fit")][:4])
    if plan:
        st = check(p, plan, 1); res["gain"] = int(st["valid"] and st["n"] == N)
        if res["gain"]: Path(".cache/lane-out").mkdir(exist_ok=True); Path(f".cache/lane-out/{name}.json").write_text(json.dumps({"placements": plan}))
    res["sec"] = round(time.time() - t0, 1); return res

if __name__ == "__main__":
    import csv
    lo, cnt, w, sec = map(int, sys.argv[1:5]); rows = list(csv.DictReader(open("models/benchmarks/grid-110.csv")))[lo:lo + cnt]; out = []
    if len(sys.argv) > 5: rows = [r for r in csv.DictReader(open("models/benchmarks/grid-110.csv")) if r["file"] in sys.argv[5].split(",")]
    with ProcessPoolExecutor(w) as ex:
        for r in ex.map(job, [(r["file"], int(r["n"]), sec) for r in rows]): out.append(r); print(json.dumps(r), flush=True)
    print("GAIN", sum(r.get("gain", 0) for r in out), "of", len(out))
