"""Compare local-repair settings: python pcmp.py FILE.jsonl ; paired by sheet, seed and draft with the first setting."""
import sys, json, collections, math
R = collections.defaultdict(dict)
for l in open(sys.argv[1]):
    r = json.loads(l)
    for t in r.get("log", []):
        w = t.split(); i = w.index("|"); v = dict(used=float(w[3]), steps=int(w[i + 2]), full0=float(w[-5]), full=float(w[-4]), sq0=float(w[-2]), sq=float(w[-1]))
        R[r["conf"]][r["file"], r["seed"], w[1]] = v
o = list(R); order = sorted(o, key=lambda c: c != "base"); b = R[order[0]]
for c in order:
    both = [x for x in b if x in R[c]]; k = [x for x in both if b[x]['sq'] < 6990 and R[c][x]['sq'] < 6990]; m = lambda f: sum(R[c][x][f] for x in k) / len(k); d = [R[c][x]["sq"] - b[x]["sq"] for x in k]; a = sum(d) / len(d); e = math.sqrt(sum((x - a) ** 2 for x in d)) / len(d); g = sum(R[c][x]["full"] - b[x]["full"] for x in k) / len(k)
    print(f"{c:10s} {len(k):4d} drafts ({len(both) - len(k)} without a valid end)  steps {m('steps'):7.0f}  start {m('used'):.0f}  draft {m('full'):.1f} ({g:+.1f})  squeezed before {m('sq0'):.1f} after {m('sq'):.1f}  ({a:+.1f} +- {e:.1f})")
