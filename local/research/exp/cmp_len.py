import json, sys, statistics as st
def load(f):
    d = {}
    for l in open(f):
        if l[0] == "{":
            r = json.loads(l)
            if r.get("log"): d.setdefault(r["file"], []).append((float(r["log"][-1].split()[-1]), r["gain"]))
    return d
D = [load(f) for f in sys.argv[1:]]; K = sorted(set.intersection(*[set(d) for d in D]))
for k in K: print(k[-3:], *("%7.1f%s" % (min(x[0] for x in d[k]), "*" if any(x[1] for x in d[k]) else " ") for d in D), end=" | ")
print(); print("n", len(K), "median", *(round(st.median(min(x[0] for x in d[k]) for k in K), 1) for d in D), "mean", *(round(st.mean(min(x[0] for x in d[k]) for k in K), 1) for d in D), "gain", *(sum(any(x[1] for x in d[k]) for k in K) for d in D))
