import math
# source: 5946/5951 outputs (repo, read 2026-12-17); rounded 2dp inputs
press=[0.81,0.84,0.36]; cook=[3.13,3.28,1.39]; costs=["0.25%","0.5%","1%"]
ratios=[c/p for c,p in zip(cook,press)]
for cost,p,c,r in zip(costs,press,cook,ratios):
    print(f"D5956 COST {cost} press_abs={p:.2f}pp cook_abs={c:.2f}pp cook_over_press={r:.4f}")
for i in range(2):
    dlog_c=math.log(cook[i+1]/cook[i]); dlog_p=math.log(press[i+1]/press[i])
    print(f"D5956 STEP {costs[i]}->{costs[i+1]} ratio_delta={ratios[i+1]-ratios[i]:+.4f} rel_pct={(ratios[i+1]/ratios[i]-1)*100:+.4f}% dlog_cook={dlog_c:+.6f} dlog_press={dlog_p:+.6f} dlog_ratio={dlog_c-dlog_p:+.6f}")
print(f"D5956 NET endpoint_delta={ratios[2]-ratios[0]:+.4f} rel_pct={(ratios[2]/ratios[0]-1)*100:+.4f}% peak_minus_endpoint_mean={ratios[1]-(ratios[0]+ratios[2])/2:+.4f} peak_rel_pct={(ratios[1]/((ratios[0]+ratios[2])/2)-1)*100:+.4f}% range={max(ratios)-min(ratios):.4f} range_over_mean_pct={(max(ratios)-min(ratios))/(sum(ratios)/3)*100:.4f}%")
assert abs(ratios[0]-3.8642)<5e-5 and abs(ratios[1]-3.9048)<5e-5 and abs(ratios[2]-3.8611)<5e-5
print("D5956 VERDICT endpoint drift 3.8642->3.8611 (-0.0031, -0.0799%) hides a mid-cost peak 3.9048 at 0.5% (+1.0497% then -1.1179%); log steps show Cook widening slightly faster then narrowing slightly faster than PRESS; inputs rounded 2dp so drift is rounding-scale, bonf p capped 1.0000 (5936); report_only_no_filter formal_pass=0")
print("DONE 5956")
