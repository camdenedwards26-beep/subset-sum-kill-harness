import json, time, numpy as np
from ortools.sat.python import cp_model
import merge_compatible as MC, merge_test as MT
Aval=MT.P@MC.Avec
def cover(points, cands, tl=60):
    cands=list(cands); mdl=cp_model.CpModel(); x=[mdl.NewBoolVar('') for _ in cands]
    for g in points:
        cov=[x[j] for j,(K,_) in enumerate(cands) if g in K]
        if not cov: return None
        mdl.AddBoolOr(cov)
    mdl.Minimize(sum(x)); so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=tl; so.parameters.num_workers=1; so.parameters.random_seed=0; so.Solve(mdl)
    return [cands[j] for j in range(len(cands)) if so.Value(x[j])]
t=time.time()
for h in (2,3):
    good,out=MC.candidates(h,1); items=[(K,eq) for (K,_),eq in out.items()]
    sl={c:frozenset(np.nonzero(good&(Aval==c))[0].tolist()) for c in (3,4,5)}
    allslice=sl[3]|sl[4]|sl[5]
    chosen=[]
    for c in (5,4,3):      # cover each slice minimally, preferring equations that touch only that slice
        rest=sl[c]-frozenset().union(*[K for K,_ in chosen]) if chosen else sl[c]
        only=[(K,eq) for K,eq in items if K & rest and not (K & (allslice - sl[c]))]
        sel=cover(rest,only) or cover(rest,[(K,eq) for K,eq in items if K & rest])
        chosen+=sel
    rest=set(np.nonzero(good)[0].tolist())-set().union(*[K for K,_ in chosen])
    noslice=[(K,eq) for K,eq in items if not (K & allslice) and K & frozenset(rest)]
    sel=cover(rest,noslice)
    if sel is None: print(f"hole {h}: remaining points cannot be covered by slice-free equations"); continue
    chosen+=sel
    kc={c:sum(1 for K,_ in chosen if K & sl[c]) for c in (3,4,5)}
    json.dump([[list(eq[0]),eq[1]] for K,eq in chosen],open(f'phiJ_{h}.json','w'))
    print(f"hole {h}: width {len(chosen)}; equations touching slices {kc}  [{time.time()-t:.0f}s]",flush=True)
