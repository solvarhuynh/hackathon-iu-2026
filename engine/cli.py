"""Offline contest interface. Only placements JSON goes to stdout."""

import argparse
import json
import os
import signal
import sys
import time
from pathlib import Path

START = time.time()  # before the heavy imports

from .core import LIMIT, solve  # noqa: E402
from .geometry import Problem, check, read_placements  # noqa: E402


class OutOfTime(Exception):
    pass


def allowance(seconds):
    """Take the time since the program started off the 120 s limit. scripts/run.mjs
    passes its own start, so compiling the solver on the first run counts as well."""
    try:
        begin = float(os.environ["SEAMNEST_STARTED"])
    except (KeyError, ValueError):
        begin = START
    if not 0 <= START - begin < 600:
        begin = START
    return max(1.0, min(seconds, LIMIT + 1 - (time.time() - begin)))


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
        res = check(p, read_placements(Path(args.check).read_text()))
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

    if args.seconds <= LIMIT:  # solve() reports a value that is too large
        budget = allowance(args.seconds)
    else:
        budget = args.seconds
    signal.signal(signal.SIGALRM, stop)
    signal.setitimer(signal.ITIMER_REAL, budget + 0.5)
    try:
        solve(p, budget, args.quality, emit=remember)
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
