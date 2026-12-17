from fractions import Fraction as F
for m in (2,3):
 ratio=F(m,m+1); gap=1-ratio
 assert gap==F(1,m+1) and ratio+gap==1
 print(f"m={m} ratio={float(ratio):.6f} gap_to_1={float(gap):.6f} gap_over_ratio={float(gap/ratio):.6f}")
print("actual_m=未核实 不放松封顶p=1")
print("formal_pass=0")
