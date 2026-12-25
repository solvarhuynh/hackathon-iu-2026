"""surr2.py : which cheap features predict the draft of a plan? Rows of .cache/surr: plan, mutated, rate, used, 12 probe features, mean of 4 random fills, 3 zeros, 6 void depths"""
import glob, numpy as np, xgboost as xgb
S = {}
for f in sorted(glob.glob("/mnt/d/IU/.cache/surr/*.txt")):
    a = [[float(x) for x in l.split()] for l in open(f) if l.strip()]; a = np.array([r for r in a if len(r) == 26])
    if len(a) < 40: continue
    a = a[(a[:, 3] < 6530) & (a[:, 16] < 6530)]
    if len(a) >= 60: S[f[-14:-4]] = a
K = list(S); print(len(K), "sheets", sum(map(len, S.values())), "plans")
r = lambda x, y: np.corrcoef(x, y)[0, 1]
print("default fill against the mean of 4 random fills: median correlation %.2f" % np.median([r(S[k][:, 3], S[k][:, 16]) for k in K]))
print("std between plans %.0f" % np.mean([S[k][:, 16].std() for k in K]))
NAMES = {4: "mean", 5: "top", 7: "miss big", 8: "miss .15", 9: "miss .06", 10: "miss .025", 20: "void0", 21: "void20", 22: "void50", 23: "void100", 24: "void160", 25: "void240"}
def report(name, pred):
    c = [r(pred[k], S[k][:, 16]) for k in K]; g = [S[k][np.argsort(pred[k])[:10], 16].mean() - np.sort(S[k][:, 16])[:10].mean() for k in K]
    print(f"{name:34s} correlation {np.median(c):.2f}   ten best picks lose {np.mean(g):.0f} mm")
report("rate", {k: S[k][:, 2] for k in K})
def linear(cols):
    out = {}
    for h in range(5):
        tr = [k for i, k in enumerate(K) if i % 5 != h]; X = np.concatenate([S[k][:, cols] - S[k][:, cols].mean(0) for k in tr]); y = np.concatenate([S[k][:, 16] - S[k][:, 16].mean() for k in tr])
        w = np.linalg.solve(X.T @ X + 10 * np.eye(len(cols)), X.T @ y)
        for i, k in enumerate(K):
            if i % 5 == h: out[k] = S[k][:, cols] @ w
    X = np.concatenate([S[k][:, cols] - S[k][:, cols].mean(0) for k in K]); y = np.concatenate([S[k][:, 16] - S[k][:, 16].mean() for k in K])
    return out, np.linalg.solve(X.T @ X + 10 * np.eye(len(cols)), X.T @ y)
for name, cols in (("front and missing", [4, 5, 7, 8, 9, 10]), ("front, missing, voids", [4, 5, 7, 8, 9, 10, 20, 21, 22, 23, 24, 25]), ("rate and voids", [2, 20, 21, 22, 23, 24, 25])):
    p, w = linear(cols); report("linear: " + name, p); print("   ", {NAMES.get(c, "rate"): round(float(v), 2) for c, v in zip(cols, w)})
cols = [2, 4, 5, 7, 8, 9, 10, 11, 20, 21, 22, 23, 24, 25]; out = {}
for h in range(5):
    tr = [k for i, k in enumerate(K) if i % 5 != h]; m = xgb.XGBRegressor(n_estimators=300, max_depth=4, learning_rate=.05, subsample=.7, colsample_bytree=.7, n_jobs=12)
    m.fit(np.concatenate([S[k][:, cols] for k in tr]), np.concatenate([S[k][:, 16] for k in tr]))
    for i, k in enumerate(K):
        if i % 5 == h: out[k] = m.predict(S[k][:, cols])
report("boosted trees, all features", out)
