"""Test inserting one more set into saved IU layouts. This is an offline diagnostic only."""

import argparse
import csv
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely as sh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.core import trial  # noqa: E402
from engine.geometry import TRAIN, Problem, check  # noqa: E402


def rectangle_possible(length, width, shapes, area):
    """Necessary condition for an empty rectangle of any orientation.

    A successful screen does not prove the pieces can be packed. We allow
    the rectangle to touch the old layout and ignore all internal gaps.
    """
    # A larger rectangle can be trimmed to exactly 'area'. Let its long
    # side be a, with sqrt(area) <= a <= limit, and its other side area/a.
    limit = math.hypot(length, width)
    for fraction in (0.30, 0.40, 0.45, 0.48, 0.49, 0.499, 0.499):
        if limit * limit < area - 0.01:
            return False
        radius = fraction * area / limit
        if 2 * radius > width:
            return False
        if radius <= 0.05:
            return True
        # Erode the rectangle by a disk. Its connected interior must be
        # contained in a single free component of the possible disk centers.
        # Under-buffer the obstacles so rounding only increases available room.
        inner = sh.box(radius, radius, length - radius, width - radius)
        obstacles = sh.union_all(sh.buffer(shapes, radius - 0.05, quad_segs=6))
        regions = sh.get_parts(sh.difference(inner, obstacles))
        # (a-2r)(area/a-2r) decreases for a >= sqrt(area).
        minimum = (limit - 2 * radius) * (area / limit - 2 * radius)
        regions = regions[
            (~sh.is_empty(regions)) & (sh.area(regions) >= minimum - 0.01)
        ]
        if not len(regions):
            return False
        x, y, u, v = sh.bounds(regions).T
        # The long side of the eroded rectangle is at most this diagonal.
        limit = min(limit, max(np.hypot(u - x, v - y)) + 2 * radius + 0.001)
    return limit * limit >= area - 0.01


def reinsert(problem, layout, count, release):
    # Try fixed incumbents first. In the separate tail test keep only pieces
    # whose entire outline lies before the cut. Always preserve set IDs.
    if release:
        attempts = [(20, 1.6, 34, 3.3, frac) for frac in (0.90, 0.78, 0.60)]
    else:
        attempts = [
            (17, 1.0, 8, 1.3, 1.0),
            (13, 1.8, 8, 1.4, 1.0),
            (20, 1.6, 25, 2.6, 1.0),
        ]
    for mode, step, rounds, seconds, frac in attempts:
        pins = (
            layout
            if frac == 1
            else [
                b for b in layout if max(x for x, _ in b["vertices"]) < frac * problem.L
            ]
        )
        proposal, _ = trial(
            problem,
            mode,
            seconds=seconds,
            step=step,
            rounds=rounds,
            target=count + 1,
            pins=pins,
        )
        if proposal:
            result = check(problem, json.loads(json.dumps(proposal, allow_nan=False)))
            if not result["valid"] or proposal[: len(pins)] != pins:
                raise ValueError("Invalid candidate or moved lock")
            if result["n"] > count:
                return result["n"] - count
    return 0


def inspect(task):
    row, placements, probe = task
    name = row["file"] + ".json"
    p = Problem(json.loads((TRAIN / name).read_text()))
    if any(p.r):
        raise ValueError(f"{name} requires a polygon-only input")
    layout = json.loads((placements / name).read_text())["placements"]
    valid = check(p, layout)
    if not valid["valid"] or valid["n"] != int(row["n"]):
        raise ValueError(f"{name} does not match the benchmark")
    shapes = [sh.Polygon(obj["vertices"]) for obj in layout]
    possible = rectangle_possible(p.L, p.W, shapes, p.area)
    record = dict(
        file=row["file"],
        n=valid["n"],
        util=valid["util"],
        area_mm2=p.area,
        tail_mm=p.L - sh.total_bounds(shapes)[2],
        possible=int(possible),
        insert_gain="",
        repack_gain="",
    )
    if probe and valid["util"] < 0.8:
        record.update(
            insert_gain=reinsert(p, layout, valid["n"], False),
            repack_gain=reinsert(p, layout, valid["n"], True),
        )
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--placements", type=Path, default=ROOT / ".cache/placements")
    parser.add_argument(
        "--csv", type=Path, default=ROOT / "models/benchmarks/evaluation.csv"
    )
    parser.add_argument(
        "--probe", action="store_true", help="Also run fixed and partial insertion"
    )
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    with args.csv.open() as f:
        rows = list(csv.DictReader(f))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        tasks = [(row, args.placements, args.probe) for row in rows]
        for i, record in enumerate(pool.map(inspect, tasks)):
            if i == 0:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=list(record), lineterminator="\n"
                )
                writer.writeheader()
            writer.writerow(record)


if __name__ == "__main__":
    main()
