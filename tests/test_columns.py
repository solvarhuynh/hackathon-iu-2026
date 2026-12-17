"""Column proposals must survive the ordinary geometry and scheduling rules."""

import csv
import json
import subprocess

import pytest

from engine import core
from engine.geometry import ROOT, TRAIN, Problem, check
from scripts.benchmark_biaxial import combine_runs, load_rows
from tests.audit_polygons import audit


@pytest.fixture
def repeated():
    return Problem(
        dict(
            L=1400,
            W=610,
            pieces=[
                dict(
                    id="body",
                    quantity=3,
                    vertices=[
                        [0, 0],
                        [98, 0],
                        [98, 201],
                        [51, 188],
                        [0, 201],
                        [10, 55],
                    ],
                ),
                dict(
                    id="tab", quantity=1, vertices=[[0, 0], [32, 0], [27, 12], [0, 15]]
                ),
            ],
        )
    )


@pytest.mark.parametrize(
    "variant,gap", [(2, 1), (4, 1), (2, 3), (4, 5), (21, 1), (21, 3)]
)
def test_repeated_concave_and_remainder(repeated, variant, gap, tmp_path):
    plan, _ = core.trial(
        repeated, core.COLUMNS, seconds=2, step=2.5, gap=gap, rounds=variant, target=5
    )
    path = tmp_path / "out.json"
    path.write_text(json.dumps({"placements": plan}, allow_nan=False))
    result = json.loads(path.read_text())
    stats = check(repeated, result["placements"], gap)
    assert stats["valid"] and stats["n"] == 5
    count, pieces, distance = audit(repeated.data, result)
    assert (count, pieces) == (5, 20)
    assert distance >= gap


@pytest.mark.parametrize("variant", [4, 21])
def test_column_guards_and_stop(repeated, variant):
    opts = dict(step=2.5, rounds=variant, target=4, seconds=2)
    plan, _ = core.trial(repeated, core.COLUMNS, **opts)
    assert plan
    for change in (
        dict(seconds=0),
        dict(target=0),
        dict(rounds=5),
        dict(target=repeated.bound(1) + 1),
        dict(pins=plan[:1]),
        dict(warm=plan),
    ):
        assert not core.trial(repeated, core.COLUMNS, **(opts | change))[0]
    mixed = Problem(
        dict(
            repeated.data, pieces=[*repeated.ps, dict(id="disk", radius=10, quantity=1)]
        )
    )
    assert not core.trial(mixed, core.COLUMNS, **opts)[0]
    assert core.trial(repeated, core.COLUMNS, cancel=lambda: True, **opts) == (
        None,
        None,
    )


def test_interleaved_long_pieces_fit_one_more_set():
    data = json.loads((TRAIN / "set_000371.json").read_text())
    for i, piece in enumerate(data["pieces"]):
        piece["id"] = f"pattern-{i}"
    problem = Problem(data)
    plan, _ = core.trial(
        problem, core.COLUMNS, seconds=8, step=2.5, rounds=2, target=18
    )
    out = json.loads(json.dumps({"placements": plan}, allow_nan=False))
    assert check(problem, out["placements"])["valid"]
    assert audit(data, out)[:2] == (18, 18 * problem.m)


@pytest.mark.parametrize(
    "enabled,budget,quality,locked",
    [
        (True, 90, "auto", False),
        (True, 110, "auto", False),
        (True, 60, "auto", False),
        (True, 90, "deep", False),
        (True, 90, "quick", False),
        (True, 90, "auto", True),
        (False, 90, "auto", False),
    ],
)
def test_columns_follow_relocation_and_keep_best(
    monkeypatch, enabled, budget, quality, locked
):
    p = Problem(json.loads((TRAIN / "set_000000.json").read_text()))
    prior, _ = core.trial(p, 21, target=1, rounds=3)
    improved, _ = core.trial(p, 21, target=2, rounds=3)
    assert prior and improved
    monkeypatch.setenv("SEAMNEST_COLUMNS", str(int(enabled)))
    monkeypatch.delenv("SEAMNEST_RELOCATE", raising=False)
    calls = []

    def simulate(problem, mode, **opts):
        calls.append((mode, opts["step"], opts["rounds"], opts["target"]))
        if mode == core.COLUMNS:
            if opts["target"] == 2:
                return improved, dict(used=1234, aborted=False, repairs=1)
            if opts["rounds"] == 4:
                # Keep the incumbent if a larger candidate violates geometry.
                overlap = improved + [dict(q, set_id=3) for q in prior]
                return overlap, dict(used=1234, aborted=False, repairs=1)
            raise subprocess.TimeoutExpired("nest", 1)
        return [], dict(used=0, aborted=True, repairs=0)

    monkeypatch.setattr(core, "trial", simulate)
    result = core.solve(
        p, budget, quality, start_plan=prior, pins=prior[:1] if locked else ()
    )
    active = enabled and budget >= 90 and quality == "auto" and not locked
    assert result == (improved if active else prior)
    assert check(p, result)["valid"]
    if active:
        n = len(core.COLUMN_PASSES)
        assert calls[-n - 1][0] == core.RELOCATE
        assert calls[-n:] == [
            (core.COLUMNS, step, v, 2 if j == 0 else 3)
            for j, (step, v) in enumerate(core.COLUMN_PASSES)
        ]
    else:
        assert all(call[0] != core.COLUMNS for call in calls)


def test_column_report_checks_stages_and_prior(tmp_path):
    old = load_rows(ROOT / "models/benchmarks/relocate-90.csv")
    rows = [
        dict(
            file=r["file"],
            area=r["area"],
            before=r["n"],
            n=r["n"],
            added=0,
            WA=r["WA"],
            min_gap=r["min_gap"],
            column_sets=0,
            column_steps="",
            seconds=r["seconds"],
            budget=90,
        )
        for r in old
    ]

    def save(part, group):
        folder = tmp_path / part
        folder.mkdir(exist_ok=True)
        with (folder / "results.csv").open("w") as f:
            w = csv.DictWriter(f, fieldnames=list(group[0]))
            w.writeheader()
            w.writerows(group)

    save("pilot", rows[:48])
    save("rest", [dict(r, column_steps="2.5") for r in rows[48:]])
    with pytest.raises(ValueError, match="gain mismatch"):
        combine_runs(tmp_path)
    save("rest", rows[48:])
    combine_runs(tmp_path)
    result = load_rows(tmp_path / "columns.csv")
    assert [r["prior_wa"] for r in result] == [r["WA"] for r in old]
