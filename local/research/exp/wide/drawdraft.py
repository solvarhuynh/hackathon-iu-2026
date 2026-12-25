"""drawdraft.py OUT.png binary seconds seed file:target ... : store the shortest draft of a failed search, draw with plotdraft.py"""
import json, math, os, subprocess, sys, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, os.getcwd())
from engine import core
from engine.geometry import Problem
out, binary, sec, seed, *jobs = sys.argv[1:]
def go(j):
    f, n = j.split(":"); p = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text()))
    data, _ = core.encode(p, 40, 1.0, 4.0, (), int(seed), float(sec), (), int(n)); d = f"/tmp/dump-{f}-{seed}.txt"
    Path(d).unlink(missing_ok=True)
    r = subprocess.run([binary], input=data, capture_output=True, text=True, env={**os.environ, "LANE_DUMP": d, "LANE_SHOW": "1"})
    head = r.stdout.split("\n", 1)[0]
    lines = Path(d).read_text() if Path(d).exists() else r.stdout.split("\n", 1)[1]
    return f, n, p, head, [l.split() for l in lines.split("\n") if l]
with cf.ThreadPoolExecutor(7) as ex: res = list(ex.map(go, jobs))
json.dump([dict(file=f, n=int(n), need=float(p.area)*int(n)/9e4, head=head, pieces=pl, shapes=[q["vertices"] for q in p.ps]) for f, n, p, head, pl in res], open(out, "w"))
for f, n, p, head, pl in res: print(f, n, head, len(pl))
