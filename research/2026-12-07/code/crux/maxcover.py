"""Max number of allowed points (Q <= tau) on one equation that contains no overloaded point.
Gives a rigorous bounded-coefficient width lower bound: width >= |G| / maxcover."""
import itertools, numpy as np, math, time, sys
def run(k,tau,C,chunk=20000):
    P=np.array(list(itertools.product([0,1],repeat=2*k)),dtype=np.int64); Q=(P[:,0::2]*P[:,1::2]).sum(1)
    G=Q<=tau; B=~G; best=0
    def forms():
        buf=[]
        for w in itertools.product(range(-C,C+1),repeat=2*k):
            if any(w) and next(x for x in w if x)>0:
                buf.append(w)
                if len(buf)==chunk: yield np.array(buf); buf=[]
        if buf: yield np.array(buf)
    for W in forms():
        V=P@W.T
        for f in range(V.shape[1]):
            v=V[:,f]; gv=v[G]; bv=np.unique(v[B])
            vals,cnt=np.unique(gv,return_counts=True)
            ok=~np.isin(vals,bv)
            if ok.any(): best=max(best,int(cnt[ok].max()))
    return int(G.sum()),best
print("tau=0 cap check (is max always 2^k?)")
for k,C in [(1,5),(2,3),(2,4),(3,2),(3,3),(4,1),(4,2)]:
    t=time.time(); g,b=run(k,0,C); print(f"  k={k} C={C}: |G|={g}, max per equation {b}, 2^k={2**k}  ({time.time()-t:.0f}s)",flush=True)
print("middle thresholds (BPHP-relevant tau ~ k/2): bounded-coefficient width lower bound |G|/max")
for k,tau,C in [(4,2,1),(4,2,2),(5,2,1),(6,3,1)]:
    t=time.time(); g,b=run(k,tau,C); print(f"  k={k} tau={tau} C={C}: |G|={g}, max per eq {b}, width >= {math.ceil(g/b)}  ({time.time()-t:.0f}s)",flush=True)
