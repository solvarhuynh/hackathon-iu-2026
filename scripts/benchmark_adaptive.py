"""Measure the complete, offline contest solver and attribute actual gains."""

import argparse
import csv
import json
import math
import os
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine import core
from engine.geometry import ROOT, TRAIN, Problem
from scripts.benchmark_alns import verified
from tests.audit_polygons import audit


def run(job):
    name, folder = job
    started = time.monotonic()
    data = json.loads((TRAIN / f"{name}.json").read_text())
    p = Problem(data)
    first = last = None
    gains = []
    trials = []
    rejected = 0
    best = 0

    def emit(kind, info, candidate=None):
        nonlocal first, last, best, rejected
        if kind == "phase":
            if info["mode"] == core.ALNS and first is None:
                first = best
            if info.get("adaptive") and last is None:
                last = best
            trials.append(info["title"])
        if kind == "skip" and not info["reason"].startswith(("Đã", "Chưa", "Hết")):
            rejected += 1
        if kind == "result" and info["improved"]:
            if first is not None and info["n"] > best:
                gains.append(info["title"])
            best = info["n"]

    start = time.monotonic()
    plan = core.solve(p, core.LIMIT, "auto", emit=emit)
    seconds = time.monotonic() - start
    path = folder / f"{name}.json"
    stats = verified(p, path, plan)
    wall = time.monotonic() - started
    if wall >= 120 or not plan or stats["n"] != best or stats["minGap"] < 1:
        raise RuntimeError((name, wall, stats))
    return dict(
        file=name,
        before_alns=first if first is not None else best,
        before_tail=last if last is not None else best,
        n=best,
        WA=p.sheet - best * p.area,
        gap=stats["minGap"],
        area=p.area,
        seconds=round(seconds, 4),
        wall=round(wall, 4),
        pieces=len(plan),
        rejected=rejected,
        passes=len(trials),
        gains=" + ".join(gains),
    )


def verify(job):
    row, folder = job
    name = row["file"] + ".json"
    n, m, gap = audit(
        json.loads((TRAIN / name).read_text()), json.loads((folder / name).read_text())
    )
    assert n == row["n"] and m == row["pieces"] and gap >= 1
    assert abs(gap - row["gap"]) < 1e-6
    return m


def report(rows, refs):
    diffs = [r["n"] - int(refs[r["file"]]["n"]) for r in rows]
    wa = sum(r["WA"] for r in rows) / 1e6
    t = sorted(r["seconds"] for r in rows)
    print(
        len(rows),
        "files",
        sum(r["n"] for r in rows),
        "sets",
        "gain/equal/loss",
        sum(v > 0 for v in diffs),
        diffs.count(0),
        sum(v < 0 for v in diffs),
        "WA",
        wa,
        "util",
        (1 - wa / (len(rows) * 9)) * 100,
        "mean/p50/p95/max",
        statistics.mean(t),
        statistics.median(t),
        t[math.ceil(0.95 * len(t)) - 1],
        t[-1],
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--part", choices=("pilot", "rest", "all"), default="all")
    parser.add_argument("--grid-retry", action="store_true")
    parser.add_argument("--lanes", type=int, default=0, help="lane searches per file")
    args = parser.parse_args()
    for name in list(os.environ):
        if name.startswith("SEAMNEST_"):
            del os.environ[name]
    os.environ.update(
        SEAMNEST_MIXED="1", SEAMNEST_ALNS="1", SEAMNEST_SPAN="1", SEAMNEST_ADAPTIVE="1"
    )
    if args.grid_retry:
        os.environ["SEAMNEST_GRID_RETRY"] = "1"
    os.environ["SEAMNEST_LANES"] = str(args.lanes)
    bench = ROOT / "models/benchmarks"
    with (bench / "alns-110.csv").open() as f:
        ref = {r["file"]: r for r in csv.DictReader(f)}
    with (bench / "holdout.csv").open() as f:
        names = [r["file"] for r in csv.DictReader(f)]
    assert len(names) == len(ref) == 200 and names == list(ref)
    args.folder.mkdir(parents=True, exist_ok=False)
    allrows = []
    with (args.folder / "results.csv").open("x") as out, ProcessPoolExecutor(4) as pool:
        for label, files in [("pilot", names[:48]), ("rest", names[48:])]:
            if args.part not in ("all", label):
                continue
            rows = []
            for r in pool.map(run, [(n, args.folder) for n in files]):
                r["archived"] = int(ref[r["file"]]["n"])
                if not allrows:
                    writer = csv.DictWriter(
                        out, fieldnames=list(r), lineterminator="\n"
                    )
                    writer.writeheader()
                writer.writerow(r)
                out.flush()
                allrows.append(r)
                rows.append(r)
                if r["n"] != r["archived"] or r["gains"] or r["rejected"]:
                    print(len(allrows), r, flush=True)
            pieces = sum(pool.map(verify, [(r, args.folder) for r in rows]))
            print(label, "independent verification", pieces, flush=True)
            report(rows, ref)
    if len(allrows) == 200:
        report(allrows, ref)


if __name__ == "__main__":
    main()
