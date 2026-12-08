import numpy as np, general_reuse as G, shared_splits as S
def refute_both(eqs,nv,cores,exact,stats):
    key=S.canon(eqs)
    if key==('FALSE',): stats['nodes']+=1; return
    if key in exact: stats['hits']+=1; return
    ks=set(key)
    for c in cores:
        if c<=ks: stats['hits']+=1; return
    stats['nodes']+=1
    if not S.rational_ok(list(key),nv): cores.append(G.core_of(key,nv)); exact.add(key); return
    score=[sum(abs(w[j]) for w,_ in key) for j in range(nv)]; j=int(np.argmax(score))
    for val in (0,1):
        refute_both([(tuple(x if i!=j else 0 for i,x in enumerate(w)), c-val*w[j]) for w,c in key],nv,cores,exact,stats)
    exact.add(key)
for k,tau in [(3,1),(4,1),(5,2)]:
    P,Q1,Q0=S.setup(k); nv=2*k; A=tuple(1 if j%2==0 else 0 for j in range(nv))
    L1=S.child_line(P,Q1,tau,k); L0=S.child_line(P,Q0,tau,k)
    systems=[[e1,e0,(A,c)] for e1 in L1 for e0 in L0 for c in range(2*tau+1,k+1)]
    r={};
    for name in ('ind','exact','both'):
        st={'nodes':0,'hits':0}
        if name=='ind':
            for s in systems: S.refute(s,nv,None,st)
        elif name=='exact':
            c=set()
            for s in systems: S.refute(s,nv,c,st)
        else:
            cores=[];ex=set()
            for s in systems: refute_both(s,nv,cores,ex,st)
        r[name]=st['nodes']
    print(f"k={k} tau={tau}: widths {len(L1)},{len(L0)}; {len(systems)} systems; nodes independent {r['ind']}, exact reuse {r['exact']}, exact+core reuse {r['both']}; per system {r['both']/len(systems):.1f}",flush=True)
