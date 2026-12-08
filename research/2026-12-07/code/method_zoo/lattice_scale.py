import random, time, json, sys
from concurrent.futures import ThreadPoolExecutor
import runner
from bench import planted
TO=60
def job(args):
    meth,n,k=args; rng=random.Random(7000+n*10+k); a,t=planted(n,n,rng)
    r=runner.run(meth,'heur',a,t,seed=k,timeout=TO); return meth,n,r['dec'],r['secs']
jobs=[(m,n,k) for n in (40,48,56,64,72,80) for m in ('lattice_LLL','lattice_BKZ20','lattice_BKZ30') for k in range(8)]
res=[]
with ThreadPoolExecutor(2) as ex:
    for out in ex.map(job,jobs): res.append(out)
json.dump(res,open('lattice_scale.json','w'))
for m in ('lattice_LLL','lattice_BKZ20','lattice_BKZ30'):
    line=[]
    for n in (40,48,56,64,72,80):
        rs=[r for r in res if r[0]==m and r[1]==n]
        ok=sum(r[2]=='yes' for r in rs); to=sum(r[2]=='timeout' for r in rs)
        sec=sorted(r[3] for r in rs)[len(rs)//2]
        line.append(f"n{n}:{ok}/8 ({sec:.1f}s{',TO'+str(to) if to else ''})")
    print(f"{m:14s} "+"  ".join(line))
