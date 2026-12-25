# ceil.py BIN : relaxed plan length (types from 3.5% of the largest in lanes, smaller ones at 35% of their area) for the 100 open sheets
import json, pathlib, subprocess, sys, os, csv
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "."); from engine import core; from engine.geometry import Problem
W="/mnt/d/IU/local/research/"; E={r["file"]:r for r in csv.DictReader(open(W+"results/2026-12-25-sua-cuc-bo/eval-1000.csv"))}
S=[l.split()[0] for l in open(W+"exp/wide/openA.txt") if l.strip()]
def go(f):
    p=Problem(json.loads(pathlib.Path(f"data/iu/train/{f}.json").read_text())); n=int(E[f]["n"])+1
    r=subprocess.run([str(pathlib.Path.home()/"seam-next/.cache"/sys.argv[1])],input=core.encode(p,40,1.0,4.0,(),5,40.,(),n)[0],capture_output=True,text=True,env={**os.environ,"SEAMNEST_LANE_DEBUG":"1","LPONLY":"2"})
    x=[float(l.split()[1]) for l in r.stderr.splitlines() if l.startswith("relaxed")]; lp=[float(l.split()[1]) for l in r.stderr.splitlines() if l.startswith("LP")]
    return dict(file=f,need=n*p.area/9e4,kit=p.area/9e4,relaxed=min(x[2:4]) if len(x)>3 else None,plan=lp[0] if lp else None)
with ThreadPoolExecutor(12) as ex: R=list(ex.map(go,S))
json.dump(R,open("/mnt/d/IU/.cache/ceil.json","w"))
