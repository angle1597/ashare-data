from fractions import Fraction as F
for m in (2,3,4):
 ratio=F(m,m-1); excess=ratio-1
 assert excess==F(1,m-1) and excess/ratio==F(1,m)
 print(f"m={m} ratio={ratio}={float(ratio):.6f} excess={excess}={float(excess):.6f} excess_share={float(excess/ratio):.4%}")
print("formal_pass=0")
