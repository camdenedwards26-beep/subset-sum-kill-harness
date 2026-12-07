from builder import Proof,H_eq,mismatch,clash
from reslin_syn import check,bphp,size,ProofError

def intersect(p,A,B,coeff):
    # Remove each A-only value using a fresh copy of B.
    S={e for e in p.line(A) if e[0]==coeff}
    U={e for e in p.line(B) if e[0]==coeff}
    T=A
    for e in sorted(S-U):
        V=B
        for f in sorted(U):
            V=clash(p,T,e,V,f)
        # If B has no H equations, its context alone suffices; weaken as needed.
        T=V
    goal=list(dict.fromkeys([e for e in p.line(A)+p.line(B) if e[0]!=coeff or e in S&U]))
    assert set(p.line(T))<=set(goal)
    return p._add(goal,('weaken',T))

def refute(l):
    N=2**l;p=Proof();R=[p.range_line([(i,b) for b in range(l)],[2**b for b in range(l)]) for i in range(N+1)];E={}
    def node(sigma):
        k=len(sigma);T=R[k];coeff=H_eq(k,l,0)[0]
        for h in range(N):
            if h in sigma:
                key=(sigma.index(h),k,h)
                if key not in E:E[key]=mismatch(p,*key[:2],l,h)
                child=E[key]
            else:child=node(sigma+[h])
            T=intersect(p,T,child,coeff)
        goal={H_eq(i,l,h) for i,a in enumerate(sigma) for h in range(N) if h!=a}
        assert set(p.line(T))<=goal
        return T
    root=node([]);assert p.line(root)==[]
    check(bphp(N+1,l),p.steps)
    return len(p.steps),size([L for L,j in p.steps],(N+1)*l)

def intersect_fast(p,A,B,coeff):
    S={e for e in p.line(A) if e[0]==coeff}; U={e for e in p.line(B) if e[0]==coeff}
    T=A
    for e in sorted(S-U):
        V=B
        for f in sorted(U-S):
            V=clash(p,T,e,V,f)
        goal=[z for z in dict.fromkeys(p.line(T)+p.line(B)) if z!=e and (z[0]!=coeff or z in S-{e})]
        assert set(p.line(V))<=set(goal)
        T=p._add(goal,('weaken',V)); S.remove(e)
    goal=list(dict.fromkeys(z for z in p.line(A)+p.line(B) if z[0]!=coeff or z in S&U))
    assert set(p.line(T))<=set(goal)
    return p._add(goal,('weaken',T))

def hall_refute(l):
    from itertools import combinations
    N=2**l;p=Proof(); R=[p.range_line([(i,b) for b in range(l)],[2**b for b in range(l)]) for i in range(N+1)]; E={}; D={frozenset():R[0]}
    for s in range(1,N+1):
        for S0 in combinations(range(N),s):
            S=frozenset(S0); T=R[s]
            for h in S0:
                V=D[S-{h}]
                for i in range(s):
                    key=(i,s,h)
                    if key not in E:E[key]=mismatch(p,i,s,l,h)
                    V=intersect_fast(p,V,E[key],H_eq(i,l,0)[0])
                T=intersect_fast(p,T,V,H_eq(s,l,0)[0])
            goal={H_eq(i,l,h) for i in range(s+1) for h in range(N) if h not in S}
            assert set(p.line(T))==goal,(s,S,set(p.line(T))-goal,goal-set(p.line(T)))
            D[S]=T
        print('hall level',l,s,len(p.steps),flush=True)
    assert not p.line(D[frozenset(range(N))]); check(bphp(N+1,l),p.steps)
    return len(p.steps),size([L for L,j in p.steps],(N+1)*l)


def test_intersection():
    from itertools import combinations
    from random import Random
    from reslin_syn import lit_eq,eq_norm
    rng=Random(51206); tested=0
    for l in (1,2,3,4):
        N=2**l; coeff=H_eq(0,l,0)[0]; domain={(0,b) for b in range(l)}
        for _ in range(25):
            S={h for h in range(N) if rng.randrange(2)}
            U={h for h in range(N) if rng.randrange(2)}
            p=Proof(); R=p.range_line([(0,b) for b in range(l)],[2**b for b in range(l)])
            F=[]
            def exclude(h):
                C=frozenset(((0,b),not bool(h>>b&1)) for b in range(l));F.append(C); t=p.ax(C)
                for v,pol in sorted(C):
                    e=lit_eq((v,pol)); b=v[1]
                    if e not in p.line(t):continue
                    t=p.front(t,e);t=p.dedupe(p.res(t,t,2**b,0));active={eq_norm({v:2**b},2**b*int(pol))}
                    for d in range(l):
                        if d==b:continue
                        nxt=set()
                        for z in sorted(active):
                            if z not in p.line(t):continue
                            t=p.split_on(t,z,(0,d),2**d); c=dict(z[0]);c[0,d]=2**d
                            nxt.update(eq_norm(c,z[1]+r*2**d) for r in (0,1))
                        active=nxt
                assert set(p.line(t))=={H_eq(0,l,a) for a in range(N) if a!=h}
                return t
            def restrict(V):
                t=R
                for h in sorted(set(range(N))-V):
                    if not p.line(t):break
                    t=intersect_fast(p,t,exclude(h),coeff)
                return t
            A=restrict(S); B=restrict(U)
            # Add distinct context equations via weakening; use an existing bit variable
            # with a coefficient different from H's coefficient.
            c1=eq_norm({(0,0):3},0);c2=eq_norm({(0,0):5},5)
            A=p._add(p.line(A)+[c1],('weaken',A));B=p._add(p.line(B)+[c2],('weaken',B))
            goal={H_eq(0,l,h) for h in S&U}|{c1,c2}
            for fn in (intersect,intersect_fast):
                t=fn(p,A,B,coeff);assert set(p.line(t))==goal
                tested+=1
            check(F,p.steps,domain)
    print('intersection checked outputs',tested,flush=True)


def summary_obstruction():
    from itertools import combinations
    for N in (4,8,12):
        k=N//2;sets=list(combinations(range(N),k))
        signatures={tuple(h not in S for h in range(N)) for S in sets}
        assert len(signatures)==len(sets)
        print('distinct exact continuation signatures',N,k,len(signatures),flush=True)
    assert sum((0,3))==sum((1,2)) and 0 in (0,3) and 0 not in (1,2)

if __name__=='__main__':
    import time,sys
    from builder import refute_hole_level
    for l in (1,2):
        p,r=refute_hole_level(l);check(bphp(2**l+1,l),p.steps)
        print('original hole-level',l,len(p.steps),size([L for L,j in p.steps],0),'final width',len(p.line(r)),flush=True)
    try:check([], [([(((),),0)],('bool',0))],domain={0})
    except ProofError:print('RL7 malformed rejected',flush=True)
    else:raise AssertionError('RL7 accepted')
    try:Proof().range_line([0,1],[1])
    except ValueError:print('RL7 range rejected',flush=True)
    else:raise AssertionError('RL7 range accepted')
    test_intersection();summary_obstruction()
    for l in (1,2):
        t=time.monotonic();print('repaired tree',l,refute(l),time.monotonic()-t,flush=True)
    for l in map(int,sys.argv[1:] or ['1','2','3']):
        t=time.monotonic();print('shared Hall proof',l,hall_refute(l),time.monotonic()-t,flush=True)
