"""Benchmark the balanced 15-second schedule. Baselines are only read for comparison."""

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
from engine.geometry import ROOT, TRAIN, Problem, check
from tests.audit_polygons import audit

bench = ROOT / "models/benchmarks"


def run(task):
    name, d, enabled = task
    for key in list(os.environ):
        if key.startswith("SEAMNEST_"):
            del os.environ[key]
    os.environ["SEAMNEST_SPRINT"] = str(int(enabled))
    p = Problem(json.loads((TRAIN / (name + ".json")).read_bytes()))
    history = []
    wins = []
    last = 0
    rejected = 0

    def record(kind, info, plan=None):
        nonlocal last, rejected
        if kind == "phase":
            history.append([info["title"], round(time.monotonic() - t, 3)])
        elif kind == "result" and info["improved"] and info["n"] > last:
            wins.append([info["mode"], info["n"], info["elapsed"]])
            last = info["n"]
        elif kind == "skip" and not info["reason"].startswith(("Hết", "Đã", "Chưa")):
            rejected += 1

    t = time.monotonic()
    plan = core.solve(p, 15, "auto", emit=record)
    elapsed = time.monotonic() - t
    path = d / (name + ".json")
    path.write_text(
        json.dumps({"placements": plan}, allow_nan=False, separators=(",", ":"))
    )
    loaded = json.loads(path.read_bytes())
    stats = check(p, loaded["placements"])
    if not stats["valid"] or stats["n"] != last:
        raise ValueError((name, stats["errors"]))
    (d / (name + ".log")).write_text(json.dumps([wins, history], ensure_ascii=False))
    return dict(
        file=name,
        n=last,
        WA=stats["WA"],
        util=stats["util"],
        pieces=len(plan),
        min_gap=stats["minGap"],
        seconds=round(elapsed, 4),
        winner=wins[-1][0],
        found_s=wins[-1][2],
        rejected=rejected,
    )


def verify(task):
    name, d = task
    data = json.loads((TRAIN / (name + ".json")).read_bytes())
    result = json.loads((d / (name + ".json")).read_bytes())
    if list(result) != ["placements"] or (data["L"], data["W"]) != (6000, 1500):
        raise ValueError(name)
    n, m, gap = audit(data, result)
    return n, m, gap, 9e6 - n * Problem(data).area


def rows(filename):
    with filename.open() as f:
        return list(csv.DictReader(f))


def compare(values, reference):
    baseline = {x["file"]: x for x in reference}
    if len(baseline) != len(reference) or len({x["file"] for x in values}) != len(
        values
    ):
        raise ValueError("Duplicate samples")
    before = [baseline[x["file"]] for x in values]
    diffs = [int(x["n"]) - int(y["n"]) for x, y in zip(values, before, strict=True)]
    old = sum(float(x["WA"]) for x in before) / 1e6
    saved = old - sum(float(x["WA"]) for x in values) / 1e6
    return dict(
        count=len(values),
        previousMeanUtil=100 * (1 - old / (9 * len(values))),
        previousWA=old,
        previousMeanSeconds=statistics.mean(float(x["seconds"]) for x in before),
        savedWA=saved,
        extraSets=sum(diffs),
        improved=sum(d > 0 for d in diffs),
        equal=diffs.count(0),
        regressed=sum(d < 0 for d in diffs),
    )


def summary(values):
    wall = sorted(float(x["seconds"]) for x in values)
    wa = sum(float(x["WA"]) for x in values) / 1e6
    baseline = rows(bench / "evaluation.csv")
    starts = {x["file"]: int(x["n_best3"]) for x in baseline}
    report = dict(
        count=len(values),
        valid=len(values),  # An invalid export aborts the run.
        sets=sum(int(x["n"]) for x in values),
        totalWA=wa,
        meanUtil=100 * (1 - wa / (9 * len(values))),
        meanSeconds=statistics.mean(wall),
        medianSeconds=statistics.median(wall),
        p95Seconds=wall[math.ceil(0.95 * len(wall)) - 1],
        maxSeconds=max(wall),
        pieces=sum(int(x["pieces"]) for x in values),
        minGap=min(float(x["min_gap"]) for x in values),
        rejected=sum(int(x["rejected"]) for x in values),
        better=sum(int(x["n"]) > starts[x["file"]] for x in values),
        worse=sum(int(x["n"]) < starts[x["file"]] for x in values),
        comparison=compare(values, baseline),
        vsRelocate=compare(values, rows(bench / "relocate-15.csv")),
    )
    print(json.dumps(report), flush=True)
    return report


def main():
    if not __debug__:
        raise RuntimeError("The independent audit needs assertions. Run without -O.")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("part", choices=["pilot", "rest", "combine"])
    ap.add_argument("--control", action="store_true")
    a = ap.parse_args()
    names = [x["file"] for x in rows(bench / "holdout.csv")]
    if a.part == "combine":
        data = rows(a.dir / "pilot/report.csv") + rows(a.dir / "rest/report.csv")
        if [r["file"] for r in data] != names or len(names) != 200:
            raise ValueError("Incomplete or out-of-order results")
        # Re-open every file at publication time. An incomplete audit cannot
        # be mistaken for a full run by concatenating two partial CSVs.
        tasks = [
            (name, a.dir / ("pilot" if i < 48 else "rest"))
            for i, name in enumerate(names)
        ]
        with ProcessPoolExecutor(max_workers=4) as pool:
            for row, (n, m, gap, wa) in zip(data, pool.map(verify, tasks), strict=True):
                if (
                    (n, m) != (int(row["n"]), int(row["pieces"]))
                    or gap < 1
                    or not math.isclose(gap, float(row["min_gap"]), abs_tol=1e-6)
                    or not math.isclose(wa, float(row["WA"]), abs_tol=1e-5)
                    or not math.isclose(
                        wa, 9e6 * (1 - float(row["util"])), abs_tol=1e-5
                    )
                ):
                    raise ValueError(row["file"])
        with (a.dir / "report.csv").open("w") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(data)
        report = summary(data)
        report["pilot"] = summary(data[:48])
        report["outsidePilot"] = summary(data[48:])
        (a.dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        return
    names = names[:48] if a.part == "pilot" else names[48:]
    d = a.dir / a.part
    d.mkdir(parents=True, exist_ok=False)
    out = []
    with ProcessPoolExecutor(max_workers=4) as pool, (d / "report.csv").open("x") as f:
        for i, x in enumerate(pool.map(run, [(n, d, not a.control) for n in names])):
            if not i:
                w = csv.DictWriter(f, fieldnames=list(x), lineterminator="\n")
                w.writeheader()
            w.writerow(x)
            f.flush()
            out.append(x)
            print(i + 1, x["file"], x["n"], x["seconds"], x["winner"], flush=True)
        for x, (n, m, g, wa) in zip(
            out, pool.map(verify, [(n, d) for n in names]), strict=True
        ):
            assert (
                (n, m) == (x["n"], x["pieces"])
                and g >= 1
                and abs(g - x["min_gap"]) < 1e-6
                and abs(wa - x["WA"]) < 1e-5
            )
    summary(out)


if __name__ == "__main__":
    main()
