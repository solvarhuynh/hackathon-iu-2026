"""surr3.py : a predictor learned on the drafts of the same sheet, for growing numbers of drafts"""
import numpy as np, xgboost as xgb, warnings
from surr2 import S, K, r
warnings.filterwarnings("ignore")
base = [4, 5, 7, 8, 9, 10, 20, 22, 23, 24, 25]
def poly(a):
    X = a[:, base]; mu, sd = X.mean(0), X.std(0) + 1e-6; Z = (X - mu) / sd; return Z
def quad(Z): i, j = np.triu_indices(Z.shape[1]); return np.concatenate([Z, Z[:, i] * Z[:, j]], 1)
def ridge(X, y, T, lam):
    m = y.mean(); w = np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ (y - m)); return T @ w + m
# general model of the other sheets
gen = {}
cols = base + [2, 11, 21]
for h in range(5):
    tr = [k for i, k in enumerate(K) if i % 5 != h]; m = xgb.XGBRegressor(n_estimators=300, max_depth=4, learning_rate=.05, subsample=.7, colsample_bytree=.7, n_jobs=12)
    m.fit(np.concatenate([S[k][:, cols] - np.r_[S[k][:, cols].mean(0)] for k in tr]), np.concatenate([S[k][:, 16] - S[k][:, 16].mean() for k in tr]))
    for i, k in enumerate(K):
        if i % 5 == h: gen[k] = m.predict(S[k][:, cols] - S[k][:, cols].mean(0))
rng = np.random.default_rng(1); res = {}
for k in K:
    a = S[k]; y = a[:, 16]; ids = np.unique(a[:, 0]); rng.shuffle(ids); test = np.isin(a[:, 0], ids[:len(ids) // 3]); pool = np.where(~test)[0]; rng.shuffle(pool); Z = poly(a); Q = quad(Z)
    res.setdefault("rate", []).append(r(a[test, 2], y[test])); res.setdefault("general trees, centred", []).append(r(gen[k][test], y[test]))
    for n in (30, 60, 120, 1000):
        t = pool[:n]
        res.setdefault(f"ridge {n}", []).append(r(ridge(Z[t], y[t], Z[test], 3), y[test])); res.setdefault(f"quadratic ridge {n}", []).append(r(ridge(Q[t], y[t], Q[test], 30), y[test]))
        m = xgb.XGBRegressor(n_estimators=120, max_depth=3, learning_rate=.08, subsample=.7, colsample_bytree=.7, n_jobs=4); m.fit(a[t][:, cols], y[t]); res.setdefault(f"trees {n}", []).append(r(m.predict(a[test][:, cols]), y[test]))
        res.setdefault(f"general + ridge {n}", []).append(r(ridge(np.c_[Z[t], gen[k][t] / 30], y[t], np.c_[Z[test], gen[k][test] / 30], 3), y[test]))
for n, v in sorted(res.items()): print(f"{n:28s} median correlation {np.nanmedian(v):.2f}  lowest quarter {np.nanpercentile(v, 25):.2f}")
