from decimal import Decimal,getcontext
getcontext().prec=50
r=Decimal("0.45829726004629334")  # 6070 run.py复算r
for hs in ("0.005","0.01","0.02"):
 h=Decimal(hs); up=2*(1+r)/h+1; down=2*(1+r)/h-1
 assert up-down==2
 print(f"h={hs} up={float(up):.4f} down={float(down):.4f} asym={float(up-down):.6f} mean={float((up+down)/2):.4f}")
print("formal_pass=0")
