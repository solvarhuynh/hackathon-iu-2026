"""Option 2 with lanes, run entirely on Modal, so this computer can be off.

modal deploy deploy/modal_two_way.py
python deploy/modal_two_way.py launch NAME [SECONDS] [LIMIT] [KINDS]
modal volume get seamnest-option-2 NAME .cache/
"""

import csv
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
        "g++ -std=c++17 -O3 -ffast-math engine/nest.cpp -o .cache/nest && "
        "g++ -std=c++17 -O3 -ffast-math engine/lane/nest.cpp -o .cache/nest-lane"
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
        env={**os.environ, "SEAMNEST_LANES": "0" if kind == "columns" else "1"},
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
def drive(run, seconds, limit, kinds):
    # The only writer. A restart skips every sample already on the volume.
    with open(f"{REMOTE}/models/benchmarks/holdout.csv") as f:
        holdout = [r["file"] for r in csv.DictReader(f)]
    rest = sorted({f"set_{i:06d}" for i in range(1000)} - set(holdout))
    # A negative limit takes training samples only, spread over the whole list.
    names = rest[:: 800 // -limit][:-limit] if limit < 0 else (holdout + rest)[: limit or None]
    volume.reload()
    done = set()
    for kind in kinds:
        folder = Path(f"/out/{run}/{kind}")
        (folder / "placements").mkdir(parents=True, exist_ok=True)
        table = folder / "results.csv"
        if table.exists():
            with table.open() as f:
                done |= {(kind, r["file"]) for r in csv.DictReader(f)}
        else:
            table.write_text(",".join(FIELDS) + "\n")
    todo = [(k, f, seconds) for f in names for k in kinds if (k, f) not in done]
    count, total = len(done), len(names) * len(kinds)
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
            print("DONE", count, "/", total, flush=True)
    if count == total:
        Path(f"/out/{run}/FINISHED").write_text(f"{count}\n")
    volume.commit()


if __name__ == "__main__":
    _, action, run, *rest = sys.argv
    if action != "launch":
        raise SystemExit(__doc__)
    seconds, limit = (int(x) for x in (*rest[:2], *("285", "0")[len(rest[:2]) :]))
    kinds = (rest[2] if len(rest) > 2 else "lanes").split(",")
    call = modal.Function.from_name(app.name, "drive").spawn(run, seconds, limit, kinds)
    print(call.object_id)
