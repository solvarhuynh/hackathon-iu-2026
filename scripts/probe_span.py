"""Paired diagnostic on the next set after mixed-110. No benchmark enters solve()."""

import argparse
import csv
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import core
from engine.geometry import ROOT, TRAIN, Problem, check
from tests.audit_polygons import audit


def run(task):
    row, folder, rule, angle = task
    name = row["file"]
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text()))
    target = int(row["n"]) + 1
    if angle:
        # Standalone experiment. This is not a complete auto run.
        step, budget = core.ROW_PASS[1], 15.0
    else:
        _, step, cap, _ = core.SPAN_PASS
        budget = min(cap, max(0, 110 - float(row["seconds"]) - 0.15))
    if budget < 0.5:
        return [name, rule, target, budget, "skip", 0, 0, None]
    try:
        plan, meta = core.trial(
            p, core.COLUMNS, seconds=budget, step=step, target=target, rounds=rule
        )
    except subprocess.TimeoutExpired:
        return [name, rule, target, budget, "timeout", budget, 0, None]
    gap = None
    outcome = "timeout" if meta["aborted"] else "miss"
    if plan:
        path = folder / f"{name}-{rule}.json"
        path.write_text(json.dumps({"placements": plan}, allow_nan=False))
        obj = json.loads(path.read_text())
        stats = check(p, obj["placements"])
        assert stats["valid"] and stats["n"] == target
        n, m, gap = audit(p.data, obj)
        assert n == target and m == target * p.m and gap >= 1
        outcome = "hit"
    return [
        name,
        rule,
        target,
        round(budget, 4),
        outcome,
        meta["seconds"],
        p.area / 1e6 if plan else 0,
        gap,
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output", type=Path)
    ap.add_argument("--rest", action="store_true")
    ap.add_argument(
        "--angles",
        action="store_true",
        help="Separate 15 s paired test of guided angles at 2.2 mm",
    )
    args = ap.parse_args()
    directory = ROOT / "models/benchmarks"
    with (directory / "mixed-110.csv").open() as f:
        rows = list(csv.DictReader(f))
    with (directory / "holdout.csv").open() as f:
        assert [r["file"] for r in rows] == [r["file"] for r in csv.DictReader(f)]
    folder = args.output
    folder.mkdir(parents=True, exist_ok=False)
    tests = rows[48:] if args.rest else rows[:48]
    with (
        (folder / "report.csv").open("x") as fp,
        ProcessPoolExecutor(max_workers=4) as pool,
    ):
        out = csv.writer(fp, lineterminator="\n")
        out.writerow(
            ["file", "rule", "target", "budget", "status", "seconds", "saved_m2", "gap"]
        )
        rules = (2, core.ROW_PASS[3] if args.angles else core.SPAN_PASS[3])
        for row in pool.map(
            run, [(x, folder, r, args.angles) for x in tests for r in rules]
        ):
            out.writerow(row)
            fp.flush()
            if row[4] == "hit":
                print(row, flush=True)


if __name__ == "__main__":
    main()
