# 752 W4 area self-similarity boundary composition
# Source: 747_w4_neighborhood_area output.txt AREA747/HALF747 (inherited, no new backtest, no param scan)
import math
# threshold_pp, grid_count (601x601, step 0.0001), frac_square, equiv_side747, area_over_t2_747
rows=[
 (0.5,792,0.0022,0.002814,0.000032),
 (1,3187,0.0089,0.005645,0.000032),
 (2,12779,0.0355,0.011304,0.000032),
 (3,29000,0.0806,0.017029,0.000032),
 (5,82586,0.2294,0.028738,0.000033),
 (10,264255,0.7340,0.051406,0.000026),
]
print("FUNNEL752 inherited747 AREA747/HALF747 only; thresholds predeclared in747; trials_new_params=0; no backtest/scan")
data=[]
for t,grid,frac,side747,ratio747 in rows:
    area=grid*0.0001**2  # grid cell area
    ratio=area/t**2
    side=math.sqrt(area)
    data.append((t,grid,area,ratio,side,frac))
    print(f"AREA752 t={t}pp grid={grid} area={area:.8f} area_over_t2={ratio:.8f} ratio747={ratio747:.6f} equiv_side={side:.6f} side747={side747:.6f} side_over_t={side/t:.6f} side_over_square0.06={side/0.06:.4f} frac_square={frac:.4f}")
core=[d for d in data if d[0]<=5]
ratios=[d[3] for d in core]
coeff=sum(ratios)/len(ratios)
print(f"CORE752 0.5-5pp n={len(core)} range_ratio={max(ratios)/min(ratios):.4f} coeff_mean={coeff:.8f} coeff_min={min(ratios):.8f} coeff_max={max(ratios):.8f} max_dev_from_mean_pct={max(abs(r/coeff-1) for r in ratios)*100:.2f}%")
for t,grid,area,ratio,side,frac in data:
    pred=coeff*t*t; pred_side=math.sqrt(pred)
    print(f"PRED752 t={t}pp pred_area={pred:.8f} actual_over_pred={area/pred:.4f} shortfall_pct={(1-area/pred)*100:.2f}% pred_side={pred_side:.6f} actual_side={side:.6f} side_shortfall_pct={(1-side/pred_side)*100:.2f}%")
for (t1,_,a1,_,s1,_),(t2,_,a2,_,s2,_) in zip(data,data[1:]):
    exp=math.log(a2/a1)/math.log(t2/t1)
    print(f"EXP752 {t1}->{t2}pp area_growth={a2/a1:.4f}x exponent={exp:.4f} side_growth={s2/s1:.4f}x (self-similar expect area_exp=2, side_growth={t2/t1:.4f}x)")
# HALF747 truncation markers at 5 vs 10pp (inherited endpoints)
print("TRUNC752 5pp max_abs_eps=0.016585 (widen +0.016585) <0.03 bound, no bound hit; 10pp L_only eps_lo=-0.030000, U_only eps_hi=+0.030000, widen eps_hi=+0.030000 bound hit")
print(f"TRUNC752 onset bracketed (5,10]pp only; no intermediate threshold in747, exact onset未核实; 10pp frac_square=0.7340 equiv_side/square={data[-1][4]/0.06:.4f}")
print(f"TRUNC752 pred_side_10pp={math.sqrt(coeff*100):.6f} vs square_side=0.060000 ratio={math.sqrt(coeff*100)/0.06:.4f}; pred_area_10pp_frac_square={coeff*100/0.0036:.4f}")
print("TRIALS752 0 mining/ranking; composition recalc of747 published numbers only")
print("NOTE752 descriptive only, paper only, no ranking/filter; exact truncation onset between5-10pp未核实 (would need new thresholds, not scanned)")
print("DONE752")
