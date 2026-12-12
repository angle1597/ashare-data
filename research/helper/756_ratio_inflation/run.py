import math
# Frozen shares from 751 report/output (746/741 caliber). No new backtest/params.
cases={
 "top2": dict(bench_ev=94.6, net_ev=3.4, bench_day=90.2, net_day=13.0),
 "three_week": dict(bench_ev=92.1, net_ev=2.6, bench_day=88.8, net_day=23.5),
}
for name,c in cases.items():
    r_ev=c["bench_ev"]/c["net_ev"]; r_day=c["bench_day"]/c["net_day"]
    num=c["bench_ev"]/c["bench_day"]          # numerator lift factor
    den=c["net_day"]/c["net_ev"]              # denominator compression factor (inverse)
    total=r_ev/r_day
    print(f"CASE756 {name} ratio_ev={r_ev:.4f}x ratio_day={r_day:.4f}x inflation={total:.4f}x")
    print(f"DECOMP756 {name} numerator_factor(bench_ev/bench_day)={num:.4f} denominator_factor(net_day/net_ev)={den:.4f} product={num*den:.4f} check_vs_inflation={num*den-total:+.2e}")
    ln_t,ln_n,ln_d=math.log(total),math.log(num),math.log(den)
    print(f"LOG756 {name} ln_total={ln_t:.4f} ln_num={ln_n:.4f} ({ln_n/ln_t*100:.1f}%) ln_den={ln_d:.4f} ({ln_d/ln_t*100:.1f}%) sum_check={ln_n+ln_d-ln_t:+.2e}")
    print(f"GAP756 {name} gap_ev={c['bench_ev']-c['net_ev']:.1f}pp gap_day={c['bench_day']-c['net_day']:.1f}pp gap_ratio={(c['bench_ev']-c['net_ev'])/(c['bench_day']-c['net_day']):.4f}x vs ratio_inflation={total:.4f}x")
    # elasticity: d ln(ratio)/d(net_pp) = -1/net ; per 0.1pp at event net
    print(f"ELAST756 {name} dln_ratio_per_1pp_net_ev={-1/c['net_ev']:.4f} per_0.1pp={-0.1/c['net_ev']*100:.2f}% ; bench side per_1pp={1/c['bench_ev']*100:.2f}%")
# Rounding: 751 rounded ratios 27.8/6.9
print(f"ROUND756 rounded_ratios 27.8/6.9={27.8/6.9:.4f}x vs share_precise={ (94.6/3.4)/(90.2/13.0):.4f}x diff={(27.8/6.9)/((94.6/3.4)/(90.2/13.0))-1:+.2%} (task 4.03x is rounded-ratio quotient)")
# 1-decimal share rounding interval for top2 inflation (worst-case bounds, arithmetic only)
lo=((94.55/3.45)/(90.25/12.95)); hi=((94.65/3.35)/(90.15/13.05))
print(f"ROUND756 top2 inflation 1-decimal-share bounds=[{lo:.3f}x,{hi:.3f}x]")
print("NOTE756 descriptive decomposition only; ex-post top2/3wk, 3 entry days top2, df_distinct=2, no significance; per-day weights/mechanism unverified; paper only, no rule/candidate")
print("DONE756")
