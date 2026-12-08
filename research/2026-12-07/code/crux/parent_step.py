"""Hidden-bottleneck check, smallest real case: half with 2 quadrants of capacity 1 (N=4 holes overall, top half).
3 pigeons with top bit 1 must fit 2 holes. Per pigeon bits (t, l)... here capacity 1 so no low bit: bit t picks the quadrant.
Children: L1 = 'at most 1 pigeon has t=1' and L0 = 'at most 1 pigeon has t=0' as R(lin) lines over (s_i, t_i), relativized to
pigeons with s_i=1 (Q1 = sum s t, Q0 = sum s (1-t)). Parent: A = sum s = 3. Combining syntactically: for each pair of
equations (e1 in L1, e0 in L0), the system {e1, e0, A=3} must be refuted. If it has no RATIONAL solution, one R(lin)
linear combination kills it (cheap). If it has a rational but no 0/1 solution, Boolean case splits are needed (the
potential hidden cost)."""
import itertools, numpy as np, sympy as sp
from ortools.sat.python import cp_model
k=3
P=np.array(list(itertools.product([0,1],repeat=2*k)),dtype=np.int64); s=P[:,0::2]; t=P[:,1::2]
Q1=(s*t).sum(1); Q0=(s*(1-t)).sum(1)
def best_line(Q,C=1):
    good=np.nonzero(Q<=1)[0]; bad=Q>=2; cols={}
    for w in itertools.product(range(-C,C+1),repeat=2*k):
        if not any(w) or next(x for x in w if x)<0: continue
        v=P@np.array(w); bv=set(v[bad].tolist())
        for c in set(v[good].tolist())-bv:
            K=frozenset(np.nonzero((v==c)&(Q<=1))[0].tolist()); cols.setdefault(K,(w,c))
    keys=list(cols); m=cp_model.CpModel(); x=[m.NewBoolVar('') for _ in keys]
    for g in good: m.AddBoolOr([x[j] for j,K in enumerate(keys) if g in K])
    m.Minimize(sum(x)); so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=60; so.Solve(m)
    return [cols[K] for j,K in enumerate(keys) if so.Value(x[j])]
L1=best_line(Q1); L0=best_line(Q0)
print("width L1",len(L1),"width L0",len(L0))
A=(np.array([1 if j%2==0 else 0 for j in range(2*k)]),3)
cheap=0; split=0; trivially_false=0
for (w1,c1) in L1:
    for (w0,c0) in L0:
        M=sp.Matrix([list(w1),list(w0),list(A[0])]); b=sp.Matrix([c1,c0,A[1]])
        rational=M.rank()==M.row_join(b).rank()
        boolean=any((P@np.array(w1)==c1)&(P@np.array(w0)==c0)&(P@A[0]==3))
        assert not boolean
        if rational: split+=1
        else: cheap+=1
print(f"pairs {len(L1)*len(L0)}: refutable by one linear combination {cheap}, need Boolean case splits {split}")
