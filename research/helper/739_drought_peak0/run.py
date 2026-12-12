"""739: year composition of peak贴0 (734 follow-up), frozen peaks only.

Source: 734 research/helper/734_drought_zero_ref (729/724 frozen 4dp peaks).
Question: is 2021's贴0 distance 0.0237pp a single-year extreme or part of a
multi-year cluster near 0? Descriptive order statistics only: sorted |peak|
distances, successive gaps/ratios, chronology, sign, tier-nearest-year
comparison, leave-one-out arithmetic. No threshold chosen to select years,
no panel re-run, no rule.
"""
import statistics

PEAK = {2018: 1.3762, 2019: -5.7417, 2020: -5.1985, 2021: 0.0237,
        2023: -1.1852, 2024: -2.4188, 2025: 0.5468, 2026: 1.5950}  # 2022 NA
POINTS = [0.0, 0.25, 0.5, 1.0]
ANCHOR_RATIO = {0.0: 23.059, 0.25: 1.311, 0.5: 10.187, 1.0: 1.205}

# --- anchor reproduction (734) ---
for p in POINTS:
    d = sorted((abs(v - p), y) for y, v in PEAK.items())
    assert abs(d[1][0] / d[0][0] - ANCHOR_RATIO[p]) < 0.02, p
assert abs(abs(PEAK[2021]) - 0.0237) < 1e-9
print(f"ANCHOR739 peak2021={PEAK[2021]:+.4f}% dist0_2021={abs(PEAK[2021]):.4f}pp "
      f"ratio0_4dp={0.5468/0.0237:.3f} anchor734_729_unrounded=23.059 diff={0.5468/0.0237-23.059:+.3f} "
      f"tier_ratios_4dp={[round(sorted((abs(v-p),y) for y,v in PEAK.items())[1][0]/sorted((abs(v-p),y) for y,v in PEAK.items())[0][0],3) for p in POINTS]} "
      f"anchors={[ANCHOR_RATIO[p] for p in POINTS]} (unrounded peaks 未核实)")

# --- sorted贴0 distances: successive gaps and ratios (full distribution) ---
srt = sorted((abs(v), y, v) for y, v in PEAK.items())
print(f"SORT739 dist0_asc={[(y, round(d,4), f'{v:+.4f}') for d,y,v in srt]}")
for i in range(len(srt) - 1):
    d1, y1, _ = srt[i]; d2, y2, _ = srt[i + 1]
    print(f"STEP739 rank{i+1}->{i+2} {y1}({d1:.4f})->{y2}({d2:.4f}) gap={d2-d1:.4f}pp ratio={d2/d1:.3f}")
gaps = [(srt[i+1][0]-srt[i][0], srt[i][1], srt[i+1][1]) for i in range(len(srt)-1)]
ratios = [(srt[i+1][0]/srt[i][0], srt[i][1], srt[i+1][1]) for i in range(len(srt)-1)]
print(f"STEPMAX739 max_gap={max(gaps)[0]:.4f}pp between {max(gaps)[1]}->{max(gaps)[2]} "
      f"first_gap={gaps[0][0]:.4f}pp gap_rank_desc={sorted(range(7), key=lambda i:-gaps[i][0]).index(0)+1}of7 "
      f"max_ratio={max(ratios)[0]:.3f} between {max(ratios)[1]}->{max(ratios)[2]} "
      f"second_max_ratio={sorted(ratios, reverse=True)[1][0]:.3f} "
      f"first_ratio_over_second_max={ratios[0][0]/sorted(ratios, reverse=True)[1][0]:.3f}")

dists = [d for d, _, _ in srt]
med = statistics.median(dists); mean = statistics.mean(dists)
print(f"SCALE739 median_dist0={med:.4f}pp mean_dist0={mean:.4f}pp "
      f"2021_over_median={dists[0]/med*100:.1f}% 2025_over_median={dists[1]/med*100:.1f}% "
      f"2023_over_median={dists[2]/med*100:.1f}% 2021_over_mean={dists[0]/mean*100:.1f}% "
      f"sum_dist0={sum(dists):.4f} 2021_share_of_sum={dists[0]/sum(dists)*100:.2f}% "
      f"top2_share_of_sum={sum(dists[:2])/sum(dists)*100:.2f}% top3_share_of_sum={sum(dists[:3])/sum(dists)*100:.2f}%")

# --- chronology & sign composition ---
print(f"CHRON739 by_year={[(y, f'{PEAK[y]:+.4f}', round(abs(PEAK[y]),4)) for y in sorted(PEAK)]} 2022=NA")
pos = sorted(y for y, v in PEAK.items() if v > 0); neg = sorted(y for y, v in PEAK.items() if v < 0)
print(f"SIGN739 positive_years={pos} negative_years={neg} "
      f"nearest3_signs={[(y, '+' if v>0 else '-') for _,y,v in srt[:3]]} "
      f"2021_2025_year_gap={2025-2021} intervening_peak_years={[y for y in sorted(PEAK) if 2021<y<2025]} "
      f"intervening_dist0={[(y, round(abs(PEAK[y]),4)) for y in sorted(PEAK) if 2021<y<2025]}")
for label, yrs in [("2018-20", [2018,2019,2020]), ("2021-23", [2021,2023]), ("2024-26", [2024,2025,2026])]:
    ds = sorted(abs(PEAK[y]) for y in yrs)
    print(f"ERA739 era={label} years={yrs} dist0_asc={[round(d,4) for d in ds]} min={ds[0]:.4f} median={statistics.median(ds):.4f}")

# --- each tier's nearest/second years vs 0% point ---
for p in POINTS:
    d = sorted((abs(v - p), y, v) for y, v in PEAK.items())
    label = "0.00%_ref" if p == 0 else f"{p:.2f}%"
    print(f"TIER739 point={label} nearest={d[0][1]}({d[0][0]:.4f}) second={d[1][1]}({d[1][0]:.4f}) "
          f"ratio={d[1][0]/d[0][0]:.3f} gap={d[1][0]-d[0][0]:.4f} third={d[2][1]}({d[2][0]:.4f})")
print(f"PAIR739 same_top2_pair_2021_2025_at_points={[p for p in POINTS if set(y for _,y,_ in sorted((abs(v-p),y,v) for y,v in PEAK.items())[:2])=={2021,2025}]} "
      f"but_dist0_ratio_2025_over_2021={abs(PEAK[2025])/abs(PEAK[2021]):.3f} "
      f"dist_to_0.25tier_ratio={abs(PEAK[2025]-0.25)/abs(PEAK[2021]-0.25):.3f}")

# --- leave-one-out arithmetic (descriptive) ---
for drop in [2021, 2025]:
    rest = sorted((abs(v), y) for y, v in PEAK.items() if y != drop)
    print(f"LOO739 drop={drop} new_nearest={rest[0][1]}({rest[0][0]:.4f}) new_second={rest[1][1]}({rest[1][0]:.4f}) "
          f"ratio={rest[1][0]/rest[0][0]:.3f} gap={rest[1][0]-rest[0][0]:.4f}")
print("JUDGE739_INPUT first successive ratio (23.072) dwarfs every later step (<=2.168); "
      "second-nearest year is 4 calendar years later with intervening distances 1.1852/2.4188; "
      "descriptive only, no threshold, no rule")
print("TRIALS739 1 descriptive recompute of frozen 8 peaks (8 dist0 + 7 successive steps + 4 tier-nearest "
      "comparisons + 2 leave-one-out, all printed); 0 new parameters, 0 near-0 threshold chosen for selection, 0 rules.")
print("NOTE739 based on 734/729 printed 4dp peaks only (panel not re-run; unrounded peaks/seed/slippage/delisted 未核实); "
      "2022 n=1 peak NA excluded; 2026 incomplete year; descriptive only, no rule, paper only.")
print("DONE739")
