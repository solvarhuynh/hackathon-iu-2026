"""Kits won over the released results (eval-1000.csv) and what that means for the mean: python gain.py FILE.jsonl"""
import csv, json, sys, collections
E={r["file"]:r for r in csv.DictReader(open("local/research/results/2026-12-25-mep-lan/eval-1000.csv"))}
total=sum(1 for r in E.values() if r["group"]=="train" and (int(r["n"])+1)*float(r["kit_area_mm2"])/9e4<92)
by=collections.defaultdict(dict)
for l in open(sys.argv[1]): r=json.loads(l); by[r["ver"]][r["file"]]=r
for v,d in by.items():
    up=[f for f,r in d.items() if r["n"]>int(E[f]["n"])]; down=[f for f,r in d.items() if r["n"]<int(E[f]["n"])]
    pp=sum((r["n"]-int(E[f]["n"]))*float(E[f]["kit_area_mm2"]) for f,r in d.items())/9e4
    keep=sum(max(0,r["n"]-int(E[f]["n"]))*float(E[f]["kit_area_mm2"]) for f,r in d.items())/9e4
    print(f"{v}: {len(d)} sheets, up {len(up)}, down {len(down)}, kits {sum(r['n']-int(E[f]['n']) for f,r in d.items()):+d}; estimate for the mean of all sheets {pp/len(d)*total/800:+.3f} points (only gains {keep/len(d)*total/800:+.3f}), invalid {sum(not r['valid'] for r in d.values())}, max {max(r['seconds'] for r in d.values())} s")
    b=collections.defaultdict(list)
    for f,r in d.items(): b[min(92,int(2*(int(E[f]["n"])+1)*float(E[f]["kit_area_mm2"])/9e4)/2)].append(r["n"]>int(E[f]["n"]))
    print("  won by needed density:", " ".join(f"{k}:{sum(x)}/{len(x)}" for k,x in sorted(b.items())))
