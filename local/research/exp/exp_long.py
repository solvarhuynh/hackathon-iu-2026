"""Experiment G1: how short can SeamNest itself build n + 1 kits?

Start from the kit count of an existing verified layout, let the engine search for
n + 1 kits on a longer sheet, then tighten the length after every success
(used - 4 mm). Every accepted layout is verified on the longer sheet. The best
layout and its length are saved, a length <= 6000 is a real extra kit.

  .venv/bin/python exp_long.py --plans .cache/base110 --out .cache/long --jobs 6
"""
import argparse, csv, json, os, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from engine import core  # noqa: E402
from engine.geometry import TRAIN, Problem, check  # noqa: E402

PASSES = [(21, 2.0, 4.0, 4), (32, 2.4, 9.0, 2), (33, 2.5, 8.0, 2), (34, 2.5, 8.0, 5),
          (31, 2.25, 4.0, 3), (20, 1.6, 8.5, 60), (32, 2.4, 9.0, 3), (33, 4.1, 8.0, 4),
          (39, 2.8, 9.0, 88), (38, 2.5, 9.0, 110), (35, 3.15, 9.0, 130), (32, 3.15, 9.0, 2),
          (33, 2.2, 8.0, 21), (35, 2.05, 9.0, 110), (34, 2.15, 9.0, 5), (32, 2.1, 9.0, 2),
          (33, 2.85, 8.0, 4), (33, 2.5, 8.0, 12), (32, 2.4, 9.0, 1), (34, 3.05, 9.0, 5),
          (32, 3.65, 9.0, 2), (35, 2.85, 8.0, 152), (33, 3.25, 8.0, 2)]

def job(task):
    name, plans, out, budget, start = task
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text()))
    n = len({b["set_id"] for b in json.loads((plans / f"{name}.json").read_text())["placements"]})
    area = (n + 1) * p.area
    res = dict(file=name, n=n, dens=round(area / 9e6, 4))
    if area > 0.955 * 9e6:
        return {**res, "length": None, "note": "dense"}
    L = max(6000 * start, area / 1500 / 0.86)
    best, hist, t0 = None, [], time.monotonic()
    k = miss = 0
    while time.monotonic() - t0 < budget and (best is None or best > 6000):
        mode, step, sec, rounds = PASSES[k % len(PASSES)]
        if k >= len(PASSES):
            step *= 1 + 0.031 * (k // len(PASSES))
        k += 1
        p.L, p.sheet = L, L * p.W
        try:
            plan, meta = core.trial(p, mode, seconds=min(sec, budget - (time.monotonic() - t0) + .3),
                                    step=step, rounds=rounds, target=n + 1)
        except subprocess.TimeoutExpired:
            plan = None
        ok = bool(plan) and len(plan) == (n + 1) * p.m and check(p, plan, 1)["valid"]
        if ok:
            u = max(q[0] for b in plan for q in b["vertices"])
            best = u
            hist.append((round(time.monotonic() - t0, 1), mode, round(step, 2), round(u, 1)))
            (out / f"{name}.json").write_text(json.dumps({"placements": plan}))
            L = max(6000.0, u - 4) if u > 6000 else 6000.0
            miss = 0
        else:
            miss += 1
            if best is None and miss % 6 == 0:
                L += 60
    valid = 0
    if best is not None and best <= 6000:
        p.L, p.sheet = 6000, 9_000_000
        valid = int(check(p, plan, 1)["valid"] and check(p, plan, 1)["n"] == n + 1)
    return {**res, "length": best and round(best, 1), "over": best and round(best - 6000, 1),
            "gain": valid, "tried": k, "sec": round(time.monotonic() - t0, 1), "hist": hist}

ap = argparse.ArgumentParser()
ap.add_argument("--plans", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--budget", type=float, default=240)
ap.add_argument("--start", type=float, default=1.045)
ap.add_argument("--jobs", type=int, default=6)
ap.add_argument("--count", type=int, default=48)
ap.add_argument("--files", default="")
a = ap.parse_args()
names = [r["file"] for r in csv.DictReader(open(ROOT / "models/benchmarks/holdout.csv"))][:a.count]
names = a.files.split(",") if a.files else names
a.out.mkdir(parents=True, exist_ok=True)
rows = []
with ProcessPoolExecutor(a.jobs) as pool:
    for r in pool.map(job, [(n, a.plans, a.out, a.budget, a.start) for n in names]):
        print(json.dumps(r), flush=True)
        rows.append(r)
(a.out / "summary.json").write_text(json.dumps(rows))
ov = sorted(r["over"] for r in rows if r["length"])
print("gained", sum(r.get("gain", 0) for r in rows), "of", len(rows), "over(mm) median",
      ov[len(ov) // 2] if ov else None, "min", ov[:8])
