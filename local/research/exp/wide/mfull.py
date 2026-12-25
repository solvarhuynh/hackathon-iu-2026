"""Whole contest solver, 116 s, 4 cores per sheet, several versions side by side on Modal.
  git archive HEAD engine | tar x -C .cache/ver/v4 ; build .cache/ver/<name>/nest with -static
  modal-repo run local/research/exp/wide/mfull.py --out full.jsonl --versions v4,new --sheets holdout
  A version may carry its number of lane processes, new:8. MF_CPU sets the cores per sheet.
Rows are written as they arrive, a second start only solves what is missing. Layouts come back with the rows and land in
.cache/plans/<run>/<version>/, a copy stays on the volume, so nothing is lost when the Modal account changes."""
import json, os, time
from pathlib import Path
import modal
CORES = int(os.environ.get("MF_CPU", "4"))
app = modal.App("seamnest-lane-full")
vol = modal.Volume.from_name("seamnest-full", create_if_missing=True)
image = modal.Image.debian_slim(python_version="3.12").pip_install("numpy==2.5.5", "shapely==2.2.0").env({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
if modal.is_local():
    ROOT = Path(__file__).resolve().parents[4]
    for d in sorted((ROOT / ".cache/ver").iterdir()):
        for q in sorted((d / "engine").glob("*.py")): image = image.add_local_file(q, f"/s/{d.name}/engine/{q.name}")
        image = image.add_local_file(d / "nest", f"/s/{d.name}/nest")
        for m in ("compaction-rank.txt", "policy.json"): image = image.add_local_file(ROOT / "models" / m, f"/s/{d.name}/models/{m}")
    image = image.add_local_file(ROOT / "tests/audit_polygons.py", "/s/audit/audit_polygons.py").add_local_dir(ROOT / "data/iu/train", "/s/data")

@app.function(image=image, cpu=(CORES, CORES), memory=2048, timeout=300, retries=1, max_containers=100, scaledown_window=2, volumes={"/vol": vol})
def solve(job):
    import gzip, shutil, sys
    name, ver, tag, seconds = job; base, _, lanes = ver.partition(":"); root = f"/s/{base}"
    os.makedirs(f"{root}/.cache", exist_ok=True); shutil.copy(f"{root}/nest", f"{root}/.cache/nest"); os.chmod(f"{root}/.cache/nest", 0o755)
    for q in [q for q in sys.modules if q == "engine" or q.startswith("engine.")]: del sys.modules[q]
    sys.path[:0] = [root, "/s/audit"]; os.chdir(root)
    os.environ.update({f"SEAMNEST_{k}": "1" for k in ("MIXED", "ALNS", "SPAN", "ADAPTIVE", "GRID_RETRY")}, SEAMNEST_LANES=lanes or "3")
    from engine import core
    from engine.geometry import Problem, check, read_placements
    from audit_polygons import audit
    data = json.loads(Path(f"/s/data/{name}.json").read_text()); p = Problem(data); begin, gains, best = time.monotonic(), [], 0
    def emit(kind, info, plan=None):
        nonlocal best
        if kind == "result" and info["improved"] and info["n"] > best:
            best = info["n"]; gains.append([round(time.monotonic() - begin, 1), best, info["mode"]])
    plan = core.solve(p, seconds, "auto", emit=emit); sec = time.monotonic() - begin
    text = json.dumps({"placements": plan}); st = check(p, read_placements(text)); n, m, gap = audit(data, json.loads(text))
    ok = st["valid"] and st["n"] == n and gap >= 1
    pack = gzip.compress(text.encode())
    os.makedirs(f"/vol/{tag}/{ver}", exist_ok=True); Path(f"/vol/{tag}/{ver}/{name}.json.gz").write_bytes(pack); vol.commit()
    sys.path.remove(root)
    return dict(pack=pack, file=name, ver=ver, n=n if ok else 0, valid=int(ok), area=p.area, seconds=round(sec, 2), gap=round(gap, 6), pieces=m, gains=gains)

@app.local_entrypoint()
def main(out: str, versions: str = "v4,new", sheets: str = "holdout", seconds: float = 116):
    import csv
    res = ROOT / "local/research/results" / os.environ.get("MF_DIR", "2026-12-25-mep-lan"); res.mkdir(parents=True, exist_ok=True); f = res / out
    names = [r["file"] for r in csv.DictReader(open(ROOT / "models/benchmarks/holdout.csv"))] if sheets == "holdout" else [l.split()[0] for l in (Path(__file__).parent / sheets).read_text().splitlines() if l.strip()]
    done = {(r["file"], r["ver"]) for r in map(json.loads, open(f))} if f.exists() else set()
    jobs = [(n, v, out.removesuffix(".jsonl"), seconds) for n in names for v in versions.split(",") if (n, v) not in done]; t = time.time()
    with open(f, "a", newline="\n") as h:
        for r in solve.map(jobs, order_outputs=False, return_exceptions=True):
            if isinstance(r, BaseException): print("FAILED", repr(r)[:300]); continue
            q = ROOT / ".cache/plans" / out.removesuffix(".jsonl") / r["ver"].replace(":", "-") / f"{r['file']}.json.gz"
            q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(r.pop("pack"))
            h.write(json.dumps(r) + "\n"); h.flush()
    print(len(jobs), "jobs", round(time.time() - t), "s"); report(f)

def report(f):
    rows = list(map(json.loads, open(f))); by = {}
    for r in rows: by.setdefault(r["ver"], {})[r["file"]] = r
    vs = list(by)
    for v in vs:
        a = by[v].values(); s = sorted(r["seconds"] for r in a)
        print(f"{v:6s} {len(a)} sheets, {sum(r['n'] for r in a)} kits, {sum(r['n']*r['area'] for r in a)/9e4/len(a):.3f}%, waste {sum(9e6-r['n']*r['area'] for r in a)/1e6:.3f} m2, invalid {sum(not r['valid'] for r in a)}, gap {min(r['gap'] for r in a)}, median {s[len(s)//2]} s, max {s[-1]} s")
    for v in vs[1:]:
        k = by[vs[0]].keys() & by[v].keys(); d = [by[v][q]["n"] - by[vs[0]][q]["n"] for q in k]
        print(f"{v} against {vs[0]} on {len(k)} sheets: up {sum(x > 0 for x in d)}, same {sum(x == 0 for x in d)}, down {sum(x < 0 for x in d)}, kits {sum(d):+d}")
if __name__ == "__main__":
    import sys; report(sys.argv[1])
