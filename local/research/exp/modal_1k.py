"""Run the lane solver (contest settings, 110 s) on IU sheets with Modal CPUs.

  Start (keeps running on Modal after this terminal closes):
    MODAL_PROFILE=alennghia PYTHONUTF8=1 python -m modal run --detach local/research/exp/modal_1k.py::launch --count 1000
  Copy results to this machine at any time:
    MODAL_PROFILE=alennghia PYTHONUTF8=1 python -m modal run local/research/exp/modal_1k.py::fetch

Every sheet is written to the Modal volume "seamnest-1k" as soon as it is solved:
  /rows/<set>.json      one result row (n, valid, seconds, gap, when each kit was found)
  /plans/<set>.json.gz  the placements JSON (contest format)
  /checkpoint-<k>.json  summary after every 100 sheets
A new launch only solves sheets that are missing. The solver is CPU code (C++), a GPU
would not make it faster, so each sheet gets 4 CPU cores."""
import json
import time
from pathlib import Path

import modal

CORES = 4  # one schedule + three lane searches, one physical core each
app = modal.App("seamnest-lanes-1k")
vol = modal.Volume.from_name("seamnest-1k", create_if_missing=True)
image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("g++")
    .pip_install("numpy==2.5.5", "shapely==2.2.0")
    .env({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
)
if modal.is_local():
    ROOT = Path(__file__).resolve().parents[3]
    PORT = ROOT / "local/research/port/engine"
    names = {p.name for d in (ROOT / "engine", PORT) for p in d.iterdir() if p.suffix in (".py", ".cpp", ".hpp")}
    for name in sorted(names):
        src = PORT / name if (PORT / name).exists() else ROOT / "engine" / name
        image = image.add_local_file(src, f"/s/engine/{name}", copy=True)
    for name in ("compaction-rank.txt", "policy.json"):
        image = image.add_local_file(ROOT / "models" / name, f"/s/models/{name}", copy=True)
    image = image.add_local_file(ROOT / "tests/audit_polygons.py", "/s/tests/audit_polygons.py", copy=True)
    image = image.add_local_dir(ROOT / "data/iu/train", "/s/data", copy=True)
    image = image.add_local_file(ROOT / "models/benchmarks/holdout.csv", "/s/holdout.csv", copy=True)
    image = image.run_commands(
        "cd /s && mkdir -p .cache && g++ -std=c++17 -O3 -ffast-math engine/nest.cpp -o .cache/nest"
    )


@app.function(image=image, cpu=(CORES, CORES), memory=2048, timeout=300, retries=1,
              max_containers=100, volumes={"/vol": vol})
def solve(name, budget=110):
    import gzip
    import os
    import sys

    sys.path.insert(0, "/s")
    os.chdir("/s")
    os.environ.update({f"SEAMNEST_{k}": "1" for k in ("MIXED", "ALNS", "SPAN", "ADAPTIVE", "GRID_RETRY")}, SEAMNEST_LANES="3")
    from engine import core
    from engine.geometry import Problem, check, read_placements
    from tests.audit_polygons import audit

    data = json.loads(Path(f"/s/data/{name}.json").read_text())
    p = Problem(data)
    begin, gains, best = time.monotonic(), [], 0

    def emit(kind, info, plan=None):
        nonlocal best
        if kind == "result" and info["improved"] and info["n"] > best:
            best = info["n"]
            gains.append([round(time.monotonic() - begin, 1), best, info["mode"]])

    plan = core.solve(p, budget, "auto", emit=emit)
    seconds = time.monotonic() - begin
    text = json.dumps({"placements": plan})
    st = check(p, read_placements(text))
    n, m, gap = audit(data, json.loads(text))
    ok = st["valid"] and st["n"] == n and gap >= 1
    row = dict(file=name, n=n if ok else 0, valid=int(ok), area=p.area, seconds=round(seconds, 2),
               gap=round(gap, 6), pieces=m, gains=gains)
    if budget == 110:
        for d in ("/vol/rows", "/vol/plans"):
            os.makedirs(d, exist_ok=True)
        Path(f"/vol/plans/{name}.json.gz").write_bytes(gzip.compress(text.encode()))
        Path(f"/vol/rows/{name}.json").write_text(json.dumps(row))
        vol.commit()
    return row


def summary(rows):
    util = sum(r["n"] * r["area"] for r in rows) / 9e6 / max(1, len(rows))
    return dict(sheets=len(rows), kits=sum(r["n"] for r in rows), util=round(util, 6),
                invalid=sum(1 for r in rows if not r["valid"]),
                max_seconds=max((r["seconds"] for r in rows), default=0))


@app.function(image=image, cpu=1, timeout=6 * 3600, volumes={"/vol": vol})
def driver(count=1000, chunk=100):
    import csv
    import os

    order = [r["file"] for r in csv.DictReader(open("/s/holdout.csv"))]
    order += sorted({f[:-5] for f in os.listdir("/s/data") if f.startswith("set_")} - set(order))
    order = order[:count]
    vol.reload()
    done = {f[:-5] for f in os.listdir("/vol/rows")} if os.path.isdir("/vol/rows") else set()
    todo = [x for x in order if x not in done]
    print(f"{len(done)} sheets already on the volume, {len(todo)} to solve", flush=True)
    for k in range(0, len(todo), chunk):
        part = todo[k:k + chunk]
        t = time.time()
        for r in solve.map(part, order_outputs=False, return_exceptions=True):
            if isinstance(r, BaseException):
                print("FAILED", repr(r)[:200], flush=True)
            else:
                print(f"{r['file']} n={r['n']} valid={r['valid']} {r['seconds']}s", flush=True)
        vol.reload()
        rows = [json.loads(open(f"/vol/rows/{f}").read()) for f in os.listdir("/vol/rows")]
        s = summary(rows)
        s["minutes_for_chunk"] = round((time.time() - t) / 60, 1)
        Path(f"/vol/checkpoint-{len(rows):04d}.json").write_text(json.dumps(s, indent=1))
        vol.commit()
        print("CHECKPOINT", json.dumps(s), flush=True)
    return "done"


@app.local_entrypoint()
def debug(name: str = "set_000025", budget: float = 20):
    t = time.time()
    print(solve.remote(name, budget), round(time.time() - t, 1))


@app.local_entrypoint()
def launch(count: int = 1000):
    print(driver.remote(count))


@app.local_entrypoint()
def fetch():
    import gzip

    out = ROOT / "local/research/results/modal-1k"
    plans = ROOT / ".cache/modal-1k"
    out.mkdir(parents=True, exist_ok=True)
    plans.mkdir(parents=True, exist_ok=True)
    rows = []
    for e in vol.listdir("/rows"):
        rows.append(json.loads(b"".join(vol.read_file(e.path))))
    rows.sort(key=lambda r: r["file"])
    (out / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), newline="\n")
    for e in vol.listdir("/"):
        if e.path.startswith("checkpoint-"):
            (out / e.path).write_bytes(b"".join(vol.read_file(e.path)))
    have = {p.name for p in plans.iterdir()}
    for e in vol.listdir("/plans"):
        name = e.path.split("/")[-1]
        if name not in have:
            (plans / name).write_bytes(b"".join(vol.read_file(e.path)))
    print(json.dumps(summary(rows)))
