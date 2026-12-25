"""Deploy only runtime inputs, never the repository, credentials, or job history."""

from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[1]
app = modal.App("seamnest-shipcode")
shared = modal.Volume.from_name("seamnest-tickets", create_if_missing=True)
image = (
    modal.Image.debian_slim(python_version="3.13")
    .apt_install("g++")
    .pip_install("fastapi==0.168.1", "numpy==2.5.5", "shapely==2.2.0")
    .env({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
)

native = [
    "nest.cpp",
    "compact.hpp",
    "columns.hpp",
    "alns.hpp",
    "weave.hpp",
    "laneplan.hpp",
    "ties.hpp",
    "tune.hpp",
    "patch.hpp",
    "polish.hpp",
    "place.hpp",
    "bands.hpp",
    "lanes.hpp",
    "separate.hpp",
    "ranked.hpp",
    "relocate.hpp",
]
for name in native:
    image = image.add_local_file(
        ROOT / "engine" / name, f"/opt/seamnest/engine/{name}", copy=True
    )
image = image.run_commands(
    "cd /opt/seamnest && mkdir -p .cache && "
    "g++ -std=c++17 -O3 -ffast-math engine/nest.cpp -o .cache/nest"
)

for name in (
    "engine/__init__.py",
    "engine/api.py",
    "engine/tickets.py",
    "engine/core.py",
    "engine/race.py",
    "engine/predict.py",
    "engine/geometry.py",
    "models/compaction-rank.txt",
    "models/policy.json",
    "models/benchmarks/metrics.json",
    "models/benchmarks/evaluation.json",
    "models/benchmarks/balanced-15.json",
    "models/benchmarks/mixed-110.csv",
    "models/benchmarks/alns-110.csv",
    "models/benchmarks/adaptive-110.csv",
    "models/benchmarks/grid-110.csv",
):
    image = image.add_local_file(ROOT / name, f"/opt/seamnest/{name}")
image = image.add_local_dir(ROOT / "mobile/dist", "/opt/seamnest/mobile/dist")
image = image.add_local_dir(ROOT / "dist", "/opt/seamnest/dist").add_local_dir(
    ROOT / "data/iu/train",
    "/opt/seamnest/data/iu/train",
    ignore=lambda p: not p.match("set_[0-9][0-9][0-9][0-9][0-9][0-9].json"),
)


# Jobs and cancellation events share a process. Scale to zero between demos.
@app.function(
    image=image,
    cpu=(1.0, 2.0),
    memory=2048,
    max_containers=1,
    volumes={"/tickets": shared},
    scaledown_window=125,
    timeout=180,
    env={
        "SEAMNEST_WEB": "1",
        "SEAMNEST_HISTORY": "/tmp/seamnest",
        "SEAMNEST_TICKETS": "/tickets/v1",
        "SEAMNEST_MIXED": "1",
        "SEAMNEST_SPAN": "1",
        "SEAMNEST_ALNS": "1",
        "SEAMNEST_ADAPTIVE": "1",
        "SEAMNEST_GRID_RETRY": "1",
        "SEAMNEST_SPRINT": "1",
    },
)
@modal.concurrent(max_inputs=24)
@modal.asgi_app(label="seamnest")
def web():
    import sys

    sys.path.insert(0, "/opt/seamnest")
    from engine import tickets
    from engine.api import app as api

    tickets.commit = shared.commit

    return api
