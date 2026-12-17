up,down,peak=1.0443,1.1242,1.0901
r=(peak-up)/(down-peak); pos=r/(1+r); width=down-up; excess=peak-(up+down)/2
a=0.25-pos*(1-pos); b=(pos-0.5)**2; c=(excess/width)**2
assert abs(a-b)<1e-15 and abs(b-c)<1e-15
print(f"pos={pos:.4%} gap_to_max={a:.6f} dev_sq={b:.6f} excess_over_width_sq={c:.6f}")
print(f"dev={pos-0.5:.6f} excess={excess:.6f} width={width:.6f} excess_over_width={excess/width:.6%}")
print("three readings are one identity, zero incremental information")
print("formal_pass=0")
