"""Round 11: derive  A <= 2  (OR_{c=0..2} A = c)  from Phi(2), Phi(3) by conditional elimination, never building
their Cartesian product as a line.
  R_A = range line of A (Boolean axioms only).  For g = (A=c), c = 5,4,3: remove g.
  Removing g: W := Phi(2). For each e in W: U := Phi(3); for each f in U: locally refute the triple {g, e, f}
  (case splits only on that triple's variables; other disjuncts ride along as context), which removes f from U.
  When U is exhausted, e is removed from W. When W is exhausted, g is gone.
Lines carry context but never more than |R_A| + |Phi2| + |Phi3| + (split literals) equations.
Phi(2), Phi(3) are derived from the BPHP axioms by the round-9 translator (leaf cost, reported separately).
Proof(intern=True): identical lines are derived once and shared (shared intermediate deductions)."""
import time, sys, numpy as np
from reslin_syn import check, size, bphp, eq_norm, lit_eq, combine
from builder import Proof
import merge_test as MT, count_template as CT
VARS=MT.VARS; m=MT.m; l=MT.l
def ev(e,rho):
    t=0
    for v,c in e[0]:
        if v not in rho: return None
        t+=c*rho[v]
    return t==e[1]
def local_refute(p, heads, order, stats):
    """heads: list of (line index, head equation). Derive the union of the lines' other equations (context)
    by DPLL on the heads' variables: leaf = some head equation fully assigned and false; it is removed with
    Boolean axioms, leaving context OR not-rho. Internal nodes resolve x=1 against x=0."""
    vs=[v for v in order if any(v in dict(h[0]) for _,h in heads)]
    def node(rho_items):
        rho=dict(rho_items)
        for L,h in heads:
            if ev(h,rho) is False:
                t=p.front(L,h)
                for v,c in h[0]:
                    B=p.front(p.boolax(v),lit_eq((v,bool(rho[v]))))
                    t=p.res(t,B,1,-c)
                stats['leaves']+=1
                return p.dedupe(p.simp(t))
        x=next(v for v in vs if v not in rho)
        c0=node(rho_items+((x,0),)); c1=node(rho_items+((x,1),))
        e1,e0=lit_eq((x,True)),lit_eq((x,False))
        if e1 not in p.line(c0): return c0
        if e0 not in p.line(c1): return c1
        return p.dedupe(p.simp(p.res(p.front(c0,e1),p.front(c1,e0),1,-1)))
    return node(())
if __name__=='__main__':
    t0=time.time(); F=list(bphp(m,l)); dom=set(VARS); order=[(i,1) for i in range(m)]+[(i,0) for i in range(m)]
    p=Proof(intern=True); ax=[p.ax(c) for c in F]
    L2=CT.derive(p,MT.phi(2),ax,order,{}); L3=CT.derive(p,MT.phi(3),ax,order,{})
    n_leafproof=len(p.steps); t_leaf=time.time()-t0
    RA=p.range_line([(i,1) for i in range(m)],[1]*m)
    stats={'leaves':0}; T=RA; maxw=0
    for c in (5,4,3):
        g=eq_norm({(i,1):1 for i in range(m)},c)
        if g not in p.line(T): continue
        W=L2
        for e in list(p.line(L2)):
            if e not in p.line(W): continue
            U=L3
            for f in list(p.line(L3)):
                if f not in p.line(U): continue
                U=local_refute(p,[(T,g),(W,e),(U,f)],order,stats)
                maxw=max(maxw,len(p.line(U)))
            W=U
        T=W
        print(f"removed A={c}: current line {len(p.line(T))} equations; steps so far {len(p.steps):,}; max width {maxw}; {time.time()-t0:.0f}s",flush=True)
    goal={eq_norm({(i,1):1 for i in range(m)},c) for c in range(3)}
    final=set(p.line(T)); t_total=time.time()-t0
    Lines=check(F,p.steps,dom)
    print(f"final line ⊆ (A <= 2): {final<=goal} (equations {sorted(e[1] for e in final if e[0]==next(iter(goal))[0])}, extra {len(final-goal)})")
    sz_leaf=size(Lines[:n_leafproof],0); sz_all=size(Lines,0)
    print(f"checked: OK | Phi derivations {n_leafproof:,} lines size {sz_leaf:,} | elimination {len(Lines)-n_leafproof:,} lines size {sz_all-sz_leaf:,} | total size {sz_all:,} | max width {maxw} | local leaves {stats['leaves']:,} | interned reuse {p.reused:,} | {t_total:.0f}s")
