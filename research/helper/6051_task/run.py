from fractions import Fraction as F
for m in (2,3):
 diff=F(1,m+1)-F(1,m); deriv=F(-1,m*m); ratio=diff/deriv
 assert ratio==F(m,m+1) and 1-ratio==F(1,m+1)
 print(f"m={m}->{m+1} diff={float(diff):.6f} deriv_at_m={float(deriv):.6f} ratio={float(ratio):.6f} gap_to_1={float(1-ratio):.6f}")
print("actual_m=未核实 不放松封顶p=1")
print("formal_pass=0")
