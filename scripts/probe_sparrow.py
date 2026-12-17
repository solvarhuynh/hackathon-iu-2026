"""Optional Sparrow 0.3.0 feasibility probe. Never imported by the solver."""

import argparse
import csv
import json
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.geometry import TRAIN, Problem, check, placed  # noqa: E402
from tests.audit_polygons import audit  # noqa: E402


def translate(problem, solution):
    """Use rigid poses on the original vertices and remove only the outer margins."""
    plan = []
    counts = [0] * len(problem.ps)
    for block in solution["layout"]["placed_items"]:
        idx = block["item_id"]
        pose = block["transformation"]
        if pose.get("reflected") or idx not in range(len(counts)):
            raise ValueError("Unsupported Sparrow pose")
        angle = math.radians(pose["rotation"])
        sid = 1 + counts[idx] // problem.ps[idx]["quantity"]
        plan.append(placed(problem, (idx, angle, *pose["translation"]), sid))
        counts[idx] += 1
    pts = [point for piece in plan for point in piece["vertices"]]
    x, y = map(min, zip(*pts, strict=True))
    for point in pts:
        point[0] -= x
        point[1] -= y
    length = max(point[0] for point in pts)
    return {"placements": plan}, length


def measure(task):
    binary, folder, name, n = task
    p = Problem(json.loads((TRAIN / (name + ".json")).read_text()))
    job = folder / name
    job.mkdir()
    items = [
        dict(
            id=i,
            demand=v["quantity"] * n,
            orientation={"rotation": {"mode": "continuous"}},
            shape={"type": "simple_polygon", "data": v["vertices"]},
        )
        for i, v in enumerate(p.ps)
    ]
    # jagua-rs reserves half the separation along each of the strip edges.
    instance = dict(
        name="trial", strip_height=p.W + 1.01, min_item_separation=1.01, items=items
    )
    (job / "input.json").write_text(json.dumps(instance, allow_nan=False))
    with (job / "run.log").open("w") as log:
        start = time.monotonic()
        subprocess.run(
            [binary, "-i", "input.json", "-s", "731", "-t", "45", "--workers", "1"],
            cwd=job,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=115,
            env={**os.environ, "RAYON_NUM_THREADS": "1"},
        )
        elapsed = time.monotonic() - start
    raw = json.loads((job / "output/final_trial.json").read_text())["solution"]
    result, length = translate(p, raw)
    path = job / "converted.json"
    path.write_text(json.dumps(result, allow_nan=False))
    data = json.loads(path.read_text())
    stats = check(p, data["placements"])
    ok = stats["valid"] and stats["n"] == n
    if ok:
        sets, _, distance = audit(p.data, data)
        assert sets == n and distance >= 1
    return dict(
        file=name,
        target=n,
        length_mm=round(length, 4),
        excess_mm=round(max(0, length - p.L), 4),
        valid=int(ok),
        budget=45,
        seconds=round(elapsed, 4),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--binary", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    with (ROOT / "models/benchmarks/ranked.csv").open() as stream:
        pilot = list(csv.DictReader(stream))[:48]

    # Diagnostic only. Select the five lowest target densities prior to solving.
    def density(row):
        return (int(row["n"]) + 1) * float(row["area"])

    rows = sorted(pilot, key=density)[:5]
    tasks = [(args.binary.resolve(), folder, r["file"], int(r["n"]) + 1) for r in rows]
    with (
        ProcessPoolExecutor(max_workers=4) as pool,
        (folder / "results.csv").open("x") as stream,
    ):
        for j, row in enumerate(pool.map(measure, tasks)):
            if not j:
                writer = csv.DictWriter(
                    stream, fieldnames=list(row), lineterminator="\n"
                )
                writer.writeheader()
            writer.writerow(row)
            stream.flush()
            print(row, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable independent checks")
    main()
