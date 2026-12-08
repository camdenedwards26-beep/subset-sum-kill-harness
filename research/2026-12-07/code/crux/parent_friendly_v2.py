"""Parent-friendly children, fixed (ChatGPT round-4 review): keep EVERY distinct normalized equation
(primitive integer vector, positive leading sign), not one representative per Boolean coverage.
Children over (s_i, t_i), k pigeons, capacity tau: L1 exact for Q1 = sum s t <= tau, L0 exact for Q0 = sum s(1-t) <= tau.
Parent: A = sum s = c for every c >= 2 tau + 1 (overloaded half). Requirement: every pair (e1 in L1, e0 in L0) is
rationally inconsistent with A = c. Exact feasibility check over the rationals (fractions), no dedupe shortcuts.
Also reports ChatGPT's claimed lower bound 2^(k - tau - 1) per child."""
import itertools, numpy as np, math, json, sys
from fractions import Fraction
from ortools.sat.python import cp_model
def setup(k):
    P=np.array(list(itertools.product([0,1],repeat=2*k)),dtype=np.int64); s=P[:,0::2]; t=P[:,1::2]
    return P,(s*t).sum(1),(s*(1-t)).sum(1),s.sum(1)
def equations(P,Q,tau,C,k):
    good=Q<=tau; bad=~good; eqs=[]
    for w in itertools.product(range(-C,C+1),repeat=2*k):
        if not any(w) or next(x for x in w if x)<0 or math.gcd(*[abs(x) for x in w if x])!=1: continue
        w=np.array(w); v=P@w; bv=set(v[bad].tolist())
        for c in sorted(set(v[good].tolist())-bv):
            eqs.append((tuple(w.tolist()),int(c),frozenset(np.nonzero((v==c)&good)[0].tolist())))
    return eqs
def rank(rows):
    M=[[Fraction(x) for x in r] for r in rows]; r=0; ncol=len(M[0])
    for col in range(ncol):
        piv=next((i for i in range(r,len(M)) if M[i][col]!=0),None)
        if piv is None: continue
        M[r],M[piv]=M[piv],M[r]
        for i in range(len(M)):
            if i!=r and M[i][col]!=0:
                f=M[i][col]/M[r][col]; M[i]=[a-f*b for a,b in zip(M[i],M[r])]
        r+=1
    return r
def consistent(e1,e0,Avec,c):
    A=[list(e1[0]),list(e0[0]),Avec]; Ab=[list(e1[0])+[e1[1]],list(e0[0])+[e0[1]],Avec+[c]]
    return rank(A)==rank(Ab)
def quot(w,k):  # coordinates modulo span(A): s-differences and t's
    s=[w[2*i] for i in range(k)]; t=[w[2*i+1] for i in range(k)]
    return tuple([s[i]-s[0] for i in range(1,k)]+t)
def direction(q):
    if not any(q): return None
    g=math.gcd(*[abs(x) for x in q if x]); q=tuple(x//g for x in q)
    return q if next(x for x in q if x)>0 else tuple(-x for x in q)
def solve(k,tau,C):
    P,Q1,Q0,Asum=setup(k); Avec=[1 if j%2==0 else 0 for j in range(2*k)]
    E1=equations(P,Q1,tau,C,k); E0=equations(P,Q0,tau,C,k)
    parents=[c for c in range(2*tau+1,k+1)]
    # group by quotient direction (Step A predicts a single shared direction); try every direction, exact ILP inside
    dirs=set(direction(quot(e[0],k)) for e in E1+E0)-{None}; best=None
    for d in dirs:
        S1=[e for e in E1 if direction(quot(e[0],k)) in (None,d)]; S0=[e for e in E0 if direction(quot(e[0],k)) in (None,d)]
        m=cp_model.CpModel(); x1=[m.NewBoolVar('') for _ in S1]; x0=[m.NewBoolVar('') for _ in S0]
        ok=True
        for Qv,S,x in ((Q1,S1,x1),(Q0,S0,x0)):
            for g in np.nonzero(Qv<=tau)[0]:
                cov=[x[j] for j,e in enumerate(S) if g in e[2]]
                if not cov: ok=False; break
                m.AddBoolOr(cov)
        if not ok: continue
        for i,e1 in enumerate(S1):
            for j,e0 in enumerate(S0):
                if any(consistent(e1,e0,Avec,c) for c in parents): m.AddBoolOr([x1[i].Not(),x0[j].Not()])
        m.Minimize(sum(x1)+sum(x0)); so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=60; so.parameters.num_workers=2
        r=so.Solve(m)
        if r in (cp_model.OPTIMAL,cp_model.FEASIBLE):
            w1=sum(so.Value(v) for v in x1); w0=sum(so.Value(v) for v in x0)
            if best is None or w1+w0<best[0]: best=(w1+w0,w1,w0,d,so.StatusName(r))
    # sanity: also check across-direction pairs really are consistent (Step A), sample
    import random; rnd=random.Random(0); viol=0
    nz1=[e for e in E1 if direction(quot(e[0],k))]; nz0=[e for e in E0 if direction(quot(e[0],k))]
    for _ in range(3000):
        e1=rnd.choice(nz1); e0=rnd.choice(nz0)
        if direction(quot(e1[0],k))!=direction(quot(e0[0],k)) and not all(consistent(e1,e0,Avec,c) for c in parents): viol+=1
    return len(E1),len(E0),len(dirs),best,viol
if __name__=='__main__':
  for k,tau,C in [(3,1,1),(3,1,2),(4,1,1),(5,1,1),(5,2,1)]:
    n1,n0,nd,best,viol=solve(k,tau,C)
    print(f"k={k} tau={tau} C={C}: equations {n1}+{n0}, directions {nd}; StepA violations {viol}; "
          f"best parent-friendly {best[:3] if best else 'INFEASIBLE'}{(' '+best[4]) if best else ''}; claimed per-child bound 2^(k-tau-1)={2**(k-tau-1)}",flush=True)
