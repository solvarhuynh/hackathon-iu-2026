"""Experiment F: PackingSolver (irregular) on IU kits.
mode=odx : OpenDimensionX, k kits on a 1500 strip -> minimal length (density).
mode=feas: Feasibility, k kits on the real 6000 x 1500 sheet.
Run with ~/ps-venv/bin/python from ~/seamnest.
"""

import argparse
import csv
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
SEP = 1.02


def load(name):
    return json.loads((ROOT / "data/iu/train" / f"{name}.json").read_text())


def solve(task):
    import packingsolver.irregular as psi
    name, k, mode, seconds = task
    d = load(name)
    b = psi.InstanceBuilder()
    b.set_objective(psi.Objective.OpenDimensionX if mode == "odx" else psi.Objective.Feasibility)
    L = d["L"] if mode == "feas" else d["L"] * 3
    b.add_bin_type(psi.build_rectangle(0, L, 0, d["W"]), copies=1, item_bin_minimum_spacing=0.0)
    b.set_item_item_minimum_spacing(SEP)
    for p in d["pieces"]:
        b.add_item_type(psi.build_shape([tuple(v) for v in p["vertices"]]),
                        copies=p["quantity"] * k, allowed_rotations=[(0, 360, False)])
    inst = b.build()
    prm = psi.OptimizeParameters()
    prm.time_limit = seconds
    prm.verbosity_level = 0
    t0 = time.monotonic()
    out = psi.optimize(inst, prm)
    el = time.monotonic() - t0
    s = out.solution
    area = sum(
        0.5 * abs(sum(v[i][0] * v[(i + 1) % len(v)][1] - v[(i + 1) % len(v)][0] * v[i][1]
                      for i in range(len(v)))) * p["quantity"]
        for p in d["pieces"] for v in [p["vertices"]])
    res = dict(file=name, k=k, mode=mode, seconds=round(el, 1),
               items=s.number_of_items(), need=sum(p["quantity"] for p in d["pieces"]) * k)
    if mode == "odx":
        res["length"] = round(s.x_max(), 2)
        res["density"] = round(k * area / (s.x_max() * d["W"]), 4) if s.x_max() > 0 else 0
    else:
        res["feasible"] = int(s.feasible() and res["items"] == res["need"])
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", default="set_000846")
    ap.add_argument("--k", default="36")
    ap.add_argument("--mode", default="odx")
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    tasks = [(f, int(k), m, a.seconds) for f in a.files.split(",")
             for k in a.k.split(",") for m in a.mode.split(",")]
    with ProcessPoolExecutor(a.jobs) as pool:
        for r in pool.map(solve, tasks):
            print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
