"""Run from harness/sat: PYTHONPATH=. python /path/sat_r3_independent.py"""
import ast,itertools,random,time
from pathlib import Path
from affine import canon,lit_eq,resolve_affine,_reduce,_point,decompositions,saturate_v3
ns={'random':random,'itertools':itertools}
for f,names in [('sat_candidates.py',{'Steps','StepLimit','derive_parities'}),('sat_families.py',{'xor_cnf','random_cubic','tseitin','bit_php','random_3cnf_unsat'})]:
 t=ast.parse(Path(f).read_text());exec(compile(ast.Module(body=[x for x in t.body if getattr(x,'name',None) in names],type_ignores=[]),f,'exec'),ns)
def holds(cl,x):return cl is None or any((m&x).bit_count()%2==b for m,b in cl)
r=random.Random(63026); nr=nc=np=0
for n in range(1,9):
 for _ in range(500):
  rows=[(r.randrange(1<<n),r.randrange(2)) for j in range(r.randrange(12))]
  piv,ok=_reduce(rows);sols=[x for x in range(1<<n) if all((x&m).bit_count()%2==b for m,b in rows)]
  assert ok==bool(sols)
  if ok:
   assert _point(piv) in sols
   assert all(sum(bool(m>>p&1) for m,b in piv.values())==1 for p in piv)
   assert [x for x in range(1<<n) if all((x&m).bit_count()%2==b for m,b in piv.values())]==sols
  nr+=1
  A=canon(rows);assert all(holds(A,x)==holds(rows,x) for x in range(1<<n));nc+=1
  B=canon([(r.randrange(1<<n),r.randrange(2)) for j in range(r.randrange(1,5))])
  if A is not None and B is not None:
   K=resolve_affine(A,B);assert all(not(holds(A,x) and holds(B,x)) or holds(K,x) for x in range(1<<n));np+=1
print('reduce',nr,'canon',nc,'pairs',np,flush=True)
C={canon(zip(ms,bs)) for k in range(4) for ms in itertools.combinations(range(1,8),k) for bs in itertools.product(range(2),repeat=k)}-{None}
for A,B in itertools.product(C,repeat=2):
 K=resolve_affine(A,B);assert all(not(holds(A,x) and holds(B,x)) or holds(K,x) for x in range(8))
print('exhaustive pairs',len(C)**2,flush=True)
A=canon([lit_eq(-3),lit_eq(2)]);B=canon([lit_eq(-1)]);J=canon([(5,0),(2,1)])
assert resolve_affine(A,B) is None and resolve_affine(B,A) is None
assert any(canon(R+S+[(e[0]^f[0],e[1]^f[1])])==J for e,R in decompositions(A) for f,S in decompositions(B))
assert all(not(holds(A,x) and holds(B,x)) or holds(J,x) for x in range(8))
assert any(holds(A,x) and not holds(J,x) for x in range(8)) and any(holds(B,x) and not holds(J,x) for x in range(8))
st={};assert saturate_v3([[-3,2],[-1]],stats=st)=='closed' and st['derived']==0
print('SH7 weaker closure',A,B,J,st,flush=True)
D=ns['derive_parities'];S=ns['Steps'];info={};assert D([[]],3,S())[1];D([[1,2],[-1,3],[-2,3]],3,S(),max_sets=3,info=info);assert info['truncated'] and info['windows']==3
print('SH4 SH5 fixed',flush=True)
st={};assert saturate_v3([[1,2,3,4]],W=3,max_clauses=0,stats=st)=='closed' and st['initial']==1
print('SH8 initial cap / width',st,flush=True)
counts={}
for _ in range(300):
 n=5;c=[[v*r.choice((-1,1)) for v in r.sample(range(1,n+1),r.randint(1,3))] for j in range(r.randint(1,16))];sol=any(all(any(bool(x>>(abs(l)-1)&1)==(l>0) for l in a) for a in c) for x in range(1<<n))
 for w in (2,3):
  res=saturate_v3(c,W=w,max_clauses=200);assert res!='unsat' or not sol;counts[res]=counts.get(res,0)+1
print('saturation',counts,flush=True)
def sat(c):
 if not c:return True
 if any(not a for a in c):return False
 l=min(c,key=len)[0];unit=any(len(a)==1 for a in c)
 def branch(v):return sat([[x for x in a if x!=-v] for a in c if v not in a])
 return branch(l) or (not unit and branch(-l))
ns['two_solver_truth']=lambda c:'sat' if sat(c) else 'unsat'
for family,sizes in [('tseitin',[10,20,40]),('bit_php',[2,3]),('random_3cnf_unsat',[10,15,20,25])]:
 for n in sizes:
  c=ns[family](n,0)['clauses'];st={};start=time.perf_counter();res=saturate_v3(c,W=3,max_clauses=30000,stats=st);print(family,n,res,st,round(time.perf_counter()-start,3),flush=True)
