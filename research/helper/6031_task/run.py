from fractions import Fraction as F
for m in (2,3,4):
 inc=F(1,m*(m-1)); der=F(1,m*m); ratio=inc/der
 assert ratio==F(m,m-1)
 print(f"m={m} increment={inc}={float(inc):.6f} deriv={der}={float(der):.6f} ratio={ratio}={float(ratio):.6f} diff={float(inc-der):.6f}")
print("formal_pass=0")
