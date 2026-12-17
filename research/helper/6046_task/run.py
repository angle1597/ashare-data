from fractions import Fraction as F
for m in (2,3,4):
 print(f"m={m} share={float(F(1,m)):.6f} deriv={float(F(-1,m*m)):.6f}")
for m in (2,3):
 diff=F(1,m+1)-F(1,m); deriv=F(-1,m*m)
 assert diff==F(-1,m*(m+1)) and diff/deriv==F(m,m+1)
 print(f"m={m}->{m+1} diff={float(diff):.6f} diff_over_deriv_at_m={float(diff/deriv):.6f}")
print("actual_m=未核实 不放松封顶p=1")
print("formal_pass=0")
