# Domino race: refute bit-PHP (N+1 pigeons, N=2^l holes) with three kinds of propagation.
import time, sys, itertools, json
from pysat.solvers import Solver
from ortools.sat.python import cp_model
def bphp_cnf(l):
    N=1<<l; m=N+1; v=lambda i,b: i*l+b+1; C=[]
    for i in range(m):
        for j in range(i+1,m):
            for h in range(N):
                # not (pigeon i in h and pigeon j in h)
                C.append([(-v(i,b) if (h>>b)&1 else v(i,b)) for b in range(l)]+[(-v(j,b) if (h>>b)&1 else v(j,b)) for b in range(l)])
    return C,m*l
def cdcl(l,name='cadical153',to=60):
    C,_=bphp_cnf(l); t=time.time()
    with Solver(name=name,bootstrap_with=C,use_timer=True) as s:
        s.conf_budget(10**8)
        r=s.solve_limited(); st=s.accum_stats()
    return dict(res=r,conflicts=st.get('conflicts'),secs=round(time.time()-t,2))
def cpsat_bits(l,to=60):
    C,nv=bphp_cnf(l); m=cp_model.CpModel(); x=[None]+[m.NewBoolVar('') for _ in range(nv)]
    for c in C: m.AddBoolOr([x[a] if a>0 else x[-a].Not() for a in c])
    s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=to; s.parameters.num_workers=1
    t=time.time(); r=s.Solve(m); return dict(res=s.StatusName(r),branches=s.NumBranches(),conflicts=s.NumConflicts(),secs=round(time.time()-t,2))
def cpsat_alldiff(l,to=60):
    N=1<<l; m=cp_model.CpModel(); H=[]
    for i in range(N+1):
        bits=[m.NewBoolVar('') for _ in range(l)]; h=m.NewIntVar(0,N-1,''); m.Add(h==sum((1<<b)*bits[b] for b in range(l))); H.append(h)
    m.AddAllDifferent(H)
    s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=to; s.parameters.num_workers=1
    t=time.time(); r=s.Solve(m); return dict(res=s.StatusName(r),branches=s.NumBranches(),conflicts=s.NumConflicts(),secs=round(time.time()-t,2))
out={}
for l in range(1,7):
    N=1<<l; row={}
    row['cdcl_unitprop']=cdcl(l) if l<=4 else 'skipped'
    row['cpsat_bits']=cpsat_bits(l) if l<=4 else 'skipped'
    row['cpsat_integer_alldiff']=cpsat_alldiff(l)
    out[N]=row; print(N,row,flush=True)
json.dump(out,open('domino.json','w'),indent=1)
