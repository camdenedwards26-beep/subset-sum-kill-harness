import itertools, numpy as np, math, json
def pts(k):
    P=np.array(list(itertools.product([0,1],repeat=2*k)),dtype=np.int64); return P,(P[:,0::2]*P[:,1::2]).sum(1)
def determines(P,Q,W):
    F=P@W; d={}
    for row,q in zip(map(tuple,F),Q):
        if d.setdefault(row,q)!=q: return None
    return len(d)
out={}
print("1) Key step of the proof, checked exhaustively: if some pair-difference subset sums coincide, f fails.")
rng=np.random.default_rng(1); viol=0; tested=0
for k in (4,5,6):
    P,Q=pts(k); m=k//2
    for t in range(3000):
        W=rng.integers(-4,5,size=(2*k,2))
        d=[tuple(W[2*(2*p)+1]-W[2*(2*p+1)+1]) for p in range(m)]   # d_p = v_i - v_j for pair (2p, 2p+1)
        sums=[tuple(np.sum([d[p] for p in S],axis=0)) if S else (0,0) for r in range(m+1) for S in itertools.combinations(range(m),r)]
        dissociated=len(set(sums))==len(sums)
        s=determines(P,Q,W); tested+=1
        if s is not None and not dissociated: viol+=1
        if s is not None and s<2**m: viol+=1
print(f"   {tested} random forms: violations of the lemma = {viol}")
print("2) Explicit upper construction f = sum 3^i (a_i+b_i): determines Q, image size")
for k in range(2,9):
    P,Q=pts(k); W=np.array([[3**(i//2)] for i in range(2*k)]); s=determines(P,Q,W)
    print(f"   k={k}: image {s} (= 3^k = {3**k}); lemma lower bound 2^{k//2} = {2**(k//2)}")
print("3) Threshold version (only need to know 'quadrant is overloaded'), BPHP parameters:")
print("   N holes; overloaded half has m_p=N/2+1 pigeons -> pairs m=(N/2+1)//2; quadrant capacity N/4, threshold tau=N/4+1")
for N in (8,16,32,64,128,256,1024):
    m=(N//2+1)//2; tau=N//4+1; s=max(0,(m-tau+1)//2)
    lb=sum(math.comb(m,j) for j in range(s+1))
    print(f"   N={N:5d}: pairs m={m}, distinct values needed >= {lb}  (compare poly N^3 = {N**3})")
    out[N]=lb
json.dump(out,open('level2_threshold.json','w'))
