import parent_friendly_v2 as pf, numpy as np, collections
from ortools.sat.python import cp_model
import itertools
def statuses(k,tau,C):
    P,Q1,Q0,_=pf.setup(k); Avec=[1 if j%2==0 else 0 for j in range(2*k)]
    E1=pf.equations(P,Q1,tau,C,k); E0=pf.equations(P,Q0,tau,C,k); parents=list(range(2*tau+1,k+1))
    dirs=set(pf.direction(pf.quot(e[0],k)) for e in E1+E0)-{None}; cnt=collections.Counter()
    for d in dirs:
        S1=[e for e in E1 if pf.direction(pf.quot(e[0],k)) in (None,d)]; S0=[e for e in E0 if pf.direction(pf.quot(e[0],k)) in (None,d)]
        cover_ok=all(any(g in e[2] for e in S) for Qv,S in ((Q1,S1),(Q0,S0)) for g in np.nonzero(Qv<=tau)[0])
        if not cover_ok: cnt['cannot even cover (one direction too weak)']+=1; continue
        m=cp_model.CpModel(); x1=[m.NewBoolVar('') for _ in S1]; x0=[m.NewBoolVar('') for _ in S0]
        for Qv,S,x in ((Q1,S1,x1),(Q0,S0,x0)):
            for g in np.nonzero(Qv<=tau)[0]: m.AddBoolOr([x[j] for j,e in enumerate(S) if g in e[2]])
        for i,e1 in enumerate(S1):
            for j,e0 in enumerate(S0):
                if any(pf.consistent(e1,e0,Avec,c) for c in parents): m.AddBoolOr([x1[i].Not(),x0[j].Not()])
        so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=60; cnt[so.StatusName(so.Solve(m))]+=1
    return cnt
for args in [(3,1,1),(3,1,2)]: print(args,dict(statuses(*args)),flush=True)
