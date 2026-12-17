up,down,peak=1.0443,1.1242,1.0901
r=(peak-up)/(down-peak); pos=r/(1+r)
assert abs((0.25-pos*(1-pos))-(pos-0.5)**2)<1e-12
print(f"pos={pos:.4%} pos(1-pos)={pos*(1-pos):.6f} gap_to_max={0.25-pos*(1-pos):.6f} (pos-0.5)^2={(pos-0.5)**2:.6f}")
print(f"gap_share_of_max={(0.25-pos*(1-pos))/0.25*100:.4f}%")
print("formal_pass=0")
