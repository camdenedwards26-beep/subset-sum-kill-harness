"""Sum-bound route. Fact used: N+1 distinct values in [0,N-1] would need sum >= N(N+1)/2 and <= (N+1)(N-2)/2 (contradiction).
Question: can the contradiction be assembled from facts about GROUPS of g pigeons (each group's sum bounds, or ANY
linear inequality valid for every distinct assignment of that group), combined linearly?
Test: LP with every group's exact sum bounds; and the stronger check that the all-equal point (N-1)/2 lies in every
group's convex hull (average over all injective assignments) -> then no linear combination of group facts refutes."""
import itertools, math, numpy as np
from scipy.optimize import linprog
def lp_feasible(N,g):
    m=N+1; A=[];b=[]
    for G in itertools.combinations(range(m),g):
        row=np.zeros(m); row[list(G)]=1
        A.append(-row); b.append(-math.comb(g,2))             # sum >= C(g,2)
        A.append(row);  b.append(g*(2*N-1-g)/2)               # sum <= sum of top g values
    r=linprog(np.zeros(m),A_ub=np.array(A),b_ub=np.array(b),bounds=[(0,N-1)]*m,method='highs')
    return r.status==0
def uniform_in_hull(N,g):
    # average of all injective maps G -> [0,N-1] gives each coordinate (N-1)/2 exactly
    if g>N: return False
    tot=np.zeros(g); cnt=0
    for vals in itertools.permutations(range(N),g): tot+=vals; cnt+=1
    return np.allclose(tot/cnt,(N-1)/2)
for N in (2,4,8):
    row=[]
    for g in range(2,N+2):
        f=lp_feasible(N,g); u=uniform_in_hull(N,g) if N<=4 or g<=4 else (g<=N)
        row.append(f"g={g}:{'no contradiction' if f else 'CONTRADICTION'}")
    print(f"N={N}: "+", ".join(row))
print("uniform point in every group's hull for g<=N (N=4 exhaustive):",all(uniform_in_hull(4,g) for g in range(1,5)))
