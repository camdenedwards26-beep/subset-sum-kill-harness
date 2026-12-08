"""Disjunctive compression test. Can ONE R(lin) line (an OR of integer linear equations) say exactly
'quadrant 11 holds at most tau of these k pigeons' on {0,1}^(2k)? Each equation must contain NO point with Q > tau.
We find valid equations (coefficients in a small range) and greedily cover all Q <= tau points: an UPPER bound on the
width (number of equations) achievable with small coefficients. Also report the trivial bound (one equation per point)."""
import itertools, numpy as np, math, sys
def run(k, tau, coef):
    P=np.array(list(itertools.product([0,1],repeat=2*k)),dtype=np.int64); Q=(P[:,0::2]*P[:,1::2]).sum(1)
    good=np.where(Q<=tau)[0]; bad=Q>tau
    eqs=[]  # list of covered-good-index sets
    for w in itertools.product(range(-coef,coef+1),repeat=2*k):
        w=np.array(w)
        if not w.any() or next(x for x in w if x)<0: continue   # canonical sign
        val=P@w
        badvals=set(val[bad].tolist())
        for c in set(val[good].tolist())-badvals:
            eqs.append(frozenset(np.where((val==c)&(Q<=tau))[0].tolist()))
    # greedy set cover
    unc=set(good.tolist()); width=0; eqs=sorted(set(eqs),key=len,reverse=True)
    while unc:
        best=max(eqs,key=lambda s:len(s&unc)); unc-=best; width+=1
    return len(good), width
for k,tau,coef in [(2,0,3),(2,1,3),(3,1,2),(3,1,3),(4,1,1),(4,2,1),(4,1,2),(5,2,1),(6,3,1)]:
    g,w=run(k,tau,coef)
    print(f"k={k} pigeons, tau={tau}, coeffs in [-{coef},{coef}]: points to cover {g}, greedy width {w}",flush=True)
