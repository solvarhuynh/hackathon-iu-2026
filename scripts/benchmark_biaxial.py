"""Audit the layout before a selected pass and the final JSON after all passes."""

import argparse
import csv
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.core import (  # noqa: E402
    COLUMN_PASSES,
    COLUMNS,
    MIXED,
    RANKED,
    RANKER,
    RELOCATE,
    RELOCATION_STEPS,
    solve,
)
from engine.geometry import TRAIN, Problem, check  # noqa: E402
from tests.audit_polygons import audit  # noqa: E402


def run(task):
    name, directory, extra_beam, ranked, budget = task
    p = Problem(json.loads((TRAIN / (name + ".json")).read_text()))
    selected = {"columns": COLUMNS, "mixed": MIXED, "relocate": RELOCATE}.get(
        ranked, RANKED
    )
    mixed_pieces = 0
    mixed_plan = None
    current = before = split = None
    rejected = 0
    ranked_end = ranked_sets = 0
    extra_strip_start = None
    strip_mm = 0
    extra_strip_gains = []

    def emit(kind, info, plan=None):
        nonlocal current, before, split, rejected, ranked_end, ranked_sets
        nonlocal extra_strip_start, strip_mm, mixed_pieces, mixed_plan
        if kind == "phase":
            strip_mm = info.get("strip_mm", 0)
            if (
                selected == RELOCATE
                and strip_mm in RELOCATION_STEPS
                and extra_strip_start is None
            ):
                extra_strip_start = time.monotonic()
            if ranked and split and not ranked_end and info["mode"] != selected:
                ranked_end = time.monotonic()
            measure = info.get("extra") if extra_beam else info["mode"] == 23
            if ranked:
                measure = info["mode"] == selected
            if selected == MIXED and budget == 110:
                # Measure the final order search against the 90 s prefix.
                measure = info.get("ordered", False)
            if measure and split is None:
                assert current is not None
                split, before = time.monotonic(), current
        if kind == "result" and info["improved"]:
            if info["mode"] == selected and split is not None:
                ranked_sets = (len(plan) - len(before)) // p.m
                if selected == MIXED:
                    mixed_pieces = info["mixed_pieces"]
                    mixed_plan = plan
                if selected == COLUMNS or strip_mm in RELOCATION_STEPS:
                    extra_strip_gains.append(str(strip_mm))
            current = plan
        if kind == "skip" and not info["reason"].startswith(("Hết", "Đã", "Chưa")):
            rejected += 1

    def verify(plan, phase):
        path = directory / phase / (name + ".json")
        path.write_text(
            json.dumps({"placements": plan}, allow_nan=False, separators=(",", ":"))
        )
        out = json.loads(path.read_text())
        r = check(p, out["placements"])
        if not r["valid"] or r["n"] > p.bound(1):
            raise ValueError((name, phase, r))
        return r

    start = time.monotonic()
    solution = solve(p, budget, "auto", emit=emit)
    end = time.monotonic()
    elapsed = end - start
    old = verify(solution if before is None else before, "before")
    new = verify(solution, "after")
    if old["n"] > new["n"]:
        raise ValueError(f"Regressed on {name}")
    result = dict(
        file=name,
        before=old["n"],
        n=new["n"],
        added=new["n"] - old["n"],
        area=p.area,
        old_wa=old["WA"],
        WA=new["WA"],
        min_gap=new["minGap"],
        old_time=round((split or end) - start, 4),
        seconds=round(elapsed, 4),
        extra=round(end - (split or end), 4),
        ran=int(split is not None),
        rejected=rejected,
    )
    if ranked:
        key = {RELOCATE: "relocate", COLUMNS: "column", MIXED: "mixed"}.get(
            selected, "ranked"
        )
        result[f"{key}_sets"] = ranked_sets
        result[f"{key}_seconds"] = round((ranked_end or end) - (split or end), 4)
        if selected == MIXED:
            result["budget"] = budget
            result["mixed_pieces"] = mixed_pieces
            if mixed_plan is not None:
                middle = verify(mixed_plan, "mixed")
                if middle["n"] != old["n"] + 1 or not 0 < mixed_pieces <= len(
                    mixed_plan
                ):
                    raise ValueError(f"Incorrect mixed batch on {name}")
        if selected == COLUMNS:
            result["budget"] = budget
            result["column_steps"] = " ".join(extra_strip_gains)
        if selected == RELOCATE:
            result["budget"] = budget
            if budget >= 60:
                result["extra_strip_sets"] = len(extra_strip_gains)
                result["extra_strip_steps"] = " ".join(extra_strip_gains)
                result["extra_strip_seconds"] = round(
                    end - (extra_strip_start or end), 4
                )
    return result


def audit_pair(task):
    directory, row = task
    name = row["file"] + ".json"
    data = json.loads((TRAIN / name).read_text())
    before = (directory / "before" / name).read_bytes()
    after = (directory / "after" / name).read_bytes()
    result = None
    for phase, blob in (("before", before), ("n", after)):
        if result is None or before != after:
            obj = json.loads(blob)
            assert set(obj) == {"placements"}
            result = audit(data, obj)
        assert result[0] == int(row[phase]), name
    if int(row.get("mixed_sets", 0)):
        middle = (directory / "mixed" / name).read_bytes()
        n, _, _ = audit(data, json.loads(middle)) if middle != after else result
        assert n == int(row["before"]) + 1
    _, count, gap = result
    assert abs(gap - float(row["min_gap"])) < 1e-6, name
    return count, gap


def verify_run(directory, names, workers):
    with (directory / "results.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert [r["file"] for r in rows] == names
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(audit_pair, [(directory, r) for r in rows]))
    counts, gaps = zip(*results, strict=True)
    saved = sum(float(r["old_wa"]) - float(r["WA"]) for r in rows)
    extra = sum(int(r["added"]) for r in rows)
    print(f"{len(names)} cases, {sum(counts)} pieces, minimum gap {min(gaps):.9f} mm")
    print(
        f"Selected pass and later passes: {extra} extra sets, {saved / 1e6:.6f} m² saved"
    )
    if {"mixed_sets", "column_sets", "ranked_sets", "relocate_sets"}.intersection(
        rows[0]
    ):
        # Load the historical results only here, after solving and auditing.
        baseline = "ranked.csv" if "relocate_sets" in rows[0] else "extra-beam.csv"
        if "column_sets" in rows[0]:
            baseline = "relocate-90.csv"
        if "mixed_sets" in rows[0]:
            baseline = "mixed-90.csv" if rows[0]["budget"] == "110" else "columns-90.csv"
        with (ROOT / "models/benchmarks" / baseline).open() as stream:
            reference = {r["file"]: r for r in csv.DictReader(stream)}
        delta = [int(r["n"]) - int(reference[r["file"]]["n"]) for r in rows]
        saved = sum(float(reference[r["file"]]["WA"]) - float(r["WA"]) for r in rows)
        print(
            f"Compared with {baseline}: {sum(delta):+d} sets, "
            f"{sum(x < 0 for x in delta)} regressions, {saved / 1e6:.6f} m² saved"
        )


def load_rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def summarize(rows):
    count = len(rows)
    seconds = sorted(float(r["seconds"]) for r in rows)
    saved = sum(float(r["prior_wa"]) - float(r["WA"]) for r in rows) / 1e6
    waste = sum(float(r["WA"]) for r in rows) / 1e6
    delta = [int(r["n"]) - int(r["prior_n"]) for r in rows]
    total = sum(int(r["n"]) for r in rows)
    print(
        f"{count} cases, {total} sets, {100 * (1 - waste / (9 * count)):.5f}%, "
        f"WA {waste:.6f} m², saved {saved:.6f} m², "
        f"up {sum(x > 0 for x in delta)}, same {delta.count(0)}, "
        f"down {sum(x < 0 for x in delta)}"
    )
    print(
        f"Runtime (s) mean {mean(seconds):.4f}, median {median(seconds):.4f}, "
        f"p95 {seconds[math.ceil(0.95 * count) - 1]:.4f}, max {seconds[-1]:.4f}"
    )


def combine_runs(output):
    # This report runs only after solving. Its inputs are never fed to solve().
    rows = load_rows(output / "pilot/results.csv")
    if len(rows) != 48:
        raise ValueError("Expected the 48 pilot cases")
    rows.extend(load_rows(output / "rest/results.csv"))
    bench = ROOT / "models/benchmarks"
    names = load_rows(bench / "holdout.csv")
    columns = "column_sets" in rows[0]
    mixed = "mixed_sets" in rows[0]
    baseline = "relocate-90.csv" if columns else "ranked.csv"
    if len(rows) != 200 or len({r["file"] for r in rows}) != 200:
        raise ValueError("Expected 200 unique cases")
    # The original 15 s probe had a single fixed budget and no budget column.
    budgets = {r.get("budget", "15") for r in rows}
    ordered = mixed and budgets == {"110"}
    if not ordered and budgets not in ({"15"}, {"45"}, {"90"}):
        raise ValueError("Expected a single budget across both runs")
    if (columns or mixed) and not ordered and budgets != {"90"}:
        raise ValueError("Column runs require a 90 second budget")
    if mixed:
        baseline = "mixed-90.csv" if ordered else "columns-90.csv"
    prior = load_rows(bench / baseline)
    for r, old, case in zip(rows, prior, names, strict=True):
        if not (r["file"] == old["file"] == case["file"]):
            raise ValueError(f"Case order mismatch at {r['file']}")
        area = float(r["area"])
        if ("mixed_sets" in r) != mixed:
            raise ValueError("Mixed measurement types")
        if mixed:
            if "column_sets" in r or "relocate_sets" in r:
                raise ValueError("Mixed measurement types")
            direct = int(r["mixed_sets"])
            gained = int(r["n"]) - int(r["before"])
            if (
                direct not in (0, 1)
                or direct > int(r["ran"])
                or direct > gained
                or (ordered and direct != gained)
                or gained != int(r["added"])
                or not 0 <= int(r["mixed_pieces"]) <= 1800
                or bool(direct) != bool(int(r["mixed_pieces"]))
            ):
                raise ValueError(f"Mixed column gain mismatch at {r['file']}")
        elif columns:
            if "column_sets" not in r or "relocate_sets" in r:
                raise ValueError("Mixed measurement types")
            steps = [float(v) for v in r["column_steps"].split()]
            gain = int(r["n"]) - int(r["before"])
            if (
                len(steps) != gain
                or int(r["column_sets"]) != gain
                or int(r["added"]) != gain
                or steps != [s for s, _ in COLUMN_PASSES if s in steps]
            ):
                raise ValueError(f"Column gain mismatch at {r['file']}")
        elif "relocate_sets" not in r or "column_sets" in r:
            raise ValueError("Mixed measurement types")
        if abs(area - float(old["area"])) > 1e-5:
            raise ValueError(f"Wrong run or area at {r['file']}")
        for source in (r, old):
            remaining = 9e6 - int(source["n"]) * area
            if not math.isclose(remaining, float(source["WA"]), abs_tol=1e-5):
                raise ValueError(f"WA mismatch at {r['file']}")
        if not float(r["min_gap"]) >= 1 or int(r["n"]) < int(r["before"]):
            raise ValueError(f"Invalid result at {r['file']}")
        r.setdefault("budget", "15")
        r["prior_n"] = old["n"]
        r["prior_wa"] = old["WA"]
    for group in (rows[:48], rows[48:], rows):
        summarize(group)
    filename = "columns.csv" if columns else "relocate.csv"
    with (output / ("mixed.csv" if mixed else filename)).open("x") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable geometry checks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("part", choices=("pilot", "rest", "report"))
    parser.add_argument("--seconds", type=int, choices=(15, 45, 90, 110), default=15)
    parser.add_argument("--verify-only", action="store_true")
    method = parser.add_mutually_exclusive_group()
    method.add_argument(
        "--ranked", choices=("model", "length", "relocate", "columns", "mixed")
    )
    method.add_argument(
        "--extra-beam",
        action="store_true",
        help="Measure the final four-branch pass against the biaxial incumbent.",
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.part == "report":
        combine_runs(args.output)
        return
    if args.seconds == 110 and args.ranked != "mixed":
        parser.error("The 110 second order search requires --ranked mixed")
    if args.ranked in ("columns", "mixed") and args.seconds < 90:
        parser.error("Column measurement requires --seconds 90")
    if args.seconds != 15 and args.ranked not in ("relocate", "columns", "mixed"):
        parser.error("Longer budgets require relocation or columns")
    if (
        args.ranked in ("model", "relocate", "columns", "mixed")
        and not args.verify_only
        and not RANKER.is_file()
    ):
        parser.error("The learned benchmark requires models/compaction-rank.txt")
    os.environ["SEAMNEST_BIAXIAL"] = "1"
    os.environ["SEAMNEST_EXTRA_BEAM"] = "1" if args.extra_beam else "0"
    os.environ["SEAMNEST_MIXED"] = "1" if args.ranked == "mixed" else "0"
    os.environ["SEAMNEST_COLUMNS"] = "1" if args.ranked == "columns" else "0"
    os.environ["SEAMNEST_RELOCATE"] = "1" if args.ranked == "relocate" else "0"
    os.environ["SEAMNEST_RANK"] = {"model": "1", "length": "length"}.get(
        args.ranked, "0"
    )
    os.environ.pop("SEAMNEST_SETTLE", None)
    os.environ.pop("SEAMNEST_SEPARATE", None)
    with (ROOT / "models/benchmarks/holdout.csv").open() as stream:
        names = [r["file"] for r in csv.DictReader(stream)]
    names = names[:48] if args.part == "pilot" else names[48:]
    directory = args.output / args.part
    if args.verify_only:
        verify_run(directory, names, args.workers)
        return
    directory.mkdir(parents=True, exist_ok=False)
    if args.ranked == "mixed":
        (directory / "mixed").mkdir()
    for phase in ("before", "after"):
        (directory / phase).mkdir()
    with (
        (directory / "results.csv").open("x") as stream,
        ProcessPoolExecutor(max_workers=args.workers) as pool,
    ):
        tasks = [
            (n, directory, args.extra_beam, args.ranked, args.seconds) for n in names
        ]
        for index, r in enumerate(pool.map(run, tasks)):
            if index == 0:
                writer = csv.DictWriter(stream, fieldnames=list(r), lineterminator="\n")
                writer.writeheader()
            writer.writerow(r)
            stream.flush()
            if r["added"] or index % 10 == 9:
                print(index + 1, r["file"], r["added"], r["seconds"], flush=True)
    verify_run(directory, names, args.workers)


if __name__ == "__main__":
    main()
