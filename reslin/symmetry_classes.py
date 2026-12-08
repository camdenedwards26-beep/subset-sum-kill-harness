"""How many proof lines of the lemma DAG are distinct up to renaming pigeons (and up to flipping bit values per position,
i.e. relabeling holes)? Exact for built proofs (N = 2, 4, 8)."""
import sys, itertools
from lemma_dag import lemma_dag
def canon(clause, l):
    # per-pigeon signature: sorted tuple of (bit, value) literals; clause up to pigeon permutation = sorted multiset
    per={}
    for (v,val) in clause: per.setdefault(v[0],[]).append((v[1],val))
    sig=tuple(sorted(tuple(sorted(x)) for x in per.values()))
    return sig
def canon_flip(clause, l):
    best=None
    for flips in itertools.product([0,1],repeat=l):
        c=frozenset(((p,b),val ^ flips[b]) for (p,b),val in clause)
        k=canon(c,l)
        if best is None or k<best: best=k
    return best
for l in map(int,sys.argv[1:] or ['1','2','3']):
    N=2**l; F,proof,st=lemma_dag(l)
    lines=[c for c,_ in proof]
    perm=len({canon(c,l) for c in lines}); both=len({canon_flip(c,l) for c in lines})
    print(f"N={N}: resolution lines {len(lines):,}; distinct up to pigeon renaming {perm:,}; also up to hole relabeling {both:,}",flush=True)
