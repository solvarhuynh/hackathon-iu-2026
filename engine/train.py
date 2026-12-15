"""Local training. Labels are verified solver outcomes, never file identifiers."""

import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .core import trial
from .geometry import ROOT, TRAIN, Problem, check

DIR = ROOT / "models" / "benchmarks"
LABELS = DIR / "labels.csv"


def run_file(f):
    p = Problem(json.loads(f.read_text()))
    labels = []
    for mode in (1, 2, 3):
        plan, meta = trial(p, mode, seconds=45)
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
            ["case"] + [f"f{i}" for i in range(16)] + ["sequence", "group", "pair"]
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


def fit_policy(x, y, tr, te):
    import xgboost as xgb

    from .predict import infer

    model = {"version": 2 if x.shape[1] == 22 else 1, "trees": []}
    for j in [1, 2]:
        gain = 100 * (y[:, j] - y[:, 0]) * x[:, 2]
        fit = xgb.XGBRegressor(
            n_estimators=68,
            max_depth=3,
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
        train=800,
        holdout=200,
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


def train():
    with LABELS.open() as h:
        rows = list(csv.reader(h))[1:]
    arr = np.array([r[1:] for r in rows], dtype=np.float32)
    x = arr[:, :16]
    y = arr[:, 16:]
    assert x.shape == (1000, 16) and y.shape == (1000, 3)
    # Predict the extra usable fabric for two alternatives relative to sequential.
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
    model, report, choice, chosen = fit_policy(x, y, tr, te)
    n = y[te]
    (DIR.parent / "policy.json").write_text(json.dumps(model, separators=(",", ":")))
    (DIR / "metrics.json").write_text(json.dumps(report, indent=2))
    with (DIR / "holdout.csv").open("w") as h:
        writer = csv.writer(h, lineterminator="\n")
        writer.writerow(["file", "first_mode", "first_n", "best3_n"])
        for i, j in enumerate(te):
            writer.writerow(
                [rows[j][0], choice[i] + 1, int(chosen[i]), int(n[i].max())]
            )
    print(report, flush=True)


if __name__ == "__main__":
    if not {"--fit-only", "--control-only"}.intersection(sys.argv):
        generate()
    train()
