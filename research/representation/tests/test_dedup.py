"""dedup_mitm against the reviewed exact solvers (exact.mitm; ss.ss_heap for big integers)."""
import itertools, random
import pytest
from dedup import dedup_mitm
from exact import mitm
from ss import ss_heap
from rfamilies import FAMILIES


def reference(a, t):
    if sum(a) < (1 << 62):
        return mitm(a, t)[0]
    return ss_heap(a, t)[0]          # exact Python integers


def brute(a, t):
    n = len(a)
    return 'yes' if any(sum(a[i] for i in range(n) if m >> i & 1) == t for m in range(1 << n)) else 'no'


def random_instances(count=500, seed=12345):
    rnd = random.Random(seed)
    for k in range(count):
        n = rnd.randint(10, 30)
        bits = rnd.choice([6, 12, 24, 40, 63, 64, 65, 80, 100, 128])
        a = [rnd.randrange(1, 1 << bits) for _ in range(n)]
        mode = k % 4
        if mode == 0:                       # planted YES
            t = sum(rnd.sample(a, rnd.randint(0, n)))
        elif mode == 1:                     # planted +- 1 (near miss)
            t = sum(rnd.sample(a, rnd.randint(1, n))) + rnd.choice([-1, 1])
        elif mode == 2:                     # random target
            t = rnd.randrange(0, sum(a) + 1)
        else:                               # out of range / edge targets
            t = rnd.choice([0, sum(a), sum(a) + 1, -1, sum(a) // 2])
        yield n, bits, a, t


def test_500_random_against_exact():
    seen_big = yes = no = 0
    for n, bits, a, t in random_instances():
        d, w = dedup_mitm(a, t)
        assert d == reference(a, t), (n, bits, t)
        if d == 'yes':
            yes += 1
            assert sum(a[i] for i in w) == t and len(set(w)) == len(w)
        else:
            no += 1
        seen_big += sum(a) >= (1 << 64)
    assert seen_big >= 100 and yes >= 100 and no >= 100


def test_small_brute_force():
    rnd = random.Random(7)
    for _ in range(300):
        n = rnd.randint(1, 12)
        a = [rnd.randrange(0, rnd.choice([3, 10, 1000, 1 << 70])) for _ in range(n)]
        t = rnd.randrange(-1, sum(a) + 2)
        assert dedup_mitm(a, t)[0] == brute(a, t)


@pytest.mark.parametrize('fam', sorted(FAMILIES))
def test_families_n24(fam):
    for seed in range(4):
        for kind in ('planted', 'random'):
            a, t = FAMILIES[fam](24, seed, kind)
            d, w = dedup_mitm(a, t)
            assert d == reference(a, t)
            if d == 'yes':
                assert sum(a[i] for i in w) == t


def test_dedup_shrinks_repeats():
    a = [5] * 20 + [7] * 20
    st = {}
    assert dedup_mitm(a, 5 * 9 + 7 * 13, st)[0] == 'yes'
    assert max(h['peak'] for h in st['halves']) <= 21 * 21


def test_rejects_negative():
    with pytest.raises(ValueError):
        dedup_mitm([1, -2, 3], 1)
