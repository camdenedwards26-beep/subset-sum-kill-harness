"""Method zoo for Subset Sum. Every method: f(a, t, rng) -> ('yes', witness) | ('no', None) | ('unknown', None).
'yes' is always re-verified by the runner. Heuristics only ever say yes/unknown. Predictors say yes/no WITHOUT a witness
and are scored separately (they are guesses, not proofs).
POLY(n) = step budget for polynomial-budget heuristics."""
import sys, math, random, itertools, heapq
import numpy as np
sys.path.insert(0, __import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'..','..','..','..')))
import exact, ss, solve as hsolve, rep, prepass as hprep
import eng

def POLY(n): return 20 * n ** 3

def W(mask_or_list, n=None):
    return sorted(int(i) for i in mask_or_list)

# ---------------------------------------------------------------- EXACT: search
def _eng(**kw):
    def f(a, t, rng):
        eng.set_weights([0] * 6)
        r, nodes, w = eng.solve(a, t, cap=10 ** 12, **kw)
        return ('yes', w) if r == 1 else ('no', None)
    return f

def brute_force(a, t, rng):
    n = len(a)
    if n > 26: return ('unknown', None)
    s = exact.half_sums(a)
    hit = np.nonzero(s == t)[0]
    if len(hit) == 0: return ('no', None)
    m = int(hit[0]); return ('yes', [i for i in range(n) if (m >> i) & 1])

def gray_code(a, t, rng):
    # enumerate all subsets by Gray code, one add/remove per step (pure python, honest 2^n)
    n = len(a)
    if n > 24: return ('unknown', None)
    s = 0; inset = [False] * n
    if t == 0: return ('yes', [])
    for k in range(1, 1 << n):
        i = (k & -k).bit_length() - 1
        if inset[i]: s -= a[i]
        else: s += a[i]
        inset[i] = not inset[i]
        if s == t: return ('yes', [j for j in range(n) if inset[j]])
    return ('no', None)

def sparse_dp(a, t, rng):
    # set of reachable partial sums <= t, with "can still reach" pruning; parents for witness
    order = sorted(range(len(a)), key=lambda i: -a[i]); suf = [0] * (len(a) + 1)
    for k in range(len(a) - 1, -1, -1): suf[k] = suf[k + 1] + a[order[k]]
    layer = {0: None}; hist = []
    for k, i in enumerate(order):
        new = dict(layer)
        for s in layer:
            v = s + a[i]
            if v <= t and v not in new: new[v] = s
        layer = {s: p for s, p in new.items() if s + suf[k + 1] >= t}
        hist.append((i, layer))
        if t in layer: break
        if len(layer) > 3 * 10 ** 7: return ('unknown', None)
    if t not in layer: return ('no', None)
    w = []; cur = t
    for i, L in reversed(hist):
        if cur == 0: break
        p = L.get(cur)
        if p is not None and cur - a[i] == p: w.append(i); cur = p
    return ('yes', w) if sum(a[i] for i in w) == t else ('unknown', None)

def bitset_dp(a, t, rng):
    if t > 1 << 28: return ('unknown', None)   # memory limit: pseudo-polynomial in t
    reach = 1; mask = (1 << (t + 1)) - 1; layers = []
    for x in a:
        layers.append(reach); reach = (reach | (reach << x)) & mask
    if not (reach >> t) & 1: return ('no', None)
    w = []; cur = t
    for i in range(len(a) - 1, -1, -1):
        if (layers[i] >> cur) & 1: continue
        w.append(i); cur -= a[i]
    return ('yes', w)

def fft_dp(a, t, rng):
    # generating-function product with numpy FFT (pseudo-polynomial); exact via rounding of counts>0
    if t > 1 << 22: return ('unknown', None)
    poly = np.zeros(t + 1); poly[0] = 1
    for x in a:
        if x <= t: poly[x:] = np.minimum(1, poly[x:] + poly[:t + 1 - x])
    if poly[t] < 0.5: return ('no', None)
    r = bitset_dp(a, t, rng); return r

def mitm(a, t, rng):
    if sum(a) >= 1 << 62 or len(a) > 44: return ('unknown', None)
    d, w = exact.mitm(a, t); return (d, w)

def schroeppel_shamir(a, t, rng):
    d, w = ss.ss_mod(a, t); return (d, w)

def harness_pipeline(a, t, rng):
    d, w, info = hsolve.solve(a, t); return (d, w)

def rep_only(a, t, rng):
    # representation technique (HGJ-style), YES-only
    n = len(a)
    for k in sorted(range(1, n), key=lambda k: abs(k - n // 2))[:9]:
        w = rep.rep_search(a, t, k, np.random.default_rng(rng.randrange(2**31)), iters=15)
        if w is not None: return ('yes', list(map(int, w)))
    return ('unknown', None)

def ckk(a, t, rng):
    # Complete Karmarkar-Karp on the partition reduction: add item d=|S-2t| ; partition exists iff subset sums to t.
    S = sum(a); d = abs(S - 2 * t)
    if t < 0 or t > S: return ('no', None)
    items = a + ([d] if d > 0 else [])
    # Exact partition decision via CKK: search over differencing (subtract) vs combining (add)
    tot = sum(items)
    if tot % 2: return ('no', None)
    sys.setrecursionlimit(10000)
    nodes = [0]
    def rec(L):
        nodes[0] += 1
        if len(L) == 1: return L[0] == 0
        L = sorted(L, reverse=True)
        if L[0] > sum(L[1:]): return False           # largest can't be balanced
        if L[0] == sum(L[1:]): return True
        x, y, rest = L[0], L[1], L[2:]
        return rec(rest + [x - y]) or rec(rest + [x + y])
    ok = rec(items)
    if not ok: return ('no', None)
    return mitm(a, t, rng) if sum(a) < 1 << 62 else schroeppel_shamir(a, t, rng)  # witness recovery

def cga(a, t, rng):
    # Complete greedy for 2-way partition (Korf): assign largest-first to lighter side, with pruning; witness direct
    S = sum(a); d = abs(S - 2 * t)
    if t < 0 or t > S: return ('no', None)
    items = sorted([(x, i) for i, x in enumerate(a)] + ([(d, -1)] if d else []), reverse=True)
    tot = sum(x for x, _ in items)
    if tot % 2: return ('no', None)
    half = tot // 2; suf = [0] * (len(items) + 1)
    for k in range(len(items) - 1, -1, -1): suf[k] = suf[k + 1] + items[k][0]
    pick = []
    def rec(k, s1, s2):
        if s1 > half or s2 > half: return False
        if k == len(items): return s1 == s2
        if s1 + suf[k] < half or s2 + suf[k] < half: return False
        first = (1, 2) if s1 <= s2 else (2, 1)
        for side in first:
            if side == 1:
                pick.append(k)
                if rec(k + 1, s1 + items[k][0], s2): return True
                pick.pop()
            else:
                if rec(k + 1, s1, s2 + items[k][0]): return True
        return False
    sys.setrecursionlimit(10000)
    if not rec(0, 0, 0): return ('no', None)
    side = {items[k][1] for k in pick}
    # the side containing the dummy item d (or either side if d==0) determines which side sums to t
    if d and -1 in side:
        side = {i for i in range(len(a))} - side
        # side now is complement; check both
    w = sorted(i for i in side if i >= 0)
    if sum(a[i] for i in w) == t: return ('yes', w)
    w2 = sorted(set(range(len(a))) - set(w))
    return ('yes', w2) if sum(a[i] for i in w2) == t else ('unknown', None)

def cpsat(a, t, rng):
    from ortools.sat.python import cp_model
    if max(a) >= 1 << 62: return ('unknown', None)
    m = cp_model.CpModel(); x = [m.NewBoolVar('') for _ in a]
    m.Add(sum(ai * xi for ai, xi in zip(a, x)) == t)
    s = cp_model.CpSolver(); s.parameters.num_workers = 1; s.parameters.max_time_in_seconds = 1e9
    r = s.Solve(m)
    if r in (cp_model.OPTIMAL, cp_model.FEASIBLE): return ('yes', [i for i in range(len(a)) if s.Value(x[i])])
    if r == cp_model.INFEASIBLE: return ('no', None)
    return ('unknown', None)

def milp_highs(a, t, rng):
    from scipy.optimize import milp, LinearConstraint, Bounds
    if t > 2 ** 52: return ('unknown', None)   # float precision limit
    n = len(a); A = np.array([a], dtype=float)
    r = milp(np.zeros(n), constraints=LinearConstraint(A, t, t), integrality=np.ones(n), bounds=Bounds(0, 1))
    if r.status == 0:
        w = [i for i in range(n) if r.x[i] > 0.5]
        return ('yes', w) if sum(a[i] for i in w) == t else ('unknown', None)
    if r.status == 2: return ('no', None) if sum(a) < 2 ** 50 else ('unknown', None)  # float-exact range only
    return ('unknown', None)

def _cnf(a, t):
    """CNF: binary adder tree computing sum(x_i * a_i) == t. Returns (clauses, xvars, nvars)."""
    from pysat.formula import IDPool
    pool = IDPool(); C = []
    x = [pool.id(('x', i)) for i in range(len(a))]
    T = pool.id('TRUE'); C.append([T])
    def const(b): return T if b else -T
    def AND(p, q):
        z = pool.id(); C.extend([[-z, p], [-z, q], [z, -p, -q]]); return z
    def XOR(p, q):
        z = pool.id(); C.extend([[-z, p, q], [-z, -p, -q], [z, -p, q], [z, p, -q]]); return z
    def OR(p, q):
        z = pool.id(); C.extend([[z, -p], [z, -q], [-z, p, q]]); return z
    def add(A, B):
        L = max(len(A), len(B)) + 1; A = A + [-T] * (L - len(A)); B = B + [-T] * (L - len(B)); out = []; c = -T
        for k in range(L):
            s1 = XOR(A[k], B[k]); out.append(XOR(s1, c)); c = OR(AND(A[k], B[k]), AND(s1, c))
        return out
    nums = []
    for i, ai in enumerate(a):
        nums.append([x[i] if (ai >> k) & 1 else -T for k in range(ai.bit_length())])
    while len(nums) > 1:
        nxt = [add(nums[j], nums[j + 1]) for j in range(0, len(nums) - 1, 2)]
        if len(nums) % 2: nxt.append(nums[-1])
        nums = nxt
    S = nums[0]; L = max(len(S), t.bit_length())
    S = S + [-T] * (L - len(S))
    for k in range(L): C.append([S[k]] if (t >> k) & 1 else [-S[k]])
    return C, x

def _sat(name):
    def f(a, t, rng):
        from pysat.solvers import Solver
        if t > sum(a): return ('no', None)
        C, x = _cnf(a, t)
        with Solver(name=name, bootstrap_with=C) as s:
            if s.solve():
                m = set(v for v in s.get_model() if v > 0)
                return ('yes', [i for i in range(len(a)) if x[i] in m])
            return ('no', None)
    return f

# ---------------------------------------------------------------- POLY-BUDGET HEURISTICS (yes / unknown)
def _ret(a, t, sel):
    w = [i for i in range(len(a)) if sel[i]]
    return ('yes', w) if sum(a[i] for i in w) == t else ('unknown', None)

def greedy(a, t, rng):
    sel = [0] * len(a); r = t
    for i in sorted(range(len(a)), key=lambda i: -a[i]):
        if a[i] <= r: sel[i] = 1; r -= a[i]
    return _ret(a, t, sel)

def greedy_all_starts(a, t, rng):
    n = len(a); order = sorted(range(n), key=lambda i: -a[i])
    for s in range(n):
        for j in range(n):
            sel = [0] * n; r = t
            for i in [order[s], order[j]] + order:
                if not sel[i] and a[i] <= r: sel[i] = 1; r -= a[i]
            if r == 0: return _ret(a, t, sel)
    return ('unknown', None)

def kk_heuristic(a, t, rng):
    # Karmarkar-Karp differencing on partition reduction, reconstruct sides
    S = sum(a); d = abs(S - 2 * t); items = [(-x, [i], []) for i, x in enumerate(a)]
    if d: items.append((-d, [-1], []))
    heapq.heapify(items)
    while len(items) > 1:
        x1, A1, B1 = heapq.heappop(items); x2, A2, B2 = heapq.heappop(items)
        heapq.heappush(items, (x1 - x2, A1 + B2, B1 + A2))
    v, A, B = items[0]
    for side in (A, B):
        w = [i for i in side if i >= 0]
        if sum(a[i] for i in w) == t: return ('yes', sorted(w))
    return ('unknown', None)

def random_sampling(a, t, rng):
    n = len(a); B = POLY(n) // n
    for _ in range(B):
        m = rng.getrandbits(n); w = [i for i in range(n) if (m >> i) & 1]
        if sum(a[i] for i in w) == t: return ('yes', w)
    return ('unknown', None)

def _local(a, t, rng, mode):
    n = len(a); steps = POLY(n)
    sel = [rng.random() < 0.5 for _ in range(n)]; s = sum(a[i] for i in range(n) if sel[i])
    T0 = max(a); tabu = [0] * n; it = 0; mv = 0; stall = 0; bestseen = abs(s - t)
    best = abs(s - t)
    while it < steps:
        it += 1
        if s == t: return _ret(a, t, sel)
        if mode == 'hill' or mode == 'tabu':
            bi, bv = -1, None
            for i in range(n):
                if mode == 'tabu' and tabu[i] > mv: continue
                v = abs(s + (-a[i] if sel[i] else a[i]) - t)
                if bv is None or v < bv: bi, bv = i, v
            it += n - 1
            if bi < 0: continue
            if mode == 'hill' and bv >= abs(s - t):
                # restart
                sel = [rng.random() < 0.5 for _ in range(n)]; s = sum(a[i] for i in range(n) if sel[i]); continue
            s += -a[bi] if sel[bi] else a[bi]; sel[bi] = not sel[bi]; mv += 1; tabu[bi] = mv + n // 3 + rng.randrange(3)
        elif mode == 'anneal':
            temp = T0 * (1 - it / steps) ** 3 + 1e-9
            i = rng.randrange(n); ns = s + (-a[i] if sel[i] else a[i])
            dlt = abs(ns - t) - abs(s - t)
            if dlt <= 0 or rng.random() < math.exp(-dlt / temp): s = ns; sel[i] = not sel[i]
        elif mode == 'swap':   # 1-flip or 2-swap moves, first improvement
            i = rng.randrange(n); j = rng.randrange(n)
            if sel[i] != sel[j]:
                ns = s + (a[j] - a[i] if sel[i] else a[i] - a[j])
            else:
                ns = s + (-a[i] if sel[i] else a[i]); j = -1
            if abs(ns - t) <= abs(s - t):
                if abs(ns - t) < abs(s - t): stall = 0
                s = ns; sel[i] = not sel[i]
                if j >= 0: sel[j] = not sel[j]
            stall += 1
            if stall > 20 * n:
                sel = [rng.random() < 0.5 for _ in range(n)]; s = sum(a[k] for k in range(n) if sel[k]); stall = 0
        elif mode == 'walk':   # WalkSAT-like: with prob p random flip else greedy flip
            if rng.random() < 0.3:
                i = rng.randrange(n)
            else:
                i = min(range(n), key=lambda i: abs(s + (-a[i] if sel[i] else a[i]) - t)); it += n - 1
            s += -a[i] if sel[i] else a[i]; sel[i] = not sel[i]
    return _ret(a, t, sel)

def hill_climb(a, t, rng): return _local(a, t, rng, 'hill')
def sim_anneal(a, t, rng): return _local(a, t, rng, 'anneal')
def tabu_search(a, t, rng): return _local(a, t, rng, 'tabu')
def swap_search(a, t, rng): return _local(a, t, rng, 'swap')
def walk_search(a, t, rng): return _local(a, t, rng, 'walk')

def parallel_tempering(a, t, rng):
    n = len(a); K = 8; steps = POLY(n) // K; T0 = max(a)
    temps = [T0 * (0.5 ** k) for k in range(K)]
    reps = [[rng.random() < 0.5 for _ in range(n)] for _ in range(K)]
    sums = [sum(a[i] for i in range(n) if r[i]) for r in reps]
    for it in range(steps):
        for k in range(K):
            i = rng.randrange(n); ns = sums[k] + (-a[i] if reps[k][i] else a[i])
            d = abs(ns - t) - abs(sums[k] - t)
            if d <= 0 or rng.random() < math.exp(-d / temps[k]): sums[k] = ns; reps[k][i] = not reps[k][i]
            if sums[k] == t: return _ret(a, t, reps[k])
        if it % 10 == 0:
            k = rng.randrange(K - 1); e1, e2 = abs(sums[k] - t), abs(sums[k + 1] - t)
            if rng.random() < math.exp(min(0, (e1 - e2) * (1 / temps[k] - 1 / temps[k + 1]))):
                reps[k], reps[k + 1] = reps[k + 1], reps[k]; sums[k], sums[k + 1] = sums[k + 1], sums[k]
    return ('unknown', None)

def genetic(a, t, rng):
    n = len(a); P = 4 * n; gens = POLY(n) // (P * n) + 1
    pop = [[rng.random() < 0.5 for _ in range(n)] for _ in range(P)]
    f = lambda s: abs(sum(a[i] for i in range(n) if s[i]) - t)
    for g in range(gens):
        pop.sort(key=f)
        if f(pop[0]) == 0: return _ret(a, t, pop[0])
        el = pop[:P // 4]; new = el[:]
        while len(new) < P:
            p, q = rng.choice(el), rng.choice(el); c = rng.randrange(n)
            ch = p[:c] + q[c:]
            for _ in range(1 + rng.randrange(2)): j = rng.randrange(n); ch[j] = not ch[j]
            new.append(ch)
        pop = new
    pop.sort(key=f); return _ret(a, t, pop[0])

def cross_entropy(a, t, rng):
    n = len(a); P = 5 * n; it = POLY(n) // (P * n) + 1; p = np.full(n, 0.5); A = np.array(a, dtype=object)
    nr = np.random.default_rng(rng.randrange(2 ** 31))
    for _ in range(it):
        X = nr.random((P, n)) < p
        sums = np.array([sum(int(a[i]) for i in np.nonzero(row)[0]) for row in X], dtype=object)
        err = np.array([abs(int(s) - t) for s in sums], dtype=float)
        if (err == 0).any(): return _ret(a, t, X[int(np.argmin(err))])
        el = X[np.argsort(err)[:P // 10]]; p = 0.7 * p + 0.3 * el.mean(0); p = np.clip(p, 0.02, 0.98)
    return ('unknown', None)

def ant_colony(a, t, rng):
    n = len(a); ants = n; iters = POLY(n) // (ants * n) + 1; tau = [1.0] * n; bestw = None
    for _ in range(iters):
        sols = []
        for _ in range(ants):
            r = t; sel = [False] * n; cand = list(range(n)); rng.shuffle(cand)
            for i in sorted(cand, key=lambda i: -tau[i] * rng.random()):
                if a[i] <= r and rng.random() < 0.5 + 0.4 * math.tanh(tau[i] - 1): sel[i] = True; r -= a[i]
            if r == 0: return _ret(a, t, sel)
            sols.append((r, sel))
        sols.sort(key=lambda s: s[0])
        tau = [0.9 * x for x in tau]
        for r, sel in sols[:3]:
            for i in range(n):
                if sel[i]: tau[i] += 0.3
    return ('unknown', None)

def binary_pso(a, t, rng):
    n = len(a); P = 2 * n; it = POLY(n) // (P * n) + 1; nr = np.random.default_rng(rng.randrange(2 ** 31))
    X = nr.random((P, n)) < 0.5; V = np.zeros((P, n))
    f = lambda x: abs(sum(int(a[i]) for i in np.nonzero(x)[0]) - t)
    pb = X.copy(); pbf = np.array([f(x) for x in X], dtype=float); g = pb[np.argmin(pbf)].copy()
    for _ in range(it):
        V = 0.7 * V + 1.5 * nr.random((P, n)) * (pb.astype(float) - X) + 1.5 * nr.random((P, n)) * (g.astype(float) - X)
        X = nr.random((P, n)) < 1 / (1 + np.exp(-V))
        fx = np.array([f(x) for x in X], dtype=float)
        if (fx == 0).any(): return _ret(a, t, X[int(np.argmin(fx))])
        imp = fx < pbf; pb[imp] = X[imp]; pbf[imp] = fx[imp]; g = pb[np.argmin(pbf)].copy()
    return ('unknown', None)

def beam_search(a, t, rng):
    # layer by layer over items (desc), keep the B partial sums whose remaining need is most "reachable"
    n = len(a); B = max(4, POLY(n) // (n * n)); order = sorted(range(n), key=lambda i: -a[i])
    suf = [0] * (n + 1)
    for k in range(n - 1, -1, -1): suf[k] = suf[k + 1] + a[order[k]]
    beam = [(0, ())]
    for k, i in enumerate(order):
        nb = {}
        for s, picks in beam:
            for s2, p2 in ((s, picks), (s + a[i], picks + (i,))):
                if s2 <= t and s2 + suf[k + 1] >= t and s2 not in nb: nb[s2] = p2
        if t in nb: return ('yes', list(nb[t]))
        # score: prefer needs near half of remaining mass (most subsets land there)
        items = sorted(nb.items(), key=lambda kv: abs((t - kv[0]) - suf[k + 1] / 2))
        beam = [(s, p) for s, p in items[:B]]
        if not beam: break
    return ('unknown', None)

def truncated_dfs(a, t, rng):
    r, nodes, w = eng.solve(a, t, order=0, lookahead=1, cap=POLY(len(a)))
    return ('yes', w) if r == 1 else ('unknown', None)

def luby_restart_dfs(a, t, rng):
    # randomized-order DFS restarts with Luby budgets, total POLY(n)
    n = len(a); used = 0; k = 1
    def luby(i):
        kk = 1
        while (1 << kk) - 1 < i: kk += 1
        return 1 << (kk - 1) if (1 << kk) - 1 == i else luby(i - (1 << (kk - 1)) + 1)
    while used < POLY(n):
        b = 100 * luby(k); k += 1; perm = list(range(n)); rng.shuffle(perm)
        r, nodes, w = eng.solve([a[i] for i in perm], t, order=2, lookahead=1, cap=b); used += nodes
        if r == 1: return ('yes', [perm[i] for i in w])
    return ('unknown', None)

def large_neighborhood(a, t, rng):
    # fix all but 14 random items, solve the free part exactly (2^7 MITM-ish), repeat; poly budget
    n = len(a); sel = [rng.random() < 0.5 for _ in range(n)]; free = min(14, n); used = 0
    while used < POLY(n):
        F = rng.sample(range(n), free); fixed = sum(a[i] for i in range(n) if sel[i] and i not in F)
        need = t - fixed; sub = [a[i] for i in F]; used += 1 << free
        if 0 <= need <= sum(sub):
            s = exact.half_sums(sub); hit = np.nonzero(s == need)[0]
            if len(hit):
                m = int(hit[0])
                for j, i in enumerate(F): sel[i] = bool((m >> j) & 1)
                return _ret(a, t, sel)
            # move to the closest reachable sum (improvement step)
            j = int(np.argmin(np.abs(s - need))); m = j
            for jj, i in enumerate(F): sel[i] = bool((m >> jj) & 1)
    return ('unknown', None)

def lp_rounding(a, t, rng):
    from scipy.optimize import linprog
    n = len(a); used = 0; A = np.array([a], float)
    while used < POLY(n):
        c = np.array([rng.gauss(0, 1) for _ in range(n)])
        r = linprog(c, A_eq=A, b_eq=[float(t)], bounds=[(0, 1)] * n, method='highs'); used += n * n * 5
        if r.status != 0: return ('unknown', None)
        sel = [rng.random() < x for x in r.x]
        # repair greedily
        s = sum(a[i] for i in range(n) if sel[i])
        for i in sorted(range(n), key=lambda i: -a[i]):
            if s == t: break
            if sel[i] and s - a[i] >= t: sel[i] = False; s -= a[i]
            elif not sel[i] and s + a[i] <= t: sel[i] = True; s += a[i]
        if s == t: return _ret(a, t, sel)
    return ('unknown', None)

def gradient_relax(a, t, rng):
    # continuous relaxation: minimize ((a.x - t)/scale)^2 + lam * sum x(1-x), x in [0,1]; random restarts, round
    n = len(a); A = np.array(a, float); sc = float(max(a)); used = 0; nr = np.random.default_rng(rng.randrange(2 ** 31))
    while used < POLY(n):
        x = nr.random(n); lam = 0.0
        for k in range(200):
            r = (A @ x - t) / sc
            g = 2 * r * A / sc + lam * (1 - 2 * x)
            x = np.clip(x - 0.05 * g, 0, 1); lam = min(2.0, lam + 0.01)
        used += 200 * n
        sel = list(x > 0.5); s = sum(a[i] for i in range(n) if sel[i])
        for i in np.argsort(-np.abs(x - 0.5))[::-1]:     # least confident first
            if s == t: break
            ns = s - a[i] if sel[i] else s + a[i]
            if abs(ns - t) < abs(s - t): sel[i] = not sel[i]; s = ns
        if s == t: return _ret(a, t, sel)
    return ('unknown', None)

def _lattice(a, t, block):
    from fpylll import IntegerMatrix, LLL, BKZ
    from fpylll.algorithms.bkz2 import BKZReduction
    n = len(a); N = int(math.isqrt(n)) + 1
    # CJLOSS basis: rows b_i = (2 e_i, N a_i), last row (1,...,1, N t); solution vector has entries +-1 and last coord 0
    M = IntegerMatrix(n + 1, n + 1)
    for i in range(n):
        M[i, i] = 2; M[i, n] = N * a[i]
    for j in range(n): M[n, j] = 1
    M[n, n] = N * t
    LLL.reduction(M)
    if block:
        BKZ.reduction(M, BKZ.Param(block_size=min(block, n + 1), max_loops=8))
    for r in range(M.nrows):
        v = [M[r, j] for j in range(n + 1)]
        if v[n] != 0: continue
        if all(abs(x) == 1 for x in v[:n]):
            for sgn in (1, -1):
                w = [i for i in range(n) if sgn * v[i] == -1]
                if sum(a[i] for i in w) == t: return ('yes', w)
                w = [i for i in range(n) if sgn * v[i] == 1]
                if sum(a[i] for i in w) == t: return ('yes', w)
    return ('unknown', None)

def lattice_lll(a, t, rng): return _lattice(a, t, 0)
def lattice_bkz10(a, t, rng): return _lattice(a, t, 10)
def lattice_bkz20(a, t, rng): return _lattice(a, t, 20)
def lattice_bkz30(a, t, rng): return _lattice(a, t, 30)

def lll_then_local(a, t, rng):
    r = lattice_lll(a, t, rng)
    return r if r[0] == 'yes' else large_neighborhood(a, t, rng)

def fptas_repair(a, t, rng):
    # approximate DP: round values to top ~2 log n bits, DP over rounded sums keeping one witness each, check exact; poly
    n = len(a); keep = max(1, int(2 * math.log2(n)) + 4); sh = max(0, max(a).bit_length() - keep)
    tr = t >> sh; table = {0: ()}
    for i in range(n):
        v = a[i] >> sh; new = dict(table)
        for s, w in table.items():
            if s + v <= tr + n and s + v not in new: new[s + v] = w + (i,)
        table = new
    for s in range(max(0, tr - n), tr + n + 1):
        w = table.get(s)
        if w is not None and sum(a[i] for i in w) == t: return ('yes', list(w))
    return ('unknown', None)

def grasp(a, t, rng):
    n = len(a); used = 0
    while used < POLY(n):
        sel = [False] * n; r = t
        for i in sorted(range(n), key=lambda i: -a[i] * rng.uniform(0.6, 1.0)):
            if a[i] <= r: sel[i] = True; r -= a[i]
        used += n
        # local 1-1 swap improvement pass
        improved = True
        while improved and r != 0 and used < POLY(n):
            improved = False
            for i in range(n):
                if not sel[i]: continue
                for j in range(n):
                    if sel[j]: continue
                    nr = r + a[i] - a[j]
                    if 0 <= nr < r: sel[i] = False; sel[j] = True; r = nr; improved = True; break
                used += n
                if improved: break
        if r == 0: return _ret(a, t, sel)
    return ('unknown', None)

def mod_dp_guided(a, t, rng):
    # residue DP mod a random prime picks a residue-consistent subset; accept only if exact (poly per prime)
    n = len(a); used = 0
    while used < POLY(n):
        p = rng.randrange(n * n, 4 * n * n) | 1
        reach = [dict() for _ in range(n + 1)]; reach[0][0] = None
        for i in range(n):
            reach[i + 1] = dict(reach[i])
            for r in reach[i]:
                reach[i + 1].setdefault((r + a[i]) % p, (r, i))
        used += n * p
        if t % p not in reach[n]: return ('unknown', None)
        # walk back a random-ish path
        w = []; r = t % p; i = n
        while i > 0:
            v = reach[i].get(r)
            if v is not None and v is not None and i - 1 >= 0 and r in reach[i] and r not in reach[i - 1]:
                pr, ii = v; w.append(ii); r = pr
            i -= 1
        if sum(a[i] for i in w) == t: return ('yes', sorted(w))
    return ('unknown', None)

# ---------------------------------------------------------------- REGISTRY
EXACT = {
 'brute_force': brute_force, 'gray_code_enum': gray_code,
 'dfs_desc': _eng(order=0, lookahead=1), 'dfs_asc': _eng(order=1, lookahead=1), 'dfs_given_order': _eng(order=2, lookahead=1),
 'dfs_exclude_first': _eng(order=0, branch=1, lookahead=1), 'dfs_memo': _eng(order=0, memo=1, lookahead=1),
 'dfs_mod210_memo(learned)': _eng(order=0, branch=1, memo=1, modprune=210, lookahead=1),
 'dfs_closest_fit': _eng(order=3), 'dfs_largest_fit': _eng(order=4),
 'sparse_set_dp': sparse_dp, 'bitset_dp': bitset_dp, 'fft_generating_fn': fft_dp,
 'meet_in_middle': mitm, 'schroeppel_shamir': schroeppel_shamir, 'harness_pipeline': harness_pipeline,
 'complete_karmarkar_karp': ckk, 'complete_greedy_partition': cga,
 'cp_sat_ortools': cpsat, 'milp_highs': milp_highs,
 'sat_cadical': _sat('cadical153'), 'sat_glucose': _sat('glucose4'), 'sat_minisat': _sat('minisat22'),
}
HEUR = {
 'representation_HGJ': rep_only,
 'greedy': greedy, 'greedy_all_starts': greedy_all_starts, 'karmarkar_karp': kk_heuristic, 'random_sampling': random_sampling,
 'hill_climb_restarts': hill_climb, 'simulated_annealing': sim_anneal, 'tabu_search': tabu_search, 'swap_search': swap_search,
 'walk_search': walk_search, 'parallel_tempering': parallel_tempering, 'genetic_algorithm': genetic, 'cross_entropy': cross_entropy,
 'ant_colony': ant_colony, 'binary_pso': binary_pso, 'beam_search': beam_search, 'truncated_dfs': truncated_dfs,
 'luby_restart_dfs': luby_restart_dfs, 'large_neighborhood': large_neighborhood, 'lp_rounding': lp_rounding,
 'gradient_relaxation': gradient_relax, 'lattice_LLL': lattice_lll, 'lattice_BKZ10': lattice_bkz10,
 'lattice_BKZ20': lattice_bkz20, 'lattice_BKZ30': lattice_bkz30, 'LLL_then_LNS': lll_then_local,
 'fptas_rounding': fptas_repair, 'grasp': grasp, 'modular_dp_guided': mod_dp_guided,
}
