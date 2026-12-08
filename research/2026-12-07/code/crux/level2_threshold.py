import math, json
# Gadget: M = N/2+1 pigeons in the overloaded half; quadrant capacity N/4, overload threshold tau = N/4+1.
# Use m pairs (alpha/beta/gamma/delta configs) + R = M-2m pigeons parked in quadrant 11.
# For disjoint pair sets A,B with |A|+|B| = t, choose labels on the other m-t pairs so Q(x') = tau-1, Q(x) = tau-1+t >= tau.
# Feasible iff R <= tau-1 <= R + (m - t). Then any linear state that decides "Q >= tau" must separate all subsets of
# size <= floor(t/2) by subset sum => at least sum_{j<=t//2} C(m, j) distinct values.
out={}
for N in (8,16,32,64,128,256,512,1024):
    M=N//2+1; tau=N//4+1; best=(1,0,0)
    for m in range(1,M//2+1):
        R=M-2*m
        if R>tau-1: continue
        t=min(m, R+m-(tau-1))
        if t<1: continue
        lb=sum(math.comb(m,j) for j in range(t//2+1))
        if lb>best[0]: best=(lb,m,t)
    out[N]=best
    print(f"N={N:5d}: needs >= {best[0]:.3g} distinct states (pairs m={best[1]}, t={best[2]}); log2 = {math.log2(best[0]):.1f}; poly ref log2(N^3) = {3*math.log2(N):.0f}")
json.dump({k:list(v) for k,v in out.items()},open('level2_threshold.json','w'))
