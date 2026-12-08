"""Shared case-split cache for the parent step.
Children: exact lines L1 (Q1 = sum s t <= tau) and L0 (Q0 = sum s(1-t) <= tau) over (s_i, t_i), k pigeons.
Parent: refute {e1, e0, A = c} for every pair (e1 in L1, e0 in L0) and every c >= 2 tau + 1.
Each system is refuted by DPLL over 0/1 variables: a node closes when the remaining linear system has no RATIONAL
solution (one R(lin) linear-combination step). Count nodes per pair independently vs with one GLOBAL cache keyed by the
canonical residual system (shared sub-refutations)."""
import itertools, numpy as np, math, sys, json
from fractions import Fraction
from ortools.sat.python import cp_model
def setup(k):
    P=np.array(list(itertools.product([0,1],repeat=2*k)),dtype=np.int64); s=P[:,0::2]; t=P[:,1::2]
    return P,(s*t).sum(1),(s*(1-t)).sum(1)
def child_line(P,Q,tau,k,C=1,tl=60):
    good=Q<=tau; bad=~good; cols={}
    for w in itertools.product(range(-C,C+1),repeat=2*k):
        if not any(w) or next(x for x in w if x)<0: continue
        v=P@np.array(w); bv=set(v[bad].tolist())
        for c in set(v[good].tolist())-bv:
            K=frozenset(np.nonzero((v==c)&good)[0].tolist())
            if K not in cols: cols[K]=(tuple(w),int(c))
    keys=list(cols); m=cp_model.CpModel(); x=[m.NewBoolVar('') for _ in keys]
    for g in np.nonzero(good)[0]: m.AddBoolOr([x[j] for j,K in enumerate(keys) if g in K])
    m.Minimize(sum(x)); so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=tl; so.parameters.num_workers=2; so.Solve(m)
    return [cols[K] for j,K in enumerate(keys) if so.Value(x[j])]
def rational_ok(eqs,nv):
    if not eqs: return True
    M=[[Fraction(x) for x in w]+[Fraction(c)] for w,c in eqs]; r=0
    for col in range(nv+1):
        piv=next((i for i in range(r,len(M)) if M[i][col]!=0),None)
        if piv is None: continue
        if col==nv: return False          # 0 = nonzero row
        M[r],M[piv]=M[piv],M[r]
        for i in range(len(M)):
            if i!=r and M[i][col]!=0:
                f=M[i][col]/M[r][col]; M[i]=[a-f*b for a,b in zip(M[i],M[r])]
        r+=1
    return True
def canon(eqs):
    out=set()
    for w,c in eqs:
        if not any(w):
            if c!=0: return ('FALSE',)
            continue
        g=math.gcd(*[abs(x) for x in w if x]+[abs(c)]); w=tuple(x//g for x in w); c//=g
        if next(x for x in w if x)<0: w=tuple(-x for x in w); c=-c
        out.add((w,c))
    return tuple(sorted(out))
def refute(eqs,nv,cache,stats):
    key=canon(eqs)
    if key==('FALSE',): stats['nodes']+=1; return
    if cache is not None and key in cache: stats['hits']+=1; return
    stats['nodes']+=1
    if not rational_ok(list(key),nv): 
        if cache is not None: cache.add(key)
        return
    # branch on the variable with the largest total |coefficient|
    score=[sum(abs(w[j]) for w,_ in key) for j in range(nv)]; j=int(np.argmax(score))
    assert score[j]>0
    for val in (0,1):
        sub=[(tuple(x if i!=j else 0 for i,x in enumerate(w)), c-val*w[j]) for w,c in key]
        refute(sub,nv,cache,stats)
    if cache is not None: cache.add(key)
def run(k,tau):
    P,Q1,Q0=setup(k); nv=2*k; A=tuple(1 if j%2==0 else 0 for j in range(nv))
    L1=child_line(P,Q1,tau,k); L0=child_line(P,Q0,tau,k)
    systems=[[e1,e0,(A,c)] for e1 in L1 for e0 in L0 for c in range(2*tau+1,k+1)]
    ind={'nodes':0,'hits':0}
    for S in systems: refute(S,nv,None,ind)
    sh={'nodes':0,'hits':0}; cache=set()
    for S in systems: refute(S,nv,cache,sh)
    cheap=sum(1 for S in systems if not rational_ok(S,nv))
    return dict(k=k,tau=tau,width=(len(L1),len(L0)),systems=len(systems),one_step=cheap,
                nodes_independent=ind['nodes'],nodes_shared=sh['nodes'],cache_hits=sh['hits'],distinct_subproofs=len(cache))
if __name__=="__main__":
  res=[]
  for k,tau in [(3,1),(4,1),(5,2),(5,1),(6,2)]:
    r=run(k,tau); res.append(r); print(r,flush=True)
  json.dump(res,open('shared_splits.json','w'),indent=1)
