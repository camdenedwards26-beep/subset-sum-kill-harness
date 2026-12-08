"""Proof reuse + conditional dominoes for BPHP, as a lemma DAG.

Lemma L(P, pre): "the pigeons in P (|P| = N/2^d + 1) do not all have top-d bits equal to pre".
- d = l: |P| = 2 and pre is a full hole, so L is a BPHP axiom.
- d = 0: P = all N+1 pigeons, pre = (), so L is the empty clause (the refutation).
To derive L(P, pre): branch on the next bit of P's pigeons in order (a conditional domino). As soon as k+1 of them
(k = N/2^(d+1)) share a value v, the branch closes with the child lemma L(first k+1 of them, pre+v).
Every lemma is derived ONCE and reused (proof reuse). The result is an ordinary DAG resolution proof, translated to
syntactic R(lin) and checked rule by rule with reslin_syn.check."""
import sys, math, time
from reslin_syn import check, size, bphp
from from_resolution import translate
sys.setrecursionlimit(1_000_000)


def lemma_dag(l):
    N = 2 ** l; m = N + 1; F = list(bphp(m, l)); Fset = set(F)
    proof = []; memo = {}; stats = {'lemmas': 0, 'res': 0}
    def add(c, just):
        proof.append((c, just)); return len(proof) - 1
    def bit(d): return l - 1 - d                     # variable bit index used at depth d (top first)

    def L(P, pre):
        key = (P, pre)
        if key in memo: return memo[key]
        d = len(pre)
        if d == l:                                     # base: axiom "pigeons i,j not both in hole pre"
            i, j = P
            c = frozenset([((i, bit(t)), not pre[t]) for t in range(l)] + [((j, bit(t)), not pre[t]) for t in range(l)])
            assert c in Fset, c
            memo[key] = add(c, ('ax',)); stats['lemmas'] += 1; return memo[key]
        k = N >> (d + 1); b = bit(d); Pl = list(P)
        def node(idx, chosen0, chosen1):
            # branch on (Pl[idx], b); close when k+1 pigeons share a value
            if len(chosen0) == k + 1: return L(tuple(chosen0), pre + (False,))
            if len(chosen1) == k + 1: return L(tuple(chosen1), pre + (True,))
            v = (Pl[idx], b)
            i0 = node(idx + 1, chosen0 + [Pl[idx]], chosen1)
            i1 = node(idx + 1, chosen0, chosen1 + [Pl[idx]])
            c0, c1 = proof[i0][0], proof[i1][0]
            # branch "v = 0" proves c0, which contains literal (v, True) ("v is 1") if it uses v
            if (v, True) not in c0: return i0
            if (v, False) not in c1: return i1
            stats['res'] += 1
            return add(frozenset((c0 - {(v, True)}) | (c1 - {(v, False)})), ('res', i0, i1, v))
        r = node(0, [], [])
        memo[key] = r; stats['lemmas'] += 1
        return r

    root = L(tuple(range(m)), ())
    assert proof[root][0] == frozenset(), proof[root][0]
    return F, proof, stats


def predicted(l):
    """Count lemmas and resolution steps without building anything (to extrapolate to large N)."""
    N = 2 ** l; m = N + 1; total_lem = 0; total_res = 0
    def tree_nodes(n, k):
        # internal nodes of the branching tree over n pigeons, closing when a value count reaches k+1
        from functools import lru_cache
        @lru_cache(None)
        def f(a, b):
            if a == k + 1 or b == k + 1: return 0
            return 1 + f(a + 1, b) + f(a, b + 1)
        return f(0, 0)
    for d in range(l):
        size_P = (N >> d) + 1; k = N >> (d + 1)
        count = (2 ** d) * math.comb(m, size_P) if d > 0 else 1
        total_lem += count; total_res += count * tree_nodes(size_P, k)
    total_lem += (2 ** l) * math.comb(m, 2)
    return total_lem, total_res


if __name__ == '__main__':
    print(" N | lemmas | resolution steps | R(lin) lines | resLinQSize | checked | predicted (lemmas, res) ")
    for l in map(int, sys.argv[1:] or ['1', '2', '3']):
        N = 2 ** l; m = N + 1; dom = {(i, b) for i in range(m) for b in range(l)}; t0 = time.time()
        F, rp, st = lemma_dag(l); steps = translate(F, rp); Lines = check(F, steps, dom); ok = [] in Lines
        print(f" {N} | {st['lemmas']:,} | {st['res']:,} | {len(Lines):,} | {size(Lines, 0):,} | {ok} | {predicted(l)} ({time.time()-t0:.0f}s)", flush=True)
