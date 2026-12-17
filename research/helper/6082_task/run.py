from decimal import Decimal,getcontext
from fractions import Fraction as F
getcontext().prec=50
N=24
fs=[F(1,10)**k/(k+1) for k in range(N)]; fb=[F(1,k+1) for k in range(N)]; q=[F(0)]*N
for n in range(N): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
coeffs=[Decimal(-q[k].numerator)/Decimal(q[k].denominator)/10 for k in range(N)]
print("coeff20=%.8f"%float(coeffs[20]))
for name,x in [("3->4",Decimal("0.759672")),("4->5",Decimal("0.084861"))]:
 rb=Decimal("0.01")/x; ratio=(1-rb/10).ln()/(-(1-rb).ln())
 s19=sum(coeffs[k]*rb**k for k in range(20)); err19=ratio-s19; t20=coeffs[20]*rb**20; err20=err19-t20
 print(f"{name} r_big={float(rb):.6f} err19={float(err19):.6e} twentieth={float(t20):.6e} share20={float(t20/err19):.4%} err20={float(err20):.6e}")
print("formal_pass=0")
