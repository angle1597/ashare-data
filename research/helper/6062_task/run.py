from decimal import Decimal,getcontext
from fractions import Fraction as F
getcontext().prec=50
N=18
fs=[F(1,10)**k/(k+1) for k in range(N)]; fb=[F(1,k+1) for k in range(N)]; q=[F(0)]*N
for n in range(N): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
coeffs=[Decimal(-q[k].numerator)/Decimal(q[k].denominator)/10 for k in range(N)]
print("coeff16=%.8f coeff17=%.8f"%(float(coeffs[16]),float(coeffs[17])))
for name,x in [("3->4",Decimal("0.759672")),("4->5",Decimal("0.084861"))]:
 rb=Decimal("0.01")/x; ratio=(1-rb/10).ln()/(-(1-rb).ln())
 s15=sum(coeffs[k]*rb**k for k in range(16)); err15=ratio-s15; t16=coeffs[16]*rb**16; err16=err15-t16; t17=coeffs[17]*rb**17
 print(f"{name} r_big={float(rb):.6f} err15={float(err15):.6e} sixteenth={float(t16):.6e} share16={float(t16/err15):.4%} err16={float(err16):.6e} seventeenth={float(t17):.6e} share17={float(t17/err16):.4%} err17={float(err16-t17):.6e}")
print("formal_pass=0")
