"""A trial map guides search. Only the original outline can certify a result."""

import json
import subprocess

import pytest

from engine import core
from engine.geometry import TRAIN, Problem, check
from tests.audit_polygons import audit


@pytest.fixture
def concave():
    return Problem(
        dict(
            L=900,
            W=400,
            pieces=[
                dict(id="a", quantity=2, vertices=[[0, 0], [80, 0], [80, 60], [0, 60]]),
                dict(
                    id="b",
                    quantity=1,
                    vertices=[
                        [0, 0],
                        [120, 0],
                        [120, 20],
                        [20, 20],
                        [20, 120],
                        [0, 120],
                    ],
                ),
            ],
        )
    )


@pytest.mark.parametrize("gap,variant", [(1, 2), (2, 1), (2, 3), (8, 2)])
def test_repair_original_outlines(concave, gap, variant):
    plan, _ = core.trial(
        concave, core.RELOCATE, seconds=1, step=2.4, gap=gap, rounds=variant, target=5
    )
    out = json.loads(json.dumps({"placements": plan}, allow_nan=False))
    stats = check(concave, out["placements"], gap)
    assert stats["valid"] and stats["n"] == 5
    count, pieces, distance = audit(concave.data, out)
    assert (count, pieces) == (5, 15)
    assert distance >= gap


def test_repair_guards(concave):
    opts = dict(step=2.4, rounds=2, target=4, seconds=1)
    plan, _ = core.trial(concave, core.RELOCATE, **opts)
    assert plan
    for change in [
        dict(target=0),
        dict(target=concave.bound(1) + 1),
        dict(pins=plan[:1]),
        dict(rounds=0),
        dict(rounds=4),
        dict(seconds=0),
    ]:
        assert not core.trial(concave, core.RELOCATE, **(opts | change))[0]
    mixed = Problem(
        dict(concave.data, pieces=[*concave.ps, dict(id="disk", radius=10, quantity=1)])
    )
    assert not core.trial(mixed, core.RELOCATE, **opts)[0]


@pytest.mark.parametrize(
    "active,quality,pinned",
    [
        (True, "auto", False),
        (True, "deep", False),
        (True, "quick", False),
        (True, "auto", True),
        (False, "auto", False),
    ],
)
def test_schedule_keeps_valid_plan_on_timeout(monkeypatch, active, quality, pinned):
    p = Problem(json.loads((TRAIN / "set_000000.json").read_text()))
    prior, _ = core.trial(p, 21, target=1, rounds=3)
    assert prior
    monkeypatch.setenv("SEAMNEST_RELOCATE", str(int(active)))
    monkeypatch.delenv("SEAMNEST_RANK", raising=False)
    calls = []

    def simulate(problem, mode, **kwargs):
        calls.append((mode, kwargs["target"]))
        if mode == core.RELOCATE:
            raise subprocess.TimeoutExpired("nest", 1)
        return [], dict(used=0, aborted=True, repairs=0)

    monkeypatch.setattr(core, "trial", simulate)
    plan = core.solve(
        p, 15, quality, start_plan=prior, pins=prior[:1] if pinned else ()
    )
    assert plan == prior and check(p, plan)["valid"]
    expected = active and quality in ("auto", "deep") and not pinned
    assert ((core.RELOCATE, 2) in calls) == expected
    assert ((core.RANKED, 2) in calls) == expected


def test_repair_rejects_overlapping_sets(monkeypatch):
    p = Problem(json.loads((TRAIN / "set_000000.json").read_text()))
    prior, _ = core.trial(p, 21, target=1, rounds=3)
    monkeypatch.setenv("SEAMNEST_RELOCATE", "1")
    seen = []

    def simulate(problem, mode, **kwargs):
        if mode == core.RELOCATE:
            seen.append(mode)
            plan = prior + [dict(piece, set_id=2) for piece in prior]
            return plan, dict(used=0, aborted=False, repairs=1)
        return [], dict(used=0, aborted=True, repairs=0)

    monkeypatch.setattr(core, "trial", simulate)
    assert core.solve(p, 15, "auto", start_plan=prior) == prior
    assert seen == [core.RELOCATE]


def test_extended_auto_raises_second_target_and_keeps_first_result(monkeypatch):
    p = Problem(json.loads((TRAIN / "set_000000.json").read_text()))
    prior, _ = core.trial(p, 21, target=1, rounds=3)
    improved, _ = core.trial(p, 21, target=2, rounds=3)
    assert prior and improved
    monkeypatch.setenv("SEAMNEST_RELOCATE", "1")
    observed = []

    def simulate(problem, mode, **kwargs):
        observed.append((mode, kwargs["rounds"], kwargs["target"]))
        if mode == core.RELOCATE and kwargs["rounds"] == 1:
            return improved, dict(used=450, aborted=False, repairs=1)
        return [], dict(used=0, aborted=True, repairs=0)

    monkeypatch.setattr(core, "trial", simulate)
    result = core.solve(p, 45, "auto", start_plan=prior)
    assert result == improved and check(p, result)["valid"]
    assert observed[-2:] == [(core.RELOCATE, 1, 2), (core.RELOCATE, 3, 3)]
    assert (core.RANKED, 3, 2) in observed[:-2]
    assert (21, 4, 2) in observed[:-2]


def test_compare_runs_rejects_mixed_budgets_or_shuffled_cases(tmp_path):
    import csv

    from engine.geometry import ROOT
    from scripts.benchmark_biaxial import combine_runs, load_rows

    base = load_rows(ROOT / "models/benchmarks/ranked.csv")
    rows = [
        dict(
            file=r["file"],
            area=r["area"],
            before=r["n"],
            n=r["n"],
            WA=r["WA"],
            min_gap=r["min_gap"],
            relocate_sets=0,
            seconds=r["seconds"],
            budget=15,
        )
        for r in base
    ]

    def put(name, group):
        path = tmp_path / name
        path.mkdir(exist_ok=True)
        with (path / "results.csv").open("w") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(group[0]))
            writer.writeheader()
            writer.writerows(group)

    put("pilot", rows[:48])
    put("rest", [dict(r, budget=45) for r in rows[48:]])
    with pytest.raises(ValueError, match="single budget"):
        combine_runs(tmp_path)
    put("rest", rows[48:][::-1])
    with pytest.raises(ValueError, match="order"):
        combine_runs(tmp_path)
    put("rest", rows[48:])
    combine_runs(tmp_path)
    combined = load_rows(tmp_path / "relocate.csv")
    assert len(combined) == 200
    assert all(r["prior_wa"] == r["WA"] for r in combined)


def test_external_trial_preserves_quantity_and_rigid_poses(concave):
    from scripts.probe_sparrow import translate

    def pose(idx, angle, x, y):
        return {
            "item_id": idx,
            "transformation": {"rotation": angle, "translation": [x, y]},
        }

    blocks = [
        pose(0, 0, 2, 2),
        pose(0, 90, 144, 2),
        pose(1, 0, 146, 2),
    ]
    solution = {"layout": {"placed_items": blocks}}
    obj, length = translate(concave, solution)
    assert length == pytest.approx(264)
    assert set(obj) == {"placements"}
    assert check(concave, obj["placements"])["valid"]
    assert audit(concave.data, json.loads(json.dumps(obj)))[:2] == (1, 3)
    blocks[0]["transformation"]["reflected"] = True
    with pytest.raises(ValueError, match="Unsupported"):
        translate(concave, solution)


def test_strip_heights_raise_targets_without_repeating_passes(monkeypatch):
    p = Problem(json.loads((TRAIN / "set_000000.json").read_text()))
    prior, _ = core.trial(p, 21, target=1, rounds=3)
    improved, _ = core.trial(p, 21, target=2, rounds=3)
    monkeypatch.setenv("SEAMNEST_RELOCATE", "1")
    observed = []

    def simulate(problem, mode, **kwargs):
        if mode == core.RELOCATE:
            observed.append((kwargs["step"], kwargs["rounds"], kwargs["target"]))
            if kwargs["rounds"] == 2 and kwargs["target"] == 2:
                return improved, dict(used=450, aborted=False, repairs=1)
        return [], dict(used=0, aborted=True, repairs=0)

    monkeypatch.setattr(core, "trial", simulate)
    result = core.solve(p, 90, "auto", start_plan=prior)
    assert result == improved and check(p, result)["valid"]
    assert observed[:2] == [(2.4, 1, 2), (2.4, 3, 2)]
    assert {3.15, 3.65}.issubset(core.RELOCATION_STEPS)
    assert len(set(core.RELOCATION_STEPS)) == len(core.RELOCATION_STEPS)
    assert observed[2:] == [
        (step, 2, 2 if k == 0 else 3) for k, step in enumerate(core.RELOCATION_STEPS)
    ]
