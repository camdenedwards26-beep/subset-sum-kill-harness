import json, sys, time
from concurrent.futures import ThreadPoolExecutor
import methods, runner
B=json.load(open('bench.json'))
names=[(f,'exact') for f in methods.EXACT]+[(f,'heur') for f in methods.HEUR]
TO=10.0
def do_method(nk):
    f,kind=nk; out=[]
    for n in (16,20,24,28,32,36,40):
        rows=[b for b in B if b['n']==n]
        res=[]
        for b in rows:
            r=runner.run(f,kind,b['a'],b['t'],seed=b['id'],timeout=TO)
            res.append(dict(id=b['id'],set=b['set'],kind=b['kind'],n=n,truth=b['truth'],**{k:r[k] for k in ('dec','secs')}))
        out+=res
        hard=[r for r in res if r['set']=='hard']
        if sum(r['dec']=='timeout' for r in hard) >= len(hard)/2: break
    return f,kind,out
T=time.time(); allres={}
with ThreadPoolExecutor(2) as ex:
    for f,kind,out in ex.map(do_method,names):
        allres[f]=dict(kind=kind,rows=out); json.dump(allres,open('results.json','w'))
        print(f"{time.time()-T:7.0f}s done {f}",flush=True)
print("ALL DONE")
