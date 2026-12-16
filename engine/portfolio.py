"""Compare first-pass policies. This experiment is never loaded by solve()."""

import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .core import trial
from .geometry import TRAIN, Problem, check
from .predict import STARTS
from .train import DIR, LABELS

ACTIONS = [(mode, step) for step in (5, 3.8, 2.2, 1.6) for mode in STARTS]
HEADER = ["case", *(f"m{mode}_{step:g}" for mode, step in ACTIONS)]
COUNTS = DIR / "portfolio.csv"
SEED = 20261216


def run(p, index):
    mode, step = ACTIONS[index]
    plan, meta = trial(p, mode, seconds=45, rounds=0, step=step)
    result = check(p, json.loads(json.dumps(plan, allow_nan=False)))
    if meta["aborted"] or not result["valid"]:
        raise RuntimeError((mode, step, result))
    return result["n"]


def problem(name):
    return Problem(json.loads((TRAIN / f"{name}.json").read_text()))


def refresh(names, workers):
    def generate(name):
        p = problem(name)
        return [name, *(run(p, i) for i in range(len(ACTIONS)))]

    tmp = COUNTS.with_suffix(".tmp")
    with ThreadPoolExecutor(workers) as pool, tmp.open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(HEADER)
        for i, row in enumerate(pool.map(generate, names), start=1):
            writer.writerow(row)
            if i % 50 == 0:
                print(i, flush=True)
    tmp.replace(COUNTS)


def data(workers, rebuild):
    with (DIR / "holdout.csv").open() as f:
        test = [r["file"] for r in csv.DictReader(f)]
    with LABELS.open() as f:
        features = {r[0]: list(map(float, r[1:17])) for r in list(csv.reader(f))[1:]}
    train = sorted(features.keys() - set(test))
    if len(train) != 800 or len(set(test)) != len(test) or len(test) != 200:
        raise ValueError("Unexpected benchmark split")
    if rebuild:
        refresh(train, workers)
    with COUNTS.open() as f:
        reader = csv.reader(f)
        if next(reader) != HEADER:
            raise ValueError("Portfolio actions changed")
        rows = list(reader)
    if [r[0] for r in rows] != train:
        raise ValueError("Training cases do not match the split")
    x = np.array([features[name] for name in train])
    n = np.array([r[1:] for r in rows], dtype=int)
    if n.shape != (800, len(ACTIONS)) or np.any(n < 0) or np.any(n * x[:, 2:3] > 1):
        raise ValueError("Invalid training outcome")
    return x, n * x[:, 2:3], test


def candidates():
    from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
    from xgboost import XGBRegressor

    return {
        "ExtraTrees": ExtraTreesRegressor(
            n_estimators=100, min_samples_leaf=6, max_features=0.7, random_state=42
        ),
        "RandomForest": RandomForestRegressor(
            n_estimators=72, min_samples_leaf=10, max_features=0.7, random_state=42
        ),
        "XGBoost": XGBRegressor(
            n_estimators=30,
            max_depth=2,
            n_jobs=1,
            learning_rate=0.1,
            reg_lambda=3,
            min_child_weight=8,
            random_state=42,
        ),
    }


def compare(x, y):
    from sklearn.model_selection import KFold

    # Targets are deviations from each case's mean. No coordinates or case
    # identifiers enter the model. A gain is worth the area of a full set.
    target = 100 * (y - y.mean(axis=1, keepdims=True))
    models = candidates()
    outcomes = {k: np.zeros(len(x)) for k in ["fixed", *models]}
    for train, test in KFold(5, shuffle=True, random_state=SEED).split(x):
        fixed = y[train].mean(axis=0).argmax()
        outcomes["fixed"][test] = y[test, fixed]
        for key, model in models.items():
            model.fit(x[train], target[train])
            action = model.predict(x[test]).argmax(axis=1)
            outcomes[key][test] = y[test, action]
    scores = {k: round(float(v.mean()) * 100, 6) for k, v in outcomes.items()}
    winner = max(models, key=scores.get)
    fixed = int(y.mean(axis=0).argmax())
    report = dict(
        train=len(y),
        folds=5,
        seed=SEED,
        actions=len(ACTIONS),
        fixedMode=ACTIONS[fixed][0],
        fixedStep=ACTIONS[fixed][1],
        meanUtil=scores,
        bestLearned=winner,
        oracle=round(float(y.max(axis=1).mean()) * 100, 6),
    )
    return models[winner].fit(x, target), fixed, report


def evaluate(test, model, fixed, workers):
    # Only the learned winner and training-set control see the held-out cases.
    problems = [problem(name) for name in test]
    actions = model.predict(np.array([p.features for p in problems])).argmax(axis=1)

    def pair(i):
        p = problems[i]
        control = run(p, fixed)
        selected = control if actions[i] == fixed else run(p, actions[i])
        return np.array([control, selected]) * (p.area / p.sheet)

    with ThreadPoolExecutor(workers) as pool:
        baseline, policy = np.array(list(pool.map(pair, range(len(test))))).T
    delta = policy - baseline
    return dict(
        count=len(delta),
        fixed=round(100 * float(baseline.mean()), 6),
        learned=round(100 * float(policy.mean()), 6),
        wins=int((delta > 0).sum()),
        ties=int((delta == 0).sum()),
        losses=int((delta < 0).sum()),
        differentAction=int((actions != fixed).sum()),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--refresh", action="store_true", help="Regenerate 800 × 12 training outcomes"
    )
    args = parser.parse_args()
    x, y, test = data(args.workers, args.refresh)
    model, fixed, report = compare(x, y)
    print(report, flush=True)
    report["holdout"] = evaluate(test, model, fixed, args.workers)
    print(report["holdout"])
    (DIR / "portfolio.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
