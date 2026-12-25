"""ub.py : what a mean of 87 to 90 percent would need, against the area bound of every sheet. Run from the WSL copy."""
import concurrent.futures as cf, csv, heapq, json, pathlib, sys
sys.path.insert(0, ".")
from engine.geometry import Problem
rows = list(csv.DictReader(open("/mnt/d/IU/local/research/results/2026-12-25-mep-lan/eval-1000.csv")))
def go(r):
    p = Problem(json.loads(pathlib.Path("data/iu/train/" + r["file"] + ".json").read_text()))
    return r["file"], r["group"], int(r["n"]), p.bound(1.0), p.area
if __name__ == "__main__":
    with cf.ProcessPoolExecutor(12) as e: x = list(e.map(go, rows, chunksize=20))
    for g in ("holdout", "all"):
        y = [r for r in x if g == "all" or r[1] == g]
        print(g, len(y), "now %.2f" % (sum(r[2] * r[4] for r in y) / 9e4 / len(y)), "area bound mean %.2f" % (sum(r[3] * r[4] for r in y) / 9e4 / len(y)), "kits below the bound", sum(r[3] - r[2] for r in y))
        t = sum(r[2] * r[4] / 9e4 for r in y); q = [((r[2] + 1) * r[4] / 9e4, i, r[2] + 1) for i, r in enumerate(y) if r[2] < r[3]]; heapq.heapify(q); k = 0; last = 0
        for goal in (87, 88, 89, 90):
            while t < goal * len(y) and q:
                h, i, n = heapq.heappop(q); t += y[i][4] / 9e4; k += 1; last = h
                if n + 1 <= y[i][3]: heapq.heappush(q, ((n + 1) * y[i][4] / 9e4, i, n + 1))
            print("  mean", goal, "needs", k, "more kits, all easier sheets packed up to %.1f%%" % last if t >= goal * len(y) else "NOT REACHABLE")
