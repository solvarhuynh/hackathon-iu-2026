"""Checks on the optional learned compression pass and the offline fallback."""

import json

import pytest

from engine import core
from engine.geometry import TRAIN, Problem, check
from scripts.train_ranker import coverage, training_rows


@pytest.fixture
def shapes():
    return Problem(
        dict(
            L=640,
            W=300,
            pieces=[
                dict(id="a", quantity=2, vertices=[[0, 0], [54, 0], [54, 73], [0, 73]]),
                dict(
                    id="b",
                    quantity=1,
                    vertices=[[0, 0], [70, 0], [70, 18], [20, 18], [20, 80], [0, 80]],
                ),
                dict(id="c", quantity=1, radius=17),
            ],
        )
    )


@pytest.mark.parametrize("setting", ["1", "length", "missing"])
def test_ranked_geometry(monkeypatch, tmp_path, shapes, setting):
    monkeypatch.setenv("SEAMNEST_RANK", setting)
    if setting == "missing":
        monkeypatch.setattr(core, "RANKER", tmp_path / "absent.txt")
    opts = dict(target=4, rounds=3, step=2.25, gap=2, seconds=2.5)
    plan, meta = core.trial(shapes, core.RANKED, **opts)
    stats = check(shapes, json.loads(json.dumps(plan)), 2)
    assert stats["valid"] and stats["n"] == 4 and stats["minGap"] >= 2
    assert meta["repairs"] > 0 and meta["used"] <= shapes.L
    assert not core.trial(shapes, core.RANKED, pins=plan[:1], **opts)[0]
    assert not core.trial(shapes, core.RANKED, target=4, seconds=0)[0]
    assert not core.trial(shapes, core.RANKED, target=shapes.bound(1) + 1)[0]


def test_invalid_ranker_fails_closed(monkeypatch, shapes, tmp_path):
    path = tmp_path / "bad-model"
    monkeypatch.setattr(core, "RANKER", path)
    monkeypatch.setenv("SEAMNEST_RANK", "1")
    for bad in ["-3", "10000000", "1\n0 -1 0 1", "2\n20 1 8 0", "1\n99 0 4 1"]:
        path.write_text(bad)
        assert not core.trial(shapes, core.RANKED, target=4, seconds=0.25)[0]


@pytest.mark.parametrize(
    "enabled,quality,expected",
    [
        (False, "auto", False),
        (True, "quick", False),
        (True, "auto", True),
        (True, "deep", True),
    ],
)
def test_ranked_schedule_only_uses_accepted_incumbent(
    monkeypatch, enabled, quality, expected
):
    monkeypatch.setenv("SEAMNEST_RANK", "1" if enabled else "0")
    monkeypatch.delenv("SEAMNEST_EXTRA_BEAM", raising=False)
    monkeypatch.delenv("SEAMNEST_BIAXIAL", raising=False)
    p = Problem(json.loads((TRAIN / "set_000000.json").read_text()))
    prior, _ = core.trial(p, 21, target=1, step=3, rounds=1)
    assert prior
    calls = []

    def simulate(problem, mode, **kwargs):
        calls.append((mode, kwargs["target"]))
        return [], dict(used=0, aborted=True, repairs=0)

    monkeypatch.setattr(core, "trial", simulate)
    result = core.solve(p, 15, quality, start_plan=prior)
    assert prior == result and check(p, result)["valid"]
    assert ((core.RANKED, 2) in calls) == expected
    if expected:
        assert calls.index((core.RANKED, 2)) < calls.index((23, 2))
        assert calls.count((core.RANKED, 2)) == 1


def test_ranking_counts_at_most_one_set_per_case():
    import numpy as np

    x = np.ones((4, 20))
    x[:, 3] = [0.8, 0.8, 0.7, 0.7]
    x[:, 7] = [18, 18, 7, 7]
    r = coverage(
        x,
        np.array([1, 1, 0, 1]),
        np.array(["a", "a", "b", "b"]),
        {"rank": np.array([0.9, 0.7, 0.6, 0.1])},
    )["rank"]
    assert r["top1"] == {"hits": 1, "area_m2": 0.4}
    assert r["top2"]["hits"] == 2 and r["top2"]["area_m2"] == pytest.approx(1.3)
    assert len(training_rows()) == 800
