"""Prepare a separate two-way dataset and measure it offline."""

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.cli import read_placements as read_output
from engine.geometry import ROOT, TRAIN, Problem, check

TWO_WAY = TRAIN.parent / "two-way"


def prepare():
    files = sorted(TRAIN.glob("set_*.json"))
    if not files:
        raise ValueError(f"Không tìm thấy dữ liệu trong {TRAIN}")
    TWO_WAY.mkdir()
    for path in files:
        data = json.loads(path.read_text())
        data["rotation_mode"] = "two_way"
        (TWO_WAY / path.name).write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(f"Đã sao chép {len(files)} mẫu sang {TWO_WAY}")


def solve_case(job):
    name, source, out, budget = job
    inp = source / f"{name}.json"
    path = out / f"{name}.json"
    print(f"START {name}", flush=True)
    started = time.monotonic()
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "engine.cli",
            str(inp),
            "--quality",
            "auto",
            "--seconds",
            str(budget),
            "-o",
            str(path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=budget + 8,
    )
    wall = time.monotonic() - started
    if proc.returncode:
        raise ValueError(proc.stderr.strip() or f"CLI exit {proc.returncode}")
    p = Problem(json.loads(inp.read_text()))
    stats = check(p, read_output(path.read_text()))
    if not stats["valid"]:
        raise ValueError(f"JSON không hợp lệ: {stats['errors'][:1]}")
    return dict(
        file=name,
        n=stats["n"],
        WA=stats["WA"],
        sheet=p.sheet,
        utilization=stats["util"],
        gap=stats["minGap"],
        seconds=round(wall, 4),
    )


def sample_names(all_samples):
    with (ROOT / "models/benchmarks/holdout.csv").open() as f:
        holdout = [row["file"] for row in csv.DictReader(f)]
    if not all_samples:
        return holdout, set(holdout)
    expected = {f"set_{i:06d}" for i in range(1000)}
    holdout_set = set(holdout)
    if len(holdout) != 200 or len(holdout_set) != 200 or not holdout_set <= expected:
        raise ValueError("Danh sách 200 mẫu đánh giá không hợp lệ.")
    return holdout + sorted(expected - holdout_set), holdout_set


def print_summary(label, rows, expected):
    if not rows:
        return
    wa = sum(float(row["WA"]) for row in rows)
    sheet = sum(float(row["sheet"]) for row in rows)
    sets = sum(int(row["n"]) for row in rows)
    print(
        f"{label} {len(rows)}/{expected} · {sets} bộ · WA {wa / 1e6:.4f} m² · "
        f"{100 * (1 - wa / sheet):.4f}%",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("prepare", help="Tạo bản sao dữ liệu đánh dấu hai chiều.")
    run = commands.add_parser("run")
    run.add_argument("out", type=Path)
    run.add_argument("--rotation", choices=("two-way", "free"), default="two-way")
    selection = run.add_mutually_exclusive_group()
    selection.add_argument("--count", type=int, default=48)
    selection.add_argument(
        "--all", action="store_true", help="Chạy đủ 1.000 mẫu công khai."
    )
    run.add_argument("--seconds", type=float, default=60)
    run.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
        return 0
    source = TWO_WAY if args.rotation == "two-way" else TRAIN
    if not (ROOT / ".cache/nest").is_file():
        parser.error("Hãy biên dịch .cache/nest trước.")
    maximum = 300 if args.rotation == "two-way" else 110
    if not 1 <= args.seconds <= maximum or args.workers < 1:
        parser.error(f"Cần 1–{maximum} giây và ít nhất một worker.")
    names, holdout = sample_names(args.all)
    if not args.all:
        if not 1 <= args.count <= len(names):
            parser.error(f"--count phải từ 1 đến {len(names)}")
        names = names[: args.count]
    if any(not (source / f"{name}.json").is_file() for name in names):
        parser.error(f"Thiếu tệp trong {source}.")
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out.resolve()
    # The best measured variant. Set SEAMNEST_KIND to same or both to compare.
    kind = os.environ.setdefault("SEAMNEST_KIND", "turn")
    if kind not in ("both", "same", "turn"):
        parser.error("SEAMNEST_KIND phải là both, same hoặc turn.")
    if kind == "both":
        os.environ["SEAMNEST_KIND"] = ""
    config = dict(
        kind=kind,
        rotation=args.rotation,
        seconds=args.seconds,
        workers=args.workers,
        names=names,
    )
    config_path = out / "config.json"
    if config_path.exists():
        if json.loads(config_path.read_text()) != config:
            parser.error("Dùng lại cùng tham số hoặc chọn thư mục mới.")
    else:
        config_path.write_text(json.dumps(config, indent=2))
    path = out / "results.csv"
    rows = []
    if path.exists():
        with path.open() as f:
            rows = list(csv.DictReader(f))
    done = {r["file"] for r in rows}
    todo = [name for name in names if name not in done]
    print(f"PROGRESS {len(rows)}/{len(names)}", flush=True)
    errors = 0
    # Fix BLAS thread count in each worker so parallel tasks do not compete
    # for additional NumPy worker threads.
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    fields = ("file", "n", "WA", "sheet", "utilization", "gap", "seconds")
    with path.open("a", buffering=1) as f, ProcessPoolExecutor(args.workers) as pool:
        writer = csv.DictWriter(f, fieldnames=fields)
        if not path.stat().st_size:
            writer.writeheader()
        pending = {
            pool.submit(solve_case, (name, source, out, args.seconds)): name
            for name in todo
        }
        try:
            for future in as_completed(pending):
                try:
                    row = future.result()
                except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
                    print(f"FAIL {pending[future]}: {exc}", file=sys.stderr, flush=True)
                    errors += 1
                    continue
                writer.writerow(row)
                rows.append(row)
                print(
                    f"DONE {row['file']} · {row['n']} bộ · {100 * row['utilization']:.2f}% · {row['seconds']}s",
                    flush=True,
                )
                print(f"PROGRESS {len(rows)}/{len(names)}", flush=True)
        except KeyboardInterrupt:
            for future in pending:
                future.cancel()
            return 130
    print_summary("TOTAL", rows, len(names))
    if args.all:
        print_summary(
            "HOLDOUT", [r for r in rows if r["file"] in holdout], len(holdout)
        )
        print_summary(
            "TRAIN",
            [r for r in rows if r["file"] not in holdout],
            len(names) - len(holdout),
        )
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
