"""Unfold every RENAME step (re-derive the renamed line by renaming its whole derivation) into plain resolution, then
translate to syntactic R(lin) and check with the harness's reslin_syn.check (independent of sym_proof's checker)."""
import sys
sys.path.insert(0,__import__('os').path.join(__import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'..','..','..','..')),'reslin')); sys.setrecursionlimit(100000)
from reslin_syn import check, size, bphp
from from_resolution import translate
from sym_proof import build, rename
def unfold(lines, root, l):
    out=[]; memo={}
    def emit(idx, perm, flips):
        key=(idx, tuple(sorted(perm.items())) if perm else None, frozenset(flips))
        if key in memo: return memo[key]
        C,rule,args=lines[idx]
        P=perm or {}
        img=lambda c: rename(c, {p:P.get(p,p) for p in range(2**l+1)}, flips)
        if rule=='ax':
            out.append((img(C),('ax',))); r=len(out)-1
        elif rule=='ren':
            i,pm,fl=args; pm=dict(pm)
            comp={p:(P.get(pm[p],pm[p])) for p in pm}              # apply pm then current perm
            r=emit(i, comp, set(flips) ^ set(fl))
        else:
            i,j,(q,b)=args
            a0=emit(i,perm,flips); a1=emit(j,perm,flips)
            q2=P.get(q,q); v=(q2,b); val=b in flips
            # after flipping bit b, literal (q,b)=True becomes (q2,b)=not val...
            A,B=out[a0][0],out[a1][0]
            pos=((v, not val), (v, val))   # (literal in A, literal in B) after flip
            out.append(((A-{pos[0]})|(B-{pos[1]}), ('res',a0,a1,v) if not val else ('res',a1,a0,v))); r=len(out)-1
            assert out[r][0]==img(C), 'unfold mismatch'
        memo[key]=r; return r
    r=emit(root,None,set()); return out, r
for l in (1,2,3):
    N=2**l; m=N+1; lines,root=build(l); rp,r=unfold(lines,root,l)
    F=list(bphp(m,l)); Fs=set(F)
    assert all(c in Fs for c,j in rp if j[0]=='ax')
    steps=translate(F,rp); dom={(i,b) for i in range(m) for b in range(l)}; L=check(F,steps,dom)
    print(f"N={N}: unfolded resolution lines {len(rp):,}; R(lin) lines {len(L):,}; resLinQSize {size(L,0):,}; reslin_syn refutation: {[] in L}",flush=True)
