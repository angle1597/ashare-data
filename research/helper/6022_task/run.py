from decimal import Decimal, getcontext
from fractions import Fraction as F
getcontext().prec=50
N=10
fs=[F(1,10)**k/(k+1) for k in range(N)]; fb=[F(1,k+1) for k in range(N)]
q=[F(0)]*N
for n in range(N): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
assert q[8]==F(-502879709,50400000000) and q[9]==F(-2352634447,280000000000)
coeffs=[Decimal(-q[k].numerator)/Decimal(q[k].denominator)/10 for k in range(N)]
print("coeffs="," ".join(str(float(c)) for c in coeffs))
for name,x in [("3->4",Decimal("0.759672")),("4->5",Decimal("0.084861"))]:
    rb=Decimal("0.01")/x; ratio=(1-rb/10).ln()/(-(1-rb).ln())
    s7=sum(coeffs[k]*rb**k for k in range(8)); eighth=coeffs[8]*rb**8; err7=ratio-s7
    ninth=coeffs[9]*rb**9; err8=err7-eighth
    print(f"{name} r_big={float(rb):.6f} err7={float(err7):.6e} eighth={float(eighth):.6e} share={float(eighth/err7):.4%} err8={float(err8):.6e} ninth={float(ninth):.6e} share9={float(ninth/err8):.4%} err9={float(err8-ninth):.6e}")
print("formal_pass=0")
