"""Second check of exported polygon coordinates using only NumPy.

This exercise deliberately bypasses the solver and GEOS. See README for usage.
Checks planar edge crossings, containment and minimum vertex-to-segment distance.
"""

import csv
import json
import math
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def edges(v):
    return np.roll(v, -1, axis=0) - v


def contains(v, d, point):
    z = point - v
    active = (z[:, 1] > 0) != (z[:, 1] > d[:, 1])
    ray = cross(d[active], z[active]) * d[active, 1]
    return bool(np.count_nonzero(ray > 0) % 2)


def dist2(p, a, d):
    # Matrix entry i,j is the distance from vertex i to segment j, squared.
    z = p[:, None] - a
    t = np.clip(np.sum(z * d, axis=2) / np.sum(d * d, axis=1), 0, 1)
    delta = z - t[..., None] * d
    return float(np.min(np.sum(delta * delta, axis=2)))


def separation(a, b):
    u, v = edges(a), edges(b)
    if contains(a, u, b[0]) or contains(b, v, a[0]):
        return 0
    z = b - a[:, None]
    side_a = cross(u[:, None], z)
    side_b = cross(v, -z)
    if np.any(
        (side_a * np.roll(side_a, -1, axis=1) < 0)
        & (side_b * np.roll(side_b, -1, axis=0) < 0)
    ):
        return 0
    return math.sqrt(min(dist2(a, b, v), dist2(b, a, u)))


def audit(data, output):
    shapes = {p["id"]: np.asarray(p["vertices"], dtype=float) for p in data["pieces"]}
    target = Counter({p["id"]: p["quantity"] for p in data["pieces"]})
    sets = defaultdict(Counter)
    polys = []
    eps = 1e-6
    for obj in output["placements"]:
        key, sid = obj["piece_id"], obj["set_id"]
        assert type(sid) is int and key in shapes
        sets[sid][key] += 1
        a, b = shapes[key], np.asarray(obj["vertices"], dtype=float)
        assert b.shape == a.shape and np.isfinite(b).all()
        assert (b >= -eps).all() and (b <= np.array([data["L"], data["W"]]) + eps).all()
        x, y = a - a.mean(0), b - b.mean(0)
        left, _, right = np.linalg.svd(x.T @ y)
        rotation = left @ right
        assert np.linalg.det(rotation) > 0
        assert np.max(np.linalg.norm(x @ rotation - y, axis=1)) <= eps
        polys.append(b)
    assert all(c == target for c in sets.values())
    lo = np.array([v.min(0) for v in polys])
    hi = np.array([v.max(0) for v in polys])
    best = float("inf")
    for i, a in enumerate(polys[:-1]):
        margin = np.maximum(0, np.maximum(lo[i] - hi[i + 1 :], lo[i + 1 :] - hi[i]))
        lower = np.linalg.norm(margin, axis=1)
        for k in np.argsort(lower):
            if lower[k] >= best:
                break
            j = i + 1 + k
            best = min(best, separation(a, polys[j]))
            assert best >= 1 - eps, (i, j, best)
    return len(sets), len(polys), best


ROOT = Path(__file__).resolve().parents[1]


def audit_saved(name):
    src = ROOT / "data" / "iu" / "train" / (name + ".json")
    out = ROOT / ".cache" / "placements" / (name + ".json")
    return audit(json.loads(src.read_text()), json.loads(out.read_text()))


def audit_all():
    with (ROOT / "models" / "benchmarks" / "evaluation.csv").open() as f:
        rows = list(csv.DictReader(f))
    total = 0
    closest = math.inf
    with ProcessPoolExecutor(max_workers=4) as pool:
        for row, (n, count, gap) in zip(
            rows, pool.map(audit_saved, [r["file"] for r in rows]), strict=True
        ):
            assert n == int(row["n"]), row["file"]
            assert abs(gap - float(row["min_gap"])) < 1e-6, row["file"]
            total += count
            closest = min(closest, gap)
    print(f"Verified {len(rows)} files, {total} pieces, smallest gap {closest:.9f} mm.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O for assertions.")
    if sys.argv[1:] == ["--all"]:
        audit_all()
        raise SystemExit(0)
    if len(sys.argv) != 3:
        raise SystemExit("Pass a polygons-only input and its placements JSON.")
    source, solution = (json.loads(Path(arg).read_text()) for arg in sys.argv[1:])
    print("sets, pieces, minimum gap (mm)", audit(source, solution))
