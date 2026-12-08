"""Round 11b (ChatGPT's bound certificates): derive A <= 2 from Phi(2), Phi(3) with NO case splits.
A triple {g, e, f} is killed by a combination h = a g + b e + c f (a, b, c in {-1,0,1}) whose rhs lies outside the
0/1 range of its left side. Formally: res steps build h (with context), then h is clashed against the cached
Boolean range line of h's linear form (derived from Boolean axioms only), value by value, and the 0 = d equations
are simplified away. Group kills: certificates using only (g, e) remove e for EVERY f; (g, f) removes f for every e;
(e, f) certificates do not mention g and are cached across c."""
import time, itertools
from reslin_syn import check, size, bphp, eq_norm, lit_eq, combine
from builder import Proof
import merge_test as MT, count_template as CT
VARS=MT.VARS; m=MT.m; l=MT.l
def bounds(eq):
    lo=sum(min(c,0) for _,c in eq[0]); hi=sum(max(c,0) for _,c in eq[0]); return lo,hi
def refuted(eq):
    lo,hi=bounds(eq); return not (lo<=eq[1]<=hi)
def cert(g,e,f):
    """best certificate (fewest equations): returns coefficient tuple (a,b,c) or None"""
    best=None
    for a,b,c in itertools.product((-1,0,1),repeat=3):
        k=(a!=0)+(b!=0)+(c!=0)
        if k==0: continue
        h=combine(combine(g if a else ((),0),e if b else ((),0),a,b),f if c else ((),0),1,c)
        if h[0] and refuted(h) and (best is None or k<best[0]): best=(k,(a,b,c))
    return best[1] if best else None
class RangeCache:
    def __init__(s,p): s.p=p; s.cache={}; s.built=0; s.spans=[]
    def get(s,form):
        if form in s.cache: return s.cache[form]
        p=s.p; vs=list(form); start=len(p.steps)
        (x0,w0)=vs[0]
        B=p.boolax(x0)                                   # [x=0, x=1]
        T=p.res(B,B,w0,0)                                # [w0 x = 0, x = 1]
        T=p.front(T,lit_eq((x0,True))); T=p.dedupe(p.res(T,T,w0,0))   # [w0 x = w0, w0 x = 0]
        for x,c in vs[1:]:
            for e in list(p.line(T)):
                if x not in dict(e[0]) and e in p.line(T): T=p.split_on(T,e,x,c)
        s.cache[form]=T; s.built+=1; s.spans.append((start,len(p.steps))); return T
def kill_h(p,X,h,RC):
    """X has first equation h, whose rhs is outside the Boolean range of its form: derive X minus h."""
    R=RC.get(h[0]); Y=R
    for v in [e for e in p.line(R) if e[0]==h[0]]:
        Y=p.dedupe(p.simp(p.res(p.front(X,h),p.front(Y,v),1,-1)))   # (0 = rhs - v) removed; X's h gone, Y loses v
    return Y
if __name__=='__main__':
    t0=time.time(); F=list(bphp(m,l)); dom=set(VARS); order=[(i,1) for i in range(m)]+[(i,0) for i in range(m)]
    p=Proof(intern=True); ax=[p.ax(c) for c in F]
    L2=CT.derive(p,MT.phi(2),ax,order,{}); L3=CT.derive(p,MT.phi(3),ax,order,{})
    n0=len(p.steps); RC=RangeCache(p)
    RA=p.range_line([(i,1) for i in range(m)],[1]*m); T=RA; st=dict(ge=0,gf=0,ef=0,gef=0,none=0); maxw=0
    ef_cache={}
    for c in (5,4,3):
        g=eq_norm({(i,1):1 for i in range(m)},c)
        if g not in p.line(T): continue
        # group kills with g alone
        W=L2
        for e in list(p.line(L2)):
            cf=cert(g,e,((),0)) if False else None
            for a,b in itertools.product((-1,1),repeat=2):
                h=combine(g,e,a,b)
                if h[0] and refuted(h):
                    X=p.res(p.front(T,g),p.front(W,e),a,b); W=kill_h(p,X,h,RC); st['ge']+=1; break
        U0=L3
        for f in list(p.line(L3)):
            for a,b in itertools.product((-1,1),repeat=2):
                h=combine(g,f,a,b)
                if h[0] and refuted(h):
                    X=p.res(p.front(T,g),p.front(U0,f),a,b); U0=kill_h(p,X,h,RC); st['gf']+=1; break
        for e in list(p.line(L2)):
            if e not in p.line(W): continue
            U=U0
            for f in list(p.line(L3)):
                if f not in p.line(U): continue
                cf=cert(g,e,f)
                if cf is None: st['none']+=1; raise SystemExit('no certificate')
                a,b,cc=cf
                if a==0:          # (e,f) only: independent of g
                    X=p.res(p.front(W,e),p.front(U,f),b,cc); h=p.line(X)[0]; U=kill_h(p,X,h,RC); st['ef']+=1
                else:
                    X=p.front(T,g); parts=[(W,e,b),(U,f,cc)]
                    X=p.res(X,X,a,0) if False else X
                    first=True; acc=None
                    for (L,hh,co) in parts:
                        if co==0: continue
                        if acc is None: acc=p.res(p.front(T,g),p.front(L,hh),a,co)
                        else: acc=p.res(acc,p.front(L,hh),1,co)
                    h=p.line(acc)[0]; assert refuted(h); U=kill_h(p,acc,h,RC); st['gef']+=1
                maxw=max(maxw,len(p.line(U)))
            W=U
        T=W
        print(f"removed A={c}: line {len(p.line(T))} eqs; steps {len(p.steps):,}; {st}; range lines built {RC.built}; {time.time()-t0:.1f}s",flush=True)
    goal={eq_norm({(i,1):1 for i in range(m)},c) for c in range(3)}
    Lines=check(F,p.steps,dom); szl=size(Lines[:n0],0); sz=size(Lines,0)
    print(f"final = (A <= 2): {set(p.line(T))<=goal and len(set(p.line(T)))>0}; extra eqs {len(set(p.line(T))-goal)}")
    rsz=sum(size(Lines[a:b],0) for a,b in RC.spans)
    print(f"widths: derived Phi(2) {len(p.line(L2))}, Phi(3) {len(p.line(L3))}; range-line derivations {sum(b-a for a,b in RC.spans):,} lines, size {rsz:,} ({100*rsz/(sz-szl):.0f}% of elimination)")
    print(f"checked OK | Phi derivations size {szl:,} | elimination {len(Lines)-n0:,} lines size {sz-szl:,} | total {sz:,} | max width {maxw} | {time.time()-t0:.1f}s")
