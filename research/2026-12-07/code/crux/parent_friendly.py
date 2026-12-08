import itertools, numpy as np
from ortools.sat.python import cp_model
k=3
P=np.array(list(itertools.product([0,1],repeat=2*k)),dtype=np.int64); s=P[:,0::2]; t=P[:,1::2]
Q1=(s*t).sum(1); Q0=(s*(1-t)).sum(1); Avec=np.array([1 if j%2==0 else 0 for j in range(2*k)])
def cands(Q,C):
    good=Q<=1; bad=Q>=2; out={}
    for w in itertools.product(range(-C,C+1),repeat=2*k):
        if not any(w) or next(x for x in w if x)<0: continue
        v=P@np.array(w); bv=set(v[bad].tolist())
        for c in set(v[good].tolist())-bv:
            K=frozenset(np.nonzero((v==c)&good)[0].tolist()); out.setdefault(K,(np.array(w),c))
    return out
def rational_consistent(w1,c1,w0,c0):
    M=np.vstack([w1,w0,Avec]).astype(float); b=np.array([c1,c0,3.0])
    r1=np.linalg.matrix_rank(M); r2=np.linalg.matrix_rank(np.column_stack([M,b])); return r1==r2
for C in (1,2):
    E1=cands(Q1,C); E0=cands(Q0,C); K1=list(E1); K0=list(E0)
    m=cp_model.CpModel(); x1=[m.NewBoolVar('') for _ in K1]; x0=[m.NewBoolVar('') for _ in K0]
    for g in np.nonzero(Q1<=1)[0]: m.AddBoolOr([x1[j] for j,K in enumerate(K1) if g in K])
    for g in np.nonzero(Q0<=1)[0]: m.AddBoolOr([x0[j] for j,K in enumerate(K0) if g in K])
    bad=0
    for i,K in enumerate(K1):
        for j,L in enumerate(K0):
            if rational_consistent(*E1[K],*E0[L]): m.AddBoolOr([x1[i].Not(),x0[j].Not()]); bad+=1
    m.Minimize(sum(x1)+sum(x0)); so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=200; so.parameters.num_workers=2
    r=so.Solve(m)
    print(f"C={C}: candidates {len(K1)}+{len(K0)}, forbidden pairs {bad}: status {so.StatusName(r)}",
          f"total width {int(so.ObjectiveValue())} (vs 5+5=10 unconstrained)" if r in (cp_model.OPTIMAL,cp_model.FEASIBLE) else "")
    if r in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        for name,K,E,x in (("L1",K1,E1,x1),("L0",K0,E0,x0)):
            for j,Kk in enumerate(K):
                if so.Value(x[j]): w,c=E[Kk]; print("   ",name," + ".join(f"{w[2*i]}s{i}+{w[2*i+1]}t{i}" for i in range(k)),"=",c)
