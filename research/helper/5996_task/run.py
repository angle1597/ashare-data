up,down,peak=1.0443,1.1242,1.0901
r=(peak-up)/(down-peak); pos=r/(1+r); width=down-up; excess=peak-(up+down)/2
assert abs((pos-0.5)-excess/width)<1e-12
assert abs((pos-0.5)**2-(excess/width)**2)<1e-15
print(f"pos={pos:.4%} dev={pos-0.5:.6f} dev_sq={(pos-0.5)**2:.6f} excess={excess:.6f} width={width:.6f} excess_over_width={excess/width:.6%} sq={(excess/width)**2:.6f}")
print(f"gap_to_max={0.25-pos*(1-pos):.6f}")
print("formal_pass=0")
