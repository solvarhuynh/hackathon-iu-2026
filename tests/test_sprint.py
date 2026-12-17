"""The web's short portfolio is confined to eligible 15 s auto jobs."""

import csv
import json
import subprocess
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from engine import api, core
from engine.geometry import ROOT, TRAIN, Problem
from scripts.benchmark_sprint import compare


@pytest.mark.parametrize(
    "seconds,quality,gap,pinned,enabled",
    [
        (15, "auto", 1, False, True),
        (15, "auto", 1, False, False),
        (15, "auto", 1, True, True),
        (15, "auto", 2, False, True),
        (15, "quick", 1, False, True),
        (15, "deep", 1, False, True),
        (14, "auto", 1, False, True),
        (90, "auto", 1, False, True),
    ],
)
def test_sprint_domain_and_timeout(monkeypatch, seconds, quality, gap, pinned, enabled):
    p = Problem(json.loads((TRAIN / "set_000701.json").read_bytes()))
    initial, _ = core.trial(p, 17, seconds=3, rounds=0, step=2.0, gap=gap)
    assert initial
    calls = []
    for key in ("MIXED", "COLUMNS", "RELOCATE", "RANK"):
        monkeypatch.delenv("SEAMNEST_" + key, raising=False)
    monkeypatch.setenv("SEAMNEST_SPRINT", str(int(enabled)))

    def fake(problem, mode, **opts):
        calls.append((mode, opts["rounds"]))
        if mode in (core.RELOCATE, core.COLUMNS, core.MIXED):
            assert opts["target"] == len(initial) // p.m + 1
            assert opts["seconds"] <= 7
            raise subprocess.TimeoutExpired("nest", 3)
        return [], {"aborted": True}

    monkeypatch.setattr(core, "trial", fake)
    assert (
        core.solve(
            p,
            seconds,
            quality,
            gap,
            pins=initial[:1] if pinned else (),
            start_plan=initial,
        )
        == initial
    )
    if enabled and not pinned and (quality, seconds, gap) == ("auto", 15, 1):
        assert [m for m, _ in calls if m >= 32] == [32, 32, 34, 33, 33, 32, 33]
        assert (core.MIXED, 5) in calls
        assert (21, 2) not in calls
    else:
        assert all(m < 32 for m, _ in calls)


def test_sprint_counts_copies_and_changes_contact_order():
    p = SimpleNamespace(
        areas=[1000, 20000],
        ps=[{"quantity": 2}, {"quantity": 1}],
        area=22000,
        sheet=9_000_000,
        m=3,
    )
    rank = (31, 2.25, 2.5, 3)
    passes = core.balanced_passes(p, rank)
    assert [r for m, _, _, r in passes if m == core.RELOCATE] == [1, 3, 2]
    assert [r for m, _, _, r in passes if m == 21] == [4, 6]
    p.ps[0]["quantity"] = 1
    p.m, p.area, p.sheet = 2, 21000, 1_000_000
    passes = core.balanced_passes(p, rank)
    assert [r for m, _, _, r in passes if m == core.RELOCATE] == [3, 1, 2]
    assert [r for m, _, _, r in passes if m == 21] == [4]


def test_web_report_uses_the_active_schedule(monkeypatch, tmp_path):
    bench = ROOT / "models/benchmarks"
    monkeypatch.setattr(api, "HISTORY", tmp_path)
    with TestClient(api.app) as client:
        for sprint, name in [(False, "evaluation"), (True, "balanced-15")]:
            monkeypatch.setenv("SEAMNEST_SPRINT", str(int(sprint)))
            public = client.get("/api/info").json()
            assert public["sprint"] is sprint
            assert public["evaluation"] == json.loads(
                (bench / f"{name}.json").read_bytes()
            )
    with (
        (bench / "balanced-15.csv").open() as f,
        (bench / "balanced-control-15.csv").open() as b,
    ):
        data, old = list(csv.DictReader(f)), list(csv.DictReader(b))
    report = public["evaluation"]
    assert len(data) == report["valid"] == report["count"] == 200
    assert report["sets"] == sum(int(r["n"]) for r in data)
    assert [row["file"] for row in data] == [row["file"] for row in old]
    # The fresh control reproduced all set counts, with new wall times.
    for key, value in compare(data, old).items():
        if key != "previousMeanSeconds":
            assert report["comparison"][key] == pytest.approx(value)
    assert report["comparison"]["savedWA"] > 0
    assert report["meanUtil"] == pytest.approx(
        100 * sum(float(r["util"]) for r in data) / 200
    )
    assert min(float(r["min_gap"]) for r in data) >= 1
