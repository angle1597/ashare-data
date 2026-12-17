from decimal import Decimal,getcontext
from fractions import Fraction as F
getcontext().prec=50
N=22
fs=[F(1,10)**k/(k+1) for k in range(N)]; fb=[F(1,k+1) for k in range(N)]; q=[F(0)]*N
for n in range(N): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
coeffs=[Decimal(-q[k].numerator)/Decimal(q[k].denominator)/10 for k in range(N)]
print("coeff19=%.8f coeff20=%.8f"%(float(coeffs[19]),float(coeffs[20])))
for name,x in [("3->4",Decimal("0.759672")),("4->5",Decimal("0.084861"))]:
 rb=Decimal("0.01")/x; ratio=(1-rb/10).ln()/(-(1-rb).ln())
 s18=sum(coeffs[k]*rb**k for k in range(19)); err18=ratio-s18; t19=coeffs[19]*rb**19; err19=err18-t19
 print(f"{name} r_big={float(rb):.6f} err18={float(err18):.6e} nineteenth={float(t19):.6e} share19={float(t19/err18):.4%} err19={float(err19):.6e}")
print("formal_pass=0")
