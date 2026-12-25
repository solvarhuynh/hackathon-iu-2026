"""Effort in the exact squeeze: python sqz.py FILE.jsonl name,name,.. (one name per way, the first is the reference)"""
import json, sys, collections, numpy as np
names=sys.argv[2].split(","); R=collections.defaultdict(dict); S=collections.defaultdict(list)
for l in open(sys.argv[1]):
    r=json.loads(l)
    for t in r.get("log",[]):
        a,_,b=t.partition("|"); w=[float(x) for x in a.split()[1:]]
        if len(w)==2+2*len(names): R[r["conf"]][r["file"],w[0]]=w[1:]
        if b: S[r["conf"]].append([float(x) for x in b.split()])
for c in sorted(R,key=lambda c:c!="base"):
    A=np.array(list(R[c].values())); ok=(A[:,1::2]<6990).all(1); B=A[ok]; print(f"{c}: {len(A)} drafts, {ok.sum()} with a valid end for all, draft {B[:,0].mean():.0f}")
    for i,n in enumerate(names):
        d=B[:,1+2*i]-B[:,1]; print(f"  {n:10s} against draft {(B[:,1+2*i]-B[:,0]).mean():+.1f}  against {names[0]} {d.mean():+.1f} +- {d.std()/len(d)**.5:.1f}  fails {(A[:,1+2*i]>6990).sum()}  time {A[:,2+2*i].mean():.1f} s")
    if S[c]: s=np.array(S[c]).sum(0); print("  steps %d won %.3f whole %d  ms per step: local %.1f maps %.1f, ms per whole %.1f" % (s[0], s[1]/s[0], s[2], 1e3*s[3]/s[0], 1e3*s[5]/s[0], 1e3*s[4]/max(1,s[2])))
