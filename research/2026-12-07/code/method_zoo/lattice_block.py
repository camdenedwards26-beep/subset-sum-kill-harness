import random, time, json, math
from concurrent.futures import ThreadPoolExecutor
from bench import planted
import methods
def job(args):
    b,n,k=args; rng=random.Random(9000+n*10+k); a,t=planted(n,n,rng)
    t0=time.perf_counter(); d,w=methods._lattice(a,t,b); return b,n,d=='yes',time.perf_counter()-t0
jobs=[(b,n,k) for n in (48,56,64) for b in (30,40,50,60) for k in range(6)]
res=[]
import multiprocessing as mp
with mp.get_context('fork').Pool(2) as p: res=p.map(job,jobs)
json.dump(res,open('lattice_block.json','w'))
for n in (48,56,64):
    print(f"n={n}: "+"  ".join(f"BKZ{b}: {sum(r[2] for r in res if r[0]==b and r[1]==n)}/6 ({sorted(r[3] for r in res if r[0]==b and r[1]==n)[3]:.1f}s)" for b in (30,40,50,60)))
