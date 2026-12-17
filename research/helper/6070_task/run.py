from decimal import Decimal,getcontext
getcontext().prec=50
r=Decimal("0.45829726004629334")  # 6065 run.py复算r
for hs in ("0.005","0.01","0.02"):
 h=Decimal(hs); f=lambda x: ((1+x)/h)**2
 up,down=f(r+h)-f(r),f(r)-f(r-h); asym=up-down
 su,sd=asym/up,asym/down; diff=sd-su; ratio=su*sd/diff**2; even=((1+r)/h)**2
 assert abs((ratio-even)-Decimal("-0.25"))<Decimal("1e-30") and abs(asym-2)<Decimal("1e-30")
 print(f"h={hs} up={float(up):.4f} down={float(down):.4f} asym={float(asym):.6f} product_over_diff_sq={float(ratio):.4f} even_ratio={float(even):.4f} diff={float(ratio-even):.6f}")
print("formal_pass=0")
