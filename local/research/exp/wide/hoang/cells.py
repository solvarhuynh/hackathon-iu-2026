import json,random,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
names=[l.split()[0] for l in open("/mnt/d/IU/local/research/exp/wide/openA.txt") if l.strip()]; random.seed(5); names=random.sample(names,int(sys.argv[1])); sec=sys.argv[2]
def go(n):
    ps=json.load(open(f"/mnt/d/IU/data/iu/train/{n}.json"))["pieces"]
    def area(v): return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(v,v[1:]+v[:1])))/2
    ps=sorted(ps,key=lambda p:-p["quantity"]*area(p["vertices"]))
    t=f"{sec} {len(ps)}\n"+"\n".join(str(len(p["vertices"]))+" "+" ".join(f"{x} {y}" for x,y in p["vertices"]) for p in ps)
    return n,[p["quantity"] for p in ps],subprocess.run([sys.argv[3]],input=t,capture_output=True,text=True).stdout
with ThreadPoolExecutor(int(sys.argv[4])) as ex:
    for n,q,o in ex.map(go,names): print("sheet",n,*q); print(o,end="",flush=True)
