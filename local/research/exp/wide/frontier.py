"""frontier.py : which sheets are solved, against the length their pieces need in the densest endless lattices (from .cache/diag.json)"""
import json, math, statistics as st
D = [r for r in json.load(open(".cache/diag.json")) if r["types"]]; X = []
for r in D:
    t = r["types"]; big = max(q[1] for q in t); f = lambda n, k: sum(n * q[2] * q[1] / (q[k] if q[k] > 0 else .9) for q in t) / 1500
    voids = sum(q[1] * q[2] for q in t if q[1] < .035 * big) / r["area"]
    X.append(dict(file=r["file"], group=r["group"], n=r["n"], area=r["area"], now=f(r["n"], 3), nxt=f(r["n"] + 1, 3), lane=f(r["n"] + 1, 4), need=(r["n"] + 1) * r["area"] / 9e4, small=voids, types=sum(q[1] >= .1 * big for q in t)))
w = sum(r["area"] * 0 + 9e6 / (f / 6000 * 1) * 0 for r in X for f in [1])
dens = [r["need"] * 60 / r["nxt"] for r in X]; print("mean density of the best endless lattices %.2f%%, of the best lanes %.2f%%" % (st.mean(dens), st.mean(r["need"] * 60 / r["lane"] for r in X)))
print("ideal length in endless lattices: sheets whose last kit is in / whose next kit is missing")
for a in range(5000, 6300, 100):
    s = sum(a <= r["now"] < a + 100 for r in X); m = sum(a <= r["nxt"] < a + 100 for r in X); print(a, "solved", s, "missing", m, "share solved %.2f" % (s / max(1, s + m)))
json.dump(X, open(".cache/frontier.json", "w"))
print("solved with the least slack:", sorted((round(r["now"]), r["file"], r["n"]) for r in X)[-8:])
print("missing with the most slack:")
for r in sorted(X, key=lambda r: r["nxt"])[:40]: print(r["file"], r["group"][0], "next", r["n"] + 1, "need %.1f ideal %d lane %d big types %d small %.3f" % (r["need"], r["nxt"], r["lane"], r["types"], r["small"]))
for goal in (87, 88, 90):
    t = sum(r["n"] * r["area"] for r in X) / 9e4; last = 0; k = 0
    for r in sorted(X, key=lambda r: r["nxt"]):
        if t >= goal * 1000: break
        t += r["area"] / 9e4; last = r["nxt"]; k += 1
    print("mean", goal, "kits", k, "every sheet up to ideal length", round(last))
