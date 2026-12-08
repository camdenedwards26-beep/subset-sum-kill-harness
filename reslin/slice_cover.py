"""Minimum number of valid child equations needed to cover the child's allowed points in the slice A = c
(c = 3,4,5). Surviving pairs at threshold c >= k2(c) * k3(c) in the line-by-line elimination architecture."""
import numpy as np, itertools, time
from ortools.sat.python import cp_model
import merge_compatible as MC, merge_test as MT
Aval=MT.P@MC.Avec
for C in (1,2):
    for h in (2,3):
        t=time.time(); good,out=MC.candidates(h,C) if C==1 else (None,None)
        if C==2:
            # C=2 over 10 vars is 5^10/2 ~ 4.9M forms: too many; skip
            print(f"hole {h} C=2: skipped (4.9M forms)"); continue
        res=[]
        for c in (3,4,5):
            pts=set(np.nonzero(good & (Aval==c))[0].tolist())
            keys=[K for (K,_) in out if K & pts]
            keys=list({K & frozenset(pts) for K in keys})
            mdl=cp_model.CpModel(); x=[mdl.NewBoolVar('') for _ in keys]
            for g in pts: mdl.AddBoolOr([x[j] for j,K in enumerate(keys) if g in K])
            mdl.Minimize(sum(x)); so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=60; so.parameters.num_workers=1; so.parameters.random_seed=0
            st=so.Solve(mdl); res.append((c,len(pts),int(so.ObjectiveValue()),int(so.BestObjectiveBound()),so.StatusName(st)))
        print(f"hole {h}, C={C}: "+"; ".join(f"A={c}: {n} pts, min eqs {w} (bound {b}, {s})" for c,n,w,b,s in res)+f"  [{time.time()-t:.0f}s]",flush=True)
