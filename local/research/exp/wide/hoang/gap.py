# gap.py BIN SHEETS SEC : plan length against the drafts that come from it
import json, pathlib, subprocess, sys, os, csv, statistics as st
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "."); from engine import core; from engine.geometry import Problem
b,n,sec=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); W="/mnt/d/IU/local/research/"
E={r["file"]:r for r in csv.DictReader(open(W+"results/2026-12-25-sua-cuc-bo/eval-1000.csv"))}
S=[l.split()[0] for l in open(W+"exp/wide/openA.txt") if l.strip()][:n]
def go(f):
    p=Problem(json.loads(pathlib.Path(f"data/iu/train/{f}.json").read_text()))
    r=subprocess.run([str(pathlib.Path.home()/"seam-next/.cache"/b)],input=core.encode(p,40,1.0,4.0,(),5,sec,(),int(E[f]["n"])+1)[0],capture_output=True,text=True,env={**os.environ,"SEAMNEST_LANE_DEBUG":"1","LPONLY":"1"})
    g=lambda k,i:next((float(l.split()[i]) for l in r.stderr.splitlines() if l.startswith(k)),0)
    rel=[float(l.split()[1]) for l in r.stderr.splitlines() if l.startswith("relaxed")]
    return f[-3:],round(min(rel)),round(g("LP",1)),round(g("floor plans",4)),round(g("start",4)),r.stdout.split()[0],round(float(r.stdout.split()[1])),[l for l in r.stderr.splitlines() if "seam" in l or "tune" in l][:2]
with ThreadPoolExecutor(12) as ex: R=list(ex.map(go,S))
print("sheet relaxed plan floor first-draft solved final")
for x in R: print(*x)
o=[x for x in R if x[3] and x[2]<9000 and x[4]]; print("mean",*[round(st.mean(x[i] for x in o)) for i in (1,2,3,4,6)])
