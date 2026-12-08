"""Benchmark sets with exact labels (MITM from the reviewed harness)."""
import sys, random, json
sys.path.insert(0, __import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'..','..','..','..')))
from exact import mitm, verify

def planted(n, bits, rng):
    a = [rng.randrange(1, 1 << bits) for _ in range(n)]
    idx = rng.sample(range(n), n // 2)
    return a, sum(a[i] for i in idx)

def central(n, bits, rng):
    a = [rng.randrange(1, 1 << bits) for _ in range(n)]
    return a, sum(a) // 2 + rng.randrange(-n, n)

def build(seed=2026):
    rng = random.Random(seed); B = []
    for n in (16, 20, 24, 28, 32, 36, 40):
        for k in range(6):
            a, t = planted(n, n, rng); B.append(dict(set='hard', kind='planted', n=n, a=a, t=t))
        for k in range(6):
            a, t = central(n, n, rng); B.append(dict(set='hard', kind='central', n=n, a=a, t=t))
    for n in (16, 24, 32, 40):          # low-density control (d = 0.5): lattice methods are known to work here
        for k in range(4):
            a, t = planted(n, min(2 * n, 56), rng); B.append(dict(set='low', kind='planted', n=n, a=a, t=t))
    for i, b in enumerate(B):
        d, w = mitm(b['a'], b['t']); b['truth'] = d; b['id'] = i
    return B

if __name__ == '__main__':
    B = build(); json.dump(B, open(__import__('os').path.join(__import__('os').path.dirname(__file__),'bench.json'), 'w'))
    from collections import Counter
    print(Counter((b['set'], b['n'], b['kind'], b['truth']) for b in B))
