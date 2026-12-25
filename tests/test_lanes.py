"""Lane drafts (mode 40) and the race beside the contest schedule."""

import json
import subprocess
import time
from pathlib import Path

import pytest

from engine import cli, core
from engine.geometry import Problem, check
from engine.race import LANES, STEP, LaneRace, workers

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
    data, _ = core.encode(p, LANES, 1.0, STEP, (), seed, seconds, (), target)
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


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5, 6])
def test_every_worker_style_gives_an_exact_layout(seed):
    # Seeds select the loss at lane ends, lanes through the seams and tied lanes.
    p = problem(
        (2, {"vertices": LEG}),
        (2, {"vertices": TOP}),
        (4, {"vertices": [[0, 0], [60, 0], [60, 24], [0, 24]]}),
    )
    target = int(0.74 * p.sheet / p.area)
    text = run(p, target, seconds=12, seed=seed)
    assert int(text.split()[0]) == target
    stats = check(p, core.decode(p, text)[0], 1)
    assert stats["valid"] and stats["n"] == target


def test_many_large_types_still_give_a_draft():
    # No choice of four full-width sections matches sixteen large types with few copies.
    # Such kits depend on the independent bands.
    pieces = []
    for i in range(16):
        w, h = 300 + 17 * i, 110 + 7 * ((7 * i) % 16)
        shape = [[0, 0], [w, 10], [w - 15, h], [w * 0.55, h - 22], [0, h - 8]]
        pieces.append((2, {"vertices": shape}))
    p = problem(*pieces)
    target = int(0.76 * p.sheet / p.area)
    text = run(p, target, seconds=16)
    assert int(text.split()[0]) == target
    stats = check(p, core.decode(p, text)[0], 1)
    assert stats["valid"] and stats["n"] == target


def test_similar_types_share_the_cloth_without_ragged_seams():
    # Three sizes of one template. Their lattices can follow each other almost without a
    # gap, so a target that needs matched seams must still give an exact layout.
    sizes = [
        [[round(x * k, 2), round(y * q, 2)] for x, y in LEG]
        for k, q in ((1, 1), (0.95, 1.03), (0.86, 0.97))
    ]
    p = problem(*[(2, {"vertices": v}) for v in sizes], (2, {"vertices": TOP}))
    target = int(0.8 * p.sheet / p.area)
    text = run(p, target, seconds=20)
    assert int(text.split()[0]) == target
    stats = check(p, core.decode(p, text)[0], 1)
    assert stats["valid"] and stats["n"] == target


def test_repair_shortens_a_draft_without_losing_or_overlapping_pieces(tmp_path):
    # The program checks every state that the repair reports as complete.
    source = Path(__file__).with_name("patch_test.cpp")
    program = tmp_path / "patch"
    subprocess.run(
        ["c++", "-std=c++17", "-O0", "-w", str(source), "-o", str(program)], check=True
    )
    out = subprocess.run([str(program)], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr[-300:]

@pytest.mark.parametrize("quarters", [0, 1, 2, 3])
def test_drawing_angle_does_not_change_what_fits(quarters):
    # One flat and one bumpy side. Four rows only fit with the flat sides at the edges, so
    # lanes that start with the piece and lanes that start with its turned copy both count.
    bump = [[0, 0], [300, 0], [300, 60], [220, 60]]
    bump += [[200, 110], [100, 110], [80, 60], [0, 60]]
    for _ in range(quarters):
        bump = [[300 - y, x] for x, y in bump]
    p = problem((1, {"vertices": bump}), L=5600, W=350)
    text = run(p, 72, seconds=5)
    assert int(text.split()[0]) == 72
    stats = check(p, core.decode(p, text)[0], 1)
    assert stats["valid"] and stats["n"] == 72


@pytest.mark.parametrize("L,W", [(900, 700), (6000, 130), (1500, 6000)])
def test_other_sheet_sizes_do_not_break_the_planner(L, W):
    p = problem((2, {"vertices": LEG}), (2, {"vertices": STRIP}), L=L, W=W)
    text = run(p, max(1, int(0.6 * p.sheet / p.area)), seconds=4)
    if int(text.split()[0]):
        assert check(p, core.decode(p, text)[0], 1)["valid"]


def test_a_free_core_adds_one_worker():
    p = garment()
    race = LaneRace(p, 1, 1, core.encode, core.decode, core.BIN)
    race.start(int(0.95 * p.sheet / p.area), 6)
    race.widen(6)
    assert race.count == 2 and len(race.procs) == 2
    race.stop()
    assert not race.active()


def test_failed_search_is_followed_by_another_planner(tmp_path):
    p = garment()
    fake = tmp_path / "nest"
    fake.write_text("#!/bin/sh\ncat > /dev/null\nsleep 1.6\necho '0 0 0 0 0 1'\n")
    fake.chmod(0o755)
    race = LaneRace(p, 1, 1, core.encode, core.decode, fake)
    race.start(5, 20)
    end = time.monotonic() + 8
    while not race.ready() and time.monotonic() < end:
        time.sleep(0.02)
    assert race.take() is None
    assert race.active() and race.round == 2 and race.closed == 0
    race.until = 0
    while not race.ready() and time.monotonic() < end:
        time.sleep(0.02)
    assert race.take() is None and not race.active()
    race.stop()


@pytest.mark.parametrize("value,expected", [("0", 0), ("3", 3), ("99", 16)])
def test_worker_count(monkeypatch, value, expected):
    monkeypatch.setenv("SEAMNEST_LANES", value)
    assert workers() == expected


def test_race_is_off_by_default(monkeypatch):
    monkeypatch.delenv("SEAMNEST_LANES", raising=False)
    assert workers() == 0
    monkeypatch.setenv("SEAMNEST_LANES", "auto")
    assert 1 <= workers() <= 8


def test_start_up_counts_towards_the_contest_limit(monkeypatch):
    monkeypatch.delenv("SEAMNEST_STARTED", raising=False)
    monkeypatch.setattr(cli, "START", time.time())
    assert cli.allowance(core.LIMIT) == core.LIMIT and cli.allowance(15) == 15
    # A first build of nine seconds leaves less for the search.
    monkeypatch.setenv("SEAMNEST_STARTED", str(cli.START - 9))
    assert core.FULL < cli.allowance(core.LIMIT) < core.LIMIT - 7
    assert cli.allowance(15) == 15
    for broken in ("x", str(cli.START + 50), "0"):
        monkeypatch.setenv("SEAMNEST_STARTED", broken)
        assert cli.allowance(core.LIMIT) == core.LIMIT


def test_limit_leaves_room_below_120_seconds():
    assert core.FULL <= 110 <= core.LIMIT <= 117
    with pytest.raises(ValueError):
        core.solve(garment(), core.LIMIT + 1)
