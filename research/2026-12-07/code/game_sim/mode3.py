import random, json, math, statistics as st, time
from multiprocessing import Pool
from eng import solve, set_weights
MODS=[0,3,5,7,11,30,210]
def gen_rand(n,rng): b=n; a=[rng.randrange(1,1<<b) for _ in range(n)]; return a,sum(a)//2
def gen_narrow(n,rng): a=[rng.randrange(1<<30,1<<31) for _ in range(n)]; return a,sum(a)//2+rng.randrange(-1000,1000)
def train_set(n,seed):
    rng=random.Random(seed); return [gen_rand(n,rng) for _ in range(10)]+[gen_narrow(n,rng) for _ in range(10)]
def rand_genome(rng):
    return dict(order=rng.randrange(6),branch=rng.randrange(3),ratio=rng.uniform(0.2,2),memo=rng.randrange(2),
                mod=rng.choice(MODS),look=rng.randrange(2),w=[rng.uniform(-2,2) for _ in range(6)])
def mutate(g,rng):
    g=json.loads(json.dumps(g)); k=rng.randrange(8)
    if k==0: g['order']=rng.randrange(6)
    elif k==1: g['branch']=rng.randrange(3)
    elif k==2: g['ratio']=max(0.05,g['ratio']*math.exp(rng.gauss(0,0.4)))
    elif k==3: g['memo']^=1
    elif k==4: g['mod']=rng.choice(MODS)
    elif k==5: g['look']^=1
    else:
        i=rng.randrange(6); g['w'][i]+=rng.gauss(0,0.7)
    return g
def run(g,a,t,cap):
    set_weights(g['w'])
    return solve(a,t,order=g['order'],branch=g['branch'],ratio=g['ratio'],memo=g['memo'],modprune=g['mod'],lookahead=g['look'],cap=cap)
def fit(args):
    g,insts=args; cap=1<<24
    return sum(math.log2(max(1,run(g,a,t,cap)[1])) for a,t in insts)/len(insts)
if __name__=='__main__':
    rng=random.Random(42); T=time.time()
    train=train_set(22,7)
    pop=[rand_genome(rng) for _ in range(30)]
    # seed with hand-made baselines so evolution must beat them
    pop[0]=dict(order=0,branch=0,ratio=1,memo=0,mod=0,look=1,w=[0]*6)
    pop[1]=dict(order=3,branch=0,ratio=1,memo=0,mod=0,look=0,w=[0]*6)
    pool=Pool(2)
    scored=list(zip(pool.map(fit,[(g,train) for g in pop]),pop))
    base=scored[0][0]
    hist=[]
    for gen in range(30):
        scored.sort(key=lambda s:s[0]); elite=scored[:10]
        kids=[mutate(rng.choice(elite)[1],rng) for _ in range(20)]
        scored=elite+list(zip(pool.map(fit,[(k,train) for k in kids]),kids))
        best=min(scored,key=lambda s:s[0]); hist.append(best[0])
        print(f"gen {gen:2d} best mean log2 nodes {best[0]:.2f}  (baseline dfs_desc {base:.2f})",flush=True)
    scored.sort(key=lambda s:s[0])
    json.dump(dict(best=scored[0][1],best_fit=scored[0][0],baseline=base,hist=hist,top5=[s[1] for s in scored[:5]]),open('mode3_ga.json','w'),indent=1)
    print("best genome",scored[0][1]); print("time",time.time()-T)
