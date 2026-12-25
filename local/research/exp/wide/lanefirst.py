"""Bound of a lane-first plan: slots of fixed height along the whole roll, types change inside a slot."""
import json, sys, os, random, subprocess, time, math
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
sys.path.insert(0, os.getcwd())
from engine import core
from engine.geometry import Problem
def kinds(f, n):
    p = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text())); d = f"/tmp/kinds-{f}.txt"
    subprocess.run([".cache/nest-d"], input=core.encode(p, 40, 1.0, 2.0, (), 1, 3.5, (), n)[0], capture_output=True, text=True, env={**os.environ, "LANE_KINDS": d})
    out = {}
    for l in open(d):
        q = l.split(); out.setdefault(int(q[0]), []).append((int(q[1]), float(q[2])))
    return p, out
def main(f, n, sec=20):
    p, K = kinds(f, n); ids = sorted(K); area = [p.areas[i] for i in ids]; need = np.array([p.ps[i]["quantity"] * n for i in ids], float)
    W = 1501; R = np.zeros((W + 1, len(ids)))
    for j, i in enumerate(ids):
        for h, r in K[i]: R[h:, j] = np.maximum(R[h:, j], r)
    m = len(ids)
    def lp(sl):
        k = len(sl); c = np.zeros(k * m + 1); c[-1] = 1
        A = []; b = []
        for j in range(m):
            row = np.zeros(k * m + 1); row[[l * m + j for l in range(k)]] = [-R[h, j] for h in sl]; A.append(row); b.append(-need[j])
        for l in range(k):
            row = np.zeros(k * m + 1); row[l * m:(l + 1) * m] = 1; row[-1] = -1; A.append(row); b.append(0)
        r = linprog(c, A_ub=np.array(A), b_ub=b, method="highs"); return (r.fun, r.x) if r.status == 0 else (1e9, None)
    hs = sorted({h for i in ids for h, _ in K[i]}); rng = random.Random(1); best = (1e9, None); t0 = time.time()
    while time.time() - t0 < sec:
        # random start: draw kinds weighted by density
        sl = []; left = W
        while True:
            c = [h for h in hs if h <= left]
            if not c: break
            h = rng.choice(c); sl.append(h); left -= h
        cur = lp(sl)[0]; T = 60; idle = 0
        while idle < 60 and time.time() - t0 < sec:
            q = sl[:]; a = rng.randrange(len(q)); op = rng.random()
            if op < .5:
                i = hs.index(min(hs, key=lambda x: abs(x - q[a]))) + rng.randint(-6, 6); q[a] = hs[max(0, min(len(hs) - 1, i))]
            elif op < .75: q[a] = rng.choice(hs)
            elif op < .87 and len(q) > 1: q.pop(a)
            else: q.append(rng.choice(hs))
            while sum(q) > W: q.pop(rng.randrange(len(q)))
            if not q: continue
            # use the slack for the slot that gains most
            v = lp(q)[0]; idle += 1; T *= .97
            if v < cur or rng.random() < math.exp((cur - v) / T): sl, cur = q, v
            if cur < best[0] - .5: best = (cur, sorted(sl)); idle = 0
    x = lp(best[1])[1]; k = len(best[1]); mix = [(best[1][l], {ids[j]: round(x[l * m + j]) for j in range(m) if x[l * m + j] > 30}) for l in range(k)]
    sw = sum(max(0, len(d) - 1) for _, d in mix)
    print(f, n, f"lane-first {best[0]:.0f} slots {best[1]} width {sum(best[1])} switches {sw}")
    if len(sys.argv) > 3: print("   ", mix)
main(sys.argv[1], int(sys.argv[2]))
