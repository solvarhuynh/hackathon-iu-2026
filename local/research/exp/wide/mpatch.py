"""Builds of the local repair at equal time on stored drafts, one Modal core per draft and seed.
  modal-repo run local/research/exp/wide/mpatch.py --exes pb-a,pb-f4 --ms 4000 --refs 60,75,90,105 --seeds 5,6
Prints the raster length over time and how many drafts reach (first length - ref) mm with the true outlines."""
import json, statistics as st, time
from pathlib import Path
import modal
app = modal.App("seamnest-patch")
image = modal.Image.debian_slim(python_version="3.12").pip_install("numpy==2.5.5", "shapely==2.2.0").env({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
if modal.is_local():
    ROOT = Path(__file__).resolve().parents[4]
    for q in sorted((ROOT / "engine").glob("*.py")): image = image.add_local_file(q, f"/s/engine/{q.name}")
    image = image.add_local_dir(ROOT / "data/iu/train", "/s/data/iu/train")
    for q in sorted((ROOT / ".cache/bin").glob("pb-*")): image = image.add_local_file(q, f"/s/bin/{q.name}")

@app.function(image=image, cpu=(1, 1), memory=1024, timeout=600, retries=2, max_containers=100, scaledown_window=2)
def run(job):
    import os, shutil, subprocess, sys
    sys.path.insert(0, "/s"); os.chdir("/s")
    from engine import core
    from engine.geometry import Problem
    name, text, target, ms, refs, seed, exes = job
    Path("/tmp/draft.txt").write_text(text); p = Problem(json.loads(Path(f"data/iu/train/{name.rsplit('_', 1)[0]}.json").read_text()))
    out = {}
    if seed % 2: exes = exes[::-1]
    for e, env in exes:
        tag = e + ":" + env
        x = f"/tmp/{e}"
        if not os.path.exists(x): shutil.copy(f"/s/bin/{e}", x); os.chmod(x, 0o755)
        env = dict(q.split("=") for q in env.split(",") if q); data, _ = core.encode(p, 40, 1.0, float(env.get("STEP", 4)), (), 1, 20, (), target)
        r = subprocess.run([x, "/tmp/draft.txt", str(target), "-" + env.get("MS", str(ms)), str(seed)], input=data, capture_output=True, text=True, env={**os.environ, "REF": refs, **env}); a = r.stdout.split(); k = len(refs.split())
        out[tag] = None if r.returncode or len(a) < 6 + k else dict(first=float(a[2]), low=float(a[3]), steps=int(a[5]), ok=[int(q) for q in a[6:6 + k]], marks=[float(q) for q in a[7 + k:]])
    return name, seed, out

@app.local_entrypoint()
def main(exes: str, drafts: str = ".cache/drafts-open", ms: int = 4000, refs: str = "60,75,90,105", seeds: str = "5", most: int = 1000, out: str = ""):
    F = sorted((ROOT / drafts).glob("*.txt"))[:most]; E = [tuple((q + ":").split(":")[:2]) for q in exes.split(";" if ";" in exes else ",")]; t = time.time()
    jobs = [(q.name[:-6], q.read_text(), int(q.name[:-6].rsplit("_", 1)[1]), ms, refs.replace(",", " "), int(s), E) for s in seeds.split(",") for q in F]
    R = [r for r in run.map(jobs, order_outputs=False, return_exceptions=True)]; bad = [r for r in R if isinstance(r, BaseException) or None in r[2].values()]; R = [r for r in R if r not in bad]
    if out: Path(out).write_text(json.dumps(R))
    names = [":".join(e) for e in E]; print("runs", len(R), "of", len(jobs), "bad", len(bad), [repr(b)[:200] for b in bad[:3]], round(time.time() - t), "s, refs", refs)
    for n in names:
        v = [r[2][n] for r in R]; b = [r[2][names[0]] for r in R]; d = [x["low"] - y["low"] for x, y in zip(v, b)]
        up = [sum(x["ok"][i] > y["ok"][i] for x, y in zip(v, b)) for i in range(len(v[0]["ok"]))]; dn = [sum(x["ok"][i] < y["ok"][i] for x, y in zip(v, b)) for i in range(len(v[0]["ok"]))]
        print(f"{n:22s} low {st.mean(x['low'] for x in v):.1f} ({st.mean(d):+.1f}±{st.pstdev(d) / len(d) ** .5:.1f}) steps {st.mean(x['steps'] for x in v):.0f} reached", *[f"{sum(x['ok'][i] for x in v)}(+{up[i]}-{dn[i]})" for i in range(len(up))], "sum", sum(sum(x["ok"]) for x in v), "({:+.2f}±{:.2f} per draft)".format(*(lambda g: (st.mean(g), st.pstdev(g) / len(g) ** .5))([sum(x["ok"]) - sum(y["ok"]) for x, y in zip(v, b)])), " after 1/2 1/4 1/8:", *[f"{st.mean(x['marks'][i] for x in v):.1f}" for i in range(3)])
