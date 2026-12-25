"""Paired table of bench.py rows: ok per sheet and per configuration."""
import json, sys, collections
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
conf = list(dict.fromkeys(r["conf"] for r in rows))
by = collections.defaultdict(dict)
for r in rows: by[r["file"], r["seed"]][r["conf"]] = r
print(f"{'conf':10s} ok  runs sheets  err  draft(mean over keys missed by all)")
common = [k for k, v in by.items() if len(v) == len(conf) and not any(x["ok"] for x in v.values()) and all(x["used"] and x["used"] < 1e6 for x in v.values())]
for c in conf:
    a = [r for r in rows if r["conf"] == c]
    m = [by[k][c]["used"] for k in common]
    print(f"{c:10s} {sum(r['ok'] for r in a):3d} {len(a):4d} {len({r['file'] for r in a if r['ok']}):4d} {sum('err' in r for r in a):4d}   {sum(m)/max(1,len(m)):.1f} ({len(m)})  evals {sum(r['evals'] or 0 for r in a)/len(a):.0f}")
if "-v" in sys.argv: pass
print("solved:", {c: sorted({r["file"][4:] for r in rows if r["conf"] == c and r["ok"]}) for c in conf})
