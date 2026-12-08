import itertools, numpy as np, sys
from ortools.sat.python import cp_model
def solve(k,tau,C):
    P=np.array(list(itertools.product([0,1],repeat=2*k)),dtype=np.int64); Q=(P[:,0::2]*P[:,1::2]).sum(1)
    good=np.where(Q<=tau)[0]; bad=Q>tau; cols={}
    for w in itertools.product(range(-C,C+1),repeat=2*k):
        if not any(w) or next(x for x in w if x)<0: continue
        v=P@np.array(w); badv=set(v[bad].tolist())
        for c in set(v[good].tolist())-badv:
            key=frozenset(np.nonzero((v==c)&(Q<=tau))[0].tolist()); cols.setdefault(key,(w,c))
    keys=list(cols); m=cp_model.CpModel(); x=[m.NewBoolVar('') for _ in keys]
    for g in good: m.AddBoolOr([x[j] for j,K in enumerate(keys) if g in K])
    m.Minimize(sum(x)); s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=200; s.parameters.num_workers=2; r=s.Solve(m)
    print(f"k={k} tau={tau} C={C}: width {int(s.ObjectiveValue())} ({s.StatusName(r)})")
    for j,K in enumerate(keys):
        if s.Value(x[j]):
            w,c=cols[K]; terms=" + ".join(f"{w[2*i]}a{i}+{w[2*i+1]}b{i}" for i in range(k))
            print(f"   {terms} = {c}   covers {len(K)} good pts")
for args in [(2,0,2),(3,0,2),(3,0,3),(4,0,2)]: solve(*args)
