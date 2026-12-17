"""Measure the ALNS tail alone or the live auto 110 s portfolio. Offline only."""

import argparse
import csv
import json
import math
import os
import statistics
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine import core
from engine.cli import read_placements
from engine.geometry import ROOT, TRAIN, Problem, check
from tests.audit_polygons import audit


def verified(p, path, plan):
    path.write_text(
        json.dumps({"placements": plan}, allow_nan=False, separators=(",", ":"))
    )
    result = read_placements(path.read_text())
    stats = check(p, result)
    if not stats["valid"] or stats["n"] > p.bound(1):
        raise ValueError((path, stats))
    return stats


def measure(job):
    row, folder, probe = job
    name = row["file"]
    p = Problem(json.loads((TRAIN / (name + ".json")).read_text()))
    if abs(p.area - float(row["area"])) > 1e-5:
        raise ValueError(f"Different input for {name}")
    n0 = int(row["n"])
    mode, step, cap, rounds = core.ALNS_PASS
    before = current = None
    start = split = None
    status = "skip"
    count = 0
    rejected = 0
    if probe:
        # Only the isolated diagnostic uses the archived count and time.
        # The C++ solver receives a target, never the identity or layout.
        budget = min(cap, 110 - float(row["seconds"]) - 0.15)
        old_time = None
        seconds = 0.0
        plan = None
        n = n0
        if budget >= 0.35 and n0 < p.bound(1):
            start = time.monotonic()
            try:
                plan, meta = core.trial(
                    p, mode, seconds=budget, step=step, rounds=rounds, target=n0 + 1
                )
                status = "timeout" if meta["aborted"] else "miss"
                count = meta["repairs"]
            except subprocess.TimeoutExpired:
                status = "timeout"
            seconds = time.monotonic() - start
        extra = seconds
    else:

        def emit(kind, info, candidate=None):
            nonlocal before, current, split, status, count, rejected
            if kind == "phase" and info["mode"] == mode:
                split = time.monotonic()
                before = current
                status = "miss"
            elif kind == "result" and info["improved"]:
                current = candidate
                if info["mode"] == mode:
                    count = info["repairs"]
            elif kind == "skip":
                if not info["reason"].startswith(("Đã", "Chưa", "Hết")):
                    if split:
                        raise ValueError((name, info))
                    rejected += 1
                if split and not info["reason"].startswith("Đã"):
                    status = "timeout"

        start = time.monotonic()
        plan = core.solve(p, 110, "auto", emit=emit)
        end = time.monotonic()
        seconds = end - start
        old_time = (split or end) - start
        extra = end - (split or end)
        if seconds > 120 or not plan:
            raise ValueError((name, seconds))
        old = verified(p, folder / (name + "-before.json"), before if split else plan)
        n = old["n"]
    gap = None
    after = n
    if plan:
        new = verified(p, folder / (name + ".json"), plan)
        after, gap = new["n"], new["minGap"]
        if after > n:
            status = "hit"
        if not n <= after <= n + 1 or (probe and after != n + 1):
            raise ValueError((name, n, after))
    return dict(
        file=name,
        archived=n0,
        before=n,
        n=after,
        added=after - n,
        WA=p.sheet - after * p.area,
        saved_m2=(after - n) * p.area / 1e6,
        gap=gap,
        old_seconds=round(old_time, 4) if old_time is not None else None,
        seconds=round(seconds, 4),
        extra=round(extra, 4),
        status=status,
        rejected=rejected,
        hit_iteration=count if after > n else None,
    )


def independent(job):
    row, folder, probe = job
    name = row["file"]
    if probe and not row["added"]:
        return 0
    data = json.loads((TRAIN / (name + ".json")).read_text())
    path = folder / (name + ".json")
    n, m, gap = audit(data, json.loads(path.read_text()))
    assert n == row["n"] and abs(gap - row["gap"]) < 1e-6 and gap >= 1
    if not probe:
        prior = folder / (name + "-before.json")
        if prior.read_bytes() != path.read_bytes():
            assert audit(data, json.loads(prior.read_text()))[0] == row["before"]
    return m


def summary(rows):
    times = sorted(r["seconds"] for r in rows)
    print(
        f"{len(rows)} cases, additions={sum(r['added'] for r in rows)}, "
        f"saved={sum(r['saved_m2'] for r in rows):.8f} m², "
        f"p50/p95/max={statistics.median(times):.4f}/{times[math.ceil(0.95 * len(times)) - 1]}/{max(times)}",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--probe", action="store_true", help="Isolated n+1 trial, never a full run"
    )
    parser.add_argument("--part", choices=("pilot", "rest", "all"), default="all")
    args = parser.parse_args()
    for k in list(os.environ):
        if k.startswith("SEAMNEST_"):
            del os.environ[k]
    os.environ.update(SEAMNEST_ALNS="1", SEAMNEST_MIXED="1", SEAMNEST_SPAN="0")
    directory = ROOT / "models/benchmarks"
    with (directory / "mixed-110.csv").open() as f:
        ref = list(csv.DictReader(f))
    with (directory / "holdout.csv").open() as f:
        assert len(ref) == 200 and [r["file"] for r in ref] == [
            r["file"] for r in csv.DictReader(f)
        ]
    args.folder.mkdir(parents=True, exist_ok=False)
    stages = {"pilot": ref[:48], "rest": ref[48:]}
    allrows = []
    with (args.folder / ("probe.csv" if args.probe else "full.csv")).open("x") as f:
        with ProcessPoolExecutor(max_workers=4) as pool:
            for phase, inputs in stages.items():
                if args.part not in (phase, "all"):
                    continue
                results = []
                for row in pool.map(
                    measure, [(r, args.folder, args.probe) for r in inputs]
                ):
                    if not allrows:
                        writer = csv.DictWriter(
                            f, fieldnames=list(row), lineterminator="\n"
                        )
                        writer.writeheader()
                    allrows.append(row)
                    results.append(row)
                    writer.writerow(row)
                    f.flush()
                    if row["added"] or row["n"] != row["archived"]:
                        print(row, flush=True)
                count = sum(
                    pool.map(
                        independent, [(r, args.folder, args.probe) for r in results]
                    )
                )
                print(phase, "verified pieces", count)
                summary(results)
    if len(allrows) == 200:
        summary(allrows)


if __name__ == "__main__":
    main()
