"""plotdraft.py IN.json OUT.png"""
import json, math, sys
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
res = json.load(open(sys.argv[1])); fig, ax = plt.subplots(len(res), 1, figsize=(20, 5.3 * len(res)))
for a, r in zip(np.atleast_1d(ax), res):
    cm = plt.get_cmap("tab20")
    for i, t, x, y in r["pieces"]:
        i, t, x, y = int(i), float(t), float(x), float(y); v = np.array(r["shapes"][i], float); c, s = math.cos(t), math.sin(t)
        a.fill(c*v[:, 0]-s*v[:, 1]+x, s*v[:, 0]+c*v[:, 1]+y, fc=cm(i % 20), ec="k", lw=.4)
    a.plot([0, 6000, 6000, 0, 0], [0, 0, 1500, 1500, 0], "r", lw=1); a.set_aspect("equal"); a.set_title(f"{r['file']} target {r['n']} need {r['need']:.1f}% | {r['head']} | {len(r['pieces'])} pieces"); a.set_xlim(-20, 6250)
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=60)
