"""Run mode 40 with its own C++ planner. cpp_lanes.py <sec> <workers> <seeds> <file,file|lo:cnt> [bin]"""
import csv, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import subprocess
from engine import core
from engine.geometry import TRAIN, Problem, check, placed
BIN = sys.argv[5] if len(sys.argv) > 5 else str(core.BIN)
def job(t):
    name, n, sec, seed = t; p = Problem(json.loads((TRAIN / f"{name}.json").read_text())); N = n + 1; t0 = time.time()
    if N * p.area > .955 * 9e6: return dict(file=name, n=n, seed=seed, gain=0, note="dense")
    data, _ = core.encode(p, 40, 1.0, 2.0, (), seed, sec, (), N)
    r = subprocess.run([BIN], input=data, capture_output=True, text=True, env={**os.environ, "SEAMNEST_LANE_DEBUG": "1"}, timeout=sec + 8); E = r.stderr.splitlines()
    res = dict(file=name, n=n, dens=round(N * p.area / 9e6, 3), seed=seed, gain=0, rc=r.returncode, log=[l for l in E if l[:3] in ("pla", "sta", "eva")], fits=len([l for l in E if l[:3] == "fit"]), last=[l[4:] for l in E if l[:3] in ("fit", "aga")][-1:])
    if r.returncode == 0 and int(r.stdout.split()[0]):
        cnt = [0] * len(p.ps); plan = []
        for l in r.stdout.splitlines()[1:]:
            i, a, x, y = l.split(); i = int(i); plan.append(placed(p, (i, float(a), float(x), float(y)), 1 + cnt[i] // p.ps[i]["quantity"])); cnt[i] += 1
        st = check(p, plan, 1); res["gain"] = int(st["valid"] and st["n"] == N)
        if res["gain"]:
            o = Path(".cache/lane-out"); o.mkdir(exist_ok=True); (o / f"{name}.json").write_text(json.dumps({"placements": plan})); back = json.loads((o / f"{name}.json").read_text())["placements"]; res["gain"] = int(check(p, back, 1)["valid"])
    res["sec"] = round(time.time() - t0, 1); return res
if __name__ == "__main__":
    sec, w, seeds = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); rows = list(csv.DictReader(open("models/benchmarks/grid-110.csv"))); sel = sys.argv[4]
    rows = rows[int(sel.split(":")[0]):][:int(sel.split(":")[1])] if ":" in sel else [r for r in rows if r["file"] in sel.split(",")]
    G = {}
    with ProcessPoolExecutor(w) as ex:
        for r in ex.map(job, [(r["file"], int(r["n"]), sec, s) for r in rows for s in range(1, seeds + 1)]): G[r["file"]] = G.get(r["file"], 0) + r["gain"]; print(json.dumps(r), flush=True)
    print("files with +1:", sum(v > 0 for v in G.values()), "of", len(G), {k: v for k, v in G.items() if v})
