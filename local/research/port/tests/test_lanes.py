"""Lane drafts (mode 40) and the race beside the contest schedule."""

import json
import subprocess
import time

import pytest

from engine import core
from engine.geometry import Problem, check
from engine.race import LANES, LaneRace, workers

LEG = [[0, 0], [430, 12], [440, 120], [300, 160], [180, 128], [0, 118]]
TOP = [[0, 0], [150, 0], [168, 60], [150, 130], [0, 130]]
STRIP = [[0, 0], [380, 0], [380, 14], [0, 14]]


def problem(*pieces, L=6000, W=1500):
    return Problem(
        {
            "L": L,
            "W": W,
            "pieces": [
                {"id": f"P{i}", "quantity": q, **shape}
                for i, (q, shape) in enumerate(pieces)
            ],
        }
    )


def garment():
    return problem(
        (2, {"vertices": LEG}), (2, {"vertices": TOP}), (2, {"vertices": STRIP})
    )


def run(p, target, seconds=8, seed=1):
    data, _ = core.encode(p, LANES, 1.0, 2.0, (), seed, seconds, (), target)
    out = subprocess.run(
        [str(core.BIN)], input=data, capture_output=True, text=True, timeout=seconds + 5
    )
    assert out.returncode == 0, out.stderr[-300:]
    return out.stdout


def test_lane_layout_is_exact_after_json():
    p = garment()
    target = int(0.72 * p.sheet / p.area)
    text = run(p, target)
    assert int(text.split()[0]) == target
    plan, _ = core.decode(p, text)
    back = json.loads(json.dumps({"placements": plan}))["placements"]
    stats = check(p, back, 1)
    assert stats["valid"], stats["errors"][:1]
    assert stats["n"] == target


def test_impossible_target_returns_no_layout():
    p = garment()
    text = run(p, int(0.99 * p.sheet / p.area), seconds=3)
    assert int(text.split()[0]) == 0


def test_circles_are_left_to_the_other_passes():
    p = problem((2, {"vertices": LEG}), (1, {"radius": 40}))
    assert int(run(p, 5, seconds=2).split()[0]) == 0
    race = LaneRace(p, 1, 2, core.encode, core.decode, core.BIN)
    race.start(5, 20)
    assert not race.active()


def test_race_accepts_a_layout_and_leaves_no_process():
    p = garment()
    target = int(0.72 * p.sheet / p.area)
    race = LaneRace(p, 1, 2, core.encode, core.decode, core.BIN)
    race.start(target, 10)
    procs = [proc for proc, _, _ in race.procs]
    assert len(procs) == 2
    end = time.monotonic() + 12
    found = None
    while not found and time.monotonic() < end:
        found = race.take() if race.ready() else None
        time.sleep(0.02)
    race.stop()
    assert found and check(p, found[0], 1)["n"] == target
    assert all(proc.poll() is not None for proc in procs)


def test_failed_worker_does_not_interrupt_the_schedule(tmp_path):
    p = garment()
    for text, won in (("0 0 0 0 0 1", False), ("", False), ("7 0 0 0 0 0", True)):
        fake = tmp_path / f"nest{len(text)}{won}"
        fake.write_text(f"#!/bin/sh\ncat > /dev/null\necho '{text}'\n")
        fake.chmod(0o755)
        race = LaneRace(p, 1, 1, core.encode, core.decode, fake)
        race.start(5, 10)
        end = time.monotonic() + 5
        while not race.ready() and time.monotonic() < end:
            time.sleep(0.01)
        assert race.ready() and race.won() is won
        race.stop()


@pytest.mark.parametrize("value,expected", [("0", 0), ("3", 3), ("99", 16)])
def test_worker_count(monkeypatch, value, expected):
    monkeypatch.setenv("SEAMNEST_LANES", value)
    assert workers() == expected


def test_race_is_off_by_default(monkeypatch):
    monkeypatch.delenv("SEAMNEST_LANES", raising=False)
    assert workers() == 0
    monkeypatch.setenv("SEAMNEST_LANES", "auto")
    assert 1 <= workers() <= 4
