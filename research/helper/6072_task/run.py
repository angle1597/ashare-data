from decimal import Decimal,getcontext
from fractions import Fraction as F
getcontext().prec=50
N=20
fs=[F(1,10)**k/(k+1) for k in range(N)]; fb=[F(1,k+1) for k in range(N)]; q=[F(0)]*N
for n in range(N): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
coeffs=[Decimal(-q[k].numerator)/Decimal(q[k].denominator)/10 for k in range(N)]
print("coeff18=%.8f coeff19=%.8f"%(float(coeffs[18]),float(coeffs[19])))
for name,x in [("3->4",Decimal("0.759672")),("4->5",Decimal("0.084861"))]:
 rb=Decimal("0.01")/x; ratio=(1-rb/10).ln()/(-(1-rb).ln())
 s17=sum(coeffs[k]*rb**k for k in range(18)); err17=ratio-s17; t18=coeffs[18]*rb**18; err18=err17-t18; t19=coeffs[19]*rb**19
 print(f"{name} r_big={float(rb):.6f} err17={float(err17):.6e} eighteenth={float(t18):.6e} share18={float(t18/err17):.4%} err18={float(err18):.6e} nineteenth={float(t19):.6e} share19={float(t19/err18):.4%} err19={float(err18-t19):.6e}")
print("formal_pass=0")
