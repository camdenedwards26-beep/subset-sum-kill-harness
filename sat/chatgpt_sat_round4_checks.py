import ast,itertools,random,time
from pathlib import Path
from affine import Facts,canon,substitute,alt_resolvents,lit_eq,saturate_subst,resolution_saturate,saturate_v3

def holds(c,x): return c is None or any((m&x).bit_count()%2==b for m,b in c)
def models(c,n): return [x for x in range(1<<n) if all(any(bool(x>>(abs(l)-1)&1)==(l>0) for l in cl) for cl in c)]
r=random.Random(41206)
for i in range(3000):
 n=r.randrange(1,9); x=r.randrange(1<<n); f=Facts()
 for j in range(r.randrange(12)):
  m=r.randrange(1<<n); assert f.add(m,(m&x).bit_count()%2)!='contradiction'
 c=canon((r.randrange(1<<n),r.randrange(2)) for j in range(r.randrange(7)))
 if c is not None:
  d=substitute(c,f)
  for y in range(1<<n):
   if all((m&y).bit_count()%2==b for m,b in f.piv.values()): assert holds(c,y)==holds(d,y)
print('3000 substitution trials passed',flush=True)
A=canon([lit_eq(-3),lit_eq(2)]); B=canon([lit_eq(-1)]); J=canon([(5,0),(2,1)])
assert J in alt_resolvents(A,B,3)
print('SH7 alternative derivation passed',flush=True)
counts={}
for i in range(300):
 n=5;c=[[v*r.choice((-1,1)) for v in r.sample(range(1,n+1),r.randint(1,3))] for j in range(r.randint(1,14))]; sat=bool(models(c,n))
 for name,fn in [('res',lambda:resolution_saturate(c,3,200)),('subst',lambda:saturate_subst(c,3,200)),('alt',lambda:saturate_subst(c,3,200,True))]:
  z=fn();assert z!='unsat' or not sat;counts[name,z]=counts.get((name,z),0)+1
print('900 saturation trials',counts,flush=True)
c=[[1,2],[-1,3]]
for name,fn in [('resolution',lambda s:resolution_saturate(c,3,1,s)),('affine',lambda s:saturate_v3(c,3,1,s)),('subst',lambda s:saturate_subst(c,3,1,stats=s))]:
 s={};print('budget',name,fn(s),s,flush=True)
ns={'random':random,'itertools':itertools}; t=ast.parse(Path('sat_families.py').read_text());exec(compile(ast.Module(body=[x for x in t.body if getattr(x,'name',None) in {'xor_cnf','random_cubic','tseitin','bit_php'}],type_ignores=[]),'sat_families.py','exec'),ns)
for name,n in [('tseitin',10),('tseitin',20),('bit_php',2),('bit_php',3)]:
 c=ns[name](n,0)['clauses']
 for label,fn in [('resolution',resolution_saturate),('affine',saturate_v3),('subst',saturate_subst)]:
  s={};start=time.perf_counter();z=fn(c,3,30000,stats=s);print(name,n,label,z,s,round(time.perf_counter()-start,3),flush=True)
