"""Experiment A: pack k complete kits with Sparrow (strip packing), then
concatenate tiles along the sheet length (unbounded knapsack over tile lengths).
Every combined layout is rebuilt on the real 6000 x 1500 sheet and checked.

Usage (WSL, from ~/seamnest):
  .venv/bin/python /path/exp_tiles.py --binary ~/sparrow/target/release/sparrow \
      --out .cache/tiles --count 48 --ks 1,2,3,4,6 --seconds 20 --jobs 8
"""

import argparse
import csv
import json
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from engine.geometry import TRAIN, Problem, check, placed  # noqa: E402

SEP = 1.02  # separation given to Sparrow (> 1 mm, margin for f32)
GAP = 1.02  # gap inserted between consecutive tiles


def tile(task):
    binary, out, name, k, seconds, seed = task
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text()))
    job = out / name / f"k{k}"
    job.mkdir(parents=True, exist_ok=True)
    items = [
        dict(
            id=i,
            demand=v["quantity"] * k,
            orientation={"rotation": {"mode": "continuous"}},
            shape={"type": "simple_polygon", "data": v["vertices"]},
        )
        for i, v in enumerate(p.ps)
    ]
    inst = dict(name="t", strip_height=p.W + SEP, min_item_separation=SEP, items=items)
    (job / "input.json").write_text(json.dumps(inst))
    t0 = time.monotonic()
    with (job / "run.log").open("w") as log:
        r = subprocess.run(
            [str(binary), "-i", "input.json", "-t", str(int(seconds)), "-s", str(seed),
             "--workers", "1"],
            cwd=job, stdout=log, stderr=subprocess.STDOUT, timeout=seconds * 3 + 30,
            env={**os.environ, "RAYON_NUM_THREADS": "1"},
        )
    el = time.monotonic() - t0
    f = job / "output" / "final_t.json"
    if r.returncode or not f.exists():
        return dict(file=name, k=k, ok=0, length=math.inf, seconds=el)
    sol = json.loads(f.read_text())["solution"]["layout"]["placed_items"]
    poses = []
    for b in sol:
        tr = b["transformation"]
        assert not tr.get("reflected")
        poses.append((b["item_id"], math.radians(tr["rotation"]), *tr["translation"]))
    # Rebuild from original vertices; normalise to x>=0, y>=0.
    pcs = [placed(p, (i, a, x, y), 1) for i, a, x, y in poses]
    pts = [q for pc in pcs for q in pc["vertices"]]
    x0 = min(q[0] for q in pts)
    y0 = min(q[1] for q in pts)
    x1 = max(q[0] for q in pts) - x0
    y1 = max(q[1] for q in pts) - y0
    (job / "poses.json").write_text(json.dumps(dict(poses=poses, x0=x0, y0=y0)))
    return dict(file=name, k=k, ok=int(y1 <= p.W + 1e-7), length=x1, height=y1,
                seconds=round(el, 2))


def assemble(name, out, plan):
    """plan: list of k values, tiles concatenated left to right."""
    p = Problem(json.loads((TRAIN / f"{name}.json").read_text()))
    placements, sid, cursor = [], 0, 0.0
    for k in plan:
        d = json.loads((out / name / f"k{k}" / "poses.json").read_text())
        counts = [0] * len(p.ps)
        width = 0.0
        for i, a, x, y in d["poses"]:
            s = sid + 1 + counts[i] // p.ps[i]["quantity"]
            counts[i] += 1
            pc = placed(p, (i, a, x - d["x0"] + cursor, y - d["y0"]), s)
            width = max(width, max(q[0] for q in pc["vertices"]) - cursor)
            placements.append(pc)
        sid += k
        cursor += width + GAP
    return p, placements


def best_plan(lengths, L):
    """Unbounded knapsack: maximise kits with sum(len)+gaps <= L (0.01 mm grid)."""
    best = {0.0: []}
    # small K, simple DP over number of tiles
    states = [(0.0, [])]
    top = (0, [])
    for _ in range(64):
        nxt = []
        for used, plan in states:
            for k, ln in lengths.items():
                u = used + ln + (GAP if plan else 0)
                if u <= L:
                    np_ = sorted(plan + [k], reverse=True)
                    key = (round(u, 2), tuple(np_))
                    nxt.append((u, np_, key))
        seen, states = set(), []
        for u, plan, key in sorted(nxt):
            if tuple(plan) in seen:
                continue
            seen.add(tuple(plan))
            states.append((u, plan))
            if sum(plan) > top[0]:
                top = (sum(plan), plan)
        states = states[:400]
        if not states:
            break
    del best
    return top


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--count", type=int, default=48)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--ks", default="1,2,3,4,6")
    ap.add_argument("--seconds", type=float, default=20)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--seed", type=int, default=731)
    ap.add_argument("--ref", type=Path, default=ROOT / "models/benchmarks/grid-110.csv")
    a = ap.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    names = [r["file"] for r in csv.DictReader(open(ROOT / "models/benchmarks/holdout.csv"))]
    names = names[a.offset:a.offset + a.count]
    ref = {r["file"]: r for r in csv.DictReader(open(a.ref))}
    ks = [int(x) for x in a.ks.split(",")]
    tasks = [(a.binary.resolve(), out, n, k, a.seconds, a.seed) for n in names for k in ks]
    res = {}
    with ProcessPoolExecutor(a.jobs) as pool:
        for r in pool.map(tile, tasks):
            res.setdefault(r["file"], {})[r["k"]] = r
            print(json.dumps(r), flush=True)
    rows = []
    for n in names:
        lengths = {k: v["length"] for k, v in res[n].items() if v["ok"]}
        p = Problem(json.loads((TRAIN / f"{n}.json").read_text()))
        kits, plan = best_plan(lengths, p.L) if lengths else (0, [])
        valid = 0
        if plan:
            p, pl = assemble(n, out, plan)
            st = check(p, pl)
            valid = int(st["valid"])
            if valid:
                kits = st["n"]
                (out / n / "best.json").write_text(json.dumps({"placements": pl}))
            else:
                print(n, st["errors"][:2], flush=True)
                kits = 0
        A = p.area
        base = int(ref[n]["n"]) if n in ref else -1
        dens = {k: round(k * A / (v * p.W), 4) for k, v in lengths.items()}
        rows.append(dict(file=n, base=base, tiles=kits if valid else 0,
                         plan="+".join(map(str, plan)), valid=valid,
                         dens=json.dumps(dens), area=A))
    with open(out / "summary.csv", "w", newline="") as s:
        w = csv.DictWriter(s, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    S = 9e6
    bu = sum(r["base"] * r["area"] for r in rows) / S / len(rows)
    bt = sum(max(r["base"], r["tiles"]) * r["area"] for r in rows) / S / len(rows)
    to = sum(r["tiles"] * r["area"] for r in rows) / S / len(rows)
    up = sum(r["tiles"] > r["base"] for r in rows)
    dn = sum(r["tiles"] < r["base"] for r in rows)
    print(f"base {bu:.4%}  tiles-only {to:.4%}  max(base,tiles) {bt:.4%}  better {up} worse {dn}")


if __name__ == "__main__":
    main()
