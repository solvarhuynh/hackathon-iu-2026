"""Paired screening of lane-search builds (mode 40) on training sheets.
usage: bench.py OUT.jsonl SECONDS SEEDS(comma) SHEETS(file) name=binary[:ENV=VAL,...] ...
Every success is verified with geometry.check. Runs are interleaved, 14 at a time."""
import concurrent.futures as cf, json, os, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, os.getcwd())
from engine import core
from engine.geometry import Problem, check

out, sec, seeds, sheets = sys.argv[1], float(sys.argv[2]), [int(x) for x in sys.argv[3].split(",")], sys.argv[4]
conf = []
for a in sys.argv[5:]:
    name, rest = a.split("=", 1)
    binary, _, env = rest.partition(":")
    conf.append((name, binary, dict(e.split("=") for e in env.split(",") if e)))
jobs = [l.split() for l in open(sheets) if l.strip()]
probs = {}

def load(f):
    if f not in probs:
        probs[f] = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text()))
    return probs[f]

def run(job):
    f, target, seed, (name, binary, env) = job
    p = load(f)
    data, cap = core.encode(p, 40, 1.0, float(env.get("STEP", 4)), (), seed, sec, (), target)
    t = time.monotonic()
    r = subprocess.run([binary], input=data, capture_output=True, text=True, env={**os.environ, **env}, timeout=sec + 20)
    row = dict(file=f, target=target, seed=seed, conf=name, sec=round(time.monotonic() - t, 2), ok=0, used=None, evals=None)
    if r.returncode or not r.stdout:
        row["err"] = r.returncode
        return row
    head = r.stdout.split("\n", 1)[0].split()
    row["used"], row["evals"] = round(float(head[1]), 1), int(head[4])
    if int(head[0]):
        plan, meta = core.decode(p, r.stdout)
        s = check(p, plan, 1.0)
        row["ok"], row["used"] = int(s["valid"] and s["n"] == target), meta["used"]
        if not s["valid"]:
            row["err"] = s["errors"][0]["message"]
    return row

if __name__ == "__main__":
    todo = [(f, int(n), s, c) for s in seeds for f, n in jobs for c in conf]
    for f, _ in jobs: load(f)
    rows = []
    with cf.ThreadPoolExecutor(int(os.getenv("JOBS", "14"))) as ex, open(out, "a") as h:
        for row in ex.map(run, todo):
            rows.append(row); h.write(json.dumps(row) + "\n"); h.flush()
    for name, *_ in conf:
        a = [r for r in rows if r["conf"] == name]
        miss = [r["used"] for r in a if not r["ok"] and r["used"] and r["used"] < 1e6]
        print(f"{name:14s} ok {sum(r['ok'] for r in a)}/{len(a)}  sheets {len({r['file'] for r in a if r['ok']})}"
              f"  err {sum('err' in r for r in a)}  mean draft of misses {sum(miss)/max(1,len(miss)):.1f}  evals {sum(r['evals'] or 0 for r in a)/len(a):.0f}")
