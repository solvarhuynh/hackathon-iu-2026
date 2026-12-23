"""Experiment G2: Sparrow warm-started from SeamNest's own overlong (n+1)-kit draft.
  .venv/bin/python exp_draft.py --drafts .cache/long-smoke --out .cache/draft --seconds 50 --jobs 4
"""
import argparse, json, math, os, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, "/mnt/d/IU/local/research/exp"); sys.path.insert(0, str(Path.cwd()))
from exp_warm import SEP, items_of, poses_of, run_sparrow, to_plan  # noqa: E402
from engine.geometry import TRAIN, Problem, check, fit  # noqa: E402

def job(t):
    f, out, sec, seed = t
    name = f.stem
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text()))
    base = json.loads(f.read_text())["placements"]
    n = len({b["set_id"] for b in base})
    u = max(q[0] for b in base for q in b["vertices"])
    items = []
    for b in base:
        i, a, x, y = fit(p, b)
        items.append(dict(item_id=i, transformation=dict(rotation=math.degrees(a), translation=[x + SEP, y + SEP])))
    w = u + 2 * SEP + .05
    dens = n * p.area / (w * p.W)
    inst = dict(name="warm", strip_height=p.W + 2 * SEP, min_item_separation=SEP, items=items_of(p, n),
                solution=dict(strip_width=w, density=dens, run_time_sec=0,
                              layout=dict(container_id=0, placed_items=items, density=dens)))
    t0 = time.monotonic()
    sol = run_sparrow(Path.home() / "sparrow/target/release/sparrow", out / name, inst, sec, seed)
    pl = to_plan(p, poses_of(sol), 0, 0)
    pts = [q for b in pl for q in b["vertices"]]
    pl = to_plan(p, poses_of(sol), -min(q[0] for q in pts), -min(q[1] for q in pts))
    v = max(q[0] for b in pl for q in b["vertices"])
    ok = v <= p.L and check(p, pl)["valid"]
    if ok:
        (out / f"{name}.json").write_text(json.dumps({"placements": pl}))
    return dict(file=name, kits=n, start=round(u, 1), end=round(v, 1), shrink=round(u - v, 1), ok=int(ok), sec=round(time.monotonic() - t0, 1))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--drafts", type=Path, required=True); ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seconds", type=float, default=50); ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    fs = [f for f in sorted(a.drafts.glob("set_*.json"))]
    with ProcessPoolExecutor(a.jobs) as pool:
        for r in pool.map(job, [(f, a.out.resolve(), a.seconds, a.seed) for f in fs]):
            print(json.dumps(r), flush=True)
