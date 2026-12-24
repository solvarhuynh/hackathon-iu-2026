"""Ephemeral Modal CPU benchmark for the public one-way dataset."""

import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[1]
REMOTE = Path("/opt/seamnest")
SOURCE = ROOT / "data/iu/one-way"
NATIVE = sorted((ROOT / "engine").glob("*.hpp")) + [ROOT / "engine/nest.cpp"]
PYTHON = [
    ROOT / f"engine/{name}.py"
    for name in ("__init__", "cli", "core", "geometry", "predict")
]
FIELDS = ("file", "split", "n", "WA", "sheet", "gap", "seconds")
MAX_CONTAINERS = int(os.getenv("SEAMNEST_MODAL_CONTAINERS", "16"))
if not 1 <= MAX_CONTAINERS <= 128:
    raise ValueError("SEAMNEST_MODAL_CONTAINERS phải từ 1 đến 128.")
# Previous driver used the same worker with fixed concurrency.
FIXED_CONCURRENCY_DRIVER = (
    "3b3f2477b742cfc8ad185a3a845ee2e7fbf35bd5ef394d01502e6e3fe7699d00"
)

app = modal.App("seamnest-one-way-benchmark")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("g++")
    .pip_install("numpy>=2,<3", "shapely>=2.1,<3")
    .env({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
)
for path in NATIVE:
    image = image.add_local_file(path, str(REMOTE / path.relative_to(ROOT)), copy=True)
image = image.run_commands(
    "cd /opt/seamnest && mkdir -p .cache && "
    "g++ -std=c++17 -O3 -ffast-math engine/nest.cpp -o .cache/nest"
)
for path in PYTHON:
    image = image.add_local_file(path, str(REMOTE / path.relative_to(ROOT)))


def evaluate(payload, workspace):
    name, split, raw, seconds = payload
    if str(workspace) not in sys.path:
        sys.path.insert(0, str(workspace))
    from engine.cli import read_placements
    from engine.geometry import Problem, check

    data = json.loads(raw)
    if data.get("rotation_mode") != "one_way":
        raise ValueError(f"{name}: thiếu rotation_mode=one_way")
    started = time.monotonic()
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "engine.cli",
            "-",
            "--rotation",
            "one-way",
            "--quality",
            "auto",
            "--seconds",
            str(seconds),
        ],
        cwd=workspace,
        input=raw,
        text=True,
        capture_output=True,
        timeout=seconds + 8,
    )
    wall = time.monotonic() - started
    if result.returncode:
        raise ValueError(f"{name}: {result.stderr.strip() or result.returncode}")
    problem = Problem(data)
    stats = check(problem, read_placements(result.stdout))
    if not stats["valid"]:
        raise ValueError(f"{name}: {stats['errors'][:1]}")
    row = dict(
        file=name,
        split=split,
        n=stats["n"],
        WA=stats["WA"],
        sheet=problem.sheet,
        gap=stats["minGap"],
        seconds=round(wall, 4),
    )
    return row, result.stdout


@app.function(
    image=image,
    cpu=1,
    memory=1024,
    max_containers=MAX_CONTAINERS,
    timeout=330,
    scaledown_window=5,
)
def solve_sample(payload):
    return evaluate(payload, REMOTE)


def dataset():
    expected = {f"set_{i:06d}" for i in range(1000)}
    with (ROOT / "models/benchmarks/holdout.csv").open() as f:
        holdout = [r["file"] for r in csv.DictReader(f)]
    if len(holdout) != 200 or len(set(holdout)) != 200 or not set(holdout) <= expected:
        raise ValueError("Danh sách 200 mẫu holdout không hợp lệ.")
    return holdout + sorted(expected - set(holdout)), set(holdout)


def read_checkpoint(path, names):
    if not path.is_file():
        return []
    with path.open() as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    done = {r["file"] for r in rows}
    if (
        tuple(reader.fieldnames or ()) != FIELDS
        or len(done) != len(rows)
        or not done <= set(names)
    ):
        raise ValueError("Checkpoint không khớp. Chọn thư mục khác hoặc tăng --count.")
    return rows


def report(label, rows, expected):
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


@app.local_entrypoint()
def main(out: str = ".cache/modal-one-way-20s", count: int = 10, seconds: int = 20):
    if not 1 <= count <= 1000 or not 1 <= seconds <= 298:
        raise ValueError("count phải từ 1–1000 và seconds từ 1–298.")
    names, holdout = dataset()
    names = names[:count]
    source = {n: SOURCE / f"{n}.json" for n in names}
    if not all(path.is_file() for path in source.values()):
        raise ValueError(f"Thiếu dữ liệu Một chiều trong {SOURCE}.")

    folder = Path(out).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    placements = folder / "placements"
    placements.mkdir(exist_ok=True)
    config_path = folder / "config.json"
    # A full run with the same code and budget can reuse the ten pilot rows.
    hashes = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (*NATIVE, *PYTHON, Path(__file__).resolve())
    }
    config = {"seconds": seconds, "rotation": "one_way", "source_sha256": hashes}
    if config_path.is_file():
        saved = json.loads(config_path.read_text())
        driver = str(Path(__file__).resolve().relative_to(ROOT))
        previous = dict(
            config, source_sha256=dict(hashes, **{driver: FIXED_CONCURRENCY_DRIVER})
        )
        if saved not in (config, previous):
            raise ValueError("Mã hoặc ngân sách đã đổi. Hãy chọn --out khác.")
    else:
        config_path.write_text(json.dumps(config, indent=2) + "\n")

    path = folder / "results.csv"
    rows = read_checkpoint(path, names)
    done = {r["file"] for r in rows}
    todo = [
        (n, "holdout" if n in holdout else "train", source[n].read_text(), seconds)
        for n in names
        if n not in done
    ]
    print(
        f"PROGRESS {len(rows)}/{count} · tối đa {MAX_CONTAINERS} mẫu song song",
        flush=True,
    )
    if todo:
        with path.open("a", buffering=1, newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            if f.tell() == 0:
                writer.writeheader()
            for result in solve_sample.map(
                todo, order_outputs=False, return_exceptions=True
            ):
                if isinstance(result, Exception):
                    print(f"FAIL {result}", file=sys.stderr, flush=True)
                    continue
                row, text = result
                output = placements / f"{row['file']}.json"
                staged = output.with_suffix(".tmp")
                staged.write_text(text)
                staged.replace(output)
                writer.writerow(row)
                rows.append(row)
                print(
                    f"DONE {len(rows)}/{count} {row['file']} · {row['n']} bộ · {row['seconds']}s",
                    flush=True,
                )

    report("TOTAL", rows, count)
    if count == 1000:
        report("HOLDOUT", [r for r in rows if r["split"] == "holdout"], 200)
        report("TRAIN", [r for r in rows if r["split"] == "train"], 800)
    if len(rows) != count:
        raise RuntimeError("Còn mẫu chưa xong. Chạy lại lệnh để tiếp tục.")
