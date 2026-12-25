"""Solved runs per seed, union over seeds, paired against the first setting: python sol.py FILE.jsonl .."""
import json, sys, collections
by=collections.defaultdict(dict)
for f in sys.argv[1:]:
    for l in open(f): r=json.loads(l); by[r["conf"]][r["file"],r["seed"]]=r
o=sorted(by,key=lambda c:c!="base"); b=by[o[0]]
for c in o:
    d=by[c]; S=sorted({s for _,s in d}); k=[x for x in b if x in d]; miss=[x for x in k if not b[x]["ok"] and not d[x]["ok"]]
    print(f"{c:9s} solved {sum(r['ok'] for r in d.values())}/{len(d)} per seed {[sum(r['ok'] for (f,s),r in d.items() if s==q) for q in S]} union {len({f for (f,s),r in d.items() if r['ok']})}  won {sum(d[x]['ok']>b[x]['ok'] for x in k)} lost {sum(d[x]['ok']<b[x]['ok'] for x in k)}  draft {sum(d[x]['used']-b[x]['used'] for x in miss)/max(1,len(miss)):+.1f} on {len(miss)}  errors {sum('err' in r for r in d.values())}")
