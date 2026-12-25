"""Run a bench binary on stored drafts, one core per sheet. Drafts are the "draft" lines of an mbench run.
  modal-repo run local/research/exp/wide/mstate.py --drafts .cache/states/drafts.jsonl --out s1.txt --binary state1 \
     --seconds 3 --seeds "5" --names "base+long+untangle+polish" --most 3 --low 0 --high 1500 --conf "t15"
Every output line: file target conf k name loss seconds | extra"""
import json, random, time
from pathlib import Path
import modal
app = modal.App("seamnest-state")
image = modal.Image.debian_slim(python_version="3.12").pip_install("numpy==2.5.5", "shapely==2.2.0").env({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
if modal.is_local():
    ROOT = Path(__file__).resolve().parents[4]
    for q in sorted((ROOT / "engine").glob("*.py")): image = image.add_local_file(q, f"/s/engine/{q.name}")
    image = image.add_local_dir(ROOT / "data/iu/train", "/s/data/iu/train")
    image = image.add_local_dir(ROOT / ".cache/bin", "/s/bin")

@app.function(image=image, cpu=(1, 1), memory=1024, timeout=900, retries=1, max_containers=100, scaledown_window=2)
def run(job):
    import os, shutil, subprocess, sys, tempfile
    sys.path.insert(0, "/s"); os.chdir("/s")
    from engine import core
    from engine.geometry import Problem
    f, target, conf, lines, binary, seconds, seed, names, env = job
    exe = f"/tmp/{binary}"
    if not os.path.exists(exe): shutil.copy(f"/s/bin/{binary}", exe); os.chmod(exe, 0o755)
    p = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text()))
    data, _ = core.encode(p, 40, 1.0, 4.0, (), 1, 60, (), target)
    d = tempfile.mktemp(); Path(d).write_text("".join(l + "\n" for l in lines))
    r = subprocess.run([exe, d, str(target), str(seconds), str(seed), names], input=data, capture_output=True, text=True, env={**os.environ, **env})
    out = [f"{f} {target} {conf} s{seed} {l}" for l in r.stdout.splitlines()]
    return out if not r.returncode else out + [f"{f} {target} {conf} ERROR {r.returncode} {r.stderr[-300:]}"]

@app.local_entrypoint()
def main(drafts: str, out: str, binary: str, names: str, seconds: float = 3, seeds: str = "5", most: int = 3, low: float = 0, high: float = 1500, conf: str = "", env: str = ""):
    rows = [json.loads(l) for q in drafts.split(",") for l in open(ROOT / q)]; rnd = random.Random(1); jobs = []; n = 0
    e = dict(x.split("=") for x in env.split(",") if x)
    for r in rows:
        if conf and r["conf"] not in conf.split("+"): continue
        v = [l[6:] for l in r["log"] if l.startswith("draft ") and low <= float(l.split()[1]) <= high]
        v = rnd.sample(v, min(most, len(v)))
        if v: n += len(v); jobs += [(r["file"], r["target"], r["conf"], v, binary, seconds, int(s), names, e) for s in seeds.split(",")]
    print(len(jobs), "jobs,", n, "drafts"); t = time.time(); path = ROOT / ".cache/states" / out
    with open(path, "a", newline="\n") as h:
        for v in run.map(jobs, order_outputs=False, return_exceptions=True):
            if isinstance(v, BaseException): print("FAILED", repr(v)[:200]); continue
            h.writelines(l + "\n" for l in v); h.flush()
    print(round(time.time() - t), "s")
