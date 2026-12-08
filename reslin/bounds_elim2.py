"""Round 12: shared prefix DAG of range lines + reuse-aware certificate selection, on the round-11b task
(derive A <= 2 from derived Phi(2), Phi(3) at N = 4). All legal R(lin), checked; width measured over EVERY line."""
import time, itertools, collections, sys
from reslin_syn import check, size, bphp, eq_norm, lit_eq, combine
from builder import Proof
import merge_test as MT, count_template as CT
VARS=MT.VARS; m=MT.m; l=MT.l
def refuted(eq):
    lo=sum(min(c,0) for _,c in eq[0]); hi=sum(max(c,0) for _,c in eq[0]); return eq[0]!=() and not (lo<=eq[1]<=hi)
class PrefixRanges:
    """Range line of a form w1 x1 + ... + wk xk (vars in canonical order) is built by extending the cached range
    line of its longest cached prefix. share=False rebuilds every form from scratch (round-11b behaviour)."""
    def __init__(s,p,share): s.p=p; s.share=share; s.cache={}; s.spans=[]; s.uses=collections.Counter(); s.ext_vars=0
    def _start(s,x0,w0):
        p=s.p; B=p.boolax(x0); T=p.res(B,B,w0,0); T=p.front(T,lit_eq((x0,True))); return p.dedupe(p.res(T,T,w0,0))
    def get(s,form):
        s.uses[form]+=1
        if form in s.cache: return s.cache[form]
        p=s.p; start=len(p.steps); k=len(form)
        j=k-1
        if s.share:
            while j>=1 and form[:j] not in s.cache: j-=1
        if s.share and j>=1: T=s.cache[form[:j]]
        else: j=1; T=s._start(*form[0])
        if s.share: s.cache.setdefault(form[:1],T) if j==1 else None
        for t in range(j,k):
            x,c=form[t]
            for e in list(p.line(T)):
                if x not in dict(e[0]) and e in p.line(T): T=p.split_on(T,e,x,c)
            s.ext_vars+=1
            if s.share: s.cache[form[:t+1]]=T
        s.cache[form]=T; s.spans.append((start,len(p.steps))); return T
    def cost(s,form):
        if form in s.cache: return 0
        if not s.share: return len(form)
        j=len(form)-1
        while j>=1 and form[:j] not in s.cache: j-=1
        return len(form)-max(j,1)
def kill_h(p,X,h,RC):
    R=RC.get(h[0]); Y=R
    for v in [e for e in p.line(R) if e[0]==h[0]]:
        Y=p.dedupe(p.simp(p.res(p.front(X,h),p.front(Y,v),1,-1)))
    return Y
def certs(g,e,f):
    out=[]
    for a,b,c in itertools.product((-1,0,1),repeat=3):
        if (a,b,c)==(0,0,0): continue
        h=combine(combine(g if a else ((),0),e if b else ((),0),a,b),f if c else ((),0),1,c)
        if refuted(h): out.append(((a!=0)+(b!=0)+(c!=0),(a,b,c),h))
    return out
def run(share,reuse_select):
    t0=time.time(); F=list(bphp(m,l)); dom=set(VARS); order=[(i,1) for i in range(m)]+[(i,0) for i in range(m)]
    p=Proof(intern=True); ax=[p.ax(c) for c in F]
    L2=CT.derive(p,MT.phi(2),ax,order,{}); L3=CT.derive(p,MT.phi(3),ax,order,{}); n0=len(p.steps)
    RC=PrefixRanges(p,share); RA=p.range_line([(i,1) for i in range(m)],[1]*m); T=RA; npairs=0
    pick=(lambda cs: min(cs,key=lambda c:(RC.cost(c[2][0]),c[0]))) if reuse_select else (lambda cs: min(cs,key=lambda c:c[0]))
    for c in (5,4,3):
        g=eq_norm({(i,1):1 for i in range(m)},c)
        if g not in p.line(T): continue
        W=L2
        for e in list(p.line(L2)):
            cs=[x for x in certs(g,e,((),0)) if x[1][2]==0 and x[1][0]!=0 and x[1][1]!=0]
            if cs:
                _, (a,b,_), h=pick(cs); W=kill_h(p,p.res(p.front(T,g),p.front(W,e),a,b),h,RC)
        U0=L3
        for f in list(p.line(L3)):
            cs=[(k,(a,c2,b),h) for k,(a,b,c2),h in certs(g,((),0),f) if b==0 and a!=0 and c2!=0]
            if cs:
                _, (a,cc,_), h=pick(cs); U0=kill_h(p,p.res(p.front(T,g),p.front(U0,f),a,cc),h,RC)
        for e in list(p.line(L2)):
            if e not in p.line(W): continue
            U=U0
            for f in list(p.line(L3)):
                if f not in p.line(U): continue
                _, (a,b,cc), h = pick(certs(g,e,f)); npairs+=1
                if a==0: X=p.res(p.front(W,e),p.front(U,f),b,cc)
                else:
                    X=None
                    for (L,hh,co) in ((W,e,b),(U,f,cc)):
                        if co==0: continue
                        X=p.res(p.front(T,g),p.front(L,hh),a,co) if X is None else p.res(X,p.front(L,hh),1,co)
                U=kill_h(p,X,p.line(X)[0],RC)
            W=U
        T=W
    goal={eq_norm({(i,1):1 for i in range(m)},c) for c in range(3)}
    assert set(p.line(T))==goal
    Lines=check(F,p.steps,dom); szl=size(Lines[:n0],0); sz=size(Lines,0)
    rsz=sum(size(Lines[a:b],0) for a,b in RC.spans)
    maxw_all=max(len(L) for L in Lines); maxw_elim=max(len(L) for L in Lines[n0:])
    reused=sum(1 for f,u in RC.uses.items() if u>1)
    return dict(share=share,reuse_select=reuse_select,total=sz,elim=sz-szl,range_size=rsz,distinct_forms=len(RC.uses),
                forms_used_more_than_once=reused,ext_var_steps=RC.ext_vars,pair_certificates=npairs,
                maxw_elim=maxw_elim,maxw_all=maxw_all,secs=round(time.time()-t0,1))
if __name__=='__main__':
    for share,rs in ((False,False),(True,False),(False,True),(True,True)):
        print(run(share,rs),flush=True)
