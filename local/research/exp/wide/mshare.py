"""Several workers on one sheet, alone or handing their best drafts to each other. Modal, one container per sheet.
  modal-repo run local/research/exp/wide/mshare.py --out share1.jsonl \
     --workers 4 --seconds 25 --sheets half.txt --conf "alone=r48:ENV=..;share=r48:ENV=..,SHARE=1"
Every worker gets another seed. A sheet counts as solved when any worker writes a layout that geometry.check accepts."""
import json, time
from pathlib import Path
import modal
app = modal.App("seamnest-share")
CORES = int(__import__("os").environ.get("SHARE_CORES", "4"))
image = modal.Image.debian_slim(python_version="3.12").pip_install("numpy==2.5.5", "shapely==2.2.0").env({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "SHARE_CORES": str(CORES)})
if modal.is_local():
    ROOT = Path(__file__).resolve().parents[4]
    for q in sorted((ROOT / "engine").glob("*.py")): image = image.add_local_file(q, f"/s/engine/{q.name}")
    image = image.add_local_dir(ROOT / "data/iu/train", "/s/data/iu/train")
    image = image.add_local_dir(ROOT / ".cache/bin", "/s/bin")

@app.function(image=image, cpu=(CORES, CORES), memory=2048, timeout=400, retries=2, max_containers=50, scaledown_window=2)
def run(job):
    import os, shutil, subprocess, sys, tempfile
    sys.path.insert(0, "/s"); os.chdir("/s")
    from engine import core
    from engine.geometry import Problem, check
    f, target, seed, sec, workers, name, binary, env = job
    exe = f"/tmp/{binary}"
    if not os.path.exists(exe): shutil.copy(f"/s/bin/{binary}", exe); os.chmod(exe, 0o755)
    p = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text())); room = tempfile.mkdtemp(); procs = []; t = time.monotonic()
    for k in range(workers):
        data, _ = core.encode(p, 40, 1.0, 4.0, (), seed * 100 + k + 1, sec, (), target)
        e = {**os.environ, **env, "SHAREID": str(k), "SHAREN": str(workers), "SEAMNEST_LANE_DEBUG": "1"}
        if e.pop("SHARE", "0") == "1": e["SHARE"] = room
        src, out, err = (tempfile.TemporaryFile("w+") for _ in range(3)); src.write(data); src.seek(0)
        procs.append((subprocess.Popen([exe], stdin=src, stdout=out, stderr=err, env=e), out, err))
    row = dict(file=f, target=target, seed=seed, conf=name, ok=0, used=None, low=None, sec=None); left = list(procs); lows = []; meets = []
    while left:
        time.sleep(.05)
        for q in list(left):
            if q[0].poll() is None: continue
            left.remove(q); q[1].seek(0); q[2].seek(0); text = q[1].read(); log = q[2].read().splitlines()
            lows += [float(l.split()[l.split().index("best") + 1]) for l in log if l.startswith("evals ") and " best " in l]; meets += [l for l in log if l.startswith("meeting")][:3]
            if q[0].returncode or not text: row["err"] = q[0].returncode; continue
            if int(text.split(None, 1)[0]) and not row["ok"]:
                plan, meta = core.decode(p, text); s = check(p, plan, 1.0)
                if s["valid"] and s["n"] == target: row["ok"], row["used"], row["sec"] = 1, meta["used"], round(time.monotonic() - t, 1)
                for o in left: o[0].kill()
                for o in left: o[0].wait()
                left = []; break
    row["low"] = min(lows) if lows else None; row["meets"] = meets[:6]
    return row

@app.local_entrypoint()
def main(out: str, workers: int = 4, seconds: float = 25, seeds: str = "1", sheets: str = "half.txt", conf: str = "", most: int = 1000):
    import statistics as st
    here = Path(__file__).parent; res = ROOT / "local/research/results/2026-12-25-xep-thang"
    if (res / out).exists(): raise SystemExit("name taken " + out)
    js = [l.split() for l in (here / sheets).read_text().splitlines() if l.strip()][:most]; cf = []
    for a in conf.split(";"):
        name, rest = a.split("=", 1); b, _, env = rest.partition(":"); cf.append((name, b, dict(e.split("=") for e in env.split(",") if e)))
    jobs = [(f, int(n), int(s), seconds, workers, *c) for s in seeds.split(",") for f, n in js for c in cf]; t = time.time(); rows = []
    with open(res / out, "a", newline="\n") as h:
        for r in run.map(jobs, order_outputs=False, return_exceptions=True):
            if isinstance(r, BaseException): print("FAILED", repr(r)[:200]); continue
            rows.append(r); h.write(json.dumps(r) + "\n"); h.flush()
    print(len(rows), "of", len(jobs), "runs,", round(time.time() - t), "s")
    D = {(r["conf"], r["file"], r["seed"]): r for r in rows}; keys = sorted({k[1:] for k in D if all((c[0], *k[1:]) in D for c in cf)}); first = cf[0][0]
    for c in cf:
        v = [D[(c[0], *k)] for k in keys]; b = [D[(first, *k)] for k in keys]
        both = [(x["low"], y["low"]) for x, y in zip(v, b) if x["low"] and y["low"]]
        d = [x - y for x, y in both] or [0]
        print(f"{c[0]:9s} solved {sum(x['ok'] for x in v)} of {len(keys)} (+{sum(x['ok'] > y['ok'] for x, y in zip(v, b))} -{sum(x['ok'] < y['ok'] for x, y in zip(v, b))}) shortest draft {st.mean(d):+.1f}±{st.pstdev(d) / len(d) ** .5:.1f} mean seconds {st.mean(x['sec'] or seconds for x in v):.1f} errors {sum('err' in x for x in v)}")
