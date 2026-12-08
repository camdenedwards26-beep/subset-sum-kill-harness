"""For g = (A = c), c = 3,4,5, and each e in Phi(2), f in Phi(3): how can {g, e, f} be refuted?
  alone_e : {g, e} already rationally inconsistent (kills e for every f, one combination)
  alone_f : {g, f} rationally inconsistent
  linear  : {g, e, f} rationally inconsistent (one 3-way linear combination)
  boolean : rationally consistent but no 0/1 solution (needs case splits)
  sat     : has a 0/1 solution (cannot happen: would mean Phi(2) & Phi(3) allow A >= 3)"""
import numpy as np, itertools
from fractions import Fraction
import merge_test as MT
from reslin_syn import eq_norm
VARS=MT.VARS; m=MT.m
phis={h:MT.phi(h) for h in (2,3)}
def vec(e):
    w=[0]*len(VARS)
    for v,c in e[0]: w[VARS.index(v)]=c
    return w,e[1]
def rat_consistent(eqs):
    M=[[Fraction(x) for x in w]+[Fraction(r)] for w,r in map(vec,eqs)]; r=0; n=len(VARS)
    for col in range(n+1):
        piv=next((i for i in range(r,len(M)) if M[i][col]!=0),None)
        if piv is None: continue
        if col==n: return False
        M[r],M[piv]=M[piv],M[r]
        for i in range(len(M)):
            if i!=r and M[i][col]!=0:
                f=M[i][col]/M[r][col]; M[i]=[a-f*b for a,b in zip(M[i],M[r])]
        r+=1
    return True
P=MT.P
def bool_sat(eqs):
    ok=np.ones(len(P),bool)
    for e in eqs:
        w,r=vec(e); ok&=(P@np.array(w))==r
    return ok.any()
tot={}
for c in (3,4,5):
    g=eq_norm({(i,1):1 for i in range(m)},c); cnt=dict(alone_e=0,alone_f=0,linear=0,boolean=0,sat=0)
    ae={e for e in phis[2] if not rat_consistent([g,e])}; af={f for f in phis[3] if not rat_consistent([g,f])}
    for e in phis[2]:
        for f in phis[3]:
            if e in ae: cnt['alone_e']+=1
            elif f in af: cnt['alone_f']+=1
            elif not rat_consistent([g,e,f]): cnt['linear']+=1
            elif not bool_sat([g,e,f]): cnt['boolean']+=1
            else: cnt['sat']+=1
    print(f"A={c}: e killed alone {len(ae)}/{len(phis[2])}, f killed alone {len(af)}/{len(phis[3])}; triples:",cnt,flush=True)
