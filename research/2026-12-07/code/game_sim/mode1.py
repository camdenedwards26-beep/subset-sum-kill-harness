import random, json, math, statistics as st, sys
from multiprocessing import Pool
from eng import solve, rand_instance
PLAYERS={'dfs_desc':(0,0,1.0,0,0,1),'dfs_desc_memo':(0,0,1.0,1,0,1),'closest_fit':(3,0,1.0,0,0,0)}
def cell(args):
    n,d,seed=args; bits=max(2,round(n/d))
    if bits>56: return None
    rng=random.Random(seed); out={}
    for name,g in PLAYERS.items():
        ns=[];yes=0;capped=0
        for k in range(15):
            a,t=rand_instance(n,bits,random.Random(seed*1000+k),tau=0.5)
            r,nodes,_=solve(a,t,*g,cap=3*10**7)
            ns.append(nodes); yes+=(r==1); capped+=(r==-1)
        out[name]=dict(med=st.median(ns),yes=yes,capped=capped)
    return dict(n=n,d=d,bits=bits,**out)
jobs=[(n,d,hash((n,d))%10**6) for n in (16,20,24,28,32,36) for d in (0.5,0.75,1.0,1.25,1.5,2.0,3.0)]
with Pool(2) as p: res=[r for r in p.map(cell,jobs) if r]
json.dump(res,open('mode1.json','w'),indent=1)
print("n  d    bits | dfs_desc med(yes/15) | memo med | closest med")
for r in res:
    print(f"{r['n']:2d} {r['d']:4} {r['bits']:3d} | {r['dfs_desc']['med']:>10.0f} ({r['dfs_desc']['yes']:2d}) | {r['dfs_desc_memo']['med']:>10.0f} | {r['closest_fit']['med']:>10.0f} cap{r['closest_fit']['capped']}")
