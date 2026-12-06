"""Instance families with CERTIFIED answers, for killing candidate algorithms.

Every instance carries its true answer. YES answers carry a verified witness;
NO answers are certified by the reviewed exact solver (MITM or Schroeppel–Shamir).
Each family is a function family(n, seed) -> dict(a, t, truth, witness, family).
"""
import random
from exact import mitm, verify
from ss import ss_mod


def certify(a, t):
    """Exact answer from the reviewed reference solvers."""
    if sum(a) < (1 << 62) and len(a) <= 44:
        d, w = mitm(a, t)
    else:
        d, w = ss_mod(a, t)
    assert d == 'no' or verify(a, t, w)
    return d, w


def _inst(a, t, fam, d=None, w=None):
    if d is None:
        d, w = certify(a, t)
    return dict(a=a, t=t, truth=d, witness=w, family=fam, n=len(a), bits=max(a).bit_length() if a else 0)


def hard_planted(n, seed):
    """Density 1, solution of weight n/2 planted. Truth YES."""
    r = random.Random(f'hp{n}-{seed}'); a = [r.randrange(1, 1 << n) for _ in range(n)]
    S = r.sample(range(n), n // 2); t = sum(a[i] for i in S)
    return _inst(a, t, 'hard_planted', 'yes', sorted(S))


def hard_no(n, seed):
    """Density 1, target near S/2, certified NO by the exact solver (resampled until NO)."""
    r = random.Random(f'hn{n}-{seed}')
    while True:
        a = [r.randrange(1, 1 << n) for _ in range(n)]
        t = sum(a) // 2 + r.randrange(-(1 << (n // 2)), 1 << (n // 2))
        d, w = certify(a, t)
        if d == 'no':
            return _inst(a, t, 'hard_no', d, w)


def hard_central(n, seed):
    """Density 1, target near S/2, whatever the answer is (certified)."""
    r = random.Random(f'hc{n}-{seed}'); a = [r.randrange(1, 1 << n) for _ in range(n)]
    return _inst(a, sum(a) // 2 + r.randrange(-1000, 1000), 'hard_central')


def low_density_no(n, seed):
    """Numbers of 2n bits (density 1/2): solutions are rare; certified NO targets near S/2."""
    r = random.Random(f'ld{n}-{seed}')
    while True:
        a = [r.randrange(1, 1 << (2 * n)) for _ in range(n)]
        t = sum(a) // 2 + r.randrange(-(1 << n), 1 << n)
        d, w = certify(a, t)
        if d == 'no':
            return _inst(a, t, 'low_density_no', d, w)


def bit_growth(bits, seed, n=12):
    """FIXED n = 12, growing bit length: exposes algorithms that are polynomial in
    the numbers' VALUES but exponential in their BIT LENGTH (pseudo-polynomial)."""
    r = random.Random(f'bg{bits}-{seed}'); a = [r.randrange(1 << (bits - 1), 1 << bits) for _ in range(n)]
    S = r.sample(range(n), n // 2); t = sum(a[i] for i in S)
    return _inst(a, t, 'bit_growth', 'yes', sorted(S))


def cardinality_mod_trap(n, seed=0):
    """KH4 (ChatGPT, harness round 1). P = 61*127*251*509*1021; items alternate 2P+1, 4P+1;
    k = n/2; B = 3k made odd; t = P*B + k. NO: every subset sum is P*(even) + c, which forces
    c = k (since P > n) and then even = B (odd), impossible. Yet every k-subset matches t
    modulo each of the five primes. `seed` is ignored (the family is deterministic)."""
    from math import prod
    n = max(2, n - n % 2); P = prod((61, 127, 251, 509, 1021)); k = n // 2
    a = [P * 2 * (1 + i % 2) + 1 for i in range(n)]; B = 3 * k
    if B % 2 == 0:
        B += 1
    return _inst(a, P * B + k, 'cardinality_mod_trap')


def parity_quotient_trap(n, seed=0):
    """KH7 (ChatGPT): M = lcm(2,61,127,251,509,1021,2039,4093); items alternate 2M+1 and 4M+1;
    k = n/2; B = 3k made odd; t = M*B + k. Provably NO (every subset sum is M*(even) + c, so
    c = k and then even = B, odd, impossible), yet t lies inside the exact cardinality-k
    sum interval [2Mk+k, 4Mk+k] with the right joint residue. NO is analytic, so no solver
    run is needed; brute force confirms it in the tests for small n."""
    n = max(4, n - n % 2); M = 2 * 61 * 127 * 251 * 509 * 1021 * 2039 * 4093; k = n // 2
    a = [M * 2 * (1 + i % 2) + 1 for i in range(n)]; B = 3 * k
    if B % 2 == 0:
        B += 1
    return dict(a=a, t=M * B + k, truth='no', witness=None, family='parity_quotient_trap', n=n, bits=max(a).bit_length())


FAMILIES = dict(parity_quotient_trap=parity_quotient_trap, cardinality_mod_trap=cardinality_mod_trap, hard_planted=hard_planted, hard_no=hard_no, hard_central=hard_central,
                low_density_no=low_density_no, bit_growth=bit_growth)
