# Was gradient boosting's 0.55 at n=24 real? Fresh train/test, 3 seeds, bigger test set.
import numpy as np, json
from predictors import gen, feats
from sklearn.ensemble import GradientBoostingClassifier
out=[]
for s in range(3):
    Xtr,ytr=gen(24,1500,5000+s); Xte,yte=gen(24,1000,6000+s)
    Ftr=np.array([feats(a,t) for a,t in Xtr]); Fte=np.array([feats(a,t) for a,t in Xte])
    m=GradientBoostingClassifier(random_state=s).fit(Ftr,ytr); acc=m.score(Fte,yte); out.append(acc)
    print(f"seed {s}: accuracy {acc:.3f} on 2000 balanced test puzzles (coin flip sd ~0.011)",flush=True)
json.dump(out,open('edge_check.json','w'))
