up,down,peak=1.0443,1.1242,1.0901
r=(peak-up)/(down-peak); pos=r/(1+r); excess=peak-(up+down)/2; w=down-up
assert abs(pos-0.573217)<5e-7 and abs((pos-0.5)-excess/w)<1e-12
assert abs((peak-up)-(down-peak)-2*excess)<1e-12
print(f"ratio={r:.4f} pos={pos:.4%} pos_minus_half_pp={(pos-0.5)*100:.4f} excess_over_width={excess/w:.4%}")
print(f"dpos_dratio={1/(1+r)**2:.4f} elasticity={1/(1+r):.4f} dist_diff={(peak-up)-(down-peak):.4f} 2excess={2*excess:.4f}")
print("formal_pass=0")
