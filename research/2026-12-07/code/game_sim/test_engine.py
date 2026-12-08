import random, itertools, sys
sys.path.insert(0,'.')
from eng import solve
rng=random.Random(1)
def brute(a,t):
    s={0}
    for x in a: s|={y+x for y in s}
    return t in s
errs=0;cnt=0
strats=[(o,b,r,m,mp,la) for o in range(5) for b in range(3) for r in (0.5,1.0) for m in (0,1) for mp in (0,7) for la in (0,1)]
for trial in range(400):
    n=rng.randint(1,14); bits=rng.choice([3,5,8,12])
    a=[rng.randrange(1,1<<bits) for _ in range(n)]
    t=rng.randrange(0,sum(a)+3)
    truth=brute(a,t)
    for g in rng.sample(strats,12):
        r,nodes,w=solve(a,t,*g)
        cnt+=1
        if r!=int(truth): errs+=1; print("ERR",a,t,g,r,truth)
print("checks",cnt,"errors",errs)
