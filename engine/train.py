"""Local training. Labels are verified solver outcomes, never file identifiers."""

import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .core import trial
from .geometry import ROOT, TRAIN, Problem, check
from .predict import STARTS

DIR = ROOT / "models" / "benchmarks"
LABELS = DIR / "labels.csv"


def run_file(f):
    p = Problem(json.loads(f.read_text()))
    labels = []
    for mode in STARTS:
        plan, meta = trial(p, mode, seconds=45, rounds=0)
        result = check(p, plan)
        if not result["valid"] or meta["aborted"]:
            raise RuntimeError((f, mode, result))
        labels.append(result["n"])
    return [f.stem, *p.features, *labels]


def generate():
    files = sorted(TRAIN.glob("set_*.json"))
    assert len(files) == 1000
    with (
        ThreadPoolExecutor(max_workers=4) as pool,
        (ROOT / ".cache" / "labels.tmp").open("w") as h,
    ):
        w = csv.writer(h, lineterminator="\n")
        w.writerow(
            ["case"] + [f"f{i}" for i in range(16)] + [f"mode{i}" for i in STARTS]
        )
        for i, row in enumerate(pool.map(run_file, files)):
            w.writerow(row)
            if (i + 1) % 50 == 0:
                print(i + 1, flush=True)
                h.flush()
    (ROOT / ".cache" / "labels.tmp").replace(LABELS)


def run_probe(stem):
    from .predict import probe

    return probe(Problem(json.loads((TRAIN / (stem + ".json")).read_text())))


def fit_policy(x, y, tr, te, depth=3, trees=68):
    import xgboost as xgb

    from .predict import infer

    model = {
        "version": 3,
        "modes": list(STARTS),
        "probe": x.shape[1] == 22,
        "trees": [],
    }
    for j in [1, 2]:
        gain = 100 * (y[:, j] - y[:, 0]) * x[:, 2]
        fit = xgb.XGBRegressor(
            n_estimators=trees,
            max_depth=depth,
            learning_rate=0.065,
            min_child_weight=8,
            subsample=0.86,
            colsample_bytree=0.85,
            reg_lambda=2,
            base_score=0,
            n_jobs=2,
            random_state=31,
        )
        fit.fit(x[tr], gain[tr])
        model["trees"].append(
            [json.loads(t) for t in fit.get_booster().get_dump(dump_format="json")]
        )
        np.testing.assert_allclose(
            [infer(model, v)[j] for v in x[te]], fit.predict(x[te]), atol=0.0001
        )
    preds = np.asarray([infer(model, v) for v in x[te]])
    choice = preds.argmax(1)
    n = y[te]
    unit = x[te, 2].astype(float)
    chosen = n[np.arange(len(te)), choice]
    fixed = (y[tr] * x[tr, 2:3]).mean(0).argmax()
    rate = lambda ns: round(float(np.mean(ns * unit) * 100), 4)
    report = dict(
        train=len(tr),
        holdout=len(te),
        modes=list(STARTS),
        features=x.shape[1],
        depth=depth,
        trees=trees,
        seed=20261216,
        trainBest=int(fixed + 1),
        single=[rate(n[:, j]) for j in range(3)],
        ai=rate(chosen),
        best3=rate(n.max(1)),
        top1=int(np.sum(chosen == n.max(1))),
        wins=int((chosen > n[:, fixed]).sum()),
        losses=int((chosen < n[:, fixed]).sum()),
        choices=np.bincount(choice, minlength=3).tolist(),
    )
    return model, report, choice, chosen


def select(x, y, tr):
    # Score out-of-fold decisions by material saved, not label accuracy.
    # tr is already shuffled. Never use a holdout label to choose a policy.
    folds = np.split(tr, 5)
    scores = []
    for features in (16, 22):
        for depth, trees in ((2, 36), (3, 68), (4, 100)):
            total = 0.0
            for i, test in enumerate(folds):
                train = np.concatenate(folds[:i] + folds[i + 1 :])
                _, _, _, counts = fit_policy(
                    x[:, :features], y, train, test, depth, trees
                )
                total += float(counts.astype(float) @ x[test, 2])
            scores.append(
                dict(
                    features=features,
                    depth=depth,
                    trees=trees,
                    meanUtil=round(100 * total / len(tr), 6),
                )
            )
    return max(scores, key=lambda s: s["meanUtil"]), scores


def train():
    with LABELS.open() as h:
        reader = csv.reader(h)
        if next(reader)[-3:] != [f"mode{i}" for i in STARTS]:
            raise ValueError("Tạo lại nhãn bằng npm run train.")
        rows = list(reader)
    arr = np.array([r[1:] for r in rows], dtype=np.float32)
    x = arr[:, :16]
    y = arr[:, 16:]
    assert x.shape == (1000, 16) and y.shape == (1000, 3)
    # Predict the extra usable fabric for two alternatives relative to the balanced frontier.
    rng = np.random.default_rng(20261216)
    perm = rng.permutation(len(x))
    tr, te = perm[:800], perm[800:]
    # Fit the control on the same labels and split as the live model.
    _, first, _, _ = fit_policy(x, y, tr, te)
    (DIR / "first-pass.json").write_text(json.dumps(first, indent=2))
    if "--control-only" in sys.argv:
        print(first, flush=True)
        return
    with ThreadPoolExecutor(max_workers=4) as pool:
        probes = np.asarray(
            list(pool.map(run_probe, [r[0] for r in rows])), dtype=np.float32
        )
    x = np.column_stack([x, probes])
    best, scores = select(x, y, tr)
    model, report, choice, chosen = fit_policy(
        x[:, : best["features"]], y, tr, te, best["depth"], best["trees"]
    )
    report["crossValidation"] = scores
    n = y[te]
    (DIR.parent / "policy.json").write_text(json.dumps(model, separators=(",", ":")))
    (DIR / "metrics.json").write_text(json.dumps(report, indent=2))
    with (DIR / "holdout.csv").open("w") as h:
        writer = csv.writer(h, lineterminator="\n")
        writer.writerow(["file", "first_mode", "first_n", "best3_n"])
        for i, j in enumerate(te):
            writer.writerow(
                [rows[j][0], STARTS[choice[i]], int(chosen[i]), int(n[i].max())]
            )
    print(report, flush=True)


if __name__ == "__main__":
    if not {"--fit-only", "--control-only"}.intersection(sys.argv):
        generate()
    if "--labels-only" not in sys.argv:
        train()
