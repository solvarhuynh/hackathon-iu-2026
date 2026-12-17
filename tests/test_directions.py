"""Comparative probes use a separate executable and never replace the CLI solver."""

import json
from copy import deepcopy

import pytest

from engine import core
from engine.geometry import Problem, check
from scripts.compare_directions import build, rank


@pytest.fixture(scope="module")
def probes(tmp_path_factory):
    return build(tmp_path_factory.mktemp("directions"))


@pytest.fixture
def mixed():
    return Problem(
        dict(
            L=920,
            W=420,
            pieces=[
                dict(id="r", quantity=2, vertices=[[0, 0], [60, 0], [60, 80], [0, 80]]),
                dict(
                    id="L",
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
                dict(id="c", quantity=1, radius=18),
            ],
        )
    )


@pytest.mark.parametrize(
    "mode,setting",
    [
        (24, 6),
        (25, 12),
        (26, 4),
        (27, 6),
        (27, 7),
        (28, 5),
        (29, 0),
        (29, 1),
        (29, 2),
        (29, 6),
    ],
)
def test_research_respects_rigid_geometry(monkeypatch, probes, mixed, mode, setting):
    prior, _ = core.trial(mixed, 21, step=2, target=4, gap=2)
    assert check(mixed, prior, 2)["n"] == 4
    original = deepcopy(prior)
    monkeypatch.setattr(core, "BIN", probes)
    opts = dict(
        target=5, step=2, gap=2, rounds=setting, warm=prior if mode == 24 else ()
    )
    plan, meta = core.trial(mixed, mode, **opts)
    report = check(mixed, json.loads(json.dumps(plan)), 2)
    assert report["valid"] and report["n"] == 5 and report["minGap"] >= 2
    assert meta["used"] <= mixed.L and not meta["aborted"]
    assert not core.trial(mixed, mode, pins=prior[:1], **opts)[0]
    assert not core.trial(mixed, mode, seconds=0, **opts)[0]
    assert prior == original


def test_research_rejects_partial_warm_start_and_bad_variant(
    monkeypatch, probes, mixed
):
    prior, _ = core.trial(mixed, 21, target=2)
    monkeypatch.setattr(core, "BIN", probes)
    assert not core.trial(mixed, 24, target=3, warm=prior[:-1])[0]
    for setting in (-1, 8):
        assert not core.trial(mixed, 29, target=3, rounds=setting)[0]


def test_ranked_and_static_orders_are_independent(mixed):
    tree = [[0, 0, 1, 2], list(range(8)), list(reversed(range(8)))]
    model = dict(fixed=[2, 0, 3], trees=[tree])
    assert rank(mixed, model, True) == [7, 6, 5]
    assert rank(mixed, model, False) == [2, 0, 3]


@pytest.mark.parametrize(
    "enabled,quality,lock",
    [
        (False, "auto", False),
        (True, "auto", False),
        (True, "quick", False),
        (True, "auto", True),
    ],
)
def test_extra_beam_only_uses_remaining_time(monkeypatch, enabled, quality, lock):
    p = Problem(
        dict(
            L=350,
            W=208,
            pieces=[
                dict(id="r", quantity=2, vertices=[[0, 0], [60, 0], [60, 80], [0, 80]]),
                dict(
                    id="L",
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
                dict(id="c", quantity=1, radius=50),
            ],
        )
    )
    monkeypatch.setenv("SEAMNEST_BIAXIAL", "1")
    monkeypatch.setenv("SEAMNEST_EXTRA_BEAM", str(int(enabled)))
    pins = [dict(piece_id="c", set_id=1, center=[50, 50])] if lock else []
    phases = []
    accepted = []

    def observe(kind, info, plan=None):
        if kind == "phase":
            phases.append(info)
        if kind == "result" and info["improved"]:
            accepted.append(info["n"])

    plan = core.solve(p, 5, quality, pins=pins, emit=observe)
    extra = [r for r in phases if r.get("extra")]
    if enabled and not lock and quality == "auto":
        assert extra == phases[-1:] and [r["mode"] for r in phases[-2:]] == [23, 21]
    else:
        assert not extra
    stats = check(p, json.loads(json.dumps(plan)))
    assert stats["valid"] and stats["n"] == max(accepted)
    assert plan[: len(pins)] == pins


def test_invalid_last_candidate_never_overwrites_prior_plan(monkeypatch, mixed):
    monkeypatch.setenv("SEAMNEST_EXTRA_BEAM", "1")
    prior, _ = core.trial(mixed, 21, target=2)
    last = []

    def bad_trial(p, mode, **kwargs):
        if mode == 21 and kwargs["rounds"] == 4:
            last.append(kwargs["target"])
            # Three complete sets by count, two in the same place.
            overlap = [
                *prior,
                *[dict(piece, set_id=3) for piece in prior if piece["set_id"] == 1],
            ]
            return overlap, dict(used=0, aborted=False, repairs=1)
        return [], dict(used=0, aborted=True, repairs=0)

    monkeypatch.setattr(core, "trial", bad_trial)
    result = core.solve(mixed, 5, "auto", start_plan=prior)
    assert last == [3]
    assert result == prior and check(mixed, result)["valid"]
