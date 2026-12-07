"""Run with python sat_independent.py /path/to/harness/sat. No external dependencies.
Loads original pure Python functions via AST, without unavailable solver imports.
"""
import ast,itertools,random,json,sys
from pathlib import Path
p=Path(sys.argv[1])
ns={'itertools':itertools,'random':random}
for filename,names in [('sat_families.py',{'xor_cnf','random_cubic','tseitin','bit_php'}),('sat_candidates.py',{'Steps','StepLimit','recover_xors','propagation_only'}),('sat_harness.py',{'model_ok'})]:
 t=ast.parse((p/filename).read_text()); exec(compile(ast.Module(body=[x for x in t.body if getattr(x,'name',None) in names],type_ignores=[]),filename,'exec'),ns)
def sat(cl,a):return all(any(a[abs(l)-1]==(l>0) for l in c) for c in cl)
def models(cl,n):return [a for a in itertools.product((False,True),repeat=n) if sat(cl,a)]
for s in range(3):
 i=ns['tseitin'](10,s); assert not models(i['clauses'],i['nvars']); assert ns['propagation_only'](i,ns['Steps']())[0]=='sat'
 print('Tseitin counterexample',s,'verified')
for n in range(4,202,2):
 for s in range(3):
  i=ns['tseitin'](n,s); xs,rest=ns['recover_xors'](i['clauses']); assert not rest and sorted((tuple(v),r) for v,r in xs)==sorted((tuple(v),r) for v,r in i['xors'])
print('297 Tseitin XOR recovery checks passed')
for l in range(1,5):
 i=ns['bit_php'](l); H=2**l; expected=[]
 for a,b in itertools.combinations(range(H+1),2):
  for h in range(H):
   expected.append(set((-1 if h>>j&1 else 1)*(q*l+j+1) for q in (a,b) for j in range(l)))
 assert list(map(set,i['clauses']))==expected
print('PHP encoding checked l=1..4')
r=random.Random(51)
for _ in range(500):
 cl=[[v*r.choice((-1,1)) for v in r.sample(range(1,7),r.randint(1,4))] for j in range(r.randrange(15))]
 if r.random()<.5:cl+=ns['xor_cnf'](r.sample(range(1,7),r.randint(2,5)),r.randrange(2))
 xs,rest=ns['recover_xors'](cl)
 for a in itertools.product((False,True),repeat=6):assert sat(cl,a)==(sat(rest,a) and all(sum(a[v-1] for v in vs)%2==rhs for vs,rhs in xs))
print('500 XOR equivalence tests passed')
assert ns['model_ok']({'nvars':1,'clauses':[[1],[-1]]},[1,-1]);print('SH1 contradictory model accepted')
# Stronger candidate: bounded semantic parity projection and GF(2) closure.
def derive(cl,n,width=3):
 rows=set()
 for ids in itertools.combinations(range(1,n+1),width):
  local=[c for c in cl if all(abs(l) in ids for l in c)]
  for mask in range(1,1<<width):
   ps={sum(a[j] for j in range(width) if mask>>j&1)%2 for a in itertools.product((0,1),repeat=width) if all(any(a[ids.index(abs(l))]==(l>0) for l in c) for c in local)}
   if len(ps)==1:rows.add((sum(1<<(ids[j]-1) for j in range(width) if mask>>j&1),ps.pop()))
 return rows
def contradiction(rows):
 basis={}
 for m,b in sorted(rows):
  while m and m.bit_length() in basis:
   q,c=basis[m.bit_length()];m^=q;b^=c
  if not m:
   if b:return True
  else:basis[m.bit_length()]=(m,b)
 return False
cl=[[-1,2], [1,-2,3],[1,-2,-3],[-2,4],[2,-4,5],[2,-4,-5],[1,4],[-1,-4]]
# x=y=z forced through resolution on auxiliary vars; x != z
assert not ns['recover_xors'](cl)[0]==[] # explicit x != z present
rows=derive(cl,5); assert contradiction(rows); assert not models(cl,5)
for a in models(cl[:-2],5):
 for m,b in derive(cl[:-2],5):assert sum(a[j] for j in range(5) if m>>j&1)%2==b
print('SH2 derived parity contradiction verified',sorted(rows))
