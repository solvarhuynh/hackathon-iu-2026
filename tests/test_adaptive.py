"""Safety and integration coverage for the 110 s adaptive portfolio."""

import json
import subprocess

import pytest

from engine import core
from engine.cli import read_placements
from engine.geometry import TRAIN, Problem, check
from tests.audit_polygons import audit


@pytest.fixture
def repeated():
    return Problem(
        {
            "L": 2600,
            "W": 800,
            "pieces": [
                {
                    "id": "A",
                    "quantity": 3,
                    "vertices": [[0, 0], [98, 0], [98, 190], [55, 163], [0, 190]],
                },
                {
                    "id": "B",
                    "quantity": 2,
                    "vertices": [[0, 0], [95, 0], [90, 182], [0, 186]],
                },
                {
                    "id": "C",
                    "quantity": 1,
                    "vertices": [[0, 0], [38, 7], [20, 39], [0, 26]],
                },
            ],
        }
    )


@pytest.mark.parametrize("mode", [core.PORTIONS, core.CELLS, core.WEAVE, core.CONTACT])
@pytest.mark.parametrize("gap", [1, 4])
def test_exact_kit_including_remainders(repeated, mode, gap):
    opts = dict(step=2.5, rounds=22, seconds=3, target=7, gap=gap)
    plan, _ = core.trial(repeated, mode, **opts)
    data = json.dumps({"placements": plan}, allow_nan=False)
    output = read_placements(data)
    assert check(repeated, output, gap)["valid"]
    n, m, clearance = audit(repeated.data, json.loads(data))
    assert n == 7 and m == 42 and clearance >= gap
    for change in (
        dict(target=0),
        dict(pins=plan[:1]),
        dict(warm=plan),
        dict(seconds=0),
        dict(rounds=0),
        dict(target=repeated.bound(gap) + 1),
    ):
        assert not core.trial(repeated, mode, **(opts | change))[0]
    assert core.trial(repeated, mode, cancel=lambda: True, **opts) == (None, None)
    circle = Problem(
        dict(repeated.data, pieces=[*repeated.ps, dict(id="D", radius=10, quantity=1)])
    )
    assert not core.trial(circle, mode, **opts)[0]


@pytest.mark.parametrize(
    "budget,quality,pins,gap,active",
    [
        (110, "auto", False, 1, True),
        (110, "auto", True, 1, False),
        (110, "auto", False, 2, False),
        (110, "deep", False, 1, False),
        (90, "auto", False, 1, False),
        (15, "auto", False, 1, False),
    ],
)
def test_adaptive_preserves_incumbent(monkeypatch, budget, quality, pins, gap, active):
    p = Problem(json.loads((TRAIN / "set_000701.json").read_text()))
    plan, _ = core.trial(p, 17, step=2, rounds=0, gap=gap)
    assert plan
    monkeypatch.setenv("SEAMNEST_ADAPTIVE", "1")
    monkeypatch.setenv("SEAMNEST_ALNS", "1")
    monkeypatch.setenv("SEAMNEST_SPAN", "1")
    modes = []
    wrong = plan + [
        dict(item, set_id=len(plan) // p.m + 1) for item in plan if item["set_id"] == 1
    ]

    def misfire(p, mode, **kw):
        modes.append(mode)
        if mode == core.WEAVE:
            return wrong, dict(aborted=False, used=0, repairs=1)
        if mode == core.CONTACT:
            raise subprocess.TimeoutExpired("nest", 1)
        return [], dict(aborted=True)

    monkeypatch.setattr(core, "trial", misfire)
    reasons = []

    def observe(tag, detail, *args):
        if tag == "skip":
            reasons.append(detail)

    assert (
        core.solve(
            p, budget, quality, gap, plan[:1] if pins else (), plan, emit=observe
        )
        == plan
    )
    assert (core.WEAVE in modes) == (core.CONTACT in modes) == active
    if active:
        assert modes.index(core.ALNS) < modes.index(core.WEAVE)
        assert any(
            "Chia nhóm" in r["title"]
            and not r["reason"].startswith(("Đã", "Chưa", "Hết"))
            for r in reasons
        )


def test_target_changes_budget_allocation(repeated):
    light = core.extra_passes(repeated, 5)
    heavy = core.extra_passes(repeated, repeated.bound(1))
    assert len(set(light)) == len(light) > len(heavy)
    assert heavy[0][0] == core.CONTACT
    assert core.ALNS_PASS not in light


def test_grid_retry_only_appends_distinct_trials_on_sparse_targets(
    repeated, monkeypatch
):
    monkeypatch.delenv("SEAMNEST_GRID_RETRY", raising=False)
    light = core.extra_passes(repeated, 5)
    dense = core.extra_passes(repeated, repeated.bound(1))
    monkeypatch.setenv("SEAMNEST_GRID_RETRY", "1")
    extra = core.extra_passes(repeated, 5)
    assert extra == light + [
        (core.MIXED, 2.10, 12.0, 5),
        (core.ALNS, 3.05, 9.0, 130),
    ]
    assert len(extra) == len(set(extra))
    assert core.extra_passes(repeated, repeated.bound(1)) == dense


@pytest.mark.parametrize("grid_retry", [False, True])
def test_api_adaptive_uses_the_measured_public_portfolio(
    monkeypatch, tmp_path, grid_retry
):
    import csv

    from fastapi.testclient import TestClient

    from engine import api
    from engine.geometry import ROOT

    filename = "grid-110.csv" if grid_retry else "adaptive-110.csv"
    path = ROOT / "models/benchmarks" / filename
    with path.open() as f:
        rows = list(csv.DictReader(f))
    with (path.parent / "holdout.csv").open() as f:
        assert [r["file"] for r in rows] == [r["file"] for r in csv.DictReader(f)]
    assert len(rows) == 200
    assert all(float(r["gap"]) >= 1 and float(r["wall"]) < 120 for r in rows)
    for r in rows:
        assert float(r["WA"]) == pytest.approx(
            9e6 - int(r["n"]) * float(r["area"]), abs=1e-5
        )
    monkeypatch.setattr(api, "HISTORY", tmp_path)
    monkeypatch.setenv("SEAMNEST_GRID_RETRY", str(int(grid_retry)))
    for flag in ("ALNS", "MIXED", "ADAPTIVE", "SPAN"):
        monkeypatch.setenv("SEAMNEST_" + flag, "1")
    with TestClient(api.app) as client:
        result = client.get("/api/info").json()["contest"]
        assert result["count"] == 200
        assert result["sets"] == sum(int(r["n"]) for r in rows)
        waste = sum(float(r["WA"]) for r in rows) / 1e6
        assert result["waste"] == pytest.approx(waste)
        assert result["meanUtil"] == pytest.approx(100 - waste / 18)
        monkeypatch.setenv("SEAMNEST_ADAPTIVE", "0")
        assert client.get("/api/info").json()["contest"]["sets"] == 3869
