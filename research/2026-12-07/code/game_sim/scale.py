import random, json, math, statistics as st, time, sys
import numpy as np
from multiprocessing import Pool
from eng import solve, set_weights
from mode3 import gen_rand, gen_narrow, run
G=json.load(open('mode3_ga.json'))
PL={'dfs_desc':dict(order=0,branch=0,ratio=1,memo=0,mod=0,look=1,w=[0]*6),
    'evolved':G['best'],
    'closest_fit':dict(order=3,branch=0,ratio=1,memo=0,mod=0,look=0,w=[0]*6)}
def mitm_work(a,t):
    # Horowitz-Sahni: enumerate both halves' subset sums (work = list sizes), exact answer
    h=len(a)//2
    def sums(v):
        s=np.zeros(1,dtype=object)
        s=np.array([0],dtype=np.int64)
        for x in v: s=np.concatenate([s,s+x])
        return s
    L=np.sort(sums(a[:h])); R=sums(a[h:])
    need=t-R; idx=np.searchsorted(L,need); idx[idx>=len(L)]=len(L)-1
    return int(np.any(L[idx]==need)), len(L)+len(R)
def job(args):
    fam,n,k=args; rng=random.Random(hash((fam,n,k))%2**31)
    a,t=(gen_rand if fam=='rand' else gen_narrow)(n,rng)
    out={'fam':fam,'n':n}
    ans,w=mitm_work(a,t); out['mitm']=w; out['ans']=ans
    for name,g in PL.items():
        r,nodes,_=run(g,a,t,cap=6*10**8)
        if r>=0: assert r==ans, (name,a,t)
        out[name]=nodes if r>=0 else None
    return out
if __name__=='__main__':
    jobs=[(f,n,k) for f in ('rand','narrow') for n in range(16,35,2) for k in range(6)]
    T=time.time()
    with Pool(2) as p: res=p.map(job,jobs,chunksize=1)
    json.dump(res,open('scale.json','w'))
    print("time",round(time.time()-T))
