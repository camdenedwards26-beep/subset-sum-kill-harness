import random, time, json, sys
import multiprocessing as mp
from bench import planted
import methods
def _c(q,a,t,b): q.put(methods._lattice(a,t,b)[0]=='yes')
def run(a,t,b,to=60):
    q=mp.get_context('fork').Queue(); p=mp.get_context('fork').Process(target=_c,args=(q,a,t,b)); p.start(); t0=time.time()
    try: ok=q.get(timeout=to)
    except Exception: p.kill(); return None,to
    p.join(); return ok,time.time()-t0
for n in (48,56,64):
    for b in (30,36,42,48):
        oks=[];ts=[]
        for k in range(4):
            a,t=planted(n,n,random.Random(9000+n*10+k)); ok,s=run(a,t,b); oks.append(ok); ts.append(s)
        print(f"n={n} BKZ{b}: found {sum(1 for o in oks if o)}/4, timeouts {sum(o is None for o in oks)}, median {sorted(ts)[2]:.1f}s",flush=True)
