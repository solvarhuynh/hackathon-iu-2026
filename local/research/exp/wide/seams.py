"""Smallest seam between two full-width lattice blocks of different types, in mm of roll length.
A block is a lattice cut after any of its r phases, turned or not, at the bottom or top of the width.
Seam = extra length on top of (pieces / rate) of both blocks. 0 means the lattice simply goes on."""
import json, math, sys, os
from pathlib import Path
import numpy as np
sys.path.insert(0, os.getcwd())
from engine.geometry import Problem
S = 6.0; W = 1501.0; N = int(W / S) + 1; R = .505
def contour(v, a):
    """min and max x per row for the piece turned by a, lower left corner of its inflated box at 0,0"""
    c, s = math.cos(a), math.sin(a); p = np.c_[c*v[:, 0]-s*v[:, 1], s*v[:, 0]+c*v[:, 1]]; p -= p.min(0) - R
    q = np.roll(p, -1, 0); m = int(p[:, 1].max() / S) + 2; lo = np.full(m, 1e9); hi = np.full(m, -1e9)
    for (x0, y0), (x1, y1) in zip(p, q):
        if y0 > y1: x0, y0, x1, y1 = x1, y1, x0, y0
        for j in range(max(0, int((y0 - R) / S)), min(m - 1, int((y1 + R) / S)) + 1):
            t0 = 0 if y1 - y0 < 1e-9 else min(1, max(0, (j*S - R - y0) / (y1 - y0))); t1 = 1 if y1 - y0 < 1e-9 else min(1, max(0, ((j+1)*S + R - y0) / (y1 - y0)))
            xa, xb = x0 + t0*(x1-x0), x0 + t1*(x1-x0); lo[j] = min(lo[j], xa - R, xb - R); hi[j] = max(hi[j], xa + R, xb + R)
    return lo, hi
def centre(v, a):
    """x of the centroid from the lower left corner of the inflated box"""
    c, s = math.cos(a), math.sin(a); x = c*v[:, 0]-s*v[:, 1]; y = s*v[:, 0]+c*v[:, 1]; x2, y2 = np.roll(x, -1), np.roll(y, -1); z = x*y2 - x2*y
    return ((x + x2) * z).sum() / 3 / z.sum() - x.min() + R
def cuts(v, k):
    """[(left contour of the rest, right contour of the first part)] around every cut of one period, nominal cut at 0"""
    typ, h, rate, kind, r, c, a, kk, u, i, vx, y1, per, bx, by, inset = k; cell = .6; units = []
    if kind == "r":
        P = u * cell
        for q in range(r): units.append((((q//2)*vx + (q % 2)*i) % u * cell + (q % 2)*inset, (q//2)*per + (q % 2)*y1, a + (q % 2)*math.pi))
    else:
        P = per; low = max(0, kk) * cell; units.append((0, low + inset, a - math.pi/2))
        if kind == "a": units.append((y1, low - kk*cell, a + math.pi/2))
    f = {q[2]: contour(v, q[2]) for q in units}
    seq = sorted((x + t*P, y, b) for t in range(-6, 7) for x, y, b in units); n0 = 6 * len(units); out = []
    H = N if kind == "r" and r > 1 else int(h / S) + 1
    # Nominal position of the cut before unit m, by centroids, so turning the block by 180 degrees keeps it.
    g = {q[2]: centre(v, q[2]) for q in units}
    x0 = np.mean([q[0] + g[q[2]] for q in seq[n0:n0+len(units)]]) - P / 2
    for m in range(len(units)):
        L = np.full(H + 40, 1e9); Rr = np.full(H + 40, -1e9); at = x0 + m * P / len(units)
        for j, (x, y, b) in enumerate(seq):
            lo, hi = f[b]; o = int(round(y / S)); e = min(len(lo), H + 40 - o)
            if j < n0 + m: Rr[o:o+e] = np.maximum(Rr[o:o+e], hi[:e] + x - at)
            else: L[o:o+e] = np.minimum(L[o:o+e], lo[:e] + x - at)
        out.append((L[:H], Rr[:H]))
    return out
def fill(c, sign):  # rows without material take part with their neighbour value
    return np.where(np.abs(c) > 1e8, -sign * 1e8, c)
def blocks(v, ks):
    A = []  # rows of (left, right) contours for full-width blocks
    for k in ks:
        kind, r, c, h = k[3], k[4], k[5], k[1]; cs = cuts(v, k)
        cs += [(-b[::-1], -a[::-1]) for a, b in cs]  # turned by 180 degrees
        if kind == "r" and r > 1:
            for a, b in cs: A.append((k, 1, a, b))
        else: A.append((k, c, cs))
    return A
if __name__ == "__main__":
    f = sys.argv[1]; p = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text())); need = [q["quantity"] for q in p.ps]
    K = {}
    for l in open(f"run/rich/{f}.txt"):
        q = l.split()
        if len(q) == 16: K.setdefault(int(q[0]), []).append((int(q[0]), int(q[1]), float(q[2]), q[3], int(q[4]), int(q[5]), float(q[6]), *map(int, q[7:11]), *map(float, q[11:])))
    big = max(p.areas); ids = [i for i in K if p.areas[i] > .2 * big]; ids.sort(key=lambda i: -p.areas[i] * need[i])
    rng = np.random.default_rng(1); B = {}
    for i in ids:
        ks = [k for k in K[i] if k[3] == "r" and k[4] > 1]; top = max(k[2] for k in ks)
        ks = sorted(ks, key=lambda k: -k[2])[:60]
        L = []; Rr = []; cost = []
        for _, _, a, b in blocks(np.array(p.ps[i]["vertices"], float), ks): L.append(a); Rr.append(b)
        cost = np.repeat([1 / k[2] for k in ks], [2 * k[4] for k in ks]); B[i] = (np.array(L), np.array(Rr), cost, [k for k in ks for _ in range(2 * k[4])])
    print(f, "types", [(i, need[i], len(p.ps[i]["vertices"]), "%.0fx%.0f" % tuple(np.ptp(np.array(p.ps[i]["vertices"], float), 0))) for i in ids])
    M = np.zeros((len(ids), len(ids)))
    for x, i in enumerate(ids):
        for y, j in enumerate(ids):
            RA = np.where(B[i][1] < -1e8, -1e6, B[i][1]); LB = np.where(B[j][0] > 1e8, 1e6, B[j][0]); best = 1e9
            for q in range(len(RA)): best = min(best, float((RA[q] - LB).max(1).min()))
            M[x, y] = best
    print(np.round(M).astype(int))
