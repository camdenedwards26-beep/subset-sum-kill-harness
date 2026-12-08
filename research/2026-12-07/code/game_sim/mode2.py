# Evolutionary attacker: evolve (a, t) at fixed n to maximize a player's node count.
import random, json, math, sys, time
from multiprocessing import Pool
from eng import solve
PLAYERS={'dfs_desc':(0,0,1.0,0,0,1),'dfs_mod7':(0,0,1.0,0,7,1),'dfs_memo':(0,0,1.0,1,0,1),'closest_fit':(3,0,1.0,0,0,0)}
MAXB=40
def fitness(inst,g,cap):
    a,t=inst; r,nodes,_=solve(a,t,*g,cap=cap); return nodes,r
def mutate(inst,rng):
    a,t=list(inst[0]),inst[1]
    k=rng.random()
    if k<0.5:
        i=rng.randrange(len(a)); a[i]=max(1,min((1<<MAXB)-1, a[i]^(1<<rng.randrange(MAXB)) if rng.random()<0.7 else rng.randrange(1,1<<rng.randint(2,MAXB))))
    elif k<0.8:
        t=max(0,min(sum(a), t+rng.choice([-1,1])*rng.randrange(1,1<<rng.randint(1,MAXB))))
    else:
        t=max(0,min(sum(a),int(sum(a)*rng.uniform(0.3,0.7))))
    return (a,t)
def cross(x,y,rng):
    a=[rng.choice(p) for p in zip(x[0],y[0])]; t=rng.choice([x[1],y[1]]); return (a,min(t,sum(a)))
def attack(args):
    pname,n,seed,gens=args; g=PLAYERS[pname]; rng=random.Random(seed); cap=4*2**(n+1)
    pop=[]
    for _ in range(24):
        b=rng.randint(n//2,MAXB); a=[rng.randrange(1,1<<b) for _ in range(n)]; pop.append((a,sum(a)//2))
    rand_nodes=sorted(fitness(p,g,cap)[0] for p in pop)[12]
    scored=[(fitness(p,g,cap)[0],p) for p in pop]
    for gen in range(gens):
        scored.sort(key=lambda s:-s[0]); elite=scored[:8]
        kids=[]
        while len(kids)<16:
            p1=rng.choice(elite)[1]; p2=rng.choice(elite)[1]
            c=cross(p1,p2,rng) if rng.random()<0.3 else p1
            c=mutate(c,rng); kids.append((fitness(c,g,cap)[0],c))
        scored=elite+kids
    scored.sort(key=lambda s:-s[0]); best=scored[0]
    return dict(player=pname,n=n,seed=seed,random_median=rand_nodes,evolved=best[0],full_tree=2**(n+1)-1,inst=best[1])
if __name__=='__main__':
    jobs=[(p,n,s,int(sys.argv[1]) if len(sys.argv)>1 else 150) for p in PLAYERS for n in (12,14,16,18,20) for s in (1,2)]
    t0=time.time()
    with Pool(2) as pool: res=pool.map(attack,jobs)
    json.dump(res,open('mode2.json','w'))
    for r in res: print(f"{r['player']:12s} n={r['n']:2d} s{r['seed']} random={r['random_median']:>8d} evolved={r['evolved']:>8d} full_tree={r['full_tree']:>8d} ratio={r['evolved']/r['full_tree']:.2f}")
    print("time",time.time()-t0)
