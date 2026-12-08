"""Round 13b: multiple interacting threshold lines. For each child h and each c in {3,4,5}: a separate valid line
L_h^(c) = minimal cover of slice A=c + cover of the rest by equations NOT touching slice c. Removing (A=c) uses
L_2^(c), L_3^(c). All lines derived from BPHP axioms (translator, leaf cost), elimination by bound certificates with
reuse-aware selection (round 12); local case-split fallback counted separately. Full proof checked."""
import json, time, itertools, numpy as np
from ortools.sat.python import cp_model
from reslin_syn import check, size, bphp, eq_norm, combine
from builder import Proof
import merge_compatible as MC, merge_test as MT, count_template as CT
import bounds_elim2 as B2, distributed_elim as DE
VARS=MT.VARS; m=MT.m; l=MT.l; Aval=MT.P@MC.Avec
def cover(points, cands, tl=40):
    mdl=cp_model.CpModel(); x=[mdl.NewBoolVar('') for _ in cands]
    for g in points:
        cov=[x[j] for j,(K,_) in enumerate(cands) if g in K]
        if not cov: return None
        mdl.AddBoolOr(cov)
    mdl.Minimize(sum(x)); so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=tl; so.parameters.num_workers=1; so.parameters.random_seed=0; so.Solve(mdl)
    return [cands[j] for j in range(len(cands)) if so.Value(x[j])]
def build_lines():
    lines={}
    for h in (2,3):
        good,out=MC.candidates(h,1); items=[(K,eq) for (K,_),eq in out.items()]
        for c in (3,4,5):
            sl=frozenset(np.nonzero(good&(Aval==c))[0].tolist())
            s1=cover(sl,[(K,e) for K,e in items if K & sl])
            rest=set(np.nonzero(good)[0].tolist())-set().union(*[K for K,_ in s1])
            s2=cover(rest,[(K,e) for K,e in items if not (K & sl) and K & frozenset(rest)])
            lines[(h,c)]=[eq_norm({VARS[j]:w[j] for j in range(len(VARS))},c0) for _,(w,c0) in s1+s2]
            print(f"  L_{h}^({c}): width {len(s1)+len(s2)}, touching slice {len(s1)}",flush=True)
    return lines
if __name__=='__main__':
    t0=time.time(); LN=build_lines(); t_rep=time.time()-t0
    F=list(bphp(m,l)); dom=set(VARS); order=[(i,1) for i in range(m)]+[(i,0) for i in range(m)]
    p=Proof(intern=True); ax=[p.ax(c) for c in F]
    D={k:CT.derive(p,v,ax,order,{}) for k,v in LN.items()}; n0=len(p.steps)
    RC=B2.PrefixRanges(p,False); T=p.range_line([(i,1) for i in range(m)],[1]*m)
    pick=lambda cs: min(cs,key=lambda c:(RC.cost(c[2][0]),c[0]))
    st=dict(ge=0,gf=0,pairs=0,fallback=0)
    for c in (5,4,3):
        g=eq_norm({(i,1):1 for i in range(m)},c); L2,L3=D[(2,c)],D[(3,c)]
        W=L2
        for e in list(p.line(L2)):
            cs=[x for x in B2.certs(g,e,((),0)) if x[1][2]==0 and x[1][0] and x[1][1]]
            if cs: _,(a,b,_),h=pick(cs); W=B2.kill_h(p,p.res(p.front(T,g),p.front(W,e),a,b),h,RC); st['ge']+=1
        U0=L3
        for f in list(p.line(L3)):
            cs=[(k,(a,cc,b),h) for k,(a,b,cc),h in B2.certs(g,((),0),f) if b==0 and a and cc]
            if cs: _,(a,cc,_),h=pick(cs); U0=B2.kill_h(p,p.res(p.front(T,g),p.front(U0,f),a,cc),h,RC); st['gf']+=1
        for e in list(p.line(L2)):
            if e not in p.line(W): continue
            U=U0
            for f in list(p.line(L3)):
                if f not in p.line(U): continue
                st['pairs']+=1; cs=B2.certs(g,e,f)
                if not cs:
                    st['fallback']+=1; U=DE.local_refute(p,[(T,g),(W,e),(U,f)],order,{'leaves':0}); continue
                _,(a,b,cc),h=pick(cs)
                if a==0: X=p.res(p.front(W,e),p.front(U,f),b,cc)
                else:
                    X=None
                    for (L,hh,co) in ((W,e,b),(U,f,cc)):
                        if co==0: continue
                        X=p.res(p.front(T,g),p.front(L,hh),a,co) if X is None else p.res(X,p.front(L,hh),1,co)
                U=B2.kill_h(p,X,p.line(X)[0],RC)
            W=U
        T=W
    goal={eq_norm({(i,1):1 for i in range(m)},c) for c in range(3)}
    assert set(p.line(T))==goal, p.line(T)
    Lines=check(F,p.steps,dom); szl=size(Lines[:n0],0); sz=size(Lines,0)
    print(f"checked OK | child-line derivations (6 lines) size {szl:,} | elimination size {sz-szl:,} | total {sz:,} | "
          f"pairs {st['pairs']} (group kills e {st['ge']}, f {st['gf']}; case-split fallbacks {st['fallback']}) | "
          f"max width {max(len(L) for L in Lines)} | search {t_rep:.0f}s, build+check {time.time()-t0-t_rep:.0f}s")
    print("round 12 best: total 7,296,731, pairs 289")
