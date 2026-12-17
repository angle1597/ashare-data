import math
from fractions import Fraction as F
fs=[F(1,10)**k/(k+1) for k in range(7)]; fb=[F(1,k+1) for k in range(7)]
q=[F(0)]*7
for n in range(7): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
assert q[4]==F(-5771,200000) and q[5]==F(-1619,80000)
print("quotient_coeffs="," ".join(str(float(x)) for x in q))
for name,x in [("3->4",0.759672),("4->5",0.084861)]:
    rb=0.01/x; ratio=math.log(1-rb/10)/(-math.log(1-rb))
    a3=-0.1+0.045*rb+0.0105*rb**2+0.004725*rb**3
    fourth=0.0028855*rb**4; fifth=0.00202375*rb**5
    print(f"{name} r_big={rb:.6f} err3={ratio-a3:.8f} fourth={fourth:.8f} err4={ratio-a3-fourth:.8f} fifth={fifth:.8f} err5={ratio-a3-fourth-fifth:.8f}")
print("formal_pass=0")
