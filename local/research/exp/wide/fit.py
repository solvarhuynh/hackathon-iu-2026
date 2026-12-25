import sys, numpy as np
R = {}
for l in open("run/laid.txt"):
    q = l.split()
    if len(q) != 10 or q[1] != "LAID": continue
    try: v = list(map(float, q[3:]))
    except ValueError: continue
    if v[-1] < 6500: R.setdefault(q[0], []).append(v)
A = []; y = []; g = []
for f, v in R.items():
    v = np.array(v)
    if len(v) < 15: continue
    top, mean, laid, a, b, c, used = v.T; void = mean - laid
    A.append(np.c_[mean, top - mean, a, b, c, void]); y.append(used); g += [f] * len(v)
X = np.concatenate(A); Y = np.concatenate(y); g = np.array(g); print(len(Y), "drafts", len(R), "sheets")
# within-sheet regression: total area is constant per sheet, so drop the small-piece column
def within(M): return M - np.array([M[g == h].mean(0) for h in np.unique(g)])[np.searchsorted(np.unique(g), g)]
names = ["mean", "top-mean", "large", "middle", "small", "void"]
for cols in ([0, 1, 2, 3, 4], [0, 1, 2, 3, 4, 5]):
    M = within(X[:, cols]); t = within(Y[:, None])[:, 0]; w, *_ = np.linalg.lstsq(M, t, rcond=None); e = t - M @ w
    print({names[c]: round(float(k), 2) for c, k in zip(cols, w)}, "sd %.1f -> %.1f" % (t.std(), e.std()))
for name, w in dict(v0=[1, .6, 1.5, 1.2, 0]).items():
    e = within(Y[:, None])[:, 0]; z = within((X[:, :5] @ np.array(w))[:, None])[:, 0]; print(name, "corr", np.corrcoef(e, z)[0, 1])
