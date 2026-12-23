"""Audit saved layouts with the independent NumPy checker, write the benchmark CSV.
python collect.py out.csv log folder [log folder ...]   (cwd = repository)"""
import csv, json, math, statistics, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from engine.geometry import TRAIN, Problem, check, read_placements
from tests.audit_polygons import audit

def one(job):
    r, folder = job
    data = json.loads((TRAIN / f"{r['file']}.json").read_text())
    text = (Path(folder) / f"{r['file']}.json").read_text()
    p = Problem(data); st = check(p, read_placements(text))
    n, m, gap = audit(data, json.loads(text))
    assert st["valid"] and st["n"] == n == r["n"] and gap >= 1, (r, st["errors"][:1], n, gap)
    return dict(file=r["file"], n=n, WA=p.sheet - n * p.area, gap=round(gap, 9), area=p.area, seconds=r["seconds"], pieces=m)

if __name__ == "__main__":
    ref = {r["file"]: int(r["n"]) for r in csv.DictReader(open("models/benchmarks/grid-110.csv"))}
    order = [r["file"] for r in csv.DictReader(open("models/benchmarks/holdout.csv"))]
    jobs = []
    for log, folder in zip(sys.argv[2::2], sys.argv[3::2]):
        jobs += [(json.loads(l), folder) for l in open(log) if l[0] == "{"]
    with ProcessPoolExecutor(6) as pool:
        rows = list(pool.map(one, jobs))
    rows.sort(key=lambda r: order.index(r["file"]))
    for r in rows: r["archived"] = ref[r["file"]]
    with open(sys.argv[1], "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    def say(name, part):
        if not part: return
        d = [r["n"] - r["archived"] for r in part]; wa = sum(r["WA"] for r in part) / 1e6; t = sorted(r["seconds"] for r in part)
        old = sum(9e6 - r["archived"] * r["area"] for r in part) / 1e6
        print(f"{name}: {len(part)} files {sum(r['n'] for r in part)} kits util {1 - wa / 9 / len(part):.4%} WA {wa:.4f} | archived {sum(r['archived'] for r in part)} util {1 - old / 9 / len(part):.4%} WA {old:.4f} | up {sum(x > 0 for x in d)} same {d.count(0)} down {sum(x < 0 for x in d)} | mean {statistics.mean(t):.2f} p50 {statistics.median(t):.2f} p95 {t[math.ceil(.95 * len(t)) - 1]:.2f} max {t[-1]:.2f} | pieces {sum(r['pieces'] for r in part)} gap {min(r['gap'] for r in part):.6f}")
        print("  changed", [(r["file"][-3:], r["archived"], r["n"]) for r in part if r["n"] != r["archived"]])
    say("first 48", [r for r in rows if r["file"] in order[:48]]); say("other 152", [r for r in rows if r["file"] in order[48:]]); say("all", rows)
