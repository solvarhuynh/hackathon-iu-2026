"""plotwaste.py IN.json OUT.png : drafts with the lanes in pale colours and the filled-in pieces in strong ones, waste stays white"""
import json, math, sys
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
res = json.load(open(sys.argv[1])); fig, ax = plt.subplots(len(res), 1, figsize=(24, 6.5 * len(res)))
for a, r in zip(np.atleast_1d(ax), res):
    cm = plt.get_cmap("tab20"); laid = r["laid"]
    for k, (i, t, x, y) in enumerate(r["pieces"]):
        v = np.array(r["shapes"][int(i)], float); c, s = math.cos(t), math.sin(t)
        a.fill(c*v[:, 0]-s*v[:, 1]+x, s*v[:, 0]+c*v[:, 1]+y, fc=cm(2 * (int(i) % 10) + (k < laid)), ec="k", lw=.4)
    a.plot([0, 6000, 6000, 0, 0], [0, 0, 1500, 1500, 0], "r", lw=1); a.set_aspect("equal"); a.set_title(f"{r['file']} target {r['n']} | {r['used']:.0f} mm | {laid} of {len(r['pieces'])} pieces in lanes"); a.set_xlim(-20, 6300); a.set_facecolor("#ffe0e0")
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=60)
