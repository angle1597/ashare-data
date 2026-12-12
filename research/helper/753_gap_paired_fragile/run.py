# 753 gap paired benchmark fragility: leave-one-out on the n=2 continuing
# benchmark tickets, recomputed only from 748's pushed numbers. No new
# backtest, no parameter scan, descriptive only.
# Anchors from research/helper/748_gap_paired_base/output.txt:
bench = {"sh603086": -7.925, "sh603599": -1.888}          # PAIR748, pp
trades = [  # TRADE748 paired_excess, pp
    ("sh603801", "REPEAT", -2.323),
    ("sz002452", "NEW",     0.337),
    ("sh603429", "NEW",     1.780),
]
did = -4.036  # ANCHOR748

full_bench = sum(bench.values()) / len(bench)
full_mean = sum(t[2] for t in trades) / len(trades)
print(f"ANCHOR753 full_bench={full_bench:.3f}pp (748: -4.906) full_mean_excess={full_mean:.3f}pp (748: -0.069) did={did:.3f}pp")
assert abs(full_bench - (-4.906)) < 0.001 and abs(full_mean - (-0.069)) < 0.001
print("FUNNEL753 frozen 748: 3 trades/3 identities, benchmark n=2 continuing; trials_new_params=0")

spread = abs(bench["sh603086"] - bench["sh603599"])
print(f"SPREAD753 bench_tickets spread={spread:.3f}pp half_spread_loo_swing={spread/2:.3f}pp swing_over_abs_mean={spread/2/abs(full_mean):.1f}x")

for drop in bench:
    keep = [v for k, v in bench.items() if k != drop]
    loo_bench = keep[0]
    delta = loo_bench - full_bench          # benchmark shift
    excess = [(c, g, e - delta) for c, g, e in trades]
    mean = sum(e for _, _, e in excess) / len(excess)
    gross = sum(abs(e) for _, _, e in excess) / len(excess)
    signs = "".join("+" if e > 0 else "-" for _, _, e in excess)
    print(f"LOO753 drop={drop} bench={loo_bench:.3f}pp bench_shift={delta:+.3f}pp mean_excess={mean:+.3f}pp sign_vs_full={'FLIP' if mean*full_mean<0 else 'same'} abs_mean_over_full={abs(mean)/abs(full_mean):.1f}x abs_mean_over_abs_did={abs(mean)/abs(did)*100:.1f}% trade_signs={signs} net_over_gross={abs(mean)/gross*100:.1f}%")
    for c, g, e in excess:
        orig = dict((t[0], t[2]) for t in trades)[c]
        print(f"TRADE753 drop={drop} {c} {g} paired_excess_full={orig:+.3f}pp paired_excess_loo={e:+.3f}pp sign_flip_vs_full={orig*e<0}")

# Analytic sign-flip threshold (not a scan): weight w on sh603086 in bench.
# mean_excess(w) = full_mean + (w-0.5)*(-spread) * -1 -> solve = 0
# bench(w) = -1.888 - spread*w ; excess = trade_mean_change - bench(w)
trade_mean_change = full_mean + full_bench
w_zero = (trade_mean_change - bench["sh603599"]) / (-spread)
print(f"THRESH753 trade_mean_change={trade_mean_change:.3f}pp zero_excess_bench={trade_mean_change:.3f}pp bench_gap_to_zero={abs(full_bench-trade_mean_change):.3f}pp = {abs(full_bench-trade_mean_change)/spread*100:.2f}% of spread")
print(f"THRESH753 weight_on_sh603086_at_zero={w_zero:.4f} vs current 0.5000 shift_needed={abs(w_zero-0.5)*100:.2f}pp_of_weight")
for cost in (0.25, 0.50, 1.00):
    print(f"COST753 cost={cost:.2f}% full_mean={full_mean:.3f}pp loo_means=-3.087/+2.950pp invariant (uniform shift, as 748)")
print("TRIALS753 1 descriptive leave-one-out recomputation, 0 new params/filters")
print("NOTE753 n=2 benchmark: each ticket is 50% of bench, LOO swing = half spread by construction; identity vs day not separable未核实; overlap not independent; survivorship未核实. Descriptive only, no filter/candidate, paper only.")
print("DONE753")
