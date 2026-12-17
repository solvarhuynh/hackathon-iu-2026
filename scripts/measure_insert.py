"""G0: measure one extra set on the first 48 saved biaxial layouts, before squeezing."""

import argparse
import csv
import json
import math
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.core import encode  # noqa: E402
from engine.geometry import TRAIN, Problem, check, placed  # noqa: E402
from tests.audit_polygons import audit  # noqa: E402

COUNT, ROUNDS, STEP, SECONDS = 48, 6, 1.8, 15


def build_probe(directory):
    binary = Path(directory) / "measure_insert"
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O3",
            "-ffast-math",
            "-Wall",
            "-Wextra",
            "-DSEAMNEST_MEASURE_INSERT",
            str(ROOT / "engine/nest.cpp"),
            "-o",
            str(binary),
        ],
        check=True,
    )
    return binary


def probe(binary, p, incumbent):
    original = check(p, incumbent)
    if not original["valid"] or not original["n"]:
        raise ValueError("G0 requires a verified, nonempty incumbent")
    target = original["n"] + 1
    packet, _ = encode(p, 24, 1, STEP, (), ROUNDS, SECONDS, incumbent, target)
    start = time.monotonic()
    result = subprocess.run(
        [binary],
        input=packet,
        text=True,
        capture_output=True,
        check=True,
        timeout=SECONDS + 1,
    )
    elapsed = time.monotonic() - start
    # The strip solver pads both ends of L by half the working gap.
    padded = p.L + 1.01
    extended = copy(p)
    extended.L = p.L + padded * 0.03
    extended.sheet = extended.L * p.W
    lines = iter(result.stdout.splitlines())
    attempts = complete = 0
    best = None
    progress = 0.0
    timed_out = False
    for line in lines:
        seed, count, internal, area, stopped = line.split()
        if int(seed) != attempts:
            raise ValueError("Missing attempt in probe output")
        attempts += 1
        timed_out |= bool(int(stopped))
        progress = max(progress, float(area))
        if not int(count):
            continue
        if int(count) != target:
            raise ValueError("Unexpected set count")
        candidate = list(incumbent)
        for _ in range(p.m):
            i, angle, x, y = next(lines).split()
            pose = (int(i), float(angle), float(x), float(y))
            candidate.append(placed(p, pose, target))
        output = json.loads(json.dumps({"placements": candidate}, allow_nan=False))
        layout = output["placements"]
        # A valid temporary layout is evidence for G0 only, never a scored solution.
        stats = check(extended, layout)
        if not stats["valid"] or stats["n"] != target:
            raise ValueError(f"Invalid insertion at seed {seed}: {stats['errors'][:1]}")
        used = max(
            max(x for x, _ in part["vertices"])
            if "vertices" in part
            else part["center"][0] + p.r[p.ids[part["piece_id"]]]
            for part in layout
        )
        if abs(used + 1.01 - float(internal)) > 1e-6:
            raise ValueError("Strip and exported lengths disagree")
        complete += 1
        if best is None or used < best:
            best = used
    if attempts != ROUNDS and not timed_out:
        raise ValueError("Incomplete probe output")
    over = None if best is None else (best - p.L) / p.L
    return dict(
        n=original["n"],
        target=target,
        attempts=attempts,
        complete=complete,
        best_inserted_fraction=round(progress / p.area, 8),
        used_mm=best,
        over=over,
        pass_g0=int(over is not None and over <= 0.02),
        timed_out=int(timed_out),
        seconds=round(elapsed, 6),
    )


def measure(task):
    binary, path, row = task
    name = row["file"] + ".json"
    p = Problem(json.loads((TRAIN / name).read_text()))
    obj = json.loads((path / name).read_text())
    n, pieces, gap = audit(p.data, obj)
    if (
        set(obj) != {"placements"}
        or n != int(row["n"])
        or abs(gap - float(row["min_gap"])) > 1e-6
    ):
        raise ValueError(f"{name} does not match the biaxial baseline")
    return dict(
        file=row["file"],
        pieces=pieces,
        min_gap=gap,
        **probe(binary, p, obj["placements"]),
    )


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable independent geometry checks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--placements", type=Path, required=True, help="Biaxial pilot/after directory"
    )
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    base = ROOT / "models/benchmarks"
    with (base / "holdout.csv").open() as stream:
        names = [row["file"] for row in csv.DictReader(stream)][:COUNT]
    with (base / "biaxial.csv").open() as stream:
        rows = list(csv.DictReader(stream))[:COUNT]
    if len(set(names)) != COUNT or names != [row["file"] for row in rows]:
        raise ValueError("Pilot order does not match holdout.csv")
    with tempfile.TemporaryDirectory() as tmp:
        binary = build_probe(tmp)
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            results = list(
                pool.map(measure, [(binary, args.placements, r) for r in rows])
            )
    writer = csv.DictWriter(
        sys.stdout, fieldnames=list(results[0]), lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(results)
    hits = sum(r["pass_g0"] for r in results)
    needed = math.ceil(0.60 * COUNT)
    print(
        f"G0 {hits}/{COUNT}, need {needed}. {'PASS' if hits >= needed else 'STOP'}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
