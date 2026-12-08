"""Round 14: structured slice lines (no coefficient search). Slice: k pigeons, exactly c with top bit s=1
(inside the parent half), r = k - c outside. Child statement: at most tau inside pigeons have second bit t=1.
Construction: for every r-set R and q <= tau:  sum_{i not in R} t_i + M * sum_{i in R} s_i = q   (M = k+1).
In the slice, sum_{i in R} s_i = 0 iff R is exactly the outside set, so the equation reads Q = q. Width C(k,r)(tau+1).
Checked exhaustively at small k: the line accepts exactly the slice points with Q <= tau."""
import itertools, math
def check(k,c,tau):
    r=k-c; M=k+1; ok=True; eqs=[(R,q) for R in itertools.combinations(range(k),r) for q in range(tau+1)]
    for bits in itertools.product([0,1],repeat=2*k):
        s=bits[0::2]; t=bits[1::2]
        if sum(s)!=c: continue
        Q=sum(si*ti for si,ti in zip(s,t))
        sat=any(sum(t[i] for i in range(k) if i not in R)+M*sum(s[i] for i in R)==q for R,q in eqs)
        if sat!=(Q<=tau): ok=False
    return ok,len(eqs)
print("exhaustive check of the construction (slice points only):")
for k,c,tau in [(3,3,1),(3,2,1),(5,5,1),(5,4,1),(5,3,1),(6,4,2),(7,5,2)]:
    ok,w=check(k,c,tau); print(f"  k={k} c={c} r={k-c} tau={tau}: correct={ok}, width={w}")
print("\nN=4 comparison with searched minima (k=5, tau=1): r=0 -> 2 (min 2), r=1 -> 10 (min 6), r=2 -> 20 (found <=10)")
print("\nwidth at the BPHP-relevant slice (level 1: k = N+1 pigeons, c = N/2+1 inside, tau = N/4):")
for N in (4,8,16,32,64):
    k=N+1; c=N//2+1; r=k-c; tau=N//4
    print(f"  N={N:3d}: r={r:3d}, width C(k,r)(tau+1) = {math.comb(k,r)*(tau+1):,}   (proved floor 2(tau+1) = {2*(tau+1)})")
