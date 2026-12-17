"""End-to-end validation on the 200 cases excluded from XGBoost fitting."""

import argparse
import csv
import json
import statistics
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from decimal import Decimal
from functools import partial

from .core import MODES, solve, trial
from .geometry import ROOT, TRAIN, Problem, check


def evaluate(row, save=False):
    name = row["file"]
    p = Problem(json.loads((TRAIN / (name + ".json")).read_text()))
    first = None
    first_n = None
    cold = []
    best = -1
    box = None
    title = ""
    attempts = 0
    bad = 0
    beam_started = None
    beam_seconds = 0.0
    beam_sets = 0
    settle_started = None
    settle_seconds = 0.0
    settle_sets = 0

    def emit(event, info, plan=None):
        nonlocal first, first_n, best, title, box, attempts, bad
        nonlocal beam_started, beam_seconds, beam_sets
        nonlocal settle_started, settle_seconds, settle_sets
        if event == "phase" and info["mode"] == 21:
            beam_started = time.monotonic()
        if event == "phase" and info["mode"] == 22:
            settle_started = time.monotonic()
        if beam_started is not None and event in ("result", "skip"):
            beam_seconds += time.monotonic() - beam_started
            beam_started = None
        if settle_started is not None and event in ("result", "skip"):
            settle_seconds += time.monotonic() - settle_started
            settle_started = None
        if event == "result":
            attempts += 1
            if first is None:
                first = info["mode"]
                first_n = info["n"]
            if attempts <= 3:
                cold.append(info["n"])
            if info["mode"] == 0:
                box = info["n"]
            if info["improved"]:
                if info["mode"] == 21:
                    beam_sets += info["n"] - max(0, best)
                if info["mode"] == 22:
                    settle_sets += info["n"] - max(0, best)
                best = info["n"]
                title = info["title"]
        if event == "skip":
            if not info["reason"].startswith(("Hết", "Chưa", "Đã")):
                bad += 1

    start = time.monotonic()
    output = solve(p, 15, "auto", emit=emit)
    elapsed = time.monotonic() - start
    blob = json.dumps({"placements": output}, allow_nan=False, separators=(",", ":"))
    result = check(p, json.loads(blob)["placements"])
    if not result["valid"] or result["n"] != best or best > p.bound(1):
        raise ValueError(name)
    if save:
        path = ROOT / ".cache" / "placements" / (name + ".json")
        tmp = path.with_suffix(".tmp")
        tmp.write_text(blob)
        tmp.replace(path)
    return dict(
        file=name,
        first=first,
        expected=int(row["first_mode"]),
        first_n=first_n,
        matches_labels=first_n == int(row["first_n"])
        and max(cold) == int(row["best3_n"]),
        upper=p.bound(1),
        n_box=box,
        n_best3=int(row["best3_n"]),
        n=best,
        area=p.area,
        util=result["util"],
        WA=result["WA"],
        min_gap=result["minGap"],
        strategy=title,
        seconds=round(elapsed, 4),
        valid=result["valid"],
        attempts=attempts,
        rejected=bad,
        beam_sets=beam_sets,
        beam_seconds=round(beam_seconds, 4),
        settle_sets=settle_sets,
        settle_seconds=round(settle_seconds, 4),
    )


def pilot(d, workers):
    """Offline diagnostic only. Reconstruct a better solution from scratch."""
    with (d / "previous.csv").open() as f:
        rows = list(csv.DictReader(f))[:48]
    strategies = [(11, 2), (14, 2), (15, 2), (17, 2), (18, 2.5), (16, 3), (19, 1.4)]

    def case(row):
        p = Problem(json.loads((TRAIN / (row["file"] + ".json")).read_text()))
        before = int(row["n"])
        out = dict(file=row["file"], previous=before)
        for mode, step in strategies:
            placements, meta = trial(
                p, mode, seconds=15, step=step, target=before + 1, rounds=12
            )
            r = check(p, placements)
            if meta["aborted"] or not r["valid"] or (r["n"] and r["n"] <= before):
                raise ValueError((row["file"], mode))
            out[f"mode{mode}"] = max(0, r["n"] - before)
        return out

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(case, rows))
    keys = [f"mode{mode}" for mode, _ in strategies]
    with (d / "pilot.csv").open("w") as f:
        writer = csv.DictWriter(
            f, fieldnames=["file", "previous", *keys], lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(results)
    for (mode, step), k in zip(strategies, keys, strict=True):
        print(MODES[mode], step, sum(r[k] > 0 for r in results))
    print("Combined", sum(any(r[k] for k in keys) for r in results))


def main():
    d = ROOT / "models" / "benchmarks"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("count", type=int, nargs="?", default=200)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--report-only", action="store_true")
    action.add_argument(
        "--pilot",
        action="store_true",
        help="Compare individual search policies on the 48 tuning cases",
    )
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument(
        "--save",
        action="store_true",
        help="Save the evaluated outputs in .cache/placements/ for the independent auditor",
    )
    args = parser.parse_args()
    if args.report_only:
        return report_only(d)
    if not 1 <= args.count <= 200 or args.workers < 1:
        parser.error("Use 1-200 samples and at least one worker.")
    if args.pilot:
        return pilot(d, args.workers)
    with (d / "holdout.csv").open() as f:
        rows = list(csv.DictReader(f))[: args.count]
    if args.save:
        (ROOT / ".cache" / "placements").mkdir(exist_ok=True)
    out = []
    with (
        # Run separate offline solvers. Geometry validation in one worker
        # must not hold the Python interpreter lock of another timed run.
        ProcessPoolExecutor(max_workers=args.workers) as pool,
        (ROOT / ".cache" / "evaluation.csv").open("w") as h,
    ):
        for i, r in enumerate(pool.map(partial(evaluate, save=args.save), rows)):
            if not i:
                w = csv.DictWriter(h, fieldnames=list(r), lineterminator="\n")
                w.writeheader()
            w.writerow(r)
            out.append(r)
            h.flush()
            if (i + 1) % 10 == 0:
                print(i + 1, flush=True)
    if len(rows) == 200:
        (ROOT / ".cache" / "evaluation.csv").replace(d / "evaluation.csv")
        report_only(d)
    else:
        print(summary(out))


def summary(rows):
    mean = statistics.mean
    times = sorted(float(r["seconds"]) for r in rows)
    return dict(
        count=len(rows),
        valid=sum(str(r["valid"]) == "True" for r in rows),
        sets=sum(int(r["n"]) for r in rows),
        meanUtil=mean(float(r["util"]) * 100 for r in rows),
        meanSeconds=mean(times),
        medianSeconds=statistics.median(times),
        p95Seconds=times[(95 * len(times) - 1) // 100],
        maxSeconds=times[-1],
        totalWA=sum(float(r["WA"]) for r in rows) / 1e6,
        firstMismatch=sum(r["first"] != r["expected"] for r in rows),
        better=sum(int(r["n"]) > int(r["n_best3"]) for r in rows),
        worse=sum(int(r["n"]) < int(r["n_best3"]) for r in rows),
        rejected=sum(int(r["rejected"]) for r in rows),
    )


def comparison(current, previous):
    old = {r["file"]: r for r in previous}
    if len(old) != len(previous) or len({r["file"] for r in current}) != len(current):
        raise ValueError("Duplicate sample in benchmark")
    diffs = []
    for r in current:
        base = old[r["file"]]
        if abs(float(base["area"]) - float(r["area"])) > 1e-6:
            raise ValueError(r["file"])
        diffs.append(int(r["n"]) - int(base["n"]))
    before = summary([old[r["file"]] for r in current])
    after = summary(current)
    delta = before["totalWA"] - after["totalWA"]
    return dict(
        count=len(diffs),
        previousMeanUtil=before["meanUtil"],
        meanUtil=after["meanUtil"],
        previousMeanSeconds=before["meanSeconds"],
        previousWA=before["totalWA"],
        savedWA=delta,
        reductionPercent=100 * delta / before["totalWA"] if before["totalWA"] else None,
        extraSets=sum(diffs),
        improved=sum(x > 0 for x in diffs),
        equal=diffs.count(0),
        regressed=sum(x < 0 for x in diffs),
    )


def target_90(rows):
    """Optimistic lower bounds for a 90% mean on the fixed 9 m² sheets."""
    used = Decimal(0)
    headroom = []
    for r in rows:
        area = Decimal(str(r["area"]))
        n, upper = int(r["n"]), int(r["upper"])
        if not 0 <= n <= upper or area <= 0:
            raise ValueError("Invalid benchmark bounds")
        used += n * area
        if n < upper:
            headroom.append((area, upper - n))
    deficit = max(Decimal(0), len(rows) * 8_100_000 - used)

    # Each extra kit saves its area. Treating every theoretical slot as
    # attainable can only underestimate the number of improvements needed.
    def minimum(gains):
        remaining = deficit
        count = 0
        for gain, limit in sorted(gains, reverse=True):
            if remaining <= gain * limit:
                whole, rest = divmod(remaining, gain)
                return count + int(whole) + int(rest > 0)
            remaining -= gain * limit
            count += limit
        return None if remaining else count

    def scenario(k):
        extra = sum(area * min(k, limit) for area, limit in headroom)
        return float((used + extra) / (len(rows) * 90_000))

    return dict(
        additionalAreaM2=float(deficit / 1_000_000),
        minExtraSets=minimum(headroom),
        minImprovedCases=minimum((area * limit, 1) for area, limit in headroom),
        meanUtilOneMore=scenario(1),
        meanUtilTwoMore=scenario(2),
    )


def report_only(d):
    def read(name):
        with (d / name).open() as f:
            return list(csv.DictReader(f))

    rows = read("evaluation.csv")
    baseline = read("before-beam.csv")
    if len(rows) != len(baseline) or {r["file"] for r in rows} != {
        r["file"] for r in baseline
    }:
        raise ValueError("Benchmark inputs changed")
    report = summary(rows)
    if "beam_sets" in rows[0]:
        report["beam"] = dict(
            improved=sum(int(r["beam_sets"]) > 0 for r in rows),
            extraSets=sum(int(r["beam_sets"]) for r in rows),
            savedWA=sum(int(r["beam_sets"]) * float(r["area"]) for r in rows) / 1e6,
            meanSeconds=statistics.mean(float(r["beam_seconds"]) for r in rows),
        )
    report["comparison"] = comparison(rows, baseline)
    if "settle_sets" in rows[0]:
        report["settle"] = dict(
            improved=sum(int(r["settle_sets"]) > 0 for r in rows),
            extraSets=sum(int(r["settle_sets"]) for r in rows),
            meanSeconds=statistics.mean(float(r["settle_seconds"]) for r in rows),
        )
    report["target90"] = target_90(rows)    # On this fixed-sheet benchmark the score of a complete set is its area.
    report["meanUpperUtil"] = 100 * statistics.mean(
        int(r["upper"]) * float(r["area"]) / 9000000 for r in rows
    )
    report["atLeast90"] = sum(float(r["util"]) >= 0.90 for r in rows)
    report["below90ByBound"] = sum(
        int(r["upper"]) * float(r["area"]) < 8100000 for r in rows
    )
    report["labelMismatch"] = sum(r["matches_labels"] != "True" for r in rows)
    report["reachedBound"] = sum(int(r["n"]) == int(r["upper"]) for r in rows)
    # The first 48 baseline cases were used to tune the search parameters.
    pilot = {r["file"] for r in baseline[:48]}
    report["pilot"] = comparison([r for r in rows if r["file"] in pilot], baseline)
    report["outsidePilot"] = comparison(
        [r for r in rows if r["file"] not in pilot], baseline
    )
    print(report)
    (d / "evaluation.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
