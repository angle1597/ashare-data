# source: 5941 output D5941 lines (repo research/helper/5941_task/output.txt, read 2026-12-17)
costs=[0.0025,0.0050,0.0100]
press=[-0.81,-0.84,-0.36]; cook=[-3.13,-3.28,-1.39]
press_asym=[1.0330,1.0339,1.0147]; cook_asym=[1.1336,1.1402,1.0570]
ratio=[3.8642,3.9048,3.8611]
for name,v,asym in [("PRESS",press,press_asym),("COOK",cook,cook_asym)]:
    print(f"D5946 {name} level_log_pp={v} step_025_05={v[1]-v[0]:+.2f}pp step_05_10={v[2]-v[1]:+.2f}pp net_025_10={v[2]-v[0]:+.2f}pp abs_narrow_025_10_pct={(abs(v[0])-abs(v[2]))/abs(v[0])*100:.2f}% asym_ratio={asym} asym_step_05_10={asym[2]-asym[1]:+.4f}")
print(f"D5946 RATIO cook_over_press={ratio} step_025_05={ratio[1]-ratio[0]:+.4f} step_05_10={ratio[2]-ratio[1]:+.4f} range={max(ratio)-min(ratio):.4f} rel_range_pct={(max(ratio)-min(ratio))/min(ratio)*100:.2f}%")
assert press[1]<press[0] and cook[1]<cook[0]  # 0.5% slightly wider, not monotone
print("D5946 VERDICT level-log gap widens slightly 0.25%->0.5% then narrows sharply at 1% (net abs narrowing PRESS 55.56% Cook 55.59%); cook/press ratio near-constant 3.86-3.90; bonf p capped 1.0000 (5936); report_only_no_filter formal_pass=0")
print("DONE 5946")
