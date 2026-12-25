"""Option 2 benchmark that runs entirely on Modal, so this computer can be off.

modal deploy deploy/modal_two_way.py
python deploy/modal_two_way.py launch NAME [SECONDS] [LIMIT] [KIND]
modal volume get seamnest-option-2 NAME .cache/
"""

import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[1] if modal.is_local() else Path("/opt/seamnest")
REMOTE = "/opt/seamnest"
FIELDS = ("file", "split", "n", "WA", "sheet", "gap", "seconds")
KINDS = ("both", "same", "turn")
app = modal.App("seamnest-option-2")
volume = modal.Volume.from_name("seamnest-option-2", create_if_missing=True)
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("g++")
    .pip_install("numpy>=2,<3", "shapely>=2.1,<3")
    .env({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
    .add_local_dir(
        ROOT / "engine", f"{REMOTE}/engine", copy=True, ignore=["__pycache__"]
    )
    .run_commands(
        f"cd {REMOTE} && mkdir -p .cache && "
        "g++ -std=c++17 -O3 -ffast-math engine/nest.cpp -o .cache/nest"
    )
    .add_local_file(
        ROOT / "models/benchmarks/holdout.csv", f"{REMOTE}/models/benchmarks/holdout.csv"
    )
    .add_local_dir(ROOT / "data/iu/train", f"{REMOTE}/data/iu/train")
)


@app.function(
    image=image, cpu=1, memory=1024, max_containers=100, timeout=330, retries=2
)
def solve(task):
    kind, name, seconds = task
    sys.path.insert(0, REMOTE)
    from engine.cli import read_placements
    from engine.geometry import Problem, check

    raw = json.loads(Path(f"{REMOTE}/data/iu/train/{name}.json").read_text())
    raw["rotation_mode"] = "two_way"
    command = [sys.executable, "-m", "engine.cli", "-", "--quality", "auto"]
    started = time.monotonic()
    result = subprocess.run(
        [*command, "--seconds", str(seconds)],
        cwd=REMOTE,
        input=json.dumps(raw),
        text=True,
        capture_output=True,
        timeout=min(seconds + 20, 299),
        env={**os.environ, "SEAMNEST_KIND": "" if kind == "both" else kind},
    )
    wall = time.monotonic() - started
    if result.returncode:
        raise ValueError(f"{name}: {result.stderr.strip()[-300:]}")
    p = Problem(raw)
    stats = check(p, read_placements(result.stdout))
    if not stats["valid"]:
        raise ValueError(f"{name}: {stats['errors'][:1]}")
    row = dict(file=name, n=stats["n"], WA=stats["WA"], sheet=p.sheet)
    return kind, dict(row, gap=stats["minGap"], seconds=round(wall, 3)), result.stdout


@app.function(image=image, volumes={"/out": volume}, timeout=6 * 3600, retries=3)
def drive(run, seconds, limit, kind=None):
    if (kind is not None and kind not in KINDS) or not 1 <= seconds <= 298 or limit < 0:
        raise ValueError("Invalid benchmark kind, time budget or limit.")
    # The only writer. A restart skips every sample already on the volume.
    with open(f"{REMOTE}/models/benchmarks/holdout.csv") as f:
        holdout = [r["file"] for r in csv.DictReader(f)]
    rest = sorted({f"set_{i:06d}" for i in range(1000)} - set(holdout))
    order = [(k, f) for k in ("both", "same", "turn") for f in holdout]
    order += [("both", f) for f in rest]
    if kind is not None:
        order = [(kind, f) for f in holdout + rest]
    order = order[: limit or None]
    volume.reload()
    run_dir = Path("/out") / run
    run_dir.mkdir(parents=True, exist_ok=True)
    if kind is not None:
        config_path = run_dir / "config.json"
        config = dict(
            kind=kind,
            seconds=seconds,
            samples=len(order),
            source_sha256={
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted((ROOT / "engine").iterdir())
                if p.is_file()
            },
        )
        if config_path.exists() and json.loads(config_path.read_text()) != config:
            raise ValueError("Use a new name for a different benchmark configuration.")
        config_path.write_text(json.dumps(config, indent=2) + "\n")
        volume.commit()
    done = set()
    for kind in dict.fromkeys(k for k, _ in order):
        folder = Path(f"/out/{run}/{kind}")
        (folder / "placements").mkdir(parents=True, exist_ok=True)
        table = folder / "results.csv"
        if table.exists():
            with table.open() as f:
                done |= {(kind, r["file"]) for r in csv.DictReader(f)}
        else:
            table.write_text(",".join(FIELDS) + "\n")
    todo = [(k, f, seconds) for k, f in order if (k, f) not in done]
    count = len(done)
    for out in solve.map(todo, order_outputs=False, return_exceptions=True):
        if isinstance(out, BaseException):
            with open(f"/out/{run}/errors.log", "a") as f:
                f.write(f"{out!r}\n")
            print("FAIL", out, flush=True)
            continue
        kind, row, text = out
        folder = Path(f"/out/{run}/{kind}")
        (folder / "placements" / f"{row['file']}.json").write_text(text)
        row["split"] = "holdout" if row["file"] in holdout else "train"
        with (folder / "results.csv").open("a", newline="") as f:
            csv.DictWriter(f, FIELDS).writerow(row)
        count += 1
        if count % 20 == 0:
            volume.commit()
            print("DONE", count, "/", len(order), flush=True)
    if count == len(order):
        (run_dir / "FINISHED").write_text(f"{count}\n")
    volume.commit()
    return {"completed": count, "expected": len(order)}


if __name__ == "__main__":
    _, action, run, *rest = sys.argv
    if action != "launch":
        raise SystemExit(__doc__)
    seconds = int(rest[0]) if rest else 90
    limit = int(rest[1]) if len(rest) > 1 else 0
    kind = rest[2] if len(rest) > 2 else None
    driver = modal.Function.from_name(os.getenv("SEAMNEST_MODAL_APP", app.name), "drive")
    call = driver.spawn(run, seconds, limit, kind) if kind else driver.spawn(run, seconds, limit)
    print(call.object_id)
