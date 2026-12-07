"""Experiment (ChatGPT reslin round 4 proposal): a top-bit split refutation of BPHP.

Branch first on every pigeon's TOP bit. Under each top-bit pattern tau, the side holding more
pigeons has at least N/2 + 1 of them in N/2 holes, so a smaller pigeonhole finishes the leaf.
The smaller refutation uses only the low bits of N/2 + 1 chosen pigeons on that side. The whole
thing is an ordinary resolution proof, translated into syntactic R(lin) and checked rule by rule.
The point is to MEASURE where the size goes: the number of top-bit patterns (2^(N+1)) versus
the cost of each leaf."""
import sys
from reslin_syn import check, size, bphp
from from_resolution import translate
sys.setrecursionlimit(1_000_000)


def top_split_resolution(l):
    N = 2 ** l; m = N + 1; F = list(bphp(m, l)); top = l - 1
    proof = []; memo = {}; stats = {'leaves_tau': 0}
    by_var = {}
    for c in F:
        for v, _ in c:
            by_var.setdefault(v, []).append(c)

    def add(c, just):
        proof.append((c, just)); return len(proof) - 1

    def falsified(assign):
        for c in F:
            if all((v, not b) in assign for v, b in c):
                return c
        return None

    def solve(assign, order):
        c = falsified(assign)
        if c is not None:
            key = ('ax', c)
            if key not in memo:
                memo[key] = add(c, ('ax',))
            return memo[key]
        v = order(assign)
        i0 = solve(assign | {(v, False)}, order); i1 = solve(assign | {(v, True)}, order)
        c0, c1 = proof[i0][0], proof[i1][0]
        if (v, True) not in c0: return i0
        if (v, False) not in c1: return i1
        return add(frozenset((c0 - {(v, True)}) | (c1 - {(v, False)})), ('res', i0, i1, v))

    def order(assign):
        assigned = {v for v, _ in assign}
        for i in range(m):                                   # 1) all top bits first
            if (i, top) not in assigned:
                return (i, top)
        tau = {v[0]: b for v, b in assign if v[1] == top}
        ones = [i for i in range(m) if tau[i]]; zeros = [i for i in range(m) if not tau[i]]
        side = ones if len(ones) > N // 2 else zeros        # the overloaded half
        chosen = side[: N // 2 + 1]
        for i in chosen:                                     # 2) low bits of N/2 + 1 pigeons there
            for b in range(top):
                if (i, b) not in assigned:
                    return (i, b)
        raise RuntimeError('no branching variable left but no clause falsified')

    root = solve(frozenset(), order)
    assert proof[root][0] == frozenset()
    return F, proof


if __name__ == '__main__':
    import time
    from builder import hall_refute
    print(' N | top-bit patterns | top-split: resolution steps / R(lin) lines / size | Hall+interning size | tree baseline size')
    base = {2: 171, 4: 16395, 8: 137135207}
    for l in map(int, sys.argv[1:] or ['1', '2', '3']):
        N = 2 ** l; m = N + 1; dom = {(i, b) for i in range(m) for b in range(l)}; t0 = time.time()
        F, rp = top_split_resolution(l); steps = translate(F, rp); L = check(F, steps, dom); assert [] in L
        ts = size(L, 0); t1 = time.time() - t0
        p, r = hall_refute(l, intern=True); H = check(bphp(m, l), p.steps, dom); assert H[r] == []
        print(f' {N} | {2 ** m:,} | {len(rp):,} / {len(L):,} / {ts:,} ({t1:.0f}s) | {size(H, 0):,} | {base[N]:,}', flush=True)
