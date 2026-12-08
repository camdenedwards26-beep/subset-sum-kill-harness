"""Round 13: jointly optimize child lines for merge compatibility.
An equation e (valid for child h: contains no point with >= 2 pigeons in hole h) is GROUP-KILLABLE if for every
c in {3,4,5} some combination a(A=c) + b e (a,b in {-1,1}) is refuted by Boolean bounds. A child line made only of
such equations needs NO pair certificates: elimination costs |Phi2| + |Phi3| certificates instead of |Phi2|*|Phi3|.
Question 1: can each child be covered by group-killable equations alone (coefficients in [-C, C])? Minimal width?
Question 2: if not, minimize width + surviving pairs jointly."""
import itertools, numpy as np, json, time, sys
from ortools.sat.python import cp_model
from reslin_syn import eq_norm, combine
import merge_test as MT
VARS=MT.VARS; m=MT.m; P=MT.P
Avec=np.array([1 if v[1]==1 else 0 for v in VARS])
def killable(w,c0):
    for c in (3,4,5):
        ok=False
        for a,b in itertools.product((-1,1),repeat=2):
            ww=a*Avec+b*np.asarray(w); r=a*c+b*c0
            if ww.any() and not (ww[ww<0].sum()<=r<=ww[ww>0].sum()): ok=True; break
        if not ok: return False
    return True
def candidates(h,C):
    occ=MT.hole_count(h); good=occ<=1; bad=~good; out={}
    for w in itertools.product(range(-C,C+1),repeat=len(VARS)):
        if not any(w) or next(x for x in w if x)<0: continue
        w=np.array(w); val=P@w; bv=set(val[bad].tolist())
        for c0 in sorted(set(val[good].tolist())-bv):
            K=frozenset(np.nonzero((val==c0)&good)[0].tolist())
            k=killable(w,int(c0))
            key=(K,k)
            if key not in out: out[key]=(tuple(w.tolist()),int(c0))
    return good,out
def solve(h,C,killable_only,tl=120):
    good,out=candidates(h,C); keys=[k for k in out if (k[1] or not killable_only)]
    mdl=cp_model.CpModel(); x=[mdl.NewBoolVar('') for _ in keys]
    for g in np.nonzero(good)[0]:
        cov=[x[j] for j,(K,_) in enumerate(keys) if g in K]
        if not cov: return None, 'UNCOVERABLE (some allowed point lies on no killable equation)'
        mdl.AddBoolOr(cov)
    mdl.Minimize(sum(x)); so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=tl; so.parameters.num_workers=1; so.parameters.random_seed=0
    st=so.Solve(mdl)
    if st not in (cp_model.OPTIMAL,cp_model.FEASIBLE): return None, so.StatusName(st)
    sel=[out[keys[j]] for j in range(len(keys)) if so.Value(x[j])]
    nk=sum(1 for j in range(len(keys)) if so.Value(x[j]) and keys[j][1])
    return sel, f"{so.StatusName(st)} width {len(sel)} (killable {nk})"
if __name__=='__main__':
    for C in (1,):
        for h in (2,3):
            t=time.time(); g,out=candidates(h,C)
            nk=sum(1 for k in out if k[1]); print(f"hole {h}, C={C}: candidate equations {len(out)}, group-killable {nk}",flush=True)
            sel,msg=solve(h,C,True); print(f"   killable-only cover: {msg}  [{time.time()-t:.0f}s]",flush=True)
            if sel: json.dump([[list(w),c] for w,c in sel],open(f'phiK_{h}.json','w'))
