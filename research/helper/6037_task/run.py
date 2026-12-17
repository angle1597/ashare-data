from decimal import Decimal,getcontext
from fractions import Fraction as F
getcontext().prec=50
N=14
fs=[F(1,10)**k/(k+1) for k in range(N)]; fb=[F(1,k+1) for k in range(N)]; q=[F(0)]*N
for n in range(N): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
assert q[11]==F(-10465271456909,1663200000000000) and q[12]==F(-277306854542623,49896000000000000)
coeffs=[Decimal(-q[k].numerator)/Decimal(q[k].denominator)/10 for k in range(N)]
print("coeff11=%.6f coeff12=%.6f"%(float(coeffs[11]),float(coeffs[12])))
for name,x in [("3->4",Decimal("0.759672")),("4->5",Decimal("0.084861"))]:
 rb=Decimal("0.01")/x; ratio=(1-rb/10).ln()/(-(1-rb).ln())
 s10=sum(coeffs[k]*rb**k for k in range(11)); err10=ratio-s10; t11=coeffs[11]*rb**11; err11=err10-t11; t12=coeffs[12]*rb**12
 print(f"{name} r_big={float(rb):.6f} err10={float(err10):.6e} eleventh={float(t11):.6e} share11={float(t11/err10):.4%} err11={float(err11):.6e} twelfth={float(t12):.6e} share12={float(t12/err11):.4%} err12={float(err11-t12):.6e}")
print("formal_pass=0")
