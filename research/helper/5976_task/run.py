up,down,peak=1.0443,1.1242,1.0901  # 5971源数（%）
w=down-up; midpt=(up+down)/2; excess=peak-midpt; pos=(peak-up)/w
assert abs(w-0.0799)<1e-9 and abs(excess-0.00585)<1e-9
assert abs(pos-(0.5+excess/w))<1e-12
print(f"interval=[{up:.4f},{down:.4f}] width={w:.4f} midpoint={midpt:.5f} peak={peak:.4f} excess={excess:.5f}")
print(f"pos={pos:.4%} dev_from_midpoint_pp={pos*100-50:.4f} excess_over_width={excess/w:.4%}")
print(f"dist_up={peak-up:.4f} dist_down={down-peak:.4f} dist_ratio={(peak-up)/(down-peak):.4f} dist_diff={(peak-up)-(down-peak):.4f}")
print(f"excess_over_halfwidth={excess/(w/2):.4%} check_pos_from_ratio={(peak-up)/(down-peak)/(1+(peak-up)/(down-peak)):.4%}")
print("formal_pass=0")
