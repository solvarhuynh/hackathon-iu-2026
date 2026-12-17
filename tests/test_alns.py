"""The ALNS draft can violate spacing. Only checked complete kits may escape."""

import json
import subprocess
from types import SimpleNamespace

import pytest

from engine import core
from engine.cli import read_placements
from engine.geometry import TRAIN, Problem, check
from tests.audit_polygons import audit


@pytest.fixture
def concave():
    return Problem(
        dict(
            L=920,
            W=410,
            pieces=[
                dict(
                    id="notch",
                    quantity=3,
                    vertices=[[0, 0], [80, 0], [80, 155], [45, 120], [0, 155]],
                ),
                dict(
                    id="tab", quantity=2, vertices=[[0, 0], [35, 0], [22, 12], [0, 10]]
                ),
            ],
        )
    )


@pytest.mark.parametrize("gap", [1, 3, 7])
def test_exact_clearance_round_trip(tmp_path, concave, gap):
    plan, _ = core.trial(
        concave, core.ALNS, step=2.5, seconds=2, rounds=10, target=4, gap=gap
    )
    path = tmp_path / "out.json"
    path.write_text(json.dumps({"placements": plan}, allow_nan=False))
    out = read_placements(path.read_text())
    assert check(concave, out, gap)["valid"]
    n, m, actual = audit(concave.data, dict(placements=out))
    assert (n, m) == (4, 20) and actual >= gap


def test_no_unsafe_restarts(concave):
    opts = dict(step=2.5, rounds=40, seconds=1, target=3)
    plan, _ = core.trial(concave, core.ALNS, **opts)
    assert plan
    for change in (
        dict(seconds=0),
        dict(rounds=0),
        dict(target=0),
        dict(target=concave.bound(1) + 1),
        dict(pins=plan[:1]),
        dict(warm=plan),
    ):
        assert not core.trial(concave, core.ALNS, **(opts | change))[0]
    circle = Problem(
        dict(concave.data, pieces=[*concave.ps, dict(id="disk", quantity=1, radius=5)])
    )
    assert not core.trial(circle, core.ALNS, **opts)[0]
    assert core.trial(concave, core.ALNS, cancel=lambda: True, **opts) == (None, None)


@pytest.mark.parametrize(
    "budget,quality,gap,pin,enabled,active",
    [
        (110, "auto", 1, False, True, True),
        (110, "auto", 1, False, False, False),
        (110, "auto", 1, True, True, False),
        (110, "auto", 2, False, True, False),
        (110, "deep", 1, False, True, False),
        (110, "quick", 1, False, True, False),
        (90, "auto", 1, False, True, False),
        (15, "auto", 1, False, True, False),
    ],
)
def test_uses_only_spare_time(monkeypatch, budget, quality, gap, pin, enabled, active):
    p = Problem(json.loads((TRAIN / "set_000701.json").read_text()))
    base, _ = core.trial(p, 17, step=2, rounds=0, gap=gap)
    assert base
    monkeypatch.setenv("SEAMNEST_ALNS", str(int(enabled)))
    monkeypatch.setenv("SEAMNEST_MIXED", "1")
    monkeypatch.setenv("SEAMNEST_SPAN", "1")
    calls = []

    def run(problem, mode, **kwargs):
        calls.append(mode)
        if mode == core.ALNS:
            assert kwargs["target"] == len(base) // p.m + 1
            assert not kwargs["pins"] and not kwargs["warm"]
            assert 0 < kwargs["seconds"] <= core.ALNS_PASS[2]
            raise subprocess.TimeoutExpired("nest", 1)
        return [], dict(aborted=True)

    monkeypatch.setattr(core, "trial", run)
    pins = base[:1] if pin else ()
    assert core.solve(p, budget, quality, gap, pins, base) == base
    assert calls.count(core.ALNS) == int(active)
    if active:
        assert calls[-1] == core.ALNS
        monkeypatch.setenv("SEAMNEST_ALNS", "0")
        original = calls[:-1]
        calls.clear()
        assert core.solve(p, budget, quality, gap, pins, base) == base
        assert calls == original


def test_does_not_extend_deadline(monkeypatch):
    p = Problem(json.loads((TRAIN / "set_000701.json").read_text()))
    base, _ = core.trial(p, 17, step=2, rounds=0)
    assert base
    monkeypatch.setenv("SEAMNEST_ALNS", "1")
    now = 0
    calls = []
    monkeypatch.setattr(core, "time", SimpleNamespace(monotonic=lambda: now))

    def consume(problem, mode, **kwargs):
        nonlocal now
        calls.append(mode)
        now += kwargs["seconds"]
        return [], dict(aborted=True)

    monkeypatch.setattr(core, "trial", consume)
    assert core.solve(p, 110, "auto", start_plan=base) == base
    assert core.ALNS not in calls and now < 110


def test_long_repair_uses_geometry_with_renamed_patterns(tmp_path):
    data = json.loads((TRAIN / "set_000843.json").read_text())
    for i, part in enumerate(data["pieces"]):
        part["id"] = f"test-{i}"
    p = Problem(data)
    mode, step, _, rounds = core.ALNS_PASS
    plan, stats = core.trial(p, mode, target=36, step=step, seconds=20, rounds=rounds)
    path = tmp_path / "batch.json"
    path.write_text(json.dumps({"placements": plan}, allow_nan=False))
    result = read_placements(path.read_text())
    assert check(p, result)["valid"]
    assert audit(data, {"placements": result})[:2] == (36, 540)
    assert stats["repairs"] >= 1


def test_reject_incomplete_or_overlapping_candidate(monkeypatch):
    p = Problem(json.loads((TRAIN / "set_000701.json").read_text()))
    base, _ = core.trial(p, 17, step=2, rounds=0)
    assert base
    monkeypatch.setenv("SEAMNEST_ALNS", "1")
    seen = []

    def simulate(problem, mode, **kwargs):
        if mode == core.ALNS:
            # A nominally complete extra kit occupying the first one's exact coordinates.
            copy = [
                dict(item, set_id=kwargs["target"])
                for item in base
                if item["set_id"] == 1
            ]
            assert len(copy) == p.m
            return [*base, *copy], dict(used=0, aborted=False, repairs=1)
        return [], dict(aborted=True)

    def emit(kind, info, plan=None):
        if kind == "skip":
            seen.append(info)

    monkeypatch.setattr(core, "trial", simulate)
    assert core.solve(p, 110, "auto", start_plan=base, emit=emit) == base
    assert seen[-1]["title"] == "Xếp lại từng nhóm rập"
    assert not seen[-1]["reason"].startswith(("Hết", "Đã", "Chưa"))


def test_contest_summary_tracks_the_enabled_profile(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    from engine import api

    monkeypatch.setattr(api, "HISTORY", tmp_path)
    monkeypatch.setenv("SEAMNEST_MIXED", "1")
    with TestClient(api.app) as client:
        for flag, sets, mean in [
            ("0", 3859, 83.4546245),
            ("1", 3869, 83.6498316),
            ("0", 3859, 83.4546245),
        ]:
            monkeypatch.setenv("SEAMNEST_ALNS", flag)
            data = client.get("/api/info").json()
            assert data["mixed"] and data["contest"]["count"] == 200
            assert data["contest"]["sets"] == sets
            assert data["contest"]["meanUtil"] == pytest.approx(mean, abs=1e-6)
