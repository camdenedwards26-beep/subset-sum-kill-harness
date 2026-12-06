"""Candidate algorithms. Each one CLAIMS to decide subset sum.

Interface: candidate(a, t, steps) -> ('yes', witness_or_None) or ('no', None).
A candidate must always answer yes or no; it may not say "unknown".
`steps.tick(k)` counts elementary operations (the candidate's own honest
accounting); the harness also measures wall time.

The first four are representative "fast" ideas (several come from this
project's own history). The last is the reviewed exact reference: correct
but exponential, included to show how the growth test looks on a correct
algorithm.
"""
from prepass import prepass, residues_reachable
from solve import solve


class StepLimit(Exception):
    pass


class Steps:
    def __init__(self, budget=None):
        self.n = 0; self.budget = budget

    def tick(self, k=1):
        self.n += k
        if self.budget is not None and self.n > self.budget:
            raise StepLimit


def greedy(a, t, steps):
    """CLAIM: taking the largest item that still fits, repeatedly, finds a solution whenever one exists."""
    rem = t; pick = []
    order = sorted(range(len(a)), key=lambda i: -a[i]); steps.tick(len(a) * max(1, len(a).bit_length()))
    for i in order:
        steps.tick()
        if a[i] <= rem:
            rem -= a[i]; pick.append(i)
    return ('yes', pick) if rem == 0 else ('no', None)


def modular_fingerprint(a, t, steps, primes=(61, 127, 251, 509, 1021, 2039, 4093)):
    """CLAIM: if the target is in range and reachable modulo several primes, it is reachable.
    (The 'modular fingerprint' idea from the project archive, used as a decider.)"""
    steps.tick(len(a))
    if t < 0 or t > sum(a):
        return 'no', None
    for p in primes:
        steps.tick(len(a) * p // 64 + 1)
        if not (residues_reachable(a, p) >> (t % p)) & 1:
            return 'no', None
    return 'yes', None


def local_consistency(a, t, steps, k=6, primes=(61, 127, 251)):
    """CLAIM (AJRC-style): run the sound reductions, then make small overlapping groups
    of k items arc-consistent (each group keeps only assignments whose residual target
    passes range + modular checks on the other items, and overlapping groups must
    agree). If no group is emptied, the instance is satisfiable.
    Every deduction is sound; the CLAIM that local consistency implies a solution is the
    part under test. Polynomial: O(n * 2^k * n * p) for fixed k and primes."""
    dec, items, rt, lift = prepass(a, t)
    steps.tick(len(a) ** 2)
    if dec != 'residual':
        return (dec, lift() if dec == 'yes' else None)
    vals = sorted(v for _, v in items); n = len(vals)
    if n <= k:
        for m in range(1 << n):
            steps.tick()
            if sum(vals[i] for i in range(n) if m >> i & 1) == rt:
                return 'yes', None
        return 'no', None
    starts = list(range(0, n - k + 1, max(1, k // 2)))
    if starts[-1] != n - k:
        starts.append(n - k)
    groups = [list(range(s, s + k)) for s in starts]
    domains = []
    for g in groups:
        rest = [vals[i] for i in range(n) if i not in g]; total = sum(rest)
        reach = []
        for p in primes:
            steps.tick(len(rest) * p // 64 + 1); reach.append((p, residues_reachable(rest, p)))
        dom = []
        for m in range(1 << k):
            steps.tick()
            r = rt - sum(vals[g[j]] for j in range(k) if m >> j & 1)
            if 0 <= r <= total and all((b >> (r % p)) & 1 for p, b in reach):
                dom.append(m)
        domains.append(dom)
    changed = True
    while changed and all(domains):
        changed = False
        for x in range(len(groups) - 1):
            y = x + 1
            shared = sorted(set(groups[x]) & set(groups[y]))
            px = [groups[x].index(v) for v in shared]; py = [groups[y].index(v) for v in shared]
            proj = lambda m, pos: tuple((m >> q) & 1 for q in pos)
            steps.tick(len(domains[x]) + len(domains[y]))
            common = {proj(m, px) for m in domains[x]} & {proj(m, py) for m in domains[y]}
            nx = [m for m in domains[x] if proj(m, px) in common]; ny = [m for m in domains[y] if proj(m, py) in common]
            if len(nx) != len(domains[x]) or len(ny) != len(domains[y]):
                changed = True
            domains[x], domains[y] = nx, ny
    return ('no', None) if not all(domains) else ('yes', None)


def bitset_dp(a, t, steps):
    """CLAIM: the classic dynamic program is 'polynomial' (it is: in the VALUE of t,
    i.e. pseudo-polynomial). Correct on every input; the growth test is the point."""
    if t < 0 or t > sum(a):
        return 'no', None
    words = (t + 1 + 63) // 64
    steps.tick(len(a) * words)          # charge the whole table up front (before allocating it)
    reach = 1; mask = (1 << (t + 1)) - 1
    for v in a:
        if v > t:                       # review audit 5: never build a shift wider than the table
            continue
        reach = (reach | (reach << v)) & mask
    return ('yes', None) if (reach >> t) & 1 else ('no', None)


def meet_in_the_middle(a, t, steps):
    """The reviewed exact reference (Horowitz–Sahni meet-in-the-middle). Correct on every
    input; included to show what the growth test reports for a correct exponential
    algorithm. Steps = subset sums enumerated (2^(n/2) per half) plus sorting."""
    from exact import mitm
    h = len(a) // 2
    m = (1 << h) + (1 << (len(a) - h)); steps.tick(m * max(1, m.bit_length()))
    if sum(a) >= (1 << 62):
        d, w, _ = solve(a, t, rep_iters=0); return d, w
    return mitm(a, t)


def cardinality_modular(a, t, steps, primes=(61, 127, 251, 509, 1021)):
    """CLAIM (proposed by ChatGPT, harness round 1): run the sound reductions, then for each prime
    track which residues are reachable with EXACTLY c items, for every c in the cardinality window;
    if some cardinality is consistent with every prime, the instance is satisfiable.
    Stronger than independent modular checks; polynomial for fixed primes."""
    st = {}; d, items, rt, lift = prepass(a, t, stats=st)
    steps.tick(len(a) ** 2)
    if d != 'residual':
        return (d, lift() if d == 'yes' else None)
    vals = sorted(v for _, v in items); n = len(vals); lo, hi = st['k_range']; ks = set(range(lo, hi + 1))
    for p in primes:
        b = [1] + [0] * n; mask = (1 << p) - 1
        for j, v in enumerate(vals):
            r = v % p
            for k in range(j + 1, 0, -1):
                steps.tick(p // 64 + 1)
                b[k] |= ((b[k - 1] << r) | (b[k - 1] >> (p - r))) & mask
        ks = {k for k in ks if b[k] >> (rt % p) & 1}
    return ('yes', None) if ks else ('no', None)


JOINT_M = 2 * 61 * 127 * 251 * 509 * 1021 * 2039 * 4093


def joint_envelope(a, t, steps, M=JOINT_M):
    """CLAIM (ChatGPT, harness round 2, KH7): for every exact cardinality c and joint residue
    r mod M, track the minimum and maximum attainable subset sums; accept iff t lies inside
    one of these intervals with the right residue. Stronger than independent moduli: it keeps
    joint congruence and exact cardinality-conditioned extrema. (Sparse states; the state
    count is not polynomially bounded in general.)"""
    d = {(0, 0): (0, 0)}
    for v in a:
        nxt = dict(d)
        for (k, r), (lo, hi) in d.items():
            steps.tick()
            key = (k + 1, (r + v) % M); l, u = lo + v, hi + v
            if key in nxt:
                l, u = min(l, nxt[key][0]), max(u, nxt[key][1])
            nxt[key] = (l, u)
        d = nxt
    return ('yes', None) if any(r == t % M and lo <= t <= hi for (k, r), (lo, hi) in d.items()) else ('no', None)


CANDIDATES = dict(joint_envelope=joint_envelope, cardinality_modular=cardinality_modular, greedy=greedy, modular_fingerprint=modular_fingerprint,
                  local_consistency=local_consistency, bitset_dp=bitset_dp,
                  meet_in_the_middle=meet_in_the_middle)
