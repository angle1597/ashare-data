from decimal import Decimal,getcontext
from fractions import Fraction as F
getcontext().prec=50
N=17
fs=[F(1,10)**k/(k+1) for k in range(N)]; fb=[F(1,k+1) for k in range(N)]; q=[F(0)]*N
for n in range(N): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
coeffs=[Decimal(-q[k].numerator)/Decimal(q[k].denominator)/10 for k in range(N)]
print("coeff14=%.8f coeff15=%.8f"%(float(coeffs[14]),float(coeffs[15])))
for name,x in [("3->4",Decimal("0.759672")),("4->5",Decimal("0.084861"))]:
 rb=Decimal("0.01")/x; ratio=(1-rb/10).ln()/(-(1-rb).ln())
 s13=sum(coeffs[k]*rb**k for k in range(14)); err13=ratio-s13; t14=coeffs[14]*rb**14; err14=err13-t14; t15=coeffs[15]*rb**15
 print(f"{name} r_big={float(rb):.6f} err13={float(err13):.6e} fourteenth={float(t14):.6e} share14={float(t14/err13):.4%} err14={float(err14):.6e} fifteenth={float(t15):.6e} share15={float(t15/err14):.4%} err15={float(err14-t15):.6e}")
print("formal_pass=0")
