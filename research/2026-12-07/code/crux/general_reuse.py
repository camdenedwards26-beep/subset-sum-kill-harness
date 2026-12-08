"""Generalized reuse: a contradiction is cached as a minimal core (subset of residual equations that is already
rationally infeasible). Any later residual system containing a cached core closes immediately (one deduction covers
many different equation pairs). Compared with exact-key caching from shared_splits.py on the same child lines."""
import itertools, numpy as np, json, sys
import shared_splits as S
def core_of(key,nv):
    eqs=list(key)
    # greedy shrink to a minimal infeasible subset
    i=0
    while i<len(eqs):
        trial=eqs[:i]+eqs[i+1:]
        if trial and not S.rational_ok(trial,nv): eqs=trial
        else: i+=1
    return frozenset(eqs)
def refute_general(eqs,nv,cores,stats):
    key=S.canon(eqs)
    if key==('FALSE',): stats['nodes']+=1; return
    ks=set(key)
    for c in cores:
        if c<=ks: stats['hits']+=1; return
    stats['nodes']+=1
    if not S.rational_ok(list(key),nv):
        cores.append(core_of(key,nv)); return
    score=[sum(abs(w[j]) for w,_ in key) for j in range(nv)]; j=int(np.argmax(score))
    for val in (0,1):
        sub=[(tuple(x if i!=j else 0 for i,x in enumerate(w)), c-val*w[j]) for w,c in key]
        refute_general(sub,nv,cores,stats)
if __name__=="__main__":
  for k,tau in [(3,1),(4,1),(5,2)]:
     P,Q1,Q0=S.setup(k); nv=2*k; A=tuple(1 if j%2==0 else 0 for j in range(nv))
     L1=S.child_line(P,Q1,tau,k); L0=S.child_line(P,Q0,tau,k)
     systems=[[e1,e0,(A,c)] for e1 in L1 for e0 in L0 for c in range(2*tau+1,k+1)]
     ind={'nodes':0,'hits':0}
     for s in systems: S.refute(s,nv,None,ind)
     ex={'nodes':0,'hits':0}; cache=set()
     for s in systems: S.refute(s,nv,cache,ex)
     ge={'nodes':0,'hits':0}; cores=[]
     for s in systems: refute_general(s,nv,cores,ge)
     print(f"k={k} tau={tau}: {len(systems)} parent systems | independent {ind['nodes']} | exact reuse {ex['nodes']} | generalized reuse {ge['nodes']} nodes, {len(cores)} distinct cores",flush=True)
