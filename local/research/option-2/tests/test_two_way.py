import math

import pytest

from engine import core
from engine.geometry import Problem, check, placed

PIECE = {"id": "a", "quantity": 1, "vertices": [[2, 3], [14, 3], [14, 23], [2, 23]]}


@pytest.mark.parametrize("angle", [math.pi / 2, math.pi, -math.pi / 2, 0.01])
def test_checker_rejects_valid_free_rotation(angle):
    p = Problem({"L": 100, "W": 100, "pieces": [PIECE]})
    locked = Problem(dict(p.data, rotation_mode="one_way"))
    turned = placed(p, (0, angle, 45, 45), 1)
    assert check(p, [turned])["valid"]
    assert not check(locked, [turned])["valid"]
    assert not check(locked, [turned], partial=True)["valid"]
    same = placed(p, (0, 0, 45, 45), 1)
    assert check(locked, [same])["valid"]
    reflected = dict(same, vertices=[[100 - x, y] for x, y in same["vertices"]])
    assert not check(locked, [reflected])["valid"]


def test_native_search_cannot_rotate_a_rectangle_to_fit():
    p = Problem({"L": 30, "W": 14, "pieces": [PIECE]})
    locked = Problem(dict(p.data, rotation_mode="one_way"))
    assert check(p, core.solve(p, 1))["n"] >= 1
    assert core.solve(locked, 1) == []


@pytest.mark.parametrize("mode", [7, 17, 18, 20])
def test_one_way_native_passes_keep_input_angles(mode):
    p = Problem(
        {
            "L": 110,
            "W": 45,
            "pieces": [
                PIECE,
                {
                    "id": "b",
                    "quantity": 1,
                    "vertices": [[0, 0], [13, 1], [8, 12], [0, 10]],
                },
            ],
            "rotation_mode": "one_way",
        }
    )
    plan, _ = core.trial(p, mode, target=2, step=1, seconds=2)
    assert check(p, plan)["n"] >= 2


def test_invalid_rotation_mode_rejected():
    with pytest.raises(ValueError, match="rotation_mode"):
        Problem({"L": 100, "W": 100, "pieces": [PIECE], "rotation_mode": "one-way"})


@pytest.mark.parametrize("mode, step", [(core.REPAIR, 2.5), (core.LANE, 2.0)])
def test_one_way_repair_separates_without_turning(mode, step):
    tri = [[0, 0], [260, 20], [40, 300]]
    leaf = [[0, 0], [90, 10], [70, 80], [10, 60]]
    p = Problem(
        {
            "L": 2000,
            "W": 1000,
            "pieces": [
                {"id": "a", "quantity": 1, "vertices": tri},
                {"id": "b", "quantity": 2, "vertices": leaf},
            ],
            "rotation_mode": "one_way",
        }
    )
    plan, _ = core.trial(p, mode, target=20, step=step, rounds=1, seconds=10)
    assert check(p, plan)["n"] == 20


def test_two_way_allows_only_a_half_turn():
    free = Problem({"L": 100, "W": 100, "pieces": [PIECE]})
    p = Problem(dict(free.data, rotation_mode="two_way"))
    for angle, ok in ((0, 1), (math.pi, 1), (math.pi / 2, 0), (math.pi + 0.01, 0)):
        assert check(p, [placed(free, (0, angle, 45, 45), 1)])["valid"] == bool(ok)
    item = placed(free, (0, 0, 45, 45), 1)
    flipped = dict(item, vertices=[[100 - x, y] for x, y in item["vertices"]])
    assert not check(p, [flipped])["valid"]


@pytest.mark.parametrize("mode, rounds", [(core.REPAIR, 1), (core.REPAIR, 2), (core.LANE, 2)])
def test_two_way_repair_nests_opposite_triangles(mode, rounds):
    tri = [[0, 0], [300, 0], [0, 300]]
    leaf = [[0, 0], [90, 10], [70, 80], [10, 60]]
    p = Problem(
        {
            "L": 2000,
            "W": 1000,
            "pieces": [
                {"id": "a", "quantity": 1, "vertices": tri},
                {"id": "b", "quantity": 1, "vertices": leaf},
            ],
            "rotation_mode": "two_way",
        }
    )
    plan, _ = core.trial(p, mode, target=28, step=2.5, rounds=rounds, seconds=10)
    assert check(p, plan)["n"] == 28
