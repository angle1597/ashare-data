import math
from fractions import Fraction as F
fs=[F(1,10)**k/(k+1) for k in range(4)]; fb=[F(1,k+1) for k in range(4)]
q=[F(0)]*4
for n in range(4): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
assert q[1]==F(-9,20) and q[2]==F(-21,200)
print("quotient_coeffs="," ".join(str(float(x)) for x in q))
for name,x in [("3->4",0.759672),("4->5",0.084861)]:
    rb=0.01/x; ratio=math.log(1-rb/10)/(-math.log(1-rb))
    a1=-0.1*(1-0.45*rb); a2=a1+0.0105*rb**2
    print(f"{name} r_big={rb:.6f} ratio={ratio:.6f} err1={ratio-a1:.6f} second={0.0105*rb**2:.6f} err2={ratio-a2:.6f}")
print("formal_pass=0")
