"""Generate verified compression labels and distill TabICLv2 into a CPU ranker."""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
BENCH = ROOT / "models/benchmarks"
# jingang/TabICL, tabicl-classifier-v2-20260212.ckpt at 4dcd344.
CHECKSUM = "bdc7dbd5e4ff21f8f0456fcf90c6b7cdf72dbea960f2d05b19bec19f9b3d4ed0"


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def training_rows():
    rows = read_csv(BENCH / "portfolio.csv")
    holdout = {r["file"] for r in read_csv(BENCH / "holdout.csv")}
    names = {r["case"] for r in rows}
    if len(rows) != 800 or len(names) != 800 or len(holdout) != 200 or names & holdout:
        raise ValueError(
            "Expected 800 distinct training and 200 disjoint evaluation cases"
        )
    return rows


def label(task):
    from engine.core import RANKED, encode
    from engine.geometry import TRAIN, Problem, check, placed

    binary, row = task
    replay = "before" in row
    name = row["file"] if replay else row["case"]
    p = Problem(json.loads((TRAIN / (name + ".json")).read_text()))
    if replay:
        n = int(row["before"]) + 1
        data, cap = encode(p, RANKED, 1, 2.25, [], -3, 20, [], n)
    else:
        n = min(max(int(v) for k, v in row.items() if k != "case") + 1, p.bound(1))
        # Training does not load any existing model weights.
        data, cap = encode(p, 23, 1, 2.25, [], 4, 20, [], n)
    header, body = data.split("\n", 1)
    fields = header.split()
    fields[5] = str(RANKED)
    if n > cap:
        if replay:
            return []
        raise ValueError(name)
    output = subprocess.check_output(
        [binary], input=" ".join(fields) + "\n" + body, text=True, timeout=25
    )
    lines = iter(output.splitlines())
    out = []
    for line in lines:
        m, *features = line.split()
        if replay:
            score = float(features.pop(0))
        if len(features) != 20 or int(m) not in (0, p.m * n):
            raise ValueError(f"Broken label for {name}")
        plan = []
        each = [0] * len(p.ps)
        for _ in range(int(m)):
            raw, a, x, y = next(lines).split()
            i = int(raw)
            sid = each[i] // p.ps[i]["quantity"] + 1
            each[i] += 1
            plan.append(placed(p, (i, float(a), float(x), float(y)), sid))
        if plan:
            stats = check(p, json.loads(json.dumps(plan, allow_nan=False)))
            if not stats["valid"] or stats["n"] != n:
                raise ValueError(f"Invalid label on {name}")
            if replay:
                from tests.audit_polygons import audit

                count, _, _ = audit(p.data, {"placements": plan})
                if count != n:
                    raise ValueError(name)
        if replay:
            out.append((score, float(features[2]), int(bool(plan))))
        else:
            out.append([name, n, int(bool(plan)), *features])
    if not replay and len(out) != 4:
        raise ValueError(f"Incomplete proposal group on {name}")
    return out


def build(output):
    output.mkdir(parents=True, exist_ok=False)
    binary = output / "labels"
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O3",
            "-ffast-math",
            "-Wall",
            "-Wextra",
            "-DSEAMNEST_LABELS",
            str(ROOT / "engine/nest.cpp"),
            "-o",
            str(binary),
        ],
        check=True,
    )
    return binary


def replay(reference, output, workers):
    """Compare both orderings on identical pools, outside the 15 s budget."""
    if not __debug__:
        raise RuntimeError("Independent checks need Python assertions")
    os.environ["SEAMNEST_RANK"] = "1"
    rows = read_csv(reference)
    names = [r["file"] for r in read_csv(BENCH / "holdout.csv")]
    if [r["file"] for r in rows] != names:
        raise ValueError("Expected 200 cases in original holdout order")
    binary = build(output)
    with (
        ProcessPoolExecutor(max_workers=workers) as pool,
        (output / "replay.csv").open("x") as stream,
    ):
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "file",
                "target",
                "candidates",
                "successes",
                "model_1",
                "model_3",
                "overflow_1",
                "overflow_3",
            ]
        )
        results = pool.map(label, [(binary, r) for r in rows])
        for row, options in zip(rows, results, strict=True):
            hits = []
            for column in (0, 1):
                ranked = sorted(options, key=lambda opt: opt[column])
                hits.extend(int(any(opt[2] for opt in ranked[:k])) for k in (1, 3))
            writer.writerow(
                [
                    row["file"],
                    int(row["before"]) + 1,
                    len(options),
                    sum(opt[2] for opt in options),
                    *hits,
                ]
            )
            stream.flush()


def collect(output, workers):
    rows = training_rows()
    binary = build(output)
    with (
        ProcessPoolExecutor(max_workers=workers) as pool,
        (output / "labels.csv").open("x") as f,
    ):
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["case", "target", "success", *[f"x{i}" for i in range(20)]])
        for i, proposals in enumerate(
            pool.map(label, [(binary, row) for row in rows]), 1
        ):
            writer.writerows(proposals)
            if i % 50 == 0:
                f.flush()
                print(i, "cases", flush=True)


def export(model, path):
    # Node offsets within each tree, preorder. Only the order of scores matters.
    nodes = []
    for estimator in model.estimators_[:, 0]:
        t = estimator.tree_
        for i in range(t.node_count):
            left, right = int(t.children_left[i]), int(t.children_right[i])
            if left < 0:
                nodes.append([-1, 0, 0, float(t.value[i, 0, 0])])
            else:
                nodes.append(
                    [int(t.feature[i]), left - i, right - i, float(t.threshold[i])]
                )
    if not 0 < len(nodes) <= 2048:
        raise ValueError("Ranker does not fit the native reader")
    with path.open("x") as f:
        print(len(nodes), file=f)
        for row in nodes:
            print(*row, file=f)


def coverage(x, y, groups, scores):
    # All IU sheets are 9 m². x3 = density, x7 = number of full sets.
    area = x[:, 3] * 9 / x[:, 7]
    cases = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    result = {}
    for name, values in scores.items():
        summary = {}
        for limit in (1, 2, 4):
            winners = [
                ids[0] for ids in cases if max(y[ids[np.argsort(-values[ids])[:limit]]])
            ]
            summary[f"top{limit}"] = {
                "hits": len(winners),
                "area_m2": float(area[winners].sum()),
            }
        result[name] = summary
    return result


def metrics(x, y, groups, scores):
    from sklearn.metrics import roc_auc_score

    result = coverage(x, y, groups, scores)
    for name, values in scores.items():
        result[name]["auc"] = float(roc_auc_score(y, values))
    return result


def fit(labels, checkpoint, output):
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TORCH_FORCE_WEIGHTS_ONLY_LOAD"] = "1"
    if hashlib.sha256(checkpoint.read_bytes()).hexdigest() != CHECKSUM:
        raise ValueError("Unexpected TabICL weights")
    import torch
    from sklearn.ensemble import ExtraTreesRegressor, GradientBoostingRegressor
    from sklearn.model_selection import GroupKFold
    from tabicl import TabICLClassifier

    data = read_csv(labels)
    x = np.array([[float(r[f"x{i}"]) for i in range(20)] for r in data])
    y = np.array([int(r["success"]) for r in data])
    g = np.array([r["case"] for r in data])
    if (
        g.tolist() != [r["case"] for r in training_rows() for _ in range(4)]
        or not np.isfinite(x).all()
    ):
        raise ValueError("Inconsistent training case order or features")
    torch.set_num_threads(3)

    def teacher(train, test):
        model = TabICLClassifier(
            model_path=checkpoint,
            allow_auto_download=False,
            device="cpu",
            batch_size=1,
            n_estimators=2,
            random_state=928,
            n_jobs=1,
        )
        return model.fit(x[train], y[train]).predict_proba(x[test])[:, 1]

    def student():
        return GradientBoostingRegressor(
            n_estimators=48,
            max_depth=3,
            min_samples_leaf=9,
            learning_rate=0.12,
            random_state=147,
        )

    folds = list(GroupKFold(5).split(x, y, g))
    scores = {
        "overflow": -x[:, 2],
        "pressure": -x[:, 17],
        "hard": np.zeros(len(y)),
        "extra_trees": np.zeros(len(y)),
        "tabicl": np.zeros(len(y)),
    }
    for train, test in folds:
        scores["tabicl"][test] = teacher(train, test)
        scores["hard"][test] = student().fit(x[train], y[train]).predict(x[test])
        tree = ExtraTreesRegressor(
            n_estimators=100, min_samples_leaf=4, random_state=12
        )
        scores["extra_trees"][test] = tree.fit(x[train], y[train]).predict(x[test])
    report = {
        "groups": len(np.unique(g)),
        "positives": int(y.sum()),
        "grouped_cv": metrics(x, y, g, scores),
    }

    # A separate inner split is necessary here. Teacher predictions from
    # the other outer folds would already encode the validation labels.
    tr, te = folds[0]
    soft = np.zeros(len(tr))
    for u, v in GroupKFold(3).split(x[tr], y[tr], g[tr]):
        soft[v] = teacher(tr[u], tr[v])
    validation = {k: s[te] for k, s in scores.items()}
    validation["distilled"] = student().fit(x[tr], soft).predict(x[te])
    validation["mixed"] = student().fit(x[tr], (soft + y[tr]) / 2).predict(x[te])
    report["validation_160"] = metrics(x[te], y[te], g[te], validation)

    model = student().fit(x, (scores["tabicl"] + y) / 2)
    output.mkdir(parents=True, exist_ok=False)
    export(model, output / "compaction-rank.txt")
    (output / "rank-metrics.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest="phase", required=True)
    gen = stages.add_parser("collect")
    gen.add_argument("--workers", type=int, default=4)
    gen.add_argument("--output", type=Path, required=True)
    compare = stages.add_parser("replay")
    compare.add_argument("--reference", type=Path, required=True)
    compare.add_argument("--output", type=Path, required=True)
    compare.add_argument("--workers", type=int, default=4)
    train = stages.add_parser("fit")
    train.add_argument("--labels", type=Path, required=True)
    train.add_argument("--checkpoint", type=Path, required=True)
    train.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.phase == "collect":
        collect(args.output, args.workers)
    elif args.phase == "replay":
        replay(args.reference, args.output, args.workers)
    else:
        fit(args.labels, args.checkpoint, args.output)


if __name__ == "__main__":
    main()
