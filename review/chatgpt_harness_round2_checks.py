"""Run with PYTHONPATH pointing at harness v2; optional original and holdout record directories."""
import sys,json, pathlib, math
import harness as h
from candidates import CANDIDATES,Steps,local_consistency,cardinality_modular
from families import cardinality_mod_trap,certify

def brute(a,t):
    s={0}
    for v in a:s |= {x+v for x in s}
    return t in s

for root in sys.argv[1:]:
    count=0
    for p in pathlib.Path(root).glob('*.json'):
        d=json.loads(p.read_text())
        for k in d['counterexamples']:
            truth='yes' if brute(k['a'],k['t']) else 'no'
            assert truth==k['truth']
            r=h.run_one(d['candidate'],k)
            assert r['answer']!=truth or (r['answer']=='yes' and not h.verify(k['a'],k['t'],r['witness']))
            count+=1
    print(root,'counterexamples verified',count)

def selective(a,t,s):
    if len(a)==1:return 'no',None
    d,w=certify(a,t)
    if d=='no':raise RuntimeError('selective failure')
    return d,w
CANDIDATES['selective']=selective
k,c,z,e=h.correctness('selective'); print('KH5 selective',h.status_of(k,c),c)
assert not k and c['errors']>0 and h.status_of(k,c)=='PASSED COMPLETED TESTS'
assert h.run_one('selective',{'a':[1],'t':1})['answer']=='no'

def malformed(a,t,s):return 'yes',1
CANDIDATES['malformed']=malformed
try:h.correctness('malformed')
except TypeError as e:print('KH6 malformed witness crashes parent:',repr(e))
else:raise AssertionError('expected TypeError')

# Resource enforcement on reduced wall limit.
def skip(a,t,s):s.tick(h.STEP_BUDGET+1)
def crash(a,t,s):raise RuntimeError('test')
def spin(a,t,s):
    while True:pass
def allocate(a,t,s):return 'yes',bytearray(4<<30)
old=h.WALL_LIMIT;h.WALL_LIMIT=0.3
for name,fn,expected in [('skip',skip,'STEP_LIMIT'),('crash',crash,'EXECUTION_ERROR'),('spin',spin,'TIME_LIMIT'),('allocate',allocate,'MEMORY_LIMIT')]:
    CANDIDATES[name]=fn;r=h.run_one(name,{'a':[1],'t':1});print(name,r['answer']);assert r['answer']==expected
h.WALL_LIMIT=old

# Actual KH4 scope: avoid costly reference generation at larger n; analytic NO.
P=math.prod((61,127,251,509,1021))
for n in range(2,42,2):
    k=n//2;a=[2*P*(1+i%2)+1 for i in range(n)];B=3*k;B+=B%2==0;t=P*B+k
    assert P>n
    x=local_consistency(a,t,Steps())[0]; y=cardinality_modular(a,t,Steps())[0]
    print('KH4',n,x,y)
    # inspect scope

# KH7: exact cardinality + JOINT residue min/max envelopes, no independent-prime ambiguity.
def joint_envelope(a,t,M):
    d={(0,0):(0,0)}
    for v in a:
        nxt=dict(d)
        for (k,r),(lo,hi) in d.items():
            key=(k+1,(r+v)%M); l,u=lo+v,hi+v
            if key in nxt:l,u=min(l,nxt[key][0]),max(u,nxt[key][1])
            nxt[key]=(l,u)
        d=nxt
    return any(r==t%M and lo<=t<=hi for (k,r),(lo,hi) in d.items())
for n in (8,12,16,20,40):
    M=math.lcm(2,61,127,251,509,1021,2039,4093);k=n//2
    a=[2*M*(1+i%2)+1 for i in range(n)];B=3*k;B+=B%2==0;t=M*B+k
    assert not brute(a,t) and joint_envelope(a,t,M)
    print('KH7',n,'false YES')
