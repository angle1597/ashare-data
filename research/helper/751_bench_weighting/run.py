# 751 frozen inputs from 746 output.txt DAY746/THREE746/RATIO746 lines; composition recompute only, 0 new params, no new backtest
# top2 (2wk/6 trades/3 entry days): event-replication-weighted vs day-equal between-week shares (%)
bench_ev, net_ev = 94.6, 3.4
bench_day, net_day = 90.2, 13.0
# three-week merged check, same 746 output
bench3_ev, net3_ev = 92.1, 2.6
bench3_day, net3_day = 88.8, 23.5

gap_ev = bench_ev - net_ev
gap_day = bench_day - net_day
w_bench = bench_ev - bench_day   # replication weighting effect on bench
w_net = net_ev - net_day         # replication weighting effect on net
gap_diff = gap_ev - gap_day
assert abs(gap_ev - 91.2) < 1e-9 and abs(gap_day - 77.2) < 1e-9
assert abs(w_bench - 4.4) < 1e-9 and abs(w_net - (-9.6)) < 1e-9
assert abs(gap_diff - (w_bench - w_net)) < 1e-9  # identity: gap widening = bench lift - net change

print(f"ANCHOR751 bench_ev={bench_ev:.1f}% net_ev={net_ev:.1f}% gap_ev={gap_ev:.1f}pp bench_day={bench_day:.1f}% net_day={net_day:.1f}% gap_day={gap_day:.1f}pp OK")
print("FUNNEL751 inherited746/741: 7923->2502->358->325->210->209->27wk/197->Q1 7wk/20->rest6 17->posnet3wk/10->top2 2wk/6trades/3days; trials_new_params=0")
print(f"LAYER751 event_weighted bench={bench_ev:.1f}% net={net_ev:.1f}% gap={gap_ev:.1f}pp bench/net={bench_ev/net_ev:.1f}x")
print(f"LAYER751 day_equal      bench={bench_day:.1f}% net={net_day:.1f}% gap={gap_day:.1f}pp bench/net={bench_day/net_day:.1f}x")
print(f"WEIGHT751 replication_minus_day bench={w_bench:+.1f}pp ({w_bench/bench_day*100:+.1f}% relative) net={w_net:+.1f}pp ({w_net/net_day*100:+.1f}% relative)")
print(f"GAPDIFF751 gap_ev-gap_day={gap_diff:.1f}pp = bench_lift {w_bench:.1f}pp - net_change ({w_net:.1f}pp); check={w_bench-w_net:.1f}pp")
print(f"SHARE751 of {gap_diff:.1f}pp widening: bench_side={w_bench/gap_diff*100:.1f}% net_side={-w_net/gap_diff*100:.1f}%")
print(f"SHARE751 weighting={gap_diff/gap_ev*100:.1f}% of event gap; day_equal retains {gap_day/gap_ev*100:.1f}% of event gap; event gap {gap_diff/gap_day*100:.1f}% larger than day-equal")
print(f"RATIO751 bench/net event={bench_ev/net_ev:.1f}x day={bench_day/net_day:.1f}x ratio_inflation={(bench_ev/net_ev)/(bench_day/net_day):.2f}x (net denominator small: net_ev/net_day={net_ev/net_day:.3f}, bench_ev/bench_day={bench_ev/bench_day:.3f})")

gap3_ev, gap3_day = bench3_ev - net3_ev, bench3_day - net3_day
w3_bench, w3_net = bench3_ev - bench3_day, net3_ev - net3_day
gap3_diff = gap3_ev - gap3_day
assert abs(gap3_diff - (w3_bench - w3_net)) < 1e-9
print(f"THREE751 event bench={bench3_ev:.1f}% net={net3_ev:.1f}% gap={gap3_ev:.1f}pp; day bench={bench3_day:.1f}% net={net3_day:.1f}% gap={gap3_day:.1f}pp")
print(f"THREE751 weighting bench={w3_bench:+.1f}pp net={w3_net:+.1f}pp gap_widening={gap3_diff:.1f}pp bench_side={w3_bench/gap3_diff*100:.1f}% net_side={-w3_net/gap3_diff*100:.1f}% day_retains={gap3_day/gap3_ev*100:.1f}% event_larger_by={gap3_diff/gap3_day*100:.1f}%")
print("DIRECTION751 both calibers bench>>net and gap>0 (top2 and 3wk): ordering/sign unchanged by weighting; magnitude and bench/net ratio are weighting-sensitive")
print("LIMIT751 746 scaled/excl-within-day layers (54.6%/6.0%) are event-caliber only; day-equal SS layers not in 746 output, not transferable, unverified")
print("TRIALS751 0 new parameters/filters/thresholds; arithmetic composition on frozen 746 shares, no new backtest")
print("NOTE751 descriptive only; ex-post top2, 3 entry days, df_distinct=2, no significance; per-day replication weights/mechanism not in 746 output, unverified;同期随机未核实; survivorship未核实. Paper only, no rule/candidate.")
print("DONE751")
