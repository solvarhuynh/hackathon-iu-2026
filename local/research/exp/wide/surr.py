"""surr.py : how well does a plan rating predict the real draft, within a sheet? Files of .cache/surr: plan, mutated, rate, used, 12 features"""
import glob, sys
import numpy as np
F = ["mean", "top", "laid", "miss>.3", "miss>.15", "miss>.06", "miss>.025", "miss tiny", "hole>80", "hole>40", "hole>15", "hole<15"]
S = {}
for f in glob.glob(".cache/surr/*.txt"):
    a = np.array([[float(x) for x in l.split()] for l in open(f) if l.strip()])
    if len(a) < 40: continue
    a = a[(a[:, 3] < 6530) & (a[:, 5] < 6530)]
    if len(a) >= 40: S[f[-14:-4]] = a
print(len(S), "sheets", sum(map(len, S.values())), "drafts")
c = [np.corrcoef(a[:, 2], a[:, 3])[0, 1] for a in S.values()]; print("correlation of rate with the draft, within a sheet: median %.2f  range %.2f..%.2f" % (np.median(c), min(c), max(c)))
print("best by rate is worse than the best draft by %.0f mm on average; std of drafts %.0f" % (np.mean([a[np.argmin(a[:, 2]), 3] - a[:, 3].min() for a in S.values()]), np.mean([a[:, 3].std() for a in S.values()])))
def fit(cols, train, test):
    X = np.concatenate([S[k][:, cols] - S[k][:, cols].mean(0) for k in train]); y = np.concatenate([S[k][:, 3] - S[k][:, 3].mean() for k in train])
    w = np.linalg.solve(X.T @ X + 1e-3 * np.eye(len(cols)), X.T @ y); return w, [np.corrcoef(S[k][:, cols] @ w, S[k][:, 3])[0, 1] for k in test], [S[k][np.argmin(S[k][:, cols] @ w), 3] - S[k][:, 3].min() for k in test]
K = sorted(S)
for name, cols in (("rate", [2]), ("mean top", [4, 5]), ("mean top miss", [4, 5, 7, 8, 9, 10, 11]), ("all", list(range(4, 16)))):
    r = []; g = []
    for h in range(5):
        w, a, b = fit(cols, [k for i, k in enumerate(K) if i % 5 != h], [k for i, k in enumerate(K) if i % 5 == h]); r += a; g += b
    print(f"{name:15s} held-out correlation median {np.median(r):.2f}  best pick loses {np.mean(g):.0f} mm")
w, _, _ = fit(list(range(4, 16)), K, K); print({n: round(float(x), 2) for n, x in zip(F, w)})
print("\nmean over sheets, all plans / the 5 best drafts")
for i, n in enumerate(["rate", "used"] + F): print(f"{n:10s} {np.mean([a[:, 2 + i].mean() for a in S.values()]):8.1f} {np.mean([a[np.argsort(a[:, 3])[:5], 2 + i].mean() for a in S.values()]):8.1f}")
d = [np.corrcoef(a[a[:, 1] == 0, 2], a[a[:, 1] == 0, 3])[0, 1] for a in S.values()]; e = [np.corrcoef(a[a[:, 1] == 1, 2], a[a[:, 1] == 1, 3])[0, 1] for a in S.values()]
print("rate correlation, plans of the planner %.2f, mutated plans %.2f" % (np.median(d), np.median(e)))
