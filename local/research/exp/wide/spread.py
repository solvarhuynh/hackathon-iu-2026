"""How well does an early length predict the length after 8 s of repair, between plans of one sheet?"""
import json, sys, numpy as np
C=[]; G=[]; best=[]; T=None
for l in open(sys.argv[1]):
    r=json.loads(l); a=[[float(x) for x in t.split()[1:]] for t in r.get("log",[])]
    n=min((len(x) for x in a),default=0)
    if len(a)<8 or n<8: continue
    a=np.array([x[:n-1]+[x[-1]] for x in a]); e=a[:,-1]
    if e.std()==0: continue
    C.append([np.corrcoef(a[:,k],e)[0,1] if a[:,k].std()>0 else 0 for k in range(1,a.shape[1]-1)]); G.append(a[:,2:].mean(0)-a[:,2].mean())
    # what the best start gives against the best end, and against choosing after some time
    best.append([e[np.argmin(a[:,k])]-e.min() for k in range(1,a.shape[1]-1)]+[e.std(), e[:4].min()-e.min(), e[:8].min()-e.min()])
m=min(map(len,C)); C=np.array([c[:m] for c in C]); print(len(C),"sheets; columns: plan rating, draft, start, then .25 .5 1 2 4 s")
print("correlation with the end", C.mean(0).round(2)); print("mean gain mm", np.array([g[:m+1] for g in G]).mean(0).round(1))
b=np.array([x[:m]+x[-3:] for x in best]).mean(0); print("mm lost when the choice is made by that column", b[:m].round(1)); print("spread of the end %.1f; best of first 4 drafts loses %.1f, of first 8 %.1f against all" % tuple(b[m:]))
