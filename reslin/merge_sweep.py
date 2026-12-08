import numpy as np
import merge_test as MT
from reslin_syn import combine
phis={h:MT.phi(h) for h in (2,3)}
bad=(MT.hole_count(2)+MT.hole_count(3))>=3
print(" b | distinct merged equations | overloaded accepted (of 512)")
for b in (1,2,3,4,5,6,8,11,16,21):
    merged={combine(e,f,1,b) for e in phis[2] for f in phis[3]}
    leak=int((MT.eval_line(merged)&bad).sum())
    print(f"{b:2d} | {len(merged):5d} | {leak}")
print("widths: Phi(2) =",len(phis[2]),", Phi(3) =",len(phis[3]),", product =",len(phis[2])*len(phis[3]),"; compact target 'A <= 2' as a range line: 3")
