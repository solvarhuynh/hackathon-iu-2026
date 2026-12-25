# marg.py SHEETS SECONDS : how much draft length do the small types cost today? Remove types below a share of the largest one, keep the kit count.
import json, pathlib, subprocess, sys, random
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "."); from engine import core; from engine.geometry import Problem
n, sec = int(sys.argv[1]), float(sys.argv[2]); W="/mnt/d/IU/local/research/"
import csv
E={r["file"]:r for r in csv.DictReader(open(W+"results/2026-12-25-sua-cuc-bo/eval-1000.csv"))}
S=[l.split()[0] for l in open(W+"exp/wide/openA.txt") if l.strip()]; random.seed(11); S=random.sample(S,n)
def area(v): return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(v,v[1:]+v[:1])))/2
def go(job):
    f,cut,seed=job; d=json.loads(pathlib.Path(f"data/iu/train/{f}.json").read_text()); big=max(area(p["vertices"]) for p in d["pieces"]); full=sum(area(p["vertices"])*p["quantity"] for p in d["pieces"])
    d["pieces"]=[p for p in d["pieces"] if area(p["vertices"])>=cut*big]; p=Problem(d); t=int(E[f]["n"])+1
    data,_=core.encode(p,40,1.0,4.0,(),seed,sec,(),t)
    out=subprocess.run([str(core.BIN)],input=data,capture_output=True,text=True).stdout.split()
    return f,cut,seed,int(out[0]),float(out[1]),t*(full-p.area)/1500
C=[0,.05,.1,.2]
with ThreadPoolExecutor(12) as ex: R=list(ex.map(go,[(f,c,s) for f in S for c in C for s in (1,)]))
D={(f,c):(k,u,a) for f,c,s,k,u,a in R}
print("file  full draft | per cut: length saved, area of removed pieces as length (100% dense)")
tot={c:[0,0] for c in C}
for f in S:
    u0=D[f,0][1]; row=[]
    for c in C[1:]:
        k,u,a=D[f,c]; row.append(f"{u0-u:6.0f}/{a:4.0f}{'*' if k else ' '}"); 
        if not k and not D[f,0][0] and u0<6500: tot[c][0]+=u0-u; tot[c][1]+=a
    print(f[-3:],round(u0),*row)
for c in C[1:]: print(c,"saved",round(tot[c][0]),"of area",round(tot[c][1]),"price",round(tot[c][0]/max(1,tot[c][1]),2))
