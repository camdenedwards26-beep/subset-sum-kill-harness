import json, math, numpy as np
from multiprocessing import Pool
import arms
best=json.load(open('mode3_ga.json'))['best']
def go(args):
    n,s=args; arms.N=n; arms.CAP=4*2**(n+1); return n,arms.attack((best,s))[0]
if __name__=='__main__':
    with Pool(2) as p: r=p.map(go,[(n,s) for n in (12,14,16,18,20,22) for s in range(4)])
    w={}
    for n,v in r: w[n]=max(w.get(n,0),v)
    for n in sorted(w): print(n, round(math.log2(w[n]),2))
    xs=sorted(w); print("worst-case slope c =",round(np.polyfit(xs,[math.log2(w[n]) for n in xs],1)[0],3))
    json.dump(w,open('worst.json','w'))
