"""Relativized width. Pigeon bits (s, t, l): s = top bit, t = second bit, l = low bit (quadrant 11 has 2 holes,
named by l). Q = #{s=t=1}. Capacity 2: overloaded iff Q >= 3.
EXACT line:       must contain every point with Q <= 2, contain no point with Q >= 3.
RELATIVIZED line: must contain every point where the quadrant-11 pigeons have DISTINCT l (so Q <= 2 automatically),
                  contain no point with Q >= 3; points with Q <= 2 but a repeated l are free.
Coefficients in [-C, C]; exact set cover by CP-SAT."""
import itertools, numpy as np, time, json, sys
from ortools.sat.python import cp_model
def space(k):
    P=np.array(list(itertools.product([0,1],repeat=3*k)),dtype=np.int64)
    s=P[:,0::3]; t=P[:,1::3]; l=P[:,2::3]; inq=s*t; Q=inq.sum(1)
    # distinct l among quadrant pigeons: at most one with l=0 and at most one with l=1
    n0=(inq*(1-l)).sum(1); n1=(inq*l).sum(1); distinct=(n0<=1)&(n1<=1)
    return P,Q,distinct
def width(k,C,mode,tl=150):
    P,Q,dist=space(k); bad=Q>=3; must=(Q<=2) if mode=='exact' else dist
    must_idx=np.nonzero(must)[0]; pos=-np.ones(len(P),int); pos[must_idx]=np.arange(len(must_idx))
    cols=set()
    W=np.array([w for w in itertools.product(range(-C,C+1),repeat=3*k) if any(w) and next(x for x in w if x)>0])
    for st in range(0,len(W),8192):
        V=P@W[st:st+8192].T
        for f in range(V.shape[1]):
            v=V[:,f]; bv=np.unique(v[bad]); mv=v[must_idx]; vals=np.unique(mv); vals=vals[~np.isin(vals,bv)]
            for c in vals:
                idx=np.nonzero(mv==c)[0]
                if len(idx)>=2: cols.add(np.packbits(np.isin(np.arange(len(must_idx)),idx)).tobytes())
    n=len(must_idx); M=[np.unpackbits(np.frombuffer(c,np.uint8))[:n].astype(bool) for c in cols]
    for g in range(n): e=np.zeros(n,bool); e[g]=True; M.append(e)
    M=np.array(M); m=cp_model.CpModel(); x=[m.NewBoolVar('') for _ in range(len(M))]
    for g in range(n): m.AddBoolOr([x[j] for j in np.nonzero(M[:,g])[0]])
    m.Minimize(sum(x)); s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=tl; s.parameters.num_workers=2
    r=s.Solve(m); return n,len(M),int(s.ObjectiveValue()),int(s.BestObjectiveBound()),s.StatusName(r)
out=[]
for k in (3,4):
    for mode in ('exact','relativized'):
        t0=time.time(); n,nc,w,lb,st=width(k,1,mode)
        out.append(dict(k=k,mode=mode,must_cover=n,eqs=nc,width=w,bound=lb,status=st))
        print(f"k={k} {mode:11s}: points to cover {n}, candidate eqs {nc}, width {w} (bound {lb}, {st}) [{time.time()-t0:.0f}s]",flush=True)
json.dump(out,open('relativized.json','w'),indent=1)
