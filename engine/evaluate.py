"""End-to-end validation on the 200 cases excluded from XGBoost fitting."""

import argparse
import csv
import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial

from .core import solve
from .geometry import ROOT, TRAIN, Problem, check


def evaluate(row, save=False):
    name = row["file"]
    p = Problem(json.loads((TRAIN / (name + ".json")).read_text()))
    first = None
    best = -1
    box = None
    title = ""
    attempts = 0
    bad = 0

    def emit(event, info, plan=None):
        nonlocal first, best, title, box, attempts, bad
        if event == "result":
            attempts += 1
            if first is None:
                first = info["mode"]
            if info["mode"] == 0:
                box = info["n"]
            if info["improved"]:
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
    if not result["valid"] or result["n"] != best:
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
    )


def main():
    d = ROOT / "models" / "benchmarks"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("count", type=int, nargs="?", default=200)
    parser.add_argument("--report-only", action="store_true")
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
    with (d / "holdout.csv").open() as f:
        rows = list(csv.DictReader(f))[: args.count]
    if args.save:
        (ROOT / ".cache" / "placements").mkdir(exist_ok=True)
    out = []
    with (
        ThreadPoolExecutor(max_workers=args.workers) as pool,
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
    return dict(
        count=len(rows),
        valid=sum(str(r["valid"]) == "True" for r in rows),
        sets=sum(int(r["n"]) for r in rows),
        meanUtil=mean(float(r["util"]) * 100 for r in rows),
        meanSeconds=mean(float(r["seconds"]) for r in rows),
        maxSeconds=max(float(r["seconds"]) for r in rows),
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


def report_only(d):
    def read(name):
        with (d / name).open() as f:
            return list(csv.DictReader(f))

    rows = read("evaluation.csv")
    baseline = read("baseline.csv")
    report = summary(rows)
    report["comparison"] = comparison(rows, baseline)
    # The first 48 baseline cases were used to tune the search parameters.
    pilot = {r["file"] for r in baseline[:48]}
    report["outsidePilot"] = comparison(
        [r for r in rows if r["file"] not in pilot], baseline
    )
    print(report)
    (d / "evaluation.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
