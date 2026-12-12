"""744: dual ranking (step ratio vs step gap) divergence of drought peak贴0 (739 follow-up).

Source: 739 helper-1427/739_drought_peak0 (734/729 frozen 4dp peaks).
Question: 739 first step ratio ranks 1/7 but its gap ranks 5/7 -- across all
7 successive steps, how do ratio-rank and gap-rank compare, and is the
贴0 isolation a ratio-scale or gap-scale phenomenon? Descriptive only:
dual ranks, rank divergence, concordance, ratio=1+gap/start decomposition.
No panel re-run, no threshold, no rule.
"""
import math, statistics

PEAK = {2018: 1.3762, 2019: -5.7417, 2020: -5.1985, 2021: 0.0237,
        2023: -1.1852, 2024: -2.4188, 2025: 0.5468, 2026: 1.5950}  # 2022 NA
srt = sorted((abs(v), y, v) for y, v in PEAK.items())
steps = []
for i in range(len(srt) - 1):
    d1, y1, _ = srt[i]; d2, y2, _ = srt[i + 1]
    steps.append(dict(i=i + 1, y1=y1, y2=y2, d1=d1, d2=d2, gap=d2 - d1, ratio=d2 / d1))

# anchors from 739 output.txt
assert abs(steps[0]["ratio"] - 23.072) < 0.001 and abs(steps[0]["gap"] - 0.5231) < 1e-9
assert abs(max(s["gap"] for s in steps) - 2.7797) < 1e-9
assert abs(sorted((s["ratio"] for s in steps), reverse=True)[1] - 2.168) < 0.001
print(f"ANCHOR744 first_ratio={steps[0]['ratio']:.3f} first_gap={steps[0]['gap']:.4f}pp "
      f"max_gap={max(s['gap'] for s in steps):.4f}pp second_ratio={sorted((s['ratio'] for s in steps), reverse=True)[1]:.3f} "
      f"(739 anchors 23.072/0.5231/2.7797/2.168; unrounded peaks 未核实)")

def ranks_desc(vals):
    order = sorted(range(len(vals)), key=lambda i: -vals[i])
    r = [0] * len(vals)
    for pos, i in enumerate(order):
        r[i] = pos + 1
    return r

rr = ranks_desc([s["ratio"] for s in steps])
gr = ranks_desc([s["gap"] for s in steps])
for s, a, b in zip(steps, rr, gr):
    s["ratio_rank"], s["gap_rank"] = a, b
    s["div"] = abs(a - b); s["signed"] = b - a  # + : gap-rank worse (larger) than ratio-rank
    print(f"STEP744 step{s['i']} {s['y1']}({s['d1']:.4f})->{s['y2']}({s['d2']:.4f}) "
          f"ratio={s['ratio']:.3f} ratio_rank={a}/7 gap={s['gap']:.4f}pp gap_rank={b}/7 "
          f"rank_divergence={s['div']} signed_gap_minus_ratio_rank={s['signed']:+d}")

divs = [s["div"] for s in steps]
print(f"DIVERGE744 divergences_by_step={divs} max={max(divs)} at_step={divs.index(max(divs))+1} "
      f"second_max={sorted(divs, reverse=True)[1]} mean={statistics.mean(divs):.3f} median={statistics.median(divs):.1f} "
      f"n_zero={sum(d == 0 for d in divs)} n_le1={sum(d <= 1 for d in divs)} n_ge2={sum(d >= 2 for d in divs)} "
      f"first_over_second_max={max(divs)/sorted(divs, reverse=True)[1]:.3f} "
      f"first_share_of_total_divergence={divs[0]/sum(divs)*100:.1f}% total={sum(divs)}")

# rank correlation / concordance (descriptive, n=7 steps, no significance claim)
n = len(steps)
rho = 1 - 6 * sum((a - b) ** 2 for a, b in zip(rr, gr)) / (n * (n * n - 1))
conc = disc = 0
for i in range(n):
    for j in range(i + 1, n):
        sgn = (steps[i]["ratio"] - steps[j]["ratio"]) * (steps[i]["gap"] - steps[j]["gap"])
        conc += sgn > 0; disc += sgn < 0
tau = (conc - disc) / (n * (n - 1) / 2)
# leave-first-step-out rank correlation among remaining 6
rr6 = ranks_desc([s["ratio"] for s in steps[1:]]); gr6 = ranks_desc([s["gap"] for s in steps[1:]])
rho6 = 1 - 6 * sum((a - b) ** 2 for a, b in zip(rr6, gr6)) / (6 * 35)
print(f"RANKCORR744 spearman_ratio_vs_gap_all7={rho:.3f} kendall_tau={tau:.3f} concordant_pairs={conc}/21 discordant={disc}/21 "
      f"spearman_excl_first_step={rho6:.3f} (n=7/6 steps, descriptive only, no significance claim 未核实)")

# decomposition ratio = 1 + gap/start_distance: why ranks diverge
for s in steps:
    print(f"DECOMP744 step{s['i']} ratio-1={s['ratio']-1:.3f} = gap/start {s['gap']:.4f}/{s['d1']:.4f}={s['gap']/s['d1']:.3f} "
          f"start_rank_asc={s['i']}/7 log_ratio={math.log(s['ratio']):.3f}")
starts = [s["d1"] for s in steps]; gaps = [s["gap"] for s in steps]
print(f"SCALE744 start_distances={[round(x,4) for x in starts]} first_start_over_second_start={starts[0]/starts[1]*100:.1f}% "
      f"first_gap_over_max_gap={gaps[0]/max(gaps)*100:.1f}% first_gap_over_median_gap={gaps[0]/statistics.median(gaps)*100:.1f}% "
      f"median_gap={statistics.median(gaps):.4f}pp mean_gap={statistics.mean(gaps):.4f}pp "
      f"total_range={srt[-1][0]-srt[0][0]:.4f}pp first_gap_share_of_range={gaps[0]/(srt[-1][0]-srt[0][0])*100:.1f}% "
      f"max_gap_share_of_range={max(gaps)/(srt[-1][0]-srt[0][0])*100:.1f}%")

# counterfactual arithmetic (descriptive): same first gap on other steps' start distances,
# and other gaps on the first start distance -- isolates denominator vs numerator role
med_start = statistics.median([d for d, _, _ in srt])
print(f"COUNTER744 same_first_gap_{gaps[0]:.4f}pp_on_median_dist_{med_start:.4f}pp_ratio={1+gaps[0]/med_start:.3f} "
      f"on_second_start_{starts[1]:.4f}pp_ratio={1+gaps[0]/starts[1]:.3f} "
      f"max_gap_{max(gaps):.4f}pp_on_first_start_{starts[0]:.4f}pp_ratio={1+max(gaps)/starts[0]:.3f} "
      f"median_gap_{statistics.median(gaps):.4f}pp_on_first_start_ratio={1+statistics.median(gaps)/starts[0]:.3f} "
      f"smallest_gap_{min(gaps):.4f}pp_on_first_start_ratio={1+min(gaps)/starts[0]:.3f}")

# where each scale puts its extreme
top_ratio = max(steps, key=lambda s: s["ratio"]); top_gap = max(steps, key=lambda s: s["gap"])
print(f"EXTREME744 ratio_extreme=step{top_ratio['i']} {top_ratio['y1']}->{top_ratio['y2']} ratio={top_ratio['ratio']:.3f} gap_rank={top_ratio['gap_rank']}/7; "
      f"gap_extreme=step{top_gap['i']} {top_gap['y1']}->{top_gap['y2']} gap={top_gap['gap']:.4f}pp ratio={top_gap['ratio']:.3f} ratio_rank={top_gap['ratio_rank']}/7; "
      f"same_step={top_ratio['i'] == top_gap['i']}")
print("JUDGE744_INPUT first step is ratio-rank 1/7 but gap-rank 5/7 (largest rank divergence of the 7); "
      "ratio=1+gap/start with start 0.0237pp, so isolation is ratio-scale (small-denominator) not gap-scale; descriptive only, no rule")
print("TRIALS744 1 descriptive recompute of frozen 8 peaks (7 steps x dual ranks + divergence/concordance/decomposition, all printed); "
      "0 new parameters, 0 thresholds, 0 rules.")
print("NOTE744 based on 739/734 printed 4dp peaks only (panel not re-run; unrounded peaks/seed/slippage/delisted 未核实); "
      "2022 n=1 peak NA excluded; 2026 incomplete year; descriptive only, no rule, paper only.")
print("DONE744")
