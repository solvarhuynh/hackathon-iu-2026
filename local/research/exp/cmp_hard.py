import json,csv,glob,sys
hard=open('.cache/hard19.txt').read().strip().split(',')
def load(p):
    d={}
    for l in open(p):
        if l.startswith('{'):
            r=json.loads(l); d[r['file']]=r
    return d
logs={p.split('hard-s')[1][:-4]:load(p) for p in sorted(glob.glob('.cache/hard-s*.log'))}
arch={}
import subprocess
p=subprocess.run(['bash','-lc','find . -name "grid-110.csv" -not -path "./node_modules/*" | head -1'],capture_output=True,text=True).stdout.strip()
for r in csv.DictReader(open(p)): arch[r.get('file') or r.get('name')]=r
print(p, list(next(iter(arch.values())).keys()))
for f in hard:
    a=arch.get(f) or arch.get(f+'.json')
    row=[f, 'arch', a and (a.get('n') or a.get('kits') or a.get('sets'))]
    for k,v in logs.items(): row+= [k, v.get(f,{}).get('n')]
    print(*row)
