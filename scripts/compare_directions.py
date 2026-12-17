"""Compare independent n+1 probes on the first 48 public cases, outside solve()."""

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine import core  # noqa: E402
from engine.geometry import TRAIN, Problem, check  # noqa: E402
from tests.audit_polygons import audit  # noqa: E402

BENCH = ROOT / "models/benchmarks"
# Pairs are (strip step in mm, mode-specific parameter). D4 uses two
# transposed starts. D6 and its fixed control use the same eight proposals.
PROBES = {
    "D1": (24, [(1.8, 6)]),
    "D2": (25, [(2.0, 18), (1.6, 16)]),
    "D3": (26, [(1.8, 5), (2.25, 4)]),
    "D4": (27, [(4.0, 6), (4.0, 7), (3.5, 6)]),
    "D5": (28, [(1.8, 5), (2.25, 4)]),
    "D6": (29, []),
    "fixed": (29, []),
}


def build(directory):
    binary = directory / "directions"
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O3",
            "-ffast-math",
            "-Wall",
            "-Wextra",
            "-DSEAMNEST_RESEARCH",
            "-I",
            str(ROOT / "scripts"),
            str(ROOT / "engine/nest.cpp"),
            "-o",
            str(binary),
        ],
        check=True,
    )
    # Pay the first executable launch cost outside any case's budget.
    if subprocess.run([binary], stdin=subprocess.DEVNULL).returncode != 1:
        raise RuntimeError("Unexpected probe executable")
    return binary


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def problem(name):
    return Problem(json.loads((TRAIN / (name + ".json")).read_text()))


def trajectory(task):
    binary, row = task
    name = row["case"]
    p = problem(name)
    target = max(int(x) for key, x in row.items() if key != "case") + 1
    encoded, _ = core.encode(p, 30, 1, 3, [], 1, 9, [], target)
    output = subprocess.check_output(
        [binary], text=True, input=encoded, timeout=11
    ).split()
    if len(output) != 9 or output[-1] != "0":
        raise RuntimeError(f"Incomplete trajectory for {name}")
    return dict(
        case=name,
        target=target,
        **{f"f{i}": x for i, x in enumerate(p.features)},
        **{f"y{i}": float(x) for i, x in enumerate(output[:-1])},
    )


def write(path, records):
    with path.open("x") as f:
        for i, row in enumerate(records):
            if i == 0:
                writer = csv.DictWriter(f, fieldnames=list(row), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
            f.flush()


def train(directory, binary, pool, holdout):
    from sklearn.ensemble import ExtraTreesRegressor
    from sklearn.model_selection import KFold

    labels = rows(BENCH / "portfolio.csv")
    train_names = {r["case"] for r in labels}
    if (
        len(labels) != 800
        or len(train_names) != 800
        or train_names.intersection(holdout)
    ):
        raise ValueError("Expected 800 distinct training cases disjoint from holdout")
    path = directory / "trajectories.csv"
    write(path, pool.map(trajectory, [(binary, r) for r in labels]))
    data = rows(path)
    x = np.array([[float(r[f"f{i}"]) for i in range(16)] for r in data])
    used = np.array([[float(r[f"y{i}"]) for i in range(8)] for r in data])
    # Relative cost within each case. A cheap construction is only a proxy
    # for how much compaction will be needed on the full beam search.
    width = np.array([0, -0.015, 0.0075, 0.025, 0.045, -0.03, 0, 0.012])
    cost = np.maximum(used - 1, 0) + np.maximum(width, 0)
    y = cost - cost.min(axis=1, keepdims=True)
    model = ExtraTreesRegressor(
        n_estimators=64, max_depth=7, min_samples_leaf=8, random_state=2026
    )
    cv, static = np.zeros_like(y), np.zeros_like(y)
    for tr, te in KFold(5, shuffle=True, random_state=42).split(x):
        cv[te] = model.fit(x[tr], y[tr]).predict(x[te])
        static[te] = y[tr].mean(axis=0)
    metrics = []
    for key, scores in (("fixed", static), ("D6", cv)):
        for k in (1, 3):
            top = np.argsort(scores)[:, :k]
            loss = np.take_along_axis(y, top, axis=1).min(axis=1)
            metrics.append(
                dict(
                    method=key,
                    k=k,
                    mean_regret=float(loss.mean()),
                    hits=int(sum(loss <= 1e-9)),
                )
            )
    write(directory / "cv.csv", metrics)
    model.fit(x, y)
    # Store only numeric nodes. The worker never needs to load training data.
    trees = []
    for tree in model.estimators_:
        t = tree.tree_
        trees.append(
            [
                [
                    int(t.feature[i]),
                    float(t.threshold[i]),
                    int(t.children_left[i]),
                    int(t.children_right[i]),
                ]
                if t.children_left[i] >= 0
                else t.value[i].ravel().tolist()
                for i in range(t.node_count)
            ]
        )
    fixed = np.argsort(y.mean(axis=0))[:3].tolist()
    with (directory / "rank.json").open("x") as f:
        json.dump(
            dict(fixed=fixed, trees=trees), f, separators=(",", ":"), allow_nan=False
        )


@lru_cache(maxsize=1)
def ranker(path):
    return json.loads(path.read_text())


def rank(p, model, learned):
    if not learned:
        return model["fixed"]
    values = np.zeros(8)
    for tree in model["trees"]:
        j = 0
        while len(tree[j]) == 4:
            k, threshold, left, right = tree[j]
            j = left if np.float32(p.features[k]) <= threshold else right
        values += tree[j]
    return np.argsort(values)[:3].tolist()


def verify(p, path, target):
    blob = json.loads(path.read_text())
    if set(blob) != {"placements"}:
        raise ValueError(f"Unexpected keys in {path}")
    result = check(p, blob["placements"])
    if not result["valid"] or result["n"] != target or target > p.bound(1):
        raise ValueError((path, result))
    return blob, result


def probe(task):
    root, incumbents, direction, row, seconds = task
    core.BIN = root / "directions"
    name = row["file"]
    p = problem(name)
    n = int(row["n"])
    if abs(float(row["area"]) - p.area) > 1e-5:
        raise ValueError(f"Wrong area in reference for {name}")
    filename = name + ".json"
    warm = []
    if direction == "D1":
        blob, _ = verify(p, incumbents / filename, n)
        warm = blob["placements"]
    mode, options = PROBES[direction]
    model = ranker(root / "rank.json") if mode == 29 else None
    attempts = []
    status = "no_gain"
    minimum = ""
    start = time.monotonic()
    if model:
        options = [
            (2.0 if i < 6 else 4.0, i) for i in rank(p, model, direction == "D6")
        ]
    for step, setting in options:
        remaining = seconds - (time.monotonic() - start)
        if remaining < 0.045:
            status = "deadline"
            break
        attempts.append(f"{step:g}/{setting}")
        try:
            plan, meta = core.trial(
                p,
                mode,
                seconds=remaining,
                step=step,
                rounds=setting,
                target=n + 1,
                warm=warm,
            )
        except subprocess.TimeoutExpired:
            status = "timeout"
            break
        if plan:
            path = root / direction / filename
            with path.open("x") as f:
                json.dump(
                    {"placements": plan}, f, separators=(",", ":"), allow_nan=False
                )
            blob, stats = verify(p, path, n + 1)
            minimum = stats["minGap"]
            status = "gain"
            break
        if meta["aborted"]:
            status = "deadline"
            break
    elapsed = time.monotonic() - start
    if status == "gain":
        sets, _, gap = audit(p.data, blob)
        if sets != n + 1 or abs(gap - minimum) > 1e-6:
            raise ValueError(f"Independent audit failed for {path}")
    return dict(
        file=name,
        direction=direction,
        n=n,
        added=int(status == "gain"),
        saved_m2=p.area / 1e6 if status == "gain" else 0,
        seconds=round(elapsed, 5),
        status=status,
        settings="|".join(attempts),
        min_gap=minimum,
    )


def main():
    if not __debug__:
        raise RuntimeError("Run without -O for independent audit assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--incumbents", type=Path, help="Verified biaxial pilot/after folder for D1"
    )
    parser.add_argument("--reference", type=Path, default=BENCH / "biaxial.csv")
    parser.add_argument("--directions", nargs="+", choices=PROBES, default=list(PROBES))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--seconds", type=float, default=4.0)
    args = parser.parse_args()
    if "D1" in args.directions and not args.incumbents:
        parser.error("--incumbents is required for D1")
    if (
        len(set(args.directions)) != len(args.directions)
        or args.workers < 1
        or not 0 < args.seconds <= 110
    ):
        parser.error("Invalid directions, workers or seconds")
    holdout = [r["file"] for r in rows(BENCH / "holdout.csv")]
    pilot = rows(args.reference)[:48]
    if len(set(holdout)) != 200 or [r["file"] for r in pilot] != holdout[:48]:
        raise ValueError("Mismatched holdout order")
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        os.environ[key] = "1"
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    binary = build(out)
    combined = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        if {"D6", "fixed"}.intersection(args.directions):
            train(out, binary, pool, holdout)
        for direction in args.directions:
            folder = out / direction
            folder.mkdir()
            tasks = [(out, args.incumbents, direction, r, args.seconds) for r in pilot]
            write(folder / "results.csv", pool.map(probe, tasks))
            results = rows(folder / "results.csv")
            combined.extend(results)
            print(
                direction,
                sum(int(r["added"]) for r in results),
                "extra sets",
                flush=True,
            )
    write(out / "directions-48.csv", combined)


if __name__ == "__main__":
    main()
