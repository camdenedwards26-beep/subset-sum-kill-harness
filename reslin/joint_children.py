"""Round 13: jointly optimized child lines. Objective per child: width + LAMBDA * sum_c (#equations touching slice A=c).
Then the full checked derivation of A <= 2 (round-12 elimination with reuse-aware certificates; local case-split
fallback only if no bound certificate exists). Compared against round 12 (7.30M)."""
import json, time, sys, itertools, numpy as np
from ortools.sat.python import cp_model
import merge_compatible as MC, merge_test as MT
Aval=MT.P@MC.Avec
LAMBDA=int(sys.argv[1]) if len(sys.argv)>1 else 10
def joint_line(h):
    good,out=MC.candidates(h,1); keys=list(out)
    slices={c:set(np.nonzero(good&(Aval==c))[0].tolist()) for c in (3,4,5)}
    touch=[sum(1 for c in (3,4,5) if K & frozenset(slices[c])) for (K,_) in keys]
    mdl=cp_model.CpModel(); x=[mdl.NewBoolVar('') for _ in keys]
    for g in np.nonzero(good)[0]: mdl.AddBoolOr([x[j] for j,(K,_) in enumerate(keys) if g in K])
    mdl.Minimize(sum(x[j]*(1+LAMBDA*touch[j]) for j in range(len(keys))))
    so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=150; so.parameters.num_workers=1; so.parameters.random_seed=0; so.Solve(mdl)
    sel=[j for j in range(len(keys)) if so.Value(x[j])]
    eqs=[out[keys[j]] for j in sel]
    kc={c:sum(1 for j in sel if keys[j][0] & frozenset(slices[c])) for c in (3,4,5)}
    return eqs,kc
if __name__=='__main__':
    t=time.time()
    for h in (2,3):
        eqs,kc=joint_line(h)
        json.dump([[list(w),c] for w,c in eqs],open(f'phiJ_{h}.json','w'))
        print(f"hole {h}: joint line width {len(eqs)}, equations touching slices {kc}  [{time.time()-t:.0f}s]",flush=True)
