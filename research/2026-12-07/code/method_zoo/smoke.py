import random, sys
from concurrent.futures import ThreadPoolExecutor
import methods, runner
sys.path.insert(0,__import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'..','..','..','..')))
rng=random.Random(3)
def brute(a,t):
    s={0}
    for x in a: s|={y+x for y in s}
    return t in s
insts=[]
for k in range(10):
    n=rng.randint(8,14); b=rng.choice([6,12,20])
    a=[rng.randrange(1,1<<b) for _ in range(n)]
    if k%2: idx=rng.sample(range(n),n//2); t=sum(a[i] for i in idx)
    else: t=sum(a)//2+rng.randrange(-3,3)
    insts.append((a,t,brute(a,t)))
names=[(f,'exact') for f in methods.EXACT]+[(f,'heur') for f in methods.HEUR]
def job(nk):
    f,kind=nk; bad=[];yes=0;unk=0
    for a,t,tr in insts:
        r=runner.run(f,kind,a,t,timeout=20)
        d=r['dec']
        if d=='error': bad.append('ERR '+r['err'][-200:]); break
        if d in('BAD_WITNESS',): bad.append(d)
        if d=='yes' and not tr: bad.append('false yes')
        if d=='no' and tr: bad.append('false no')
        if kind=='exact' and d in('unknown','timeout'): unk+=1
        yes+= d=='yes'
    return f,kind,bad,yes,unk
with ThreadPoolExecutor(2) as ex:
    for f,kind,bad,yes,unk in ex.map(job,names):
        print(f"{kind:5s} {f:28s} yes={yes:2d} unk={unk} {'OK' if not bad else bad[:2]}")
print("true yes count:",sum(x[2] for x in insts))
