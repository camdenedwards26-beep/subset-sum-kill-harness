# Arms race: attacker evolves hard puzzles vs current best strategy; strategy re-evolves on them. 4 rounds at n=18.
import random, json, math, time
from multiprocessing import Pool
import mode2, mode3
from mode3 import run, mutate as smut, rand_genome
N=18; CAP=4*2**(N+1)
def nodes(g,inst): return run(g,inst[0],inst[1],CAP)[1]
def attack(args):
    g,seed=args; rng=random.Random(seed)
    pop=[]
    for _ in range(20):
        b=rng.randint(N//2,40); a=[rng.randrange(1,1<<b) for _ in range(N)]; pop.append((a,sum(a)//2))
    sc=[(nodes(g,p),p) for p in pop]
    for _ in range(120):
        sc.sort(key=lambda s:-s[0]); el=sc[:6]; kids=[]
        for _ in range(14):
            c=mode2.mutate(rng.choice(el)[1],rng); kids.append((nodes(g,c),c))
        sc=el+kids
    sc.sort(key=lambda s:-s[0]); return sc[0]
def fitness(args):
    g,insts=args; return sum(math.log2(max(1,nodes(g,i))) for i in insts)/len(insts)
if __name__=='__main__':
    rng=random.Random(9); pool=Pool(2)
    best=json.load(open('mode3_ga.json'))['best']; bank=mode3.train_set(N,3)
    full=math.log2(2**(N+1)-1); log=[]
    for rnd in range(4):
        hard=pool.map(attack,[(best,rnd*100+s) for s in range(6)])
        worst=max(h[0] for h in hard); bank+= [h[1] for h in hard]
        # re-evolve strategy on bank (pop 24, 15 gens), seeded with current best
        pop=[best]+[smut(best,rng) for _ in range(11)]+[rand_genome(rng) for _ in range(12)]
        sc=list(zip(pool.map(fitness,[(g,bank) for g in pop]),pop))
        for _ in range(15):
            sc.sort(key=lambda s:s[0]); el=sc[:8]; kids=[smut(rng.choice(el)[1],rng) for _ in range(16)]
            sc=el+list(zip(pool.map(fitness,[(k,bank) for k in kids]),kids))
        sc.sort(key=lambda s:s[0]); newbest=sc[0][1]
        worst_new=max(nodes(newbest,h[1]) for h in hard)
        line=dict(round=rnd,attacker_worst_log2=round(math.log2(worst),2),full_tree_log2=round(full,2),
                  after_relearn_worst_on_those_log2=round(math.log2(worst_new),2),strategy=newbest)
        print({k:v for k,v in line.items() if k!='strategy'},flush=True); log.append(line); best=newbest
    # final: fresh attack on final strategy
    hard=pool.map(attack,[(best,999+s) for s in range(4)])
    print("final fresh attack worst log2:",round(math.log2(max(h[0] for h in hard)),2),"of full tree",round(full,2))
    json.dump(dict(log=log,final_worst=max(h[0] for h in hard)),open('arms.json','w'))
