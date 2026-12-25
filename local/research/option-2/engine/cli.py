"""Offline contest interface. Only placements JSON goes to stdout."""

import argparse
import json
import signal
import sys
from pathlib import Path

from .core import solve
from .geometry import Problem, check


class OutOfTime(Exception):
    pass


def _unique_fields(pairs):
    # A duplicate JSON key would silently overwrite an earlier placement.
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Tệp placements có tên trường JSON bị lặp.")
    return obj


def read_placements(text):
    """Validate the submission format separately from geometric feasibility."""
    obj = json.loads(text, object_pairs_hook=_unique_fields)
    if not isinstance(obj, dict) or set(obj) != {"placements"}:
        raise ValueError("Tệp kết quả chỉ được chứa trường placements.")
    items = obj["placements"]
    if not isinstance(items, list):
        raise ValueError("Trường placements phải là một danh sách.")
    polygon = {"piece_id", "set_id", "vertices"}
    circle = {"piece_id", "set_id", "center"}
    for i, item in enumerate(items):
        if not isinstance(item, dict) or set(item) not in (polygon, circle):
            raise ValueError(
                f"placements[{i}] chỉ được chứa piece_id, set_id "
                "và một trong hai trường vertices hoặc center."
            )
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="JSON hoặc dấu - cho stdin")
    ap.add_argument("-o", "--output")
    ap.add_argument("--check", help="Kiểm tra placements JSON")
    ap.add_argument("--seconds", type=float, default=45)
    ap.add_argument("--rotation", choices=["one-way", "two-way", "free"])
    ap.add_argument("--progress", action="store_true", help="In tiến độ vào stderr.")
    ap.add_argument(
        "--quality", choices=["quick", "auto", "deep", "viewer"], default="deep"
    )
    args = ap.parse_args()
    raw = json.loads(
        sys.stdin.read() if args.input == "-" else Path(args.input).read_text()
    )
    if args.rotation and isinstance(raw, dict):
        requested = args.rotation.replace("-", "_")
        if "rotation_mode" in raw and raw["rotation_mode"] != requested:
            ap.error("--rotation mâu thuẫn với rotation_mode của tệp đầu vào.")
        raw["rotation_mode"] = requested
    p = Problem(raw)
    if args.check:
        res = check(p, read_placements(Path(args.check).read_text()))
        print(json.dumps(res, ensure_ascii=False, allow_nan=False))
        return 0 if res["valid"] else 1
    saved = '{"placements":[]}'

    def remember(kind, info, plan=None):
        nonlocal saved
        if args.progress and kind == "phase":
            print(
                f"[{info['index'] + 1}/{info['total']}] {info['title']}",
                file=sys.stderr,
                flush=True,
            )
        if kind == "result" and info["improved"]:
            if args.progress:
                print(
                    f"{info['n']} bộ · {100 * info['util']:.2f}% · {info['elapsed']:.1f}s",
                    file=sys.stderr,
                    flush=True,
                )
            saved = json.dumps(
                {"placements": plan}, separators=(",", ":"), allow_nan=False
            )

    def stop(*args):
        raise OutOfTime

    signal.signal(signal.SIGALRM, stop)
    signal.setitimer(
        signal.ITIMER_REAL, min(302 if p.fixed_rotation else 112, max(1, args.seconds + 0.5))
    )
    try:
        solve(p, args.seconds, args.quality, emit=remember)
    except OutOfTime:
        pass
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    if args.output:
        Path(args.output).write_text(saved + "\n")
    else:
        print(saved)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, TypeError, OSError) as ex:
        print(ex, file=sys.stderr)
        raise SystemExit(2) from ex
