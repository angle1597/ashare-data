from decimal import Decimal,getcontext
getcontext().prec=50
r=Decimal("0.45829726004629334")  # 6075 run.py复算r
for hs in ("0.005","0.01","0.02"):
 h=Decimal(hs); M=2*(1+r)/h; up=M+1; down=M-1
 assert up*down==M*M-1
 print(f"h={hs} mean={float(M):.4f} product={float(up*down):.4f} mean_sq_minus_1={float(M*M-1):.4f}")
print("formal_pass=0")
