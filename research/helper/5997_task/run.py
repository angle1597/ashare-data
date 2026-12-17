import math
from fractions import Fraction as F
fs=[F(1,10)**k/(k+1) for k in range(5)]; fb=[F(1,k+1) for k in range(5)]
q=[F(0)]*5
for n in range(5): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
assert q[3]==F(-189,4000) and q[4]==F(-5771,200000)
print("quotient_coeffs="," ".join(str(float(x)) for x in q))
for name,x in [("3->4",0.759672),("4->5",0.084861)]:
    rb=0.01/x; ratio=math.log(1-rb/10)/(-math.log(1-rb))
    a2=-0.1+0.045*rb+0.0105*rb**2; third=0.004725*rb**3; fourth=0.0028855*rb**4
    print(f"{name} r_big={rb:.6f} err2={ratio-a2:.8f} third={third:.8f} err3={ratio-a2-third:.8f} fourth={fourth:.8f} err4={ratio-a2-third-fourth:.8f}")
print("formal_pass=0")
