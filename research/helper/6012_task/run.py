from decimal import Decimal, getcontext
from fractions import Fraction as F
getcontext().prec=50
N=8
fs=[F(1,10)**k/(k+1) for k in range(N)]; fb=[F(1,k+1) for k in range(N)]
q=[F(0)]*N
for n in range(N): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
assert q[6]==F(-183689,12000000) and q[7]==F(-20413649,1680000000)
coeffs=[Decimal(-q[k].numerator)/Decimal(q[k].denominator)/10 for k in range(N)]
print("coeffs="," ".join(str(float(c)) for c in coeffs))
for name,x in [("3->4",Decimal("0.759672")),("4->5",Decimal("0.084861"))]:
    rb=Decimal("0.01")/x; ratio=(1-rb/10).ln()/(-(1-rb).ln())
    s5=sum(coeffs[k]*rb**k for k in range(6)); sixth=coeffs[6]*rb**6; err5=ratio-s5
    print(f"{name} r_big={float(rb):.6f} err5={float(err5):.6e} sixth={float(sixth):.6e} share={float(sixth/err5):.4%} err6={float(err5-sixth):.6e}")
print("formal_pass=0")
