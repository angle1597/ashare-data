up,down,peak=1.0443,1.1242,1.0901
r=(peak-up)/(down-peak); pos=r/(1+r); width=down-up; excess=peak-(up+down)/2
a=0.25-pos*(1-pos); b=(pos-0.5)**2; c=(excess/width)**2
assert abs(a-b)<1e-15 and abs(b-c)<1e-15
print(f"5991 gap_to_max={a:.6f} 5996 dev_sq={b:.6f} 6001 excess_over_width_sq={c:.6f}")
print("independent_degrees=1 not 3; repeated bookkeeping adds zero evidence")
print("formal_pass=0")
