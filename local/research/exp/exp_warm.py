"""Experiment B: Sparrow warm-started from SeamNest's verified n-kit layout plus
one extra kit appended beyond x = L. Sparrow then shrinks the strip; success iff
a feasible layout with length <= L is found. Result rebuilt and checked on L x W.

  .venv/bin/python exp_warm.py --binary ~/sparrow/target/release/sparrow \
      --plans .cache/base110 --out .cache/warm --seconds 60 --jobs 4
"""

import argparse
import csv
import json
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from engine.geometry import TRAIN, Problem, check, fit, placed  # noqa: E402

SEP = 1.02


def items_of(p, kits):
    return [
        dict(id=i, demand=v["quantity"] * kits,
             orientation={"rotation": {"mode": "continuous"}},
             shape={"type": "simple_polygon", "data": v["vertices"]})
        for i, v in enumerate(p.ps)
    ]


def run_sparrow(binary, job, inst, seconds, seed=7):
    job.mkdir(parents=True, exist_ok=True)
    (job / "input.json").write_text(json.dumps(inst))
    with (job / "run.log").open("w") as log:
        subprocess.run(
            [str(binary), "-i", "input.json", "-t", str(int(seconds)), "-s", str(seed),
             "--workers", os.getenv("SP_WORKERS", "1")],
            cwd=job, stdout=log, stderr=subprocess.STDOUT, timeout=seconds * 3 + 60,
            env={**os.environ, "RAYON_NUM_THREADS": os.getenv("SP_WORKERS", "1")})
    f = job / "output" / f"final_{inst['name']}.json"
    return json.loads(f.read_text())["solution"] if f.exists() else None


def poses_of(sol):
    return [(b["item_id"], math.radians(b["transformation"]["rotation"]),
             *b["transformation"]["translation"]) for b in sol["layout"]["placed_items"]]


def to_plan(p, poses, dx, dy):
    counts = [0] * len(p.ps)
    out = []
    for i, a, x, y in poses:
        sid = 1 + counts[i] // p.ps[i]["quantity"]
        counts[i] += 1
        out.append(placed(p, (i, a, x + dx, y + dy), sid))
    return out


def job(task):
    binary, plans, out, name, seconds = task
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text()))
    base = json.loads((plans / f"{name}.json").read_text())["placements"]
    n = len({b["set_id"] for b in base})
    t0 = time.monotonic()
    # 1) a compact single kit (Sparrow, 8 s) used as the extra kit
    one = run_sparrow(binary, out / name / "one",
                      dict(name="one", strip_height=p.W + 2 * SEP,
                           min_item_separation=SEP, items=items_of(p, 1)), 8)
    extra = poses_of(one)
    ex_min = min(q[0] for pc in to_plan(p, extra, 0, 0) for q in pc["vertices"])
    # 2) warm start: SeamNest poses shifted by +SEP, extra kit after x = L
    placed_items = []
    for b in base:
        i, a, x, y = fit(p, b)
        placed_items.append(dict(item_id=i, transformation=dict(
            rotation=math.degrees(a), translation=[x + SEP, y + SEP])))
    shift = p.L + 2 * SEP + SEP - ex_min
    for i, a, x, y in extra:
        placed_items.append(dict(item_id=i, transformation=dict(
            rotation=math.degrees(a), translation=[x + shift, y])))
    width = p.L + 2 * SEP + SEP + one["strip_width"]
    inst = dict(name="warm", strip_height=p.W + 2 * SEP, min_item_separation=SEP,
                items=items_of(p, n + 1),
                solution=dict(strip_width=width, density=0.5, run_time_sec=0,
                              layout=dict(container_id=0, placed_items=placed_items,
                                          density=0.5)))
    sol = run_sparrow(binary, out / name / "warm", inst, seconds)
    el = time.monotonic() - t0
    res = dict(file=name, n=n, start_width=round(width, 2), seconds=round(el, 1))
    if sol is None:
        return {**res, "final_width": None, "ok": 0}
    pl = to_plan(p, poses_of(sol), 0, 0)
    pts = [q for pc in pl for q in pc["vertices"]]
    x0 = min(q[0] for q in pts)
    y0 = min(q[1] for q in pts)
    pl = to_plan(p, poses_of(sol), -x0, -y0)
    length = max(q[0] for pc in pl for q in pc["vertices"])
    st = check(p, pl) if length <= p.L else {"valid": False, "n": 0}
    if st["valid"]:
        (out / name / "best.json").write_text(json.dumps({"placements": pl}))
    return {**res, "final_width": round(sol["strip_width"], 2),
            "length": round(length, 2), "over_mm": round(length - p.L, 2),
            "ok": int(st["valid"] and st["n"] == n + 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", type=Path, required=True)
    ap.add_argument("--plans", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--count", type=int, default=48)
    a = ap.parse_args()
    names = [r["file"] for r in csv.DictReader(open(ROOT / "models/benchmarks/holdout.csv"))][:a.count]
    names = [n for n in (os.getenv("SP_FILES").split(",") if os.getenv("SP_FILES") else names) if (a.plans / f"{n}.json").exists()]
    tasks = [(a.binary.resolve(), a.plans.resolve(), a.out.resolve(), n, a.seconds) for n in names]
    a.out.mkdir(parents=True, exist_ok=True)
    rows = []
    with ProcessPoolExecutor(a.jobs) as pool:
        for r in pool.map(job, tasks):
            print(json.dumps(r), flush=True)
            rows.append(r)
    with open(a.out / "summary.csv", "w", newline="") as s:
        w = csv.DictWriter(s, fieldnames=sorted({k for r in rows for k in r}))
        w.writeheader()
        w.writerows(rows)
    print("gained kits:", sum(r["ok"] for r in rows), "of", len(rows))


if __name__ == "__main__":
    main()
