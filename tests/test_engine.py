import csv
import json
import math
import subprocess
import sys
import time
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient
from shapely import Polygon, box

from engine import api
from engine.cli import read_placements
from engine.core import lattice, rectangle_grid, solve, trial
from engine.geometry import ROOT, TRAIN, Problem, check, fit, placed
from engine.predict import recommend
from scripts.check_tail import rectangle_possible
from scripts.measure_insert import build_probe, probe

rect = {"id": "R1", "quantity": 2, "vertices": [[0, 0], [60, 0], [60, 80], [0, 80]]}
disc = {"id": "C1", "quantity": 1, "radius": 50}
example = {"L": 6000, "W": 1500, "pieces": [rect, disc]}
sample = [
    {"set_id": 1, "piece_id": "R1", "vertices": [[0, 0], [60, 0], [60, 80], [0, 80]]},
    {
        "set_id": 1,
        "piece_id": "R1",
        "vertices": [[180, 0], [180, 60], [100, 60], [100, 0]],
    },
    {"set_id": 1, "piece_id": "C1", "center": [260, 50]},
]
concave = {
    "id": "L",
    "quantity": 1,
    "vertices": [[0, 0], [120, 0], [120, 20], [20, 20], [20, 120], [0, 120]],
}


def test_official_example():
    p = Problem(example)
    actual = check(p, sample)
    assert actual["valid"] and actual["n"] == 1
    assert actual["WA"] == pytest.approx(9e6 - 2 * 60 * 80 - math.pi * 2500)
    assert actual["minGap"] == pytest.approx(30)
    assert (
        check(
            p,
            [
                *sample,
                *[
                    placed(p, (0, 0, 400, 0), 2),
                    placed(p, (0, math.pi / 2, 580, 0), 2),
                    placed(p, (1, 0, 660, 50), 2),
                ],
            ],
        )["n"]
        == 2
    )
    assert check(p, [])["WA"] == 9e6


@pytest.mark.parametrize(
    "mutate",
    [
        lambda v: v[0]["vertices"].pop(),
        lambda v: v[0]["vertices"].reverse(),
        lambda v: v[0]["vertices"][0].__setitem__(0, 0.01),
        lambda v: v[2].update(center=[220, 50]),
        lambda v: v[2].update(center=[260, 49.999]),
        lambda v: v[2].update(piece_id="bad"),
        lambda v: v.pop(),
        lambda v: v[0].update(set_id=True),
        lambda v: v[0].update(set_id=2),
        lambda v: v[0].update(vertices=[[0, 0]] * 4),
        lambda v: v[1].update(vertices=v[0]["vertices"]),
        lambda v: v[2].update(center=[float("nan"), 50]),
    ],
)
def test_violations(mutate):
    plan = deepcopy(sample)
    mutate(plan)
    result = check(Problem(example), plan)
    assert not result["valid"] and result["n"] == 0 and result["errors"]


def test_concavity_and_gap():
    p = Problem({"L": 120, "W": 120, "pieces": [concave, {**disc, "radius": 15}]})
    plan = [placed(p, (0, 0, 0, 0), 1), placed(p, (1, 0, 36, 36), 1)]
    assert check(p, plan)["minGap"] == pytest.approx(1)
    assert check(p, plan)["valid"] and not check(p, plan, 1.2)["valid"]
    plan[1]["center"] = [35.99999, 36]
    assert not check(p, plan)["valid"]


@pytest.mark.parametrize(
    "width,ok", [(101, True), (100.9999996, True), (100.99, False), (0, False)]
)
def test_circles(width, ok):
    p = Problem({"L": 300, "W": 100, "pieces": [disc]})
    v = [placed(p, (0, 0, 50, 50), 1), placed(p, (0, 0, 50 + width, 50), 2)]
    assert check(p, v)["valid"] == ok


@pytest.mark.parametrize("radius", [751, 10**9 + 1, 10**80, 10**400])
@pytest.mark.parametrize("quality", ["quick", "auto", "deep", "viewer"])
def test_required_circle_too_wide(radius, quality, monkeypatch):
    p = Problem({**example, "pieces": [rect, {**disc, "radius": radius}]})
    assert p.bound(1) == 0
    assert not check(p, sample)["valid"]
    assert not check(p, sample[-1:], partial=True)["valid"]
    events = []
    monkeypatch.setattr("engine.core.trial", lambda *a, **kw: pytest.fail("trial"))
    assert solve(p, 1, quality, emit=lambda *v: events.append(v)) == []
    json.dumps(events, allow_nan=False)
    kind, report, plan = events[-1]
    assert kind == "result" and report["improved"] and plan == []
    assert report["valid"] and report["WA"] == p.sheet
    assert report["n"] == 0 and report["util"] == 0


def test_no_fit_does_not_hide_invalid_data_or_drop_pins():
    big = {**disc, "radius": 10**400}
    for invalid in [{**rect, "quantity": 0}, {**rect, "vertices": []}, big]:
        with pytest.raises(ValueError):
            Problem({**example, "pieces": [big, invalid]})
    p = Problem({**example, "pieces": [big, rect]})
    with pytest.raises(ValueError, match="khóa"):
        solve(p, pins=sample[:1])
    with pytest.raises(ValueError, match="ban đầu"):
        solve(p, start_plan=sample)


@pytest.mark.parametrize(
    "piece",
    [
        {**rect, "quantity": 0},
        {**rect, "radius": 1},
        {**rect, "quantity": 41},
        {**rect, "id": ""},
        {**rect, "id": 1},
        {**disc, "radius": 0},
        {**disc, "radius": -1},
        {**disc, "radius": 1.5},
        {**disc, "radius": False},
        {**rect, "vertices": [[0, 0], [1, 1], [0, 1], [1, 0]]},
        {**rect, "vertices": [[0, 0], [0, 1], [1, 1], [1, 1]]},
        {**rect, "vertices": [[0, 0], [1, 1], [2, 2]]},
    ],
)
def test_invalid_input(piece):
    with pytest.raises(ValueError):
        Problem({**example, "pieces": [piece]})


@pytest.mark.parametrize(
    "data,count",
    [
        ({"L": 121, "W": 80, "pieces": [rect]}, 1),
        ({"L": 201, "W": 100, "pieces": [disc]}, 2),
        ({"L": 30, "W": 30, "pieces": [disc]}, 0),
        ({**example, "pieces": [{**disc, "radius": 750}]}, 3),
        ({"L": 120, "W": 80, "pieces": [rect]}, 0),
        ({"L": 60, "W": 80, "pieces": [{**rect, "quantity": 1}]}, 1),
    ],
)
def test_tight_cases(data, count):
    p = Problem(data)
    plan = solve(p, 3, "quick")
    report = check(p, plan)
    assert report["valid"] and report["n"] == count


@pytest.mark.parametrize("quantity", [1, 2, 3])
def test_rotated_blocks(quantity):
    # A single grid holds 3. Two orthogonal blocks fit 4 before rounding to kits.
    piece = {
        **rect,
        "vertices": [[10, 1], [16, 1], [16, 4], [10, 4]],
        "quantity": quantity,
    }
    p = Problem({"L": 12, "W": 12, "pieces": [piece]})
    plan = rectangle_grid(p, 1)
    r = check(p, plan)
    assert r["valid"] and r["n"] == 4 // quantity
    assert r["minGap"] == pytest.approx(1)


@pytest.mark.parametrize("length,width", [(36, 31), (31, 36)])
def test_adjustable_stagger(length, width):
    # Equal spacing fits six and half-pitch staggering fits eight. A 4 mm
    # offset keeps all three columns in each of three rows.
    p = Problem({"L": length, "W": width, "pieces": [{**disc, "radius": 5}]})
    layout = lattice(p, 1)
    r = check(p, layout)
    assert r["valid"] and r["n"] == 9
    assert r["minGap"] == pytest.approx(1)


def test_offset_bound():
    square = {**rect, "quantity": 1, "vertices": [[0, 0], [1, 0], [1, 1], [0, 1]]}
    p = Problem({"L": 3, "W": 3, "pieces": [square]})
    assert p.bound(1) == 4  # Diameter bound alone permits 6.
    assert p.bound(2) == 2
    assert check(p, rectangle_grid(p, 1))["n"] == p.bound(1)
    mixed = Problem({"L": 800, "W": 400, "pieces": [concave, disc, rect]})
    # A concavity must use the hull perimeter, not the longer input path.
    assert mixed.hull_perimeter == pytest.approx(
        280 + math.hypot(100, 100) + 100 * math.pi + 2 * 280
    )
    for g in (1, 3, 10):
        plan, _ = trial(mixed, 17, gap=g, rounds=2)
        result = check(mixed, plan, g)
        assert result["valid"] and result["n"] <= mixed.bound(g)


@pytest.mark.parametrize("mode", [*range(8), *range(11, 24)])
def test_all_modes(mode):
    p = Problem({"L": 920, "W": 420, "pieces": [concave, rect, {**disc, "radius": 18}]})
    plan, meta = trial(p, mode, seconds=5, gap=1.5, rounds=2)
    r = check(p, plan, 1.5)
    assert r["n"] > 0 and r["valid"] and not meta["aborted"] and r["n"] <= p.bound(1.5)


@pytest.mark.parametrize("mode", range(11, 20))
def test_refinement_respects_incumbent_and_pins(mode):
    p = Problem({"L": 920, "W": 420, "pieces": [concave, rect, {**disc, "radius": 18}]})
    original, _ = trial(p, 1, gap=1.5)
    pins = original[:2]
    assert len(pins) == 2
    plan, _ = trial(p, mode, gap=1.5, pins=pins, warm=original, rounds=4)
    assert plan[:2] == pins and len(plan) >= len(original)
    assert check(p, plan, 1.5)["valid"]
    goal = len(original) // p.m + 1
    restart, _ = trial(p, mode, gap=1.5, pins=pins, target=goal, rounds=4)
    if restart:
        assert restart[:2] == pins and check(p, restart, 1.5)["valid"]
        assert len(restart) >= p.m * goal
    assert len(restart or []) == (len(plan) if len(plan) > len(original) else 0)


@pytest.mark.parametrize(
    "step,length,lock",
    [(1.6, 98, False), (1.25, 98, False), (1.6, 101, True), (1.25, 100, True)],
)
def test_continuous_compaction(step, length, lock):
    # A triangle and a disc per kit. Fitting all six with one starting
    # order requires rotations off the initial bounding-box axes.
    triangle = {"id": "t", "quantity": 1, "vertices": [[0, 0], [35, 2], [8, 48]]}
    circle = {"id": "c", "quantity": 1, "radius": 8}
    p = Problem({"L": length, "W": 88, "pieces": [triangle, circle]})
    pins = [{"piece_id": "c", "set_id": 1, "center": [8, 8]}] if lock else []
    plan, meta = trial(p, 20, step=step, pins=pins, rounds=1, target=6, seconds=2)
    assert plan and plan[: len(pins)] == pins and not meta["aborted"]
    result = check(p, json.loads(json.dumps(plan)))
    assert result["valid"] and result["n"] == 6 and result["minGap"] >= 1
    assert meta["used"] <= length
    assert any(
        abs(math.sin(2 * (fit(p, z)[1] - p.angles[0]))) > 1e-5
        for z in plan
        if z["piece_id"] == "t"
    )


def test_compaction_rejects_overflow_and_obeys_deadline():
    # Two 60x80 rectangles would fit end-to-end only on the extended sheet.
    # Their total area fits the original sheet, so the area cap alone cannot reject them.
    p = Problem({"L": 119, "W": 90, "pieces": [rect]})
    assert p.bound(1) >= 1
    plan, meta = trial(p, 20, step=1.6, rounds=6, target=1)
    assert not plan and not meta["aborted"]
    plan, meta = trial(p, 20, step=1.6, rounds=100000, target=1, seconds=0.02)
    assert not plan and meta["aborted"]


@pytest.mark.parametrize("mode", [21, 23])
@pytest.mark.parametrize("step", [1.6, 2.2])
def test_beam_preserves_quantities_and_sheet(step, mode):
    p = Problem({"L": 920, "W": 420, "pieces": [rect, concave, {**disc, "radius": 18}]})
    plan, meta = trial(p, mode, step=step, gap=2, target=5, rounds=6)
    result = check(p, json.loads(json.dumps(plan)), 2)
    assert result["valid"] and result["n"] == 5 and result["minGap"] >= 2
    assert meta["repairs"] >= 5 * len(p.ps) and meta["used"] <= p.L
    impossible = Problem({"L": 119, "W": 90, "pieces": [rect]})
    assert not trial(impossible, mode, step=step, target=1)[0]
    assert not trial(p, mode, step=step, target=p.bound(1) + 1)[0]
    assert not trial(p, mode, step=step, target=5, pins=plan[:1])[0]
    assert not trial(p, mode, step=step, target=5, seconds=0)[0]


def test_biaxial_rejects_width_only_overflow():
    # The temporary 101 mm width accepts this piece. No orientation can reduce
    # its minimum span to 100 mm, even though the length is generous.
    part = dict(id="a", quantity=1, vertices=[[0, 0], [160, 0], [160, 101], [0, 101]])
    p = Problem(dict(L=250, W=100, pieces=[part]))
    assert p.bound(1) >= 1
    plan, meta = trial(p, 23, step=1.8, target=1)
    assert not plan and not meta["aborted"]


def test_tail_screen_handles_disconnects_and_rotation():
    # Two disjoint strips leave 8000 mm² free, but no rectangle above 4000.
    divider = [box(40, 0, 60, 100)]
    assert not rectangle_possible(100, 100, divider, 5000)
    assert rectangle_possible(100, 100, divider, 4000)
    # A tilted 82 x 53 rectangle fits between the opposite corners.
    corners = [
        Polygon([(0, 0), (60, 0), (0, 60)]),
        Polygon([(100, 100), (100, 40), (40, 100)]),
    ]
    assert rectangle_possible(100, 100, corners, 82 * 53)


@pytest.fixture(scope="module")
def insert_probe(tmp_path_factory):
    return build_probe(tmp_path_factory.mktemp("insert"))


@pytest.mark.parametrize(
    "width, over, passes",
    [(48, -0.0299, 1), (50, 0.0101, 1), (50.8, 0.0261, 0), (54, None, 0)],
)
def test_insert_probe_keeps_verified_incumbent(insert_probe, width, over, passes):
    # Two pieces can only fit side by side. The working gap is 1.01 mm.
    v = [[0, 0], [width, 0], [width, 15], [0, 15]]
    piece = dict(id="r", quantity=1, vertices=v)
    p = Problem(dict(L=100, W=20, pieces=[piece]))
    incumbent = [dict(piece_id="r", set_id=1, vertices=v)]
    original = deepcopy(incumbent)
    result = probe(insert_probe, p, incumbent)
    assert result["pass_g0"] == passes
    assert result["attempts"] == 6 and not result["timed_out"]
    if over is None:
        assert result["complete"] == 0 and result["over"] is None
    else:
        assert result["complete"] == 6 and result["over"] == pytest.approx(over)
    assert incumbent == original
    assert check(p, incumbent)["n"] == 1


@pytest.mark.parametrize("enabled", [False, True])
def test_biaxial_opt_in_retains_the_incumbent(monkeypatch, enabled):
    p = Problem(dict(L=350, W=208, pieces=[rect, concave, disc]))
    monkeypatch.setenv("SEAMNEST_BIAXIAL", str(int(enabled)))
    phases = []
    history = []

    def observe(event, info, plan=None):
        if event == "phase":
            phases.append(info["mode"])
        elif event == "result":
            history.append(info["n"])

    plan = solve(p, 5, "auto", emit=observe)
    assert (23 in phases) == enabled
    if enabled:
        assert phases[-1] == 23
    verified = check(p, json.loads(json.dumps(plan)))
    assert verified["valid"] and verified["n"] == max(history)


def test_beam_keeps_alternative_prefixes():
    # On this sheet a single best partial arrangement can strand the last type.
    dims = [(16, 22), (20, 30), (35, 23), (19, 16)]
    pieces = [
        dict(id=str(i), quantity=1, vertices=[[0, 0], [w, 0], [w, h], [0, h]])
        for i, (w, h) in enumerate(dims)
    ]
    p = Problem(dict(L=138, W=82, pieces=pieces))
    plan, meta = trial(p, 21, target=4, step=2.2, rounds=6)
    result = check(p, plan)
    assert meta["repairs"] > 5 * len(dims)
    assert result["valid"] and result["n"] == 4 and result["minGap"] >= 1


def test_offline_trial_can_finish_writing_large_request(tmp_path, monkeypatch):
    # Exceed pipe capacity and delay reading past the interactive poll interval.
    # A second communicate(input=None) would leave the child waiting forever.
    from engine import core

    solver = tmp_path / "slow-reader"
    solver.write_text(
        "#!/usr/bin/env python3\n"
        "import sys, time\n"
        "time.sleep(0.22)\n"
        "assert len(sys.stdin.read()) == 2**20\n"
        "print('0 0 0 0 0 0')\n"
    )
    solver.chmod(0o700)
    monkeypatch.setattr(core, "BIN", solver)
    monkeypatch.setattr(core, "encode", lambda *args: ("x" * (2**20), 1))
    plan, meta = trial(Problem(example), 17, seconds=3)
    assert plan == [] and not meta["aborted"]


def test_portfolio_split_and_features():
    from engine.portfolio import ACTIONS, data

    x, y, test = data(workers=1, rebuild=False)
    assert x.shape == (800, 16)
    assert y.shape == (800, 12) and len(set(ACTIONS)) == 12
    assert len(test) == len(set(test)) == 200
    assert (y > 0).all() and (y <= 1).all()
    # The trial labels must be integer counts of complete sets.
    counts = y / x[:, 2:3]
    assert abs(counts - counts.round()).max() < 1e-8


def test_model_split():
    def read(f):
        with (ROOT / "models" / "benchmarks" / f).open() as h:
            return list(csv.DictReader(h))

    hold = read("holdout.csv")
    fit = read("labels.csv")
    assert len(hold) == 200 and len(fit) == 1000
    names = {x["file"] for x in hold}
    assert len(names) == 200 and len({x["case"] for x in fit} - names) == 800
    metrics = json.loads((ROOT / "models" / "benchmarks" / "metrics.json").read_text())
    configs = metrics["crossValidation"]
    selected = max(configs, key=lambda r: r["meanUtil"])
    assert len(configs) == 6 and all(
        selected[k] == metrics[k] for k in ("features", "trees", "depth")
    )
    for r in hold[:5]:
        p = Problem(json.loads((TRAIN / (r["file"] + ".json")).read_text()))
        decision = recommend(p, 1, [])
        assert decision["ai"] and decision["order"][0] == int(r["first_mode"])
        assert sorted(decision["order"]) == metrics["modes"]
        predicted = decision["modes"][decision["gain"].index(max(decision["gain"]))]
        assert predicted == decision["order"][0]
        plan, _ = trial(p, predicted, rounds=0)
        assert len(plan) == p.m * int(r["first_n"])
    assert not recommend(Problem(example), 1, [])["ai"]


def test_benchmark_pairing():
    from engine.evaluate import comparison

    def row(key, n):
        return dict(
            file=key,
            first=1,
            expected=1,
            n=n,
            area=1e6,
            util=n / 9,
            seconds=1.0,
            WA=(9 - n) * 1e6,
            valid=True,
            n_best3=1,
            rejected=0,
        )

    before = [row("a", 2), row("b", 4), row("c", 3)]
    after = [row("b", 4), row("c", 2), row("a", 5)]
    diff = comparison(after, before)
    assert diff["extraSets"] == 2 and diff["savedWA"] == 2
    assert diff["improved"] == diff["equal"] == diff["regressed"] == 1
    with pytest.raises(ValueError):
        comparison(after + [after[-1]], before)
    with pytest.raises(ValueError):
        comparison([{**after[0], "area": 2}], before)


def test_average_target_uses_area_and_caps_each_case():
    from engine.evaluate import target_90

    rows = [dict(area="1500000", n=4, upper=6), dict(area="900000", n=8, upper=10)]
    report = target_90(rows)
    assert report["additionalAreaM2"] == 3
    assert report["minExtraSets"] == 2 and report["minImprovedCases"] == 1
    assert report["meanUtilOneMore"] == pytest.approx(100 * 15.6 / 18)
    assert report["meanUtilTwoMore"] == 100
    rows[0]["upper"] = 4
    assert target_90(rows)["minExtraSets"] is None
    assert target_90(rows)["minImprovedCases"] is None
    rows[0].update(n=6, upper=6)
    assert target_90(rows)["minExtraSets"] == target_90(rows)["minImprovedCases"] == 0
    with pytest.raises(ValueError):
        target_90([dict(area="200000", n=4, upper=3)])


def test_pinned():
    p = Problem({"L": 450, "W": 400, "pieces": [rect, disc]})
    original = solve(p, 3, "quick")
    pins = [original[-1], original[0]]
    result = solve(p, 4, "auto", pins=pins, start_plan=original)
    assert (
        result[:2] == pins
        and len(result) >= len(original)
        and check(p, result)["valid"]
    )


@pytest.mark.parametrize(
    "content",
    [
        "[]",
        '{"placements": null}',
        '{"placements": [], "score": 1}',
        '{"placements": [], "placements": []}',
        '{"placements": [{"set_id":1, "set_id":2, "piece_id":"R1", "vertices":[]}]}',
        json.dumps({"placements": [*sample[:-1], dict(sample[-1], radius=50)]}),
        json.dumps({"placements": [dict(sample[0], center=[0, 0])]}),
        '{"placements": [42]}',
    ],
)
def test_cli_and_web_reject_invalid_submission_format(tmp_path, content, client):
    response = client.post("/api/check", json={"data": example, "output": content})
    assert response.status_code == 422 and "placements" in response.json()["detail"]
    output = tmp_path / "incorrect.json"
    output.write_text(content)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "engine.cli",
            str(TRAIN / "set_000000.json"),
            "--check",
            str(output),
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 2 and "placements" in result.stderr
    assert not result.stdout and "Traceback" not in result.stderr


@pytest.mark.parametrize("complete", [True, False])
def test_cli_checks_mixed_geometry_after_readback(tmp_path, complete):
    src, out = tmp_path / "input.json", tmp_path / "result.json"
    src.write_text(json.dumps(example))
    out.write_text(json.dumps({"placements": sample if complete else sample[:-1]}))
    result = subprocess.run(
        [sys.executable, "-m", "engine.cli", str(src), "--check", str(out)],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == (0 if complete else 1)
    report = json.loads(result.stdout)
    assert report["valid"] is complete and report["n"] == int(complete)


def test_offline_cli():
    f = TRAIN / "set_000019.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "engine.cli",
            str(f),
            "--seconds",
            "5",
            "--quality",
            "quick",
        ],
        capture_output=True,
        check=True,
        timeout=10,
    )
    obj = json.loads(result.stdout)
    assert list(obj) == ["placements"] and obj["placements"]
    assert check(Problem(json.loads(f.read_text())), obj["placements"])["valid"]


def long_ids():
    prefix = "Vải" * 90
    return {
        "L": 740,
        "W": 520,
        "pieces": [{**rect, "id": prefix + " A"}, {**disc, "id": prefix + " B"}],
    }


def test_cli_preserves_distinct_long_ids():
    data = long_ids()
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "engine.cli",
            "-",
            "--seconds",
            "2",
            "--quality",
            "quick",
        ],
        input=json.dumps(data, ensure_ascii=False),
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
    )
    plan = read_placements(proc.stdout)
    assert {q["piece_id"] for q in plan} == {q["id"] for q in data["pieces"]}
    assert check(Problem(data), plan)["valid"]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "HISTORY", tmp_path)
    with TestClient(api.app) as c:
        yield c


def wait(client, key):
    for _ in range(240):
        s = client.get("/api/jobs/" + key).json()
        if s["status"] != "running":
            return s
        time.sleep(0.05)
    raise AssertionError("Không kết thúc lượt chạy")


@pytest.mark.parametrize("radius", [50, 10**9 + 1, 10**400])
def test_web_round_trip_of_edge_inputs(client, radius):
    data = long_ids()
    data["pieces"][1]["radius"] = radius
    inspection = client.post("/api/inspect", json=data)
    assert inspection.status_code == 200
    assert (inspection.json()["bound"] == 0) == (radius > 260)
    req = {"name": "edge.json", "data": data, "quality": "quick", "seconds": 2}
    response = client.post("/api/jobs", json=req)
    assert response.status_code == 202
    key = response.json()["id"]
    job = wait(client, key)
    assert job["status"] == "done" and job["best"] >= 0
    output = client.get(f"/api/jobs/{key}/result/{job['best']}")
    plan = read_placements(output.text)
    checked = client.post("/api/check", json={"data": data, "output": output.json()})
    report = checked.json()
    assert report["valid"] and job["results"][job["best"]]["WA"] == report["WA"]
    if radius > 260:
        assert plan == [] and report["n"] == 0 and report["WA"] == 740 * 520
        rejected = client.post(f"/api/jobs/{key}/ticket/{job['best']}", json={})
        assert rejected.status_code == 422 and "chưa có bộ" in rejected.json()["detail"]
    else:
        assert report["n"] > 0
        assert {q["piece_id"] for q in plan} == {q["id"] for q in data["pieces"]}


@pytest.mark.parametrize(
    "output",
    [
        {"placements": sample, "n": 1},
        {"placements": [{**sample[0], "angle": 0}, *sample[1:]]},
        {"placements": [*sample[:-1], {**sample[-1], "vertices": []}]},
    ],
)
def test_web_and_cli_reject_extra_fields(client, output):
    with pytest.raises(ValueError, match="placements"):
        read_placements(json.dumps(output))
    response = client.post("/api/check", json={"data": example, "output": output})
    assert response.status_code == 422 and "placements" in response.json()["detail"]


def test_web_check_raw_json(client):
    data = {"data": example, "output": json.dumps({"placements": sample})}
    assert client.post("/api/check", json=data).json()["n"] == 1
    invalid = client.post("/api/check", json={**data, "output": '{"placements":'})
    assert invalid.status_code == 422 and "dòng 1" in invalid.json()["detail"]


def test_web_detects_repeated_ids_exceeding_payload_budget(client, monkeypatch):
    monkeypatch.setattr(api, "MAX_WEB_BYTES", 1024)
    data = {"L": 6000, "W": 1500, "pieces": [{**disc, "id": "x" * 300}]}
    response = client.post("/api/jobs", json={"name": "long.json", "data": data})
    assert response.status_code == 202
    job = wait(client, response.json()["id"])
    assert job["status"] == "failed" and "ngoại tuyến" in job["error"]
    assert job["results"] == []


def test_lifecycle(client):
    assert len(client.get("/api/info").json()["samples"]) == 1000
    assert client.get("/api/sample/unknown").status_code == 404
    assert client.post("/api/inspect", json={"L": 3}).status_code == 422
    assert (
        client.post(
            "/api/jobs", json={"name": "fail", "data": example, "seconds": 120}
        ).status_code
        == 422
    )
    assert client.post(
        "/api/check", json={"data": example, "output": {"placements": sample}}
    ).json()["valid"]
    req = {
        "data": {"L": 740, "W": 520, "pieces": [rect, disc]},
        "name": "abc.json",
        "quality": "quick",
        "seconds": 4,
    }
    result = client.post("/api/jobs", json=req)
    assert result.status_code == 202
    key = result.json()["id"]
    r = wait(client, key)
    assert r["status"] == "done" and r["best"] >= 0
    route = "/api/jobs/" + key
    path = route + "/result/" + str(r["best"])
    plan = client.get(path).json()["placements"]
    assert check(Problem(req["data"]), plan)["valid"] and plan
    assert client.get(route + "/result/-1").status_code == 404
    invalid = client.post("/api/jobs", json={**req, "locks": [-1], "previous": key})
    assert invalid.status_code == 422
    j = client.post(
        "/api/jobs", json={**req, "locks": [1], "previous": key, "variant": r["best"]}
    ).json()["id"]
    task = wait(client, j)
    assert task["status"] == "done"
    assert (
        client.get(f"/api/jobs/{j}/result/{task['best']}").json()["placements"][0]
        == plan[1]
    )
    assert len(client.get("/api/jobs").json()) == 2
    assert (
        client.delete(route).status_code == 200 and client.get(route).status_code == 404
    )


def test_stop(client):
    k = client.post(
        "/api/jobs",
        json={
            "name": "test",
            "data": json.loads((TRAIN / "set_000019.json").read_text()),
            "quality": "deep",
            "seconds": 90,
        },
    ).json()["id"]
    assert client.post("/api/jobs/" + k + "/stop", json={}).status_code == 200
    assert wait(client, k)["status"] == "stopped"


@pytest.mark.parametrize("key", ["000000", "000422", "000846", "000589"])
def test_viewer(key):
    p = Problem(json.loads((TRAIN / f"set_{key}.json").read_text()))
    solution = solve(p, 10, "viewer")
    assert 0 < len(solution) <= 400
    assert check(p, solution)["valid"]
    for obj in solution:
        angle = fit(p, obj)[1]
        assert abs(math.sin(2 * angle)) < 1e-7
    with pytest.raises(ValueError):
        solve(p, 10, "viewer", pins=solution[:1], start_plan=solution)


def test_at_limits_mixed():
    # 30 types, 40 pieces, one concave CCW polygon with exactly 256 vertices.
    pieces = []
    for i in range(30):
        spec = {"id": f"r{i}", "quantity": 2 if i < 10 else 1}
        if i == 0:
            vertices = []
            for j in range(256):
                a = math.tau * j / 256
                r = 100 + 23 * math.cos(8 * a)
                vertices.append([round(r * math.cos(a), 6), round(r * math.sin(a), 6)])
            spec["vertices"] = vertices
        elif i % 3 == 0:
            spec["radius"] = 84 + i
        else:
            spec["vertices"] = [[0, 0], [200 + i, 0], [104, 170 + i]]
        pieces.append(spec)
    p = Problem({"L": 6000, "W": 1500, "pieces": pieces})
    plan = solve(p, 5, "quick")
    result = check(p, json.loads(json.dumps(plan)))
    assert result["valid"] and result["n"] > 0 and len(plan) == 40 * result["n"]


def test_polygon_auditor():
    import numpy as np
    from audit_polygons import audit, separation

    u = np.array([[0, 0], [7, 0], [7, 2], [0, 2]], dtype=float)
    v = np.array([[2, -2], [4, -2], [4, 4], [2, 4]], dtype=float)
    assert separation(u, v) == 0
    assert separation(u, u / 2 + [0.5, 0.2]) == 0
    assert separation(u, u + [0, 3]) == 1
    data = {"L": 130, "W": 90, "pieces": [rect]}
    p = Problem(data)
    layout = [placed(p, (0, 0, x, 0), 1) for x in [0, 61]]
    assert audit(data, {"placements": layout}) == (1, 2, 1)
    with pytest.raises(AssertionError):
        audit(data, {"placements": [layout[0], layout[0]]})
    layout[1]["vertices"].reverse()
    with pytest.raises(AssertionError):
        audit(data, {"placements": layout})
