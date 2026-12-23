import json,glob,gzip,sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,".")
from engine.geometry import Problem,check,read_placements
def one(f):
    n=f.split("/")[-1].split(".")[0]
    d=json.load(open(f"data/iu/train/{n}.json"))
    s=check(Problem(d),read_placements(gzip.open(f,"rt").read()))
    return n,s
if __name__=="__main__":
    fs=sorted(glob.glob(sys.argv[1]+"/*.json.gz"))
    with ProcessPoolExecutor(12) as ex: R=list(ex.map(one,fs))
    print(R[0][1].keys() if isinstance(R[0][1],dict) else R[0][1])
    json.dump({n:s for n,s in R},open("/tmp/check1k.json","w"),default=str)
