import math
# source: 5946 output D5946 lines (repo research/helper/5946_task/output.txt, read 2026-12-17)
press=[-0.81,-0.84,-0.36]; cook=[-3.13,-3.28,-1.39]
for name,v in [("PRESS",press),("COOK",cook)]:
    narrow=(abs(v[0])-abs(v[2]))/abs(v[0])*100; remain=abs(v[2])/abs(v[0])
    print(f"D5951 {name} init={v[0]:.2f} final={v[2]:.2f} abs_drop={abs(v[0])-abs(v[2]):.2f}pp narrow={narrow:.4f}% remain_ratio={remain:.6f} log_narrow={math.log(abs(v[0])/abs(v[2])):.6f}")
pn=(abs(press[0])-abs(press[2]))/abs(press[0])*100; cn=(abs(cook[0])-abs(cook[2]))/abs(cook[0])*100
print(f"D5951 DIFF narrow_cook_minus_press={cn-pn:+.4f}pp remain_diff={abs(cook[2])/abs(cook[0])-abs(press[2])/abs(press[0]):+.6f} init_ratio_cook_press={abs(cook[0])/abs(press[0]):.4f} final_ratio={abs(cook[2])/abs(press[2]):.4f} ratio_of_ratios={(abs(cook[2])/abs(press[2]))/(abs(cook[0])/abs(press[0])):.6f} drop_ratio={(abs(cook[0])-abs(cook[2]))/(abs(press[0])-abs(press[2])):.4f} counterfactual_cook_final_at_press_remain={abs(cook[0])*abs(press[2])/abs(press[0]):.4f}pp actual={abs(cook[2]):.4f}pp diff={abs(cook[2])-abs(cook[0])*abs(press[2])/abs(press[0]):+.4f}pp")
assert abs(cn-pn)<0.05
print("D5951 VERDICT near-identical net narrowing (PRESS 55.5556% Cook 55.5911% diff +0.0355pp on rounded inputs) is endpoint-ratio identity: cook/press 3.8642 at 0.25% vs 3.8611 at 1% (ratio-of-ratios 0.999201), drop ratio 3.8667 vs init ratio 3.8642; bonf p capped 1.0000 (5936); report_only_no_filter formal_pass=0")
print("DONE 5951")
