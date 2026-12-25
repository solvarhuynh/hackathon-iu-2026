"""Settings of the local repair on stored drafts, one Modal core per draft and block of settings.
  modal-repo run local/research/exp/wide/mreplay.py \
     --binary r46 --drafts .cache/drafts-open --seconds 4 --conf "old:PATCH=1|new:PATCH=1,PTALL=.5" --blocks 4
Every setting has to reach the same length on a draft (its first length minus REF mm) with the true shapes.
Prints the raster length over time, the overlap left there and how many drafts reached it, paired with the first setting."""
import json, statistics as st, time
from pathlib import Path
import modal
app = modal.App("seamnest-replay")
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
    from engine.geometry import Problem
    name, text, target, seconds, conf, binary, env = job
    f = name.rsplit("_", 1)[0]; exe = f"/tmp/{binary}"
    if not os.path.exists(exe): shutil.copy(f"/s/bin/{binary}", exe); os.chmod(exe, 0o755)
    Path("/tmp/draft.txt").write_text(text); n = conf.count("|") + 1
    p = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text()))
    data, _ = core.encode(p, 40, 1.0, 4.0, (), 1, 20 + n * (seconds + 8), (), target)
    r = subprocess.run([exe], input=data, capture_output=True, text=True, env={**os.environ, "REF": "90", **env, "SLIPFILE": "/tmp/draft.txt", "SLIPV": conf, "SLIPT": str(seconds)}, timeout=380)
    out = []
    for l in r.stderr.splitlines():
        w = l.split()
        if w[:1] == ["replay"] and "|" in w: k = w.index("|"); out.append((w[1], [float(x) for x in w[2:k]], float(w[k + 1]), w[k + 2] == "1"))
    return name, out, r.returncode

@app.local_entrypoint()
def main(binary: str, drafts: str, conf: str, seconds: float = 4, blocks: int = 4, env: str = "", most: int = 1000, out: str = ""):
    F = sorted((ROOT / drafts).glob("*.txt"))[:most]; C = conf.split("|"); t = time.time()
    E = dict(e.split("=") for e in env.split(",") if e)
    jobs = [(q.name[:-6], q.read_text(), int(q.name[:-6].rsplit("_", 1)[1]), seconds, "|".join(C[k:k + blocks]), binary, E) for q in F for k in range(0, len(C), blocks)]
    V = {c.split(":")[0]: {} for c in C}; bad = 0
    for r in run.map(jobs, order_outputs=False, return_exceptions=True):
        if isinstance(r, BaseException): print("FAILED", repr(r)[:200]); continue
        bad += r[2] != 0
        for n, a, v, ok in r[1]: V[n][r[0]] = (a, min(v, 1500.), ok)
    if out: Path(out).write_text(json.dumps(V))
    names = list(V); keys = [q.name[:-6] for q in F if all(q.name[:-6] in V[n] for n in names)]
    print("drafts", len(keys), "of", len(F), "failed runs", bad, round(time.time() - t), "s")
    for n in names:
        v = [V[n][k] for k in keys]; b = [V[names[0]][k] for k in keys]
        d = [x[0][-1] - y[0][-1] for x, y in zip(v, b)]; e = [x[1] - y[1] for x, y in zip(v, b)]
        up, down = sum(x[2] > y[2] for x, y in zip(v, b)), sum(x[2] < y[2] for x, y in zip(v, b))
        print(f"{n:10s}", *[f"{st.mean(x[0][i] for x in v):.0f}" for i in range(len(v[0][0]))], f" {st.mean(d):+.1f}±{st.pstdev(d) / len(d) ** .5:.1f} | overlap {st.mean(x[1] for x in v):.0f} ({st.mean(e):+.0f}±{st.pstdev(e) / len(e) ** .5:.0f}) reached {sum(x[2] for x in v)} (+{up} -{down})")
