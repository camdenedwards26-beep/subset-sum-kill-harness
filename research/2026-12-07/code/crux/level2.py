"""Level-2 counting lemma, checked numerically.
CLAIM: let f(x) = sum_i (u_i a_i + v_i b_i) + c, with u_i, v_i in Z^r (any integer linear forms in the two bits
(a_i, b_i) of k pigeons). If f(x) determines Q(x) = #{i : a_i = b_i = 1} (pigeons in quadrant 11) on all of {0,1}^{2k},
then f takes at least 2^floor(k/2) distinct values.
Proof sketch: pair pigeons (i, j). Configs alpha=(11,00), beta=(10,01), gamma=(01,10), delta=(00,11).
Q: alpha=delta=1, beta=gamma=0. Affinity gives f(alpha)-f(beta) = f(gamma)-f(delta) =: d_p = v_i - v_j.
For disjoint pair sets A, B: x = alpha on A, delta on B; x' = beta on A, gamma on B (same elsewhere).
Q(x) - Q(x') = |A| + |B| > 0, but f(x) - f(x') = sum_A d - sum_B d. So all subset sums of {d_p} must differ
(the d_p are dissociated), and x_S = beta on S, alpha elsewhere gives 2^m distinct values of f.
This script (1) searches hard for counterexamples at small k, (2) records the minimum image size found."""
import itertools, random, sys, numpy as np, json
def all_points(k):
    P=np.array(list(itertools.product([0,1],repeat=2*k)),dtype=np.int64)  # columns: a0,b0,a1,b1,...
    Q=(P[:,0::2]*P[:,1::2]).sum(1); return P,Q
def image_if_determines(P,Q,W):
    # W: (2k, r) integer coefficients
    F=P@W; keys={}
    for row,q in zip(map(tuple,F),Q):
        if keys.setdefault(row,q)!=q: return None
    return len(keys)
def search(k,r,iters,B,seed):
    rng=np.random.default_rng(seed); P,Q=all_points(k); best=None
    for t in range(iters):
        W=rng.integers(-B,B+1,size=(2*k,r))
        s=image_if_determines(P,Q,W)
        if s is not None and (best is None or s<best[0]): best=(s,W.tolist())
    # local improvement on best
    if best:
        W=np.array(best[1]); s=best[0]
        for t in range(iters):
            W2=W.copy(); i=rng.integers(2*k); j=rng.integers(r); W2[i,j]+=rng.choice([-1,1])
            s2=image_if_determines(P,Q,W2)
            if s2 is not None and s2<=s: W,s=W2,s2
        best=(s,W.tolist())
    return best
res={}
for k in (2,3,4,5,6,7,8):
    found=[]
    for r in (1,2,3):
        b=search(k,r,4000 if k<=6 else 1500,B=3 if r>1 else 12,seed=k*10+r)
        if b: found.append((b[0],r))
    mn=min(found) if found else None
    bound=2**(k//2)
    res[k]=dict(min_image_found=mn,lemma_bound=bound,ok=(mn is None or mn[0]>=bound))
    print(f"k={k}: smallest image found {mn} (size, dims); lemma says >= {bound}; violation: {not res[k]['ok']}",flush=True)
json.dump(res,open('level2.json','w'),indent=1)
# also: symmetric forms (quadrant lemma) never determine Q, pigeon-specific need exponential; contrast level 1:
P,Q1=None,None
