"""Run the full offline contest solver (auto, 110 s) on holdout files with a given
environment, save verified JSON, write a CSV. Env vars SEAMNEST_* are passed
through from the caller (contest flags are always set).

  .venv/bin/python exp_run.py --out .cache/run-s093 --count 48 --workers 8 \
      --env SEAMNEST_STEP_SCALE=0.93
"""

import argparse
import csv
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

CONTEST = dict(SEAMNEST_MIXED="1", SEAMNEST_ALNS="1", SEAMNEST_SPAN="1",
               SEAMNEST_ADAPTIVE="1", SEAMNEST_GRID_RETRY="1")


def run(task):
    name, out, budget, env = task
    os.environ.update(env)
    from engine import core
    from engine.geometry import TRAIN, Problem, check, read_placements
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text()))
    t0 = time.monotonic()
    plan = core.solve(p, budget, "auto")
    sec = time.monotonic() - t0
    path = out / f"{name}.json"
    path.write_text(json.dumps({"placements": plan}))
    st = check(p, read_placements(path.read_text()))
    return dict(file=name, n=st["n"] if st["valid"] else 0, valid=int(st["valid"]),
                area=p.area, seconds=round(sec, 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--count", type=int, default=48)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--budget", type=float, default=110)
    ap.add_argument("--env", action="append", default=[])
    ap.add_argument("--files", default="")
    a = ap.parse_args()
    env = dict(CONTEST)
    env.update(dict(e.split("=", 1) for e in a.env))
    names = [r["file"] for r in csv.DictReader(open(ROOT / "models/benchmarks/holdout.csv"))]
    names = a.files.split(",") if a.files else names[a.offset:a.offset + a.count]
    a.out.mkdir(parents=True, exist_ok=True)
    rows = []
    with ProcessPoolExecutor(a.workers) as pool:
        for r in pool.map(run, [(n, a.out.resolve(), a.budget, env) for n in names]):
            rows.append(r)
            print(json.dumps(r), flush=True)
    with open(a.out / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    util = sum(r["n"] * r["area"] for r in rows) / 9e6 / len(rows)
    print(f"kits {sum(r['n'] for r in rows)} util {util:.4%} env {env}")


if __name__ == "__main__":
    main()
