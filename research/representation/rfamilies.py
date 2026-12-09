"""Instance families for Task 0 (all at a chosen n; each returns (a, t, label))."""
import random


def _target(rnd, a, kind):
    if kind == 'planted':
        sol = rnd.sample(range(len(a)), len(a) // 2)
        return sum(a[i] for i in sol)
    return rnd.randrange(sum(a) // 4, 3 * sum(a) // 4)   # 'random': YES or NO, decided exactly


def random_density1(n, seed, kind):
    rnd = random.Random(seed); a = [rnd.randrange(1, 1 << n) for _ in range(n)]
    return a, _target(rnd, a, kind)


def crowded_small(n, seed, kind, top=1000):
    rnd = random.Random(seed); a = [rnd.randrange(1, top) for _ in range(n)]
    return a, _target(rnd, a, kind)


def repeated4(n, seed, kind):
    rnd = random.Random(seed); base = [rnd.randrange(1, 1 << n) for _ in range(n // 4)]
    a = [v for v in base for _ in range(4)]; rnd.shuffle(a)
    return a, _target(rnd, a, kind)


def near_repeat(n, seed, kind, noise_bits):
    rnd = random.Random(seed); base = [rnd.randrange(1 << 20, 1 << n) for _ in range(n // 4)]
    a = [v + rnd.randrange(1 << noise_bits) for v in base for _ in range(4)]; rnd.shuffle(a)
    return a, _target(rnd, a, kind)


def _prime_near(x, rnd):
    from ss import _is_prime
    while True:
        m = rnd.randrange(x, 2 * x)
        if _is_prime(m):
            return m


def disguised(n, seed, kind, small_bits=8):
    """a_i = s_i * w mod M with s_i small: hides the small-number structure."""
    rnd = random.Random(seed); M = _prime_near(1 << n, rnd); w = rnd.randrange(2, M - 1)
    s = [rnd.randrange(1, 1 << small_bits) for _ in range(n)]
    a = [si * w % M for si in s]
    return a, _target(rnd, a, kind)


def arith_prog(n, seed, kind):
    rnd = random.Random(seed); c = rnd.randrange(1, 1 << 30); d = rnd.randrange(1, 1 << 20)
    a = [c + i * d for i in range(n)]; rnd.shuffle(a)
    return a, _target(rnd, a, kind)


FAMILIES = {
    'random_density1': random_density1,
    'crowded_small': crowded_small,
    'repeated_x4': repeated4,
    'near_repeat_3bit': lambda n, s, k: near_repeat(n, s, k, 3),
    'near_repeat_10bit': lambda n, s, k: near_repeat(n, s, k, 10),
    'disguised': disguised,
    'arith_prog': arith_prog,
}
