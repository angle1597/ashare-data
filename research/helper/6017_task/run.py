from decimal import Decimal, getcontext
from fractions import Fraction as F
getcontext().prec=50
N=9
fs=[F(1,10)**k/(k+1) for k in range(N)]; fb=[F(1,k+1) for k in range(N)]
q=[F(0)]*N
for n in range(N): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
assert q[7]==F(-20413649,1680000000) and q[8]==F(-502879709,50400000000)
coeffs=[Decimal(-q[k].numerator)/Decimal(q[k].denominator)/10 for k in range(N)]
print("coeffs="," ".join(str(float(c)) for c in coeffs))
for name,x in [("3->4",Decimal("0.759672")),("4->5",Decimal("0.084861"))]:
    rb=Decimal("0.01")/x; ratio=(1-rb/10).ln()/(-(1-rb).ln())
    s6=sum(coeffs[k]*rb**k for k in range(7)); seventh=coeffs[7]*rb**7; err6=ratio-s6
    print(f"{name} r_big={float(rb):.6f} err6={float(err6):.6e} seventh={float(seventh):.6e} share={float(seventh/err6):.4%} err7={float(err6-seventh):.6e}")
print("formal_pass=0")
