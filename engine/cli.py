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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="JSON hoặc dấu - cho stdin")
    ap.add_argument("-o", "--output")
    ap.add_argument("--check", help="Kiểm tra placements JSON")
    ap.add_argument("--seconds", type=float, default=45)
    ap.add_argument(
        "--quality", choices=["quick", "auto", "deep", "viewer"], default="deep"
    )
    args = ap.parse_args()
    p = Problem(
        json.loads(
            sys.stdin.read() if args.input == "-" else Path(args.input).read_text()
        )
    )
    if args.check:
        obj = json.loads(Path(args.check).read_text())
        if not isinstance(obj, dict):
            raise ValueError("Kết quả cần là một đối tượng JSON có trường placements.")
        res = check(p, obj.get("placements"))
        print(json.dumps(res, ensure_ascii=False, allow_nan=False))
        return 0 if res["valid"] else 1
    saved = '{"placements":[]}'

    def remember(kind, info, plan=None):
        nonlocal saved
        if kind == "result" and info["improved"]:
            saved = json.dumps(
                {"placements": plan}, separators=(",", ":"), allow_nan=False
            )

    def stop(*args):
        raise OutOfTime

    signal.signal(signal.SIGALRM, stop)
    signal.setitimer(signal.ITIMER_REAL, min(112, max(1, args.seconds + 0.5)))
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
