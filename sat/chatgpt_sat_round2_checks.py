import ast,itertools as it,random,sys
from pathlib import Path
p=Path(sys.argv[1]); ns={'itertools':it,'random':random}
for f,names in [('sat_candidates.py',{'Steps','StepLimit','derive_parities','gauss_gf2','recover_xors','propagation_only'}),('sat_harness.py',{'model_ok'}),('sat_families.py',{'xor_cnf','random_cubic','tseitin','bit_php'})]:
 t=ast.parse((p/f).read_text());exec(compile(ast.Module(body=[x for x in t.body if getattr(x,'name',None) in names],type_ignores=[]),f,'exec'),ns)
D=ns['derive_parities']; G=ns['gauss_gf2']; S=ns['Steps']
def models(c,n):return [a for a in range(1<<n) if all(any(bool(a>>(abs(l)-1)&1)==(l>0) for l in cl) for cl in c)]
def exhaustive(c,n,w):
 rows=set()
 for k in range(1,min(n,w)+1):
  for ids in it.combinations(range(1,n+1),k):
   local=[cl for cl in c if all(abs(l) in ids for l in cl)]
   sols=models(local,n)
   if not sols:return [],True
   for m in range(1,1<<k):
    mask=sum(1<<(v-1) for j,v in enumerate(ids) if m>>j&1)
    ps={(a&mask).bit_count()%2 for a in sols}
    if len(ps)==1:rows.add((mask,ps.pop()))
 return rows,False
def implied(rows,m,b):return G(list(rows)+[(m,b^1)],S())[1]
def resolve(c,w=3,cap=10000):
 cs={frozenset(cl) for cl in c if not any(-l in cl for l in cl)}
 while True:
  if frozenset() in cs:return True,cs
  new=set(); old=list(cs)
  for a,b in it.combinations(old,2):
   for l in a:
    if -l in b:
     r=(a-{l})|(b-{-l})
     if len(r)<=w and not any(-x in r for x in r):new.add(r)
  new-=cs
  if not new or len(cs)+len(new)>cap:return False,cs
  cs|=new
if __name__=='__main__':
 # rerun prior checks with only obsolete assertion changed
 source=(p/'chatgpt_sat_round1_checks.py').read_text().replace("assert ns['model_ok']({'nvars':1,'clauses':[[1],[-1]]},[1,-1]);print('SH1 contradictory model accepted')","assert not ns['model_ok']({'nvars':1,'clauses':[[1],[-1]]},[1,-1]);print('SH1 fixed')")
 exec(compile(source,'round1_adjusted','exec'),{'__name__':'prior'})
 r=random.Random(7612); count=eq=rawmiss=0; stronger=0; example=None
 for _ in range(400):
  n=6;c=[[v*r.choice((-1,1)) for v in r.sample(range(1,n+1),r.randint(1,3))] for j in range(r.randrange(1,18))]; sol=models(c,n)
  for w in (2,3,4):
   rows,bad=D(c,w,S()); allrows,allbad=exhaustive(c,n,w); contra=bad or G(rows,S())[1]; assert not contra or not sol
   for m,b in rows:
    assert all((a&m).bit_count()%2==b for a in sol);eq+=1
   if not contra:
    assert not allbad
    assert all(implied(rows,m,b) for m,b in allrows)
    rawmiss+=bool(set(allrows)-set(rows))
   count+=1
  hit,cs=resolve(c); rows,bad=D([list(x) for x in cs],3,S()); hit=hit or bad or G(rows,S())[1];assert not hit or not sol
  rows,bad=D(c,3,S()); old=bad or G(rows,S())[1]
  if hit and not old:
   stronger+=1
   if example is None:example=c
 print('soundness and span',count,'rows',eq,'raw omissions',rawmiss,'stronger cases',stronger,'example',example)
 c=[[1],[2]];rows,bad=D(c,2,S());assert (3,0) not in rows and implied(rows,3,0);print('disconnected raw equation omitted but implied',rows)
 c=[[]];rows,bad=D(c,3,S());assert not bad and not rows;print('empty clause missed',rows,bad)
 c=[[1,2],[-1,3],[-2,3]]; rows,bad=D(c,3,S(),max_sets=3); print('cap example',rows,bad);assert not implied(rows,4,1);assert implied(D(c,3,S())[0],4,1)
 for n in (60,):
  c=ns['tseitin'](n,0)['clauses'];rows,bad=D(c,3,S());assert bad or G(rows,S())[1];print('Tseitin 60 contradiction confirmed')
 for l in (2,3):
  c=ns['bit_php'](l,0)['clauses'];print('PHP',l,[(w,len(D(c,w,S())[0])) for w in range(2,7)])
