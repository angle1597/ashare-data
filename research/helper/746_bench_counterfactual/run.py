# 746 frozen inputs from 741 output.txt POOL/LAYER/DAYEQUAL/MECH lines; descriptive only, 0 new params
bench_bw=94.6; scaled=54.6; net_bw=3.4; net_exwd=6.0; bench_day=90.2; net_day=13.0
bench3=92.1; net3=2.6; net3_exwd=4.7; bench3_day=88.8; net3_day=23.5
# exact SS from 741
b_tot,b_bw,b_bd=1.8494,1.7496,0.0998
n_tot,n_bw,n_bd,n_wd=6.6968,0.2305,3.6348,2.8315
print(f"ANCHOR746 bench_bw={b_bw/b_tot*100:.1f}% net_bw={n_bw/n_tot*100:.1f}% net_exwd={n_bw/(n_tot-n_wd)*100:.1f}% net_wd={n_wd/n_tot*100:.1f}% scaled={bench_bw*(1-n_wd/n_tot):.1f}% OK")
print("FUNNEL746 inherited741: 7923->2502->358->325->210->209->27wk/197->Q1 7wk/20->rest6 17->posnet3wk/10->top2 2wk/6; trials_new_params=0")
layers=[("bench_event",bench_bw),("bench_scaled_same_wd_share",scaled),("net_excl_within_day",net_exwd),("net_total",net_bw)]
for n,v in layers: print(f"LAYER746 {n} between_week_share={v:.1f}%")
print(f"GAP746 bench_to_scaled={bench_bw-scaled:.1f}pp ({(bench_bw-scaled)/(bench_bw-net_bw)*100:.1f}% of bench-net gap {bench_bw-net_bw:.1f}pp)")
print(f"GAP746 scaled_to_net_exwd={scaled-net_exwd:.1f}pp ({(scaled-net_exwd)/(bench_bw-net_bw)*100:.1f}% of gap) remaining_after_mechanical_scaling")
print(f"GAP746 net_exwd_to_net_total={net_exwd-net_bw:.1f}pp ({(net_exwd-net_bw)/(bench_bw-net_bw)*100:.1f}% of gap)")
print(f"GAP746 check_sum={(bench_bw-scaled)+(scaled-net_exwd)+(net_exwd-net_bw):.1f}pp = bench-net {bench_bw-net_bw:.1f}pp")
print(f"DAY746 bench_day_equal={bench_day:.1f}% net_day_equal={net_day:.1f}% gap={bench_day-net_day:.1f}pp event_weighting_bench={bench_bw-bench_day:.1f}pp net={net_bw-net_day:.1f}pp")
print(f"THREE746 bench={bench3:.1f}% net={net3:.1f}% net_exwd={net3_exwd:.1f}% gap={bench3-net3:.1f}pp bench_day={bench3_day:.1f}% net_day={net3_day:.1f}% day_gap={bench3_day-net3_day:.1f}pp")
# implied wd share needed for bench scaled to reach net_exwd
need=1-net_exwd/bench_bw
print(f"IMPLIED746 wd_share_needed_for_bench_scaled_to_equal_net_exwd={need*100:.1f}% vs net_actual_wd={n_wd/n_tot*100:.1f}% ratio={need/(n_wd/n_tot):.2f}x")
print(f"RATIO746 bench/net={bench_bw/net_bw:.1f}x scaled/net_exwd={scaled/net_exwd:.1f}x bench_day/net_day={bench_day/net_day:.1f}x")
print("TRIALS746 0 new parameters/filters/thresholds; layered arithmetic on frozen 741 shares")
print("NOTE746 descriptive only; scaled 54.6% is arithmetic counterfactual not an estimate (bench has no within-day layer); ex-post top2, df_distinct=2, no significance;同期随机未核实; survivorship未核实. Paper only, no rule/candidate.")
print("DONE746")
