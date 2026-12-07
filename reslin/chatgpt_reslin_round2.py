from builder import Proof,H_eq
from reslin_syn import *

def mismatch(p,i,j,l,a):
    C=frozenset(((k,b),not bool(a>>b&1)) for k in (i,j) for b in range(l))
    t=p.ax(C)
    for v,pol in sorted(C):
        e=lit_eq((v,pol)); k,b=v
        if e not in p.line(t): continue
        t=p.front(t,e)
        t=p.dedupe(p.res(t,t,2**b,0))
        # expand only this literal, retaining all other disjuncts
        active={eq_norm({v:2**b},2**b*int(pol))}
        for d in range(l):
            if d==b: continue
            nxt=set()
            for z in sorted(active):
                if z not in p.line(t): continue
                t=p.split_on(t,z,(k,d),2**d)
                coeff=dict(z[0]);coeff[k,d]=2**d
                nxt.update(eq_norm(coeff,z[1]+r*2**d) for r in (0,1))
            active=nxt
    goal=[H_eq(k,l,h) for k in (i,j) for h in range(2**l) if h!=a]
    assert set(p.line(t))<=set(goal),(l,a,p.line(t))
    return p._add(goal,('weaken',t))

def test():
    for l in range(1,7):
        p=Proof(); D={(0,b) for b in range(l)};t=p.range_line(sorted(D),[2**b for b in range(l)])
        assert set(p.line(t))=={H_eq(0,l,h) for h in range(2**l)}
        print('A',l,len(p.steps),size(check([],p.steps,D),len(D)),flush=True)
    for l in range(1,6):
        D={(k,b) for k in (0,1) for b in range(l)};F=bphp(2,l)
        for a in range(2**l):
            p=Proof();t=mismatch(p,0,1,l,a); lines=check(F,p.steps,D)
            assert set(lines[t])=={H_eq(k,l,h) for k in (0,1) for h in range(2**l) if h!=a}
            if a==0: print('B',l,len(lines),size(lines,len(D)),flush=True)
        print('B all holes pass',l,flush=True)
    for l in range(1,4):
        N=2**l;D={(k,b) for k in range(N+1) for b in range(l)};xs=sorted(D);p=Proof();t=p.range_line(xs,[2**b for k,b in xs]);lines=check([],p.steps,D)
        S={eq_norm({(k,b):2**b for k,b in xs},h) for h in range((N+1)*(N-1)+1)}
        assert set(lines[t])==S
        print('C range',l,len(lines),size(lines,len(D)),flush=True)
def distinct(p,i,j,l):
    N=2**l
    Ri=p.range_line([(i,b) for b in range(l)],[2**b for b in range(l)])
    clauses=[]
    for a in range(N):
        t=mismatch(p,i,j,l,a)
        r=p.front(Ri,H_eq(i,l,a))
        for h in range(N):
            if h==a: continue
            t=p.front(t,H_eq(j,l,h))
            t=p.dedupe(p.res(t,r,-1,1))
        clauses.append(t)
    D=[combine(H_eq(i,l,d),H_eq(j,l,0),1,-1) for d in range(-(N-1),N) if d]
    t=p._add(p.line(Ri)+D,('weaken',Ri))
    for a,c in enumerate(clauses):
        r=p.front(t,H_eq(i,l,a))
        for h in range(a):
            e=H_eq(i,l,h)
            if e in p.line(c):
                c=p.dedupe(p.simp(p.res(p.front(c,e),r,1,-1)))
        goal=[H_eq(i,l,h) for h in range(a+1,N)]+D
        assert set(p.line(c))<=set(goal)
        t=p._add(goal,('weaken',c))
    return t

def test_distinct():
    for l in range(1,5):
        N=2**l; p=Proof(); F=bphp(2,l);domain={(k,b) for k in (0,1) for b in range(l)}
        t=distinct(p,0,1,l);lines=check(F,p.steps,domain)
        assert set(lines[t])=={combine(H_eq(0,l,d),H_eq(1,l,0),1,-1) for d in range(-(N-1),N) if d}
        print('B distinct',l,len(lines),size(lines,len(domain)),flush=True)

if __name__=='__main__':
    test();test_distinct()
