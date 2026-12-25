import json,random,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
names=[l.split()[0] for l in open("/mnt/d/IU/local/research/exp/wide/openA.txt") if l.strip()]; random.seed(5); names=random.sample(names,int(sys.argv[1])); sec=sys.argv[2]
def go(n):
    d=json.load(open(f"/mnt/d/IU/data/iu/train/{n}.json")); ps=[p for p in d["pieces"] if "vertices" in p]
    def area(v): return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(v,v[1:]+v[:1])))/2
    ps=sorted(ps,key=lambda p:-p["quantity"]*area(p["vertices"])); big=ps[:4]
    t=f"{sec} {len(big)}\n"+"\n".join(str(len(p["vertices"]))+" "+" ".join(f"{x} {y}" for x,y in p["vertices"]) for p in big)
    return n,[p["quantity"] for p in big],subprocess.run([sys.argv[3]],input=t,capture_output=True,text=True).stdout
with ThreadPoolExecutor(8) as ex:
    for n,q,o in ex.map(go,names): print(n,q); print(o,flush=True)
