import itertools, numpy as np, time, json, sys
from ortools.sat.python import cp_model
def cols_for(k,tau,C):
    P=np.array(list(itertools.product([0,1],repeat=2*k)),dtype=np.int64); Q=(P[:,0::2]*P[:,1::2]).sum(1)
    G=np.nonzero(Q<=tau)[0]; B=Q>tau; cols=set()
    W=np.array([w for w in itertools.product(range(-C,C+1),repeat=2*k) if any(w) and next(x for x in w if x)>0])
    for s in range(0,len(W),8192):
        V=P@W[s:s+8192].T
        for f in range(V.shape[1]):
            v=V[:,f]; gv=v[G]; bv=np.unique(v[B]); vals=np.unique(gv); vals=vals[~np.isin(vals,bv)]
            for c in vals:
                idx=np.nonzero(gv==c)[0]
                if len(idx)>=4: cols.add(np.packbits(np.isin(np.arange(len(G)),idx)).tobytes())
    return len(G),[np.unpackbits(np.frombuffer(c,dtype=np.uint8))[:len(G)].astype(bool) for c in cols]
def greedy(ng,cols):
    unc=np.ones(ng,bool); M=np.array(cols); w=0
    while unc.any():
        j=int((M&unc).sum(1).argmax()); unc&=~M[j]; w+=1
        if (M&unc).sum()==0 and unc.any(): return None
    return w
def exact(ng,cols,tl):
    m=cp_model.CpModel(); x=[m.NewBoolVar('') for _ in cols]; M=np.array(cols)
    for g in range(ng): m.AddBoolOr([x[j] for j in np.nonzero(M[:,g])[0]])
    m.Minimize(sum(x)); s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=tl; s.parameters.num_workers=2
    r=s.Solve(m); return int(s.ObjectiveValue()),int(s.BestObjectiveBound()),s.StatusName(r)
for k,tau,C,tl in [(3,1,1,60),(4,2,1,120),(5,2,1,150),(6,3,1,150)]:
    t=time.time(); ng,cols=cols_for(k,tau,C)
    # equations covering <4 points dropped from search space; single points are added back as fallback
    for g in range(ng):
        e=np.zeros(ng,bool); e[g]=True; cols.append(e)
    gw=greedy(ng,cols); w,lb,st=exact(ng,cols,tl)
    print(f"k={k} tau={tau} C={C}: allowed pts {ng}, equations {len(cols)}, greedy {gw}, exact best {w} (bound {lb}, {st}), proved floor 2(tau+1)={2*(tau+1)}  [{time.time()-t:.0f}s]",flush=True)
