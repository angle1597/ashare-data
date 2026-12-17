from decimal import Decimal,getcontext
from fractions import Fraction as F
getcontext().prec=50
N=13
fs=[F(1,10)**k/(k+1) for k in range(N)]; fb=[F(1,k+1) for k in range(N)]; q=[F(0)]*N
for n in range(N): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
assert q[10]==F(-109088215189,15120000000000) and q[11]==F(-10465271456909,1663200000000000)
coeffs=[Decimal(-q[k].numerator)/Decimal(q[k].denominator)/10 for k in range(N)]
print("coeff10=%.6f coeff11=%.6f"%(float(coeffs[10]),float(coeffs[11])))
for name,x in [("3->4",Decimal("0.759672")),("4->5",Decimal("0.084861"))]:
 rb=Decimal("0.01")/x; ratio=(1-rb/10).ln()/(-(1-rb).ln())
 s9=sum(coeffs[k]*rb**k for k in range(10)); err9=ratio-s9; tenth=coeffs[10]*rb**10; err10=err9-tenth; eleventh=coeffs[11]*rb**11
 print(f"{name} r_big={float(rb):.6f} err9={float(err9):.6e} tenth={float(tenth):.6e} share10={float(tenth/err9):.4%} err10={float(err10):.6e} eleventh={float(eleventh):.6e} share11={float(eleventh/err10):.4%} err11={float(err10-eleventh):.6e}")
print("formal_pass=0")
