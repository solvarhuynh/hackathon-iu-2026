"""Summary of GRIND logs: python gcmp.py FILE.jsonl"""
import json, collections, sys
R=collections.defaultdict(dict)
for l in open(sys.argv[1]):
    r=json.loads(l)
    for t in r.get("log",[]):
        w=t.split(); g=lambda k: float(w[w.index(k)+1])
        R[r["conf"]][r["file"],r["seed"]]=dict(used=g("used"),draft=g("draft"),sq=g("squeezed"),final=g("final"),rounds=g("rounds"),won=g("won"),fits=g("fits"),fit=g("in"),steps=g("steps"),t0=g("t"))
o=sorted(R,key=lambda c:c!="base"); b=R[o[0]]
for c in o:
    k=[x for x in b if x in R[c]]; m=lambda f:sum(R[c][x][f] for x in k)/len(k)
    print(f"{c:9s} {len(k)} used {m('used'):.0f} draft {m('draft'):.0f} squeezed {m('sq'):.1f} at {m('t0'):.0f} s, final {m('final'):.1f} | rounds {m('rounds'):.1f} won {m('won'):.1f} fits {m('fits'):.0f} in {m('fit'):.0f} s, steps {m('steps'):.0f}, under 6001: {sum(R[c][x]['final']<6001 for x in k)}")
