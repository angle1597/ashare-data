from decimal import Decimal, getcontext
from fractions import Fraction as F
getcontext().prec=50
fs=[F(1,10)**k/(k+1) for k in range(7)]; fb=[F(1,k+1) for k in range(7)]
q=[F(0)]*7
for n in range(7): q[n]=fs[n]-sum(fb[k]*q[n-k] for k in range(1,n+1))
assert q[5]==F(-1619,80000) and q[6]==F(-183689,12000000)
coeffs=[Decimal(-q[k].numerator)/Decimal(q[k].denominator)/10 for k in range(7)]
print("coeffs="," ".join(str(float(c)) for c in coeffs))
for name,x in [("3->4",Decimal("0.759672")),("4->5",Decimal("0.084861"))]:
    rb=Decimal("0.01")/x; ratio=(1-rb/10).ln()/(-(1-rb).ln())
    s4=sum(coeffs[k]*rb**k for k in range(5)); fifth=coeffs[5]*rb**5; sixth=coeffs[6]*rb**6
    print(f"{name} r_big={float(rb):.6f} err4={float(ratio-s4):.6e} fifth={float(fifth):.6e} share={float(fifth/(ratio-s4)):.4%} err5={float(ratio-s4-fifth):.6e} sixth={float(sixth):.6e}")
print("formal_pass=0")
