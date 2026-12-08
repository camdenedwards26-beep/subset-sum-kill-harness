"""Can a polynomial-time *guesser* tell YES from NO on hard instances? Train on labeled central-target instances, test on fresh ones.
Balanced classes, so 50% = no signal. Labels are exact (MITM)."""
import sys, random, json, math, numpy as np
sys.path.insert(0, __import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'..','..','..','..')))
from exact import mitm
import prepass as hp
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

def gen(n, count, seed):
    rng = random.Random(seed); Y = []; N = []
    while len(Y) < count or len(N) < count:
        a = [rng.randrange(1, 1 << n) for _ in range(n)]; S = sum(a)
        t = S // 2 + rng.randrange(-S // 8, S // 8)
        d, _ = mitm(a, t)
        (Y if d == 'yes' else N).append((a, t)) if len(Y if d == 'yes' else N) < count else None
    X = Y + N; y = [1] * len(Y) + [0] * len(N); return X, y

def feats(a, t):
    n = len(a); S = sum(a); s = sorted(a); M = 1 << n
    f = [t / S, (t - S / 2) / S, max(a) / S, min(a) / S, np.std(a) / S * n]
    f += [x / M for x in s]                                      # the sorted puzzle itself, normalized
    for p in (2, 3, 4, 5, 7, 8, 11, 13, 16):                     # residue features
        f.append((t % p) / p); f.append(sum(1 for x in a if x % p == 0) / n)
        # fraction of residues mod p reachable (cheap modular DP) and whether t's residue is reachable
        R = {0}
        for x in a: R |= {(r + x) % p for r in R}
        f.append(float(t % p in R))
    # greedy residual, KK residual, LLL-free scale features
    r = t
    for x in sorted(a, reverse=True):
        if x <= r: r -= x
    f.append(r / M)
    return f

MODELS = {
 'logistic_regression': lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
 'random_forest': lambda: RandomForestClassifier(300, n_jobs=1, random_state=0),
 'gradient_boosting': lambda: GradientBoostingClassifier(random_state=0),
 'neural_net_mlp': lambda: make_pipeline(StandardScaler(), MLPClassifier((128, 64), max_iter=600, random_state=0)),
 'k_nearest_neighbors': lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(15)),
}

if __name__ == '__main__':
    out = {}
    for n in (12, 16, 20, 24):
        Xtr, ytr = gen(n, 1200, 1000 + n); Xte, yte = gen(n, 400, 2000 + n)
        Ftr = np.array([feats(a, t) for a, t in Xtr]); Fte = np.array([feats(a, t) for a, t in Xte])
        res = {}
        # baseline: necessary modular conditions (prepass) -> say yes if not refuted
        pre = [0 if hp.prepass(a, t)[0] == 'no' else 1 for a, t in Xte]
        res['modular_conditions'] = float(np.mean(np.array(pre) == np.array(yte)))
        for name, mk in MODELS.items():
            m = mk(); m.fit(Ftr, ytr); res[name] = float(m.score(Fte, yte))
        out[n] = res
        print(n, {k: round(v, 3) for k, v in res.items()}, flush=True)
    json.dump(out, open('predictors.json', 'w'), indent=1)
