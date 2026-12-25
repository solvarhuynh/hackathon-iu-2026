"""Paired screening of lane-search builds on Modal CPUs, one core per run, 100 at a time.
  MODAL_PROFILE=hoconlinea10 PYTHONUTF8=1 python -m modal run local/research/exp/wide/mbench.py \
     --out run.jsonl --seconds 30 --seeds 1,2,4,6 --sheets all.txt --conf "v4=nest-s;new=nest-s2:LANE_X=1,LANE_Y=2"
Binaries are static builds in .cache/bin. Every layout is verified with geometry.check."""
import json, time
from pathlib import Path
import modal
app = modal.App("seamnest-lane-bench")
image = modal.Image.debian_slim(python_version="3.12").pip_install("numpy==2.5.5", "shapely==2.2.0").env({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
if modal.is_local():
    ROOT = Path(__file__).resolve().parents[4]
    for q in sorted((ROOT / "engine").glob("*.py")): image = image.add_local_file(q, f"/s/engine/{q.name}")
    image = image.add_local_dir(ROOT / "data/iu/train", "/s/data/iu/train")
    image = image.add_local_dir(ROOT / ".cache/bin", "/s/bin")

@app.function(image=image, cpu=(1, 1), memory=1024, timeout=400, retries=2, max_containers=100, scaledown_window=2)
def run(job):
    import os, shutil, subprocess, sys
    sys.path.insert(0, "/s"); os.chdir("/s")
    from engine import core
    from engine.geometry import Problem, check
    f, target, seed, sec, name, binary, env = job
    exe = f"/tmp/{binary}"
    if not os.path.exists(exe): shutil.copy(f"/s/bin/{binary}", exe); os.chmod(exe, 0o755)
    p = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text()))
    data, _ = core.encode(p, 40, 1.0, float(env.get("STEP", 4)), (), seed, sec, (), target)
    t = time.monotonic(); r = subprocess.run([exe], input=data, capture_output=True, text=True, env={**os.environ, **env}, timeout=sec + float(env.get("EXTRA", 60)))
    row = dict(file=f, target=target, seed=seed, conf=name, sec=round(time.monotonic() - t, 2), ok=0, used=None, evals=None)
    if env.get("GRAB"): row["log"] = [l for l in r.stderr.split("\n") if l.startswith(env["GRAB"])]
    if r.returncode or not r.stdout: row["err"] = r.returncode; return row
    head = r.stdout.split("\n", 1)[0].split(); row["used"], row["evals"] = round(float(head[1]), 1), int(head[4])
    if int(head[0]):
        plan, meta = core.decode(p, r.stdout); s = check(p, plan, 1.0)
        row["ok"], row["used"] = int(s["valid"] and s["n"] == target), meta["used"]
        if not s["valid"]: row["err"] = s["errors"][0]["message"]
    return row

@app.local_entrypoint()
def main(out: str, seconds: float = 30, seeds: str = "1,2,4,6", sheets: str = "all.txt", conf: str = "v4=nest-s"):
    here = Path(__file__).parent; res = ROOT / "local/research/results" / __import__("os").environ.get("MF_DIR", "2026-12-25-xep-thang"); res.mkdir(parents=True, exist_ok=True)
    js = [l.split() for l in (here / sheets).read_text().splitlines() if l.strip()]; cf = []
    for a in conf.split(";"):
        name, rest = a.split("=", 1); b, _, env = rest.partition(":"); cf.append((name, b, dict(e.split("=") for e in env.split(",") if e)))
    jobs = [(f, int(n), int(s), seconds, *c) for s in seeds.split(",") for f, n in js for c in cf]; t = time.time(); rows = []
    with open(res / out, "a", newline="\n") as h:
        for r in run.map(jobs, order_outputs=False, return_exceptions=True):
            if isinstance(r, BaseException): print("FAILED", repr(r)[:200]); continue
            rows.append(r); h.write(json.dumps(r) + "\n"); h.flush()
    print(len(rows), "of", len(jobs), "runs,", round(time.time() - t), "s")
    if "GRAB" in conf: return
    import sys; sys.argv = ["cmp", str(res / out)]; exec((here / "cmp.py").read_text())
