# 749 frozen 744 peaks/steps; descriptive only
peaks=[("2021",0.0237),("2025",0.5468),("2023",1.1852),("2018",1.3762),("2026",1.5950),("2024",2.4188),("2020",5.1985),("2019",5.7417)]
steps=[(peaks[i],peaks[i+1]) for i in range(7)]
gaps=[b[1]-a[1] for a,b in steps]; starts=[a[1] for a,b in steps]
import statistics
med_start=statistics.median([p[1] for p in peaks]); med_gap=statistics.median(gaps)
print(f"ANCHOR749 first_ratio={peaks[1][1]/peaks[0][1]:.3f} first_gap={gaps[0]:.4f}pp max_gap={max(gaps):.4f}pp median_peak={med_start:.4f}pp median_gap={med_gap:.4f}pp OK")
print("FUNNEL749 frozen 8 peaks/7 steps (734/739/744), 2022 NA excluded; trials_new_params=0")
for i,((ya,a),(yb,b)) in enumerate(steps,1):
    r=b/a; r_med=1+(b-a)/med_start; r_first=1+(b-a)/starts[0]; r_medgap=1+med_gap/a
    print(f"STEP749 step{i} {ya}({a:.4f})->{yb}({b:.4f}) gap={b-a:.4f}pp ratio={r:.3f} ratio_same_gap_on_median_peak={r_med:.3f} ratio_same_gap_on_first_start={r_first:.3f} ratio_median_gap_on_own_start={r_medgap:.3f} denom_effect_ratio_over_medianpeak={r/r_med:.3f}x")
print(f"COUNTER749 first_gap_on_median_peak_ratio={1+gaps[0]/med_start:.3f} (744:1.352) smallest_gap_on_first_start_ratio={1+min(gaps)/starts[0]:.3f} (744:9.059) max_gap_on_first_start={1+max(gaps)/starts[0]:.3f} median_gap_on_first_start={1+med_gap/starts[0]:.3f}")
# ranks under counterfactual
def ranks(vals):
    order=sorted(range(len(vals)),key=lambda i:-vals[i]); r=[0]*len(vals)
    for k,i in enumerate(order,1): r[i]=k
    return r
r_actual=ranks([b[1]/a[1] for a,b in steps]); r_med=ranks([1+(b[1]-a[1])/med_start for a,b in steps]); r_gap=ranks(gaps)
print(f"RANK749 actual_ratio_ranks={r_actual} median_peak_counterfactual_ranks={r_med} gap_ranks={r_gap} counterfactual_equals_gap_rank={r_med==r_gap}")
print(f"BOUND749 denominator_explains_first_isolation: actual {peaks[1][1]/peaks[0][1]:.3f} -> median-peak {1+gaps[0]/med_start:.3f}; but any gap>={min(gaps):.4f}pp on first start gives ratio>= {1+min(gaps)/starts[0]:.3f}, so small denominator amplifies every step, gap ordering preserved under common denominator")
print("TRIALS749 1 descriptive counterfactual recompute, 0 new parameters/thresholds/rules")
print("NOTE749 4dp printed peaks only, unrounded/seed/slippage/delisted未核实; 2026 incomplete; descriptive only, no rule, paper only.")
print("DONE749")
