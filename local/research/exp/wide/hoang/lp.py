# lp.py BIN SHEETS "name:ENV=..,..;name:.." [from] : length of the best lane plan (no draft), paired
import json, pathlib, subprocess, sys, os, csv, statistics as st
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "."); from engine import core; from engine.geometry import Problem
b,n,conf=sys.argv[1:4]; lst=sys.argv[4] if len(sys.argv)>4 else "openA.txt"; W="/mnt/d/IU/local/research/"
E={r["file"]:r for r in csv.DictReader(open(W+"results/2026-12-25-sua-cuc-bo/eval-1000.csv"))}
S=[l.split()[0] for l in open(W+"exp/wide/"+lst) if l.strip()][:int(n)]
C=[(c.partition(":")[0],dict(kv.split("=") for kv in c.partition(":")[2].split(",") if kv)) for c in conf.split(";")]
def go(j):
    f,(c,env)=j; p=Problem(json.loads(pathlib.Path(f"data/iu/train/{f}.json").read_text()))
    seed=int(env.get("SEED",5)); r=subprocess.run([str(pathlib.Path.home()/"seam-next/.cache"/b)],input=core.encode(p,40,1.0,4.0,(),seed,float(env.get("SEC",40)),(),int(E[f]["n"])+1)[0],capture_output=True,text=True,env={**os.environ,"SEAMNEST_LANE_DEBUG":"1","LPONLY":"2",**env})
    l=[x.split() for x in r.stderr.splitlines() if x.startswith("LP")]
    x=[float(x.split()[1]) for x in r.stderr.splitlines() if x.startswith('relaxed')]
    return (f,c),([float(l[0][1])]+[int(x) for x in l[0][3::2]] + [min(x[:2]+x[4:6]),min(x)] if l else None)
with ThreadPoolExecutor(12) as ex: R=dict(ex.map(go,[(f,c) for f in S for c in C]))
b0=C[0][0]
for c,_ in C:
    ok=[f for f in S if R[f,c] and R[f,b0] and R[f,c][0]<9000 and R[f,b0][0]<9000]; d=[R[f,c][0]-R[f,b0][0] for f in ok]
    print(f"{c:8s} sheets {len(ok)} LP mean {st.mean(R[f,c][0] for f in ok):.0f}  diff {st.mean(d):+.1f} +- {st.pstdev(d)/len(d)**.5:.1f}  best/worst {min(d):+.0f}/{max(d):+.0f}  relaxed {st.mean(R[f,c][5] for f in ok):.0f} ({st.mean(R[f,c][5]-R[f,b0][5] for f in ok):+.1f})  tied {st.mean(R[f,c][1] for f in ok):.1f} ragged {st.mean(R[f,c][2] for f in ok):.1f} kinds {st.mean(R[f,c][3] for f in ok):.0f}")
