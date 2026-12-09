"""Representation engine: every YES is a verified witness; misses are NOT FOUND, never NO."""
import random
import pytest
import common, bcj, params
from confidence import lower_bound, reruns_needed, confident_search
from exact import mitm


@pytest.mark.parametrize('ms,slack', [((0,), 0), ((0, 0), 0), ((0, 0, 0), 2), ((1, 1, 1), 1)])
def test_planted_found_and_verified(ms, slack):
    n = 32; found = 0
    e = bcj.config(n, n // 2, ms, slack)
    for s in range(6):
        a, t, _ = common.planted(n, n, n // 2, 300 + s)
        r = bcj.rep_solve(a, t, n // 2, e, seed=s, iters=200)
        if r['result'] == 'YES':
            found += 1
            assert sum(a[i] for i in r['witness']) == t and len(r['witness']) == n // 2
    assert found >= 5


def test_big_numbers_exact_check():
    n = 32; e = bcj.config(n, 16, (0, 0), 0)
    rnd = random.Random(5)
    a = [rnd.randrange(1 << 100, 1 << 110) for _ in range(n)]
    sol = rnd.sample(range(n), 16); t = sum(a[i] for i in sol)
    r = bcj.rep_solve(a, t, 16, e, seed=1, iters=300)
    assert r['result'] == 'YES' and sum(a[i] for i in r['witness']) == t
    # same low 64 bits, different high bits: must not be reported
    r2 = bcj.rep_solve(a, t + (1 << 64), 16, e, seed=1, iters=20)
    assert r2['result'] == 'NOT FOUND'


def test_no_instance_is_not_found_never_no():
    n = 28; e = bcj.config(n, 14, (0, 0), 0)
    for s in range(30):
        a, _, _ = common.planted(n, n, 14, 600 + s)
        t = random.Random(s).randrange(sum(a) // 3, 2 * sum(a) // 3)
        if mitm(a, t)[0] == 'no':
            r = bcj.rep_solve(a, t, 14, e, seed=s, iters=5)
            assert r['result'] == 'NOT FOUND' and r['witness'] is None
            res = confident_search(a, t, 14, e, 0.5, target=1e-3, seed=s)
            assert res[0] == 'NOT FOUND' and 'not a proof of NO' in res[2]
            return
    pytest.skip('no NO instance found')


def test_reps_count_matches_bruteforce():
    import itertools
    n = 7
    for p, m, pA, mA, pB, mB in [(3, 0, 2, 0, 1, 0), (3, 0, 2, 1, 2, 1), (2, 1, 2, 1, 1, 1)]:
        x = [1] * p + [-1] * m + [0] * (n - p - m)
        cnt = 0
        for y in itertools.product((-1, 0, 1), repeat=n):
            z = [x[i] - y[i] for i in range(n)]
            if all(-1 <= v <= 1 for v in z) and y.count(1) == pA and y.count(-1) == mA and z.count(1) == pB and z.count(-1) == mB:
                cnt += 1
        assert params.reps(n, p, m, pA, mA, pB, mB) == cnt


def test_clopper_pearson():
    assert lower_bound(0, 10) == 0.0
    lo = lower_bound(30, 100)
    assert 0.21 < lo < 0.30
    assert reruns_needed(0.5) == 20
