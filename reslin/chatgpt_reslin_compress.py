"""Exact DAG interning experiment; run with PYTHONPATH pointing to reslin/ and
reslin_r3_independent.py in the same directory as this script."""
import sys,time
from builder import Proof
import reslin_r3_independent as r
class InternedProof(Proof):
    def __init__(self):
        super().__init__(); self.cache={}; self.hits=0
    def _add(self,line,just):
        line=list(line); key=tuple(line)
        if key in self.cache:
            self.hits+=1; return self.cache[key]
        i=super()._add(line,just); self.cache[key]=i; return i
if __name__=='__main__':
    for l in map(int,sys.argv[1:] or ['1','2','3']):
        r.Proof=InternedProof
        start=time.monotonic(); result=r.hall_refute(l)
        print('interned',2**l,result,'seconds',time.monotonic()-start,flush=True)
