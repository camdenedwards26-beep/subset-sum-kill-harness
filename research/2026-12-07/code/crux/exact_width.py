"""Exact minimum width of an R(lin) line equivalent to 'Q <= tau' on k pigeons (2 bits each),
using equations with coefficients in [-C, C] (bounded-coefficient minimum). Exact set cover with CP-SAT.
Also compares with the proved unrestricted lower bound 2(tau+1)."""
import itertools, numpy as np, sys, time, json
from ortools.sat.python import cp_model
def instance(k):
    P=np.array(list(itertools.product([0,1],repeat=2*k)),dtype=np.int64); Q=(P[:,0::2]*P[:,1::2]).sum(1); return P,Q
def columns(k,tau,C):
    P,Q=instance(k); good=np.where(Q<=tau)[0]; gpos={g:j for j,g in enumerate(good)}
    bad=Q>tau; cols=set()
    W=np.array([w for w in itertools.product(range(-C,C+1),repeat=2*k) if any(w) and next(x for x in w if x)>0],dtype=np.int64)
    for s in range(0,len(W),4096):
        V=P@W[s:s+4096].T          # points x forms
        for f in range(V.shape[1]):
            v=V[:,f]; badv=np.unique(v[bad]); gv=v[good]
            ok=~np.isin(gv,badv)
            if not ok.any(): continue
            for c in np.unique(gv[ok]):
                idx=np.nonzero(gv==c)[0]
                cols.add(int(sum(1<<int(i) for i in idx)) if len(idx)<60 else frozenset(idx.tolist()))
    # normalize to python int bitsets
    cols=[c if isinstance(c,int) else sum(1<<i for i in c) for c in cols]
    # remove dominated columns (subset of another)
    cols=sorted(set(cols),key=lambda c:-bin(c).count('1')); keep=[]
    for c in cols:
        if not any((c|d)==d for d in keep[:20000]): keep.append(c)
    return len(good),keep
def min_cover(ng,cols,tl=120):
    m=cp_model.CpModel(); x=[m.NewBoolVar('') for _ in cols]
    for g in range(ng):
        cover=[x[j] for j,c in enumerate(cols) if (c>>g)&1]
        m.AddBoolOr(cover)
    m.Minimize(sum(x)); s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=tl; s.parameters.num_workers=2
    r=s.Solve(m); return int(s.ObjectiveValue()),int(s.BestObjectiveBound()),s.StatusName(r)
res=[]
for k,C in [(2,1),(2,2),(2,3),(3,1),(3,2),(4,1),(4,2),(5,1)]:
    for tau in range(0,k):
        t0=time.time(); ng,cols=columns(k,tau,C); w,lb,st=min_cover(ng,cols)
        line=dict(k=k,C=C,tau=tau,good=ng,cols=len(cols),width=w,bound=lb,status=st,proved_lb=2*(tau+1),secs=round(time.time()-t0,1))
        res.append(line); print(line,flush=True)
json.dump(res,open('exact_width.json','w'),indent=1)
