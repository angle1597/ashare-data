# 759 denom share caliber: linear |e-1| vs log |ln e| shares, descriptive only
# Source: research/helper/754_drought_denom_effect/output.txt STEP754/ISOLATION754/LOG754
import math
effects = [17.063, 1.516, 1.029, 1.010, 0.976, 0.749, 0.809]  # steps 1..7
lin = [abs(e-1) for e in effects]
log = [abs(math.log(e)) for e in effects]
tl, tg = sum(lin), sum(log)
sl = [x/tl*100 for x in lin]
sg = [x/tg*100 for x in log]
print(f"ANCHOR759 eff_first=17.063x lin_first_share={sl[0]:.1f}% log_first_share={sg[0]:.1f}% diff_pp={sl[0]-sg[0]:.1f} matches_754={abs(sl[0]-94.0)<0.05 and abs(sg[0]-74.3)<0.05}")
print(f"FUNNEL759 frozen 7 steps from 754, trials_new_params=0")
print(f"TOTAL759 sum_abs_dev={tl:.3f} sum_abs_log={tg:.3f} rest_abs_dev={tl-lin[0]:.3f} rest_abs_log={tg-log[0]:.3f}")
for i,e in enumerate(effects,1):
    print(f"STEP759 step{i} eff={e:.3f}x abs_dev={lin[i-1]:.3f} lin_share={sl[i-1]:.2f}% abs_log={log[i-1]:.3f} log_share={sg[i-1]:.2f}% diff_log_minus_lin_pp={sg[i-1]-sl[i-1]:+.2f} log_over_lin_ratio={log[i-1]/lin[i-1]:.3f}")
rest_gain = sum(sg[i]-sl[i] for i in range(1,7))
print(f"DECOMP759 first_diff_pp={sg[0]-sl[0]:+.2f} rest_gain_pp={rest_gain:+.2f} sum_pp={sg[0]-sl[0]+rest_gain:+.4f}")
order_gain = sorted(range(1,7), key=lambda i: -(sg[i]-sl[i]))
print("DECOMP759 rest_gain_rank=" + " ".join(f"step{i+1}:{sg[i]-sl[i]:+.2f}pp({(sg[i]-sl[i])/rest_gain*100:.1f}% of rest gain)" for i in order_gain))
print(f"COMPRESS759 log_over_lin_first={log[0]/lin[0]:.3f} rest_range={min(log[i]/lin[i] for i in range(1,7)):.3f}-{max(log[i]/lin[i] for i in range(1,7)):.3f} first_vs_rest_compression={(log[0]/lin[0])/( (tg-log[0])/(tl-lin[0]) ):.3f}")
print(f"REST759 lin_rest_share={100-sl[0]:.2f}% log_rest_share={100-sg[0]:.2f}% first_over_rest_lin={lin[0]/(tl-lin[0]):.2f}x first_over_rest_log={log[0]/(tg-log[0]):.2f}x")
rank_lin = sorted(range(7), key=lambda i:-sl[i]); rank_log = sorted(range(7), key=lambda i:-sg[i])
print(f"RANK759 lin_order={[i+1 for i in rank_lin]} log_order={[i+1 for i in rank_log]} identical={rank_lin==rank_log}")
print(f"ROBUST759 first_majority_both={sl[0]>50 and sg[0]>50} first_gt_rest_combined_both={lin[0]>tl-lin[0] and log[0]>tg-log[0]} second_share_lin={sl[1]:.2f}% second_share_log={sg[1]:.2f}% first_over_second_share_lin={sl[0]/sl[1]:.1f}x log={sg[0]/sg[1]:.1f}x")
# sensitivity: share if first effect were capped / log is the cap; show threshold eff where log share =50%
# solve ln(E)=rest_log -> E=exp(rest_log)
print(f"THRESH759 log_share_50pct_at_eff={math.exp(tg-log[0]):.3f}x actual=17.063x lin_share_50pct_at_eff={1+(tl-lin[0]):.3f}x")
print("VERDICT759 isolation robust to caliber: first share 94.0% linear vs 74.3% log, both >50% and >rest combined, share ranking identical; 19.7pp gap is log compression of the single large effect (log/lin=0.177) vs near-unity for rest, redistributed mainly to steps2/6/7; descriptive only, no rule")
print("TRIALS759 1 descriptive recompute of 754 published numbers, 0 new parameters/thresholds/rules/backtests")
print("NOTE759 3dp printed effects only, unrounded/seed/slippage/delisted未核实; n=7 steps no inference; descriptive only, no rule, paper only.")
print("DONE759")
