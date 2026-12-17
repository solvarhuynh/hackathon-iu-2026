"""Verify alternate columns, accounting of both types, and the 90 s schedule."""

import csv
import json
import subprocess

import pytest

from engine import core
from engine.geometry import ROOT, TRAIN, Problem, check
from scripts.benchmark_biaxial import combine_runs, load_rows
from tests.audit_polygons import audit


@pytest.fixture
def two_types():
    return Problem(
        dict(
            L=3000,
            W=840,
            pieces=[
                dict(
                    id="alpha",
                    quantity=3,
                    vertices=[
                        [0, 0],
                        [110, 0],
                        [95, 140],
                        [102, 270],
                        [2, 270],
                        [8, 90],
                    ],
                ),
                dict(
                    id="beta",
                    quantity=2,
                    vertices=[
                        [0, 0],
                        [90, 0],
                        [100, 165],
                        [65, 211],
                        [0, 202],
                        [10, 104],
                    ],
                ),
                dict(
                    id="last", quantity=1, vertices=[[0, 0], [55, 0], [55, 50], [0, 50]]
                ),
            ],
        )
    )


@pytest.mark.parametrize("gap", [1, 3, 5])
@pytest.mark.parametrize("variant", [2, 5])
def test_mixed_slack_and_remainders(two_types, gap, variant, tmp_path):
    p = two_types
    plan, meta = core.trial(
        p, core.MIXED, seconds=3, step=2.5, rounds=variant, gap=gap, target=7
    )
    # The two profiles have different heights. Both have unused copies.
    assert 0 < meta["mixed_pieces"] < 7 * 5 and meta["pairs"] == 0
    ids = {piece["piece_id"] for piece in plan[: meta["mixed_pieces"]]}
    assert ids == {"alpha", "beta"}
    path = tmp_path / "layout.json"
    path.write_text(json.dumps({"placements": plan}, allow_nan=False))
    result = json.loads(path.read_text())
    assert check(p, result["placements"], gap)["valid"]
    sets, count, distance = audit(p.data, result)
    assert (sets, count) == (7, 42) and distance >= gap


@pytest.mark.parametrize("variant", [2, 5])
def test_skips_ineligible_pairs_and_cancellation(two_types, variant):
    p = two_types
    opts = dict(target=7, rounds=variant, seconds=2, step=2.5)
    plan, _ = core.trial(p, core.MIXED, **opts)
    assert plan
    for changes in (
        dict(target=0),
        dict(target=1),
        dict(pins=plan[:1]),
        dict(warm=plan),
        dict(seconds=0),
        dict(target=p.bound(1) + 1),
        dict(rounds=0),
        dict(rounds=6),
        dict(step=0.5),
    ):
        assert not core.trial(p, core.MIXED, **(opts | changes))[0]
    assert core.trial(p, core.MIXED, cancel=lambda: True, **opts) == (None, None)
    for pieces in ([p.ps[0], p.ps[2]], [*p.ps, dict(id="disk", quantity=1, radius=5)]):
        other = Problem(dict(p.data, pieces=pieces))
        assert not core.trial(other, core.MIXED, **opts)[0]


@pytest.mark.parametrize(
    "file,enabled,seconds,pinned",
    [
        ("820", True, 90, False),
        ("000", True, 90, False),
        ("000", False, 90, False),
        ("000", True, 60, False),
        ("000", True, 90, True),
    ],
)
def test_one_trial_keeps_incumbent(monkeypatch, file, enabled, seconds, pinned):
    p = Problem(json.loads((TRAIN / f"set_000{file}.json").read_text()))
    start, _ = core.trial(p, 17, seconds=3, rounds=0, step=2.0)
    assert start
    monkeypatch.setenv("SEAMNEST_MIXED", str(int(enabled)))
    monkeypatch.delenv("SEAMNEST_COLUMNS", raising=False)
    modes = []
    phases = []

    def simulate(problem, mode, **kwargs):
        modes.append(mode)
        if mode == core.MIXED:
            assert kwargs["target"] == len(start) // p.m + 1 and not kwargs["warm"]
            assert kwargs["seconds"] <= 20
            raise subprocess.TimeoutExpired("nest", 1)
        return [], dict(used=0, aborted=True, repairs=0)

    def emit(kind, info, plan=None):
        if kind == "phase":
            phases.append(info["index"])

    monkeypatch.setattr(core, "trial", simulate)
    got = core.solve(
        p,
        seconds,
        "auto",
        start_plan=start,
        pins=start[:1] if pinned else (),
        emit=emit,
    )
    assert got == start
    assert phases == list(range(len(modes)))
    if enabled and seconds >= 90 and not pinned:
        assert modes.count(core.MIXED) == 1
        if file == "820":
            assert modes.index(core.MIXED) < modes.index(core.RELOCATE)
        else:
            assert modes[-1] == core.MIXED
    else:
        assert core.MIXED not in modes


@pytest.mark.parametrize("file", ["000", "820"])
@pytest.mark.parametrize("consume_budget", [True, False])
def test_order_pass_preserves_first_90_seconds(monkeypatch, file, consume_budget):
    from types import SimpleNamespace

    p = Problem(json.loads((TRAIN / f"set_000{file}.json").read_text()))
    start, _ = core.trial(p, 17, seconds=3, rounds=0, step=2.0)
    assert start
    monkeypatch.setenv("SEAMNEST_MIXED", "1")
    elapsed = 0
    calls = []
    monkeypatch.setattr(core, "time", SimpleNamespace(monotonic=lambda: elapsed))

    def simulate(problem, mode, **kwargs):
        nonlocal elapsed
        calls.append((mode, kwargs["step"], kwargs["rounds"], kwargs["target"]))
        assert kwargs["seconds"] > 0
        if mode == core.MIXED and kwargs["rounds"] == 5:
            assert kwargs["seconds"] == pytest.approx(20, abs=0.001)
            assert not kwargs["warm"] and kwargs["target"] == len(start) // p.m + 1
            raise subprocess.TimeoutExpired("nest", 1)
        if consume_budget:
            elapsed += kwargs["seconds"]
            assert elapsed < 90
        return [], dict(used=0, aborted=True, repairs=0)

    monkeypatch.setattr(core, "trial", simulate)
    assert core.solve(p, 90, "auto", start_plan=start) == start
    original = calls.copy()
    calls.clear()
    elapsed = 0
    assert core.solve(p, 110, "auto", start_plan=start) == start
    assert calls[:-1] == original
    assert calls[-1][:3] == (core.MIXED, 2.5, 5)


def test_mixed_report_counts_later_wins_separately(tmp_path):
    old = load_rows(ROOT / "models/benchmarks/columns-90.csv")
    rows = [
        dict(
            file=r["file"],
            area=r["area"],
            before=r["n"],
            n=r["n"],
            added=0,
            WA=r["WA"],
            min_gap=r["min_gap"],
            seconds=r["seconds"],
            ran=1,
            budget=90,
            mixed_sets=0,
            mixed_pieces=0,
        )
        for r in old
    ]

    def save(part, items):
        folder = tmp_path / part
        folder.mkdir(exist_ok=True)
        with (folder / "results.csv").open("w") as f:
            writer = csv.DictWriter(f, fieldnames=list(items[0]))
            writer.writeheader()
            writer.writerows(items)

    save("rest", rows[48:])
    rows[0].update(before=int(rows[0]["n"]) - 1, added=1, mixed_sets=1)
    save("pilot", rows[:48])
    with pytest.raises(ValueError, match="gain mismatch"):
        combine_runs(tmp_path)
    rows[0].update(mixed_pieces=30)
    rows[1].update(before=int(rows[1]["n"]) - 1, added=1)
    save("pilot", rows[:48])
    combine_runs(tmp_path)
    got = load_rows(tmp_path / "mixed.csv")
    assert [r["prior_n"] for r in got] == [r["n"] for r in old]
    assert got[1]["mixed_sets"] == "0" and got[1]["added"] == "1"


def test_measure_order_separately_from_earlier_mixed_pass(monkeypatch, tmp_path):
    from scripts import benchmark_biaxial as bench

    name = "set_000000"
    p = Problem(json.loads((TRAIN / (name + ".json")).read_text()))
    plan, _ = core.trial(p, 17, seconds=3, rounds=0, step=2.0)
    assert len(plan) >= 3 * p.m
    n = len(plan) // p.m
    first = [q for q in plan if q["set_id"] <= n - 2]
    second = [q for q in plan if q["set_id"] <= n - 1]

    def simulate(problem, budget, quality, emit):
        emit("result", dict(mode=17, improved=True), first)
        for ordered, result in ((False, second), (True, plan)):
            emit("phase", dict(mode=core.MIXED, ordered=ordered))
            emit(
                "result", dict(mode=core.MIXED, improved=True, mixed_pieces=10), result
            )
        return plan

    monkeypatch.setattr(bench, "solve", simulate)
    for phase in ("before", "mixed", "after"):
        (tmp_path / phase).mkdir()
    row = bench.run((name, tmp_path, False, "mixed", 110))
    assert (row["before"], row["n"], row["mixed_sets"]) == (n - 1, n, 1)
    assert bench.audit_pair((tmp_path, row))[0] == len(plan)


@pytest.mark.parametrize("interrupted", [True, False])
def test_span_runs_only_after_order_and_never_repeats_a_finished_miss(
    monkeypatch, interrupted
):
    p = Problem(json.loads((TRAIN / "set_000000.json").read_text()))
    start, _ = core.trial(p, 17, seconds=3, rounds=0, step=2)
    monkeypatch.setenv("SEAMNEST_MIXED", "1")
    monkeypatch.setenv("SEAMNEST_SPAN", "1")
    calls = []

    def trial(problem, mode, **opts):
        calls.append((mode, opts["rounds"], opts["step"]))
        assert opts["seconds"] > 0
        return [], dict(used=0, repairs=0, aborted=interrupted)

    monkeypatch.setattr(core, "trial", trial)
    assert core.solve(p, 90, "auto", start_plan=start) == start
    prefix = calls.copy()
    calls.clear()
    assert core.solve(p, 110, "auto", start_plan=start) == start
    tail = [(core.MIXED, 5, 2.5), (core.COLUMNS, 12, 2.5)]
    if interrupted:
        tail.append((core.COLUMNS, 2, 2.5))
    assert calls == prefix + tail


@pytest.mark.parametrize("option,expected", [("base", 2), ("angles", 21), ("0", None)])
def test_experimental_column_time_slot(monkeypatch, option, expected):
    p = Problem(json.loads((TRAIN / "set_000000.json").read_text()))
    start, _ = core.trial(p, 17, seconds=3, rounds=0, step=2)
    monkeypatch.setenv("SEAMNEST_MIXED", "1")
    calls = []

    def trial(problem, mode, **opts):
        calls.append((mode, opts["step"], opts["rounds"]))
        return [], dict(used=0, repairs=0, aborted=False)

    monkeypatch.setattr(core, "trial", trial)
    for seconds in [90, 110]:
        calls.clear()
        monkeypatch.delenv("SEAMNEST_EARLY_COLUMNS", raising=False)
        assert core.solve(p, seconds, "auto", start_plan=start) == start
        default = calls.copy()
        calls.clear()
        monkeypatch.setenv("SEAMNEST_EARLY_COLUMNS", option)
        assert core.solve(p, seconds, "auto", start_plan=start) == start
        if seconds == 110 and expected:
            default.remove((core.COLUMNS, 2.2, 2))
            idx = default.index((core.RELOCATE, 3.15, 2))
            default.insert(idx, (core.COLUMNS, 2.2, expected))
        assert calls == default
