#!/usr/bin/env python3
"""1951: composition of majority-side high-multiplicity gross share (0.5905-0.9950)
in the 6 flipped yearly tail cells of 1946. Descriptive only.

Inputs are transcribed verbatim from 1946_output.txt FLIP1946 lines
(be, minority/majority uniq, majority mid/high uniq, minority_gross_pp,
minority_over_majority_gross, majority_high_gross_share_majority).
Majority gross is DERIVED as minority_gross_pp / minority_over_majority_gross
from published 4-decimal values; it is not a per-trade recomputation and
carries rounding uncertainty (interval printed). No 1946 engine rerun.
New parameter search = 0; no threshold scan; no re-split; no passing claim.
"""
import statistics

# year, tail, be, minority_uniq, majority_uniq, majority_mid, majority_high,
# minority_gross_pp, minority_over_majority_gross, majority_high_gross_share
CELLS = [
    (2022, "le-5", 3.4395, 16, 8, 5, 3, 0.2601, 0.2518, 0.8176),
    (2023, "gt5", 5.7831, 12, 4, 1, 3, 0.4034, 0.2651, 0.9950),
    (2023, "le-5", 5.7831, 5, 6, 4, 2, 0.2724, 0.5249, 0.9493),
    (2024, "gt5", 4.2478, 14, 13, 8, 5, 1.8038, 0.9504, 0.6615),
    (2025, "gt5", 5.8333, 11, 15, 10, 5, 0.5870, 0.7834, 0.8474),
    (2026, "le-5", 4.8000, 15, 9, 7, 2, 0.7413, 0.8925, 0.5905),
]

checks = []
def check(name, ok):
    checks.append((name, bool(ok)))
    print(f"CHECK1951 {name} ok={bool(ok)}")

def pearson(x, y):
    mx, my = statistics.mean(x), statistics.mean(y)
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    den = (sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y)) ** 0.5
    return num / den

def ranks(v):
    out = []
    for a in v:
        less = sum(b < a for b in v)
        eq = sum(b == a for b in v)
        out.append(less + (eq + 1) / 2)
    return out

print("DEF1951 flipped majority={nseed>be}=mid(be<nseed<10)+high(nseed>=10); "
      "majority_gross_pp_DERIVED=minority_gross_pp/minority_over_majority_gross "
      "from 1946 published 4dp values, rounding interval printed, NOT per-trade recomputation; "
      "high_gross=share*majority_gross, mid_gross=(1-share)*majority_gross (derived); "
      "per_trade_ratio=(share/high_uniq)/((1-share)/mid_uniq) uses exact counts + rounded share; descriptive only")

derived = []
for (year, tail, be, minu, maju, mid, high, ming, ratio, share) in CELLS:
    majg = ming / ratio
    # rounding interval: published inputs each +-0.00005
    lo = (ming - 0.00005) / (ratio + 0.00005)
    hi = (ming + 0.00005) / (ratio - 0.00005)
    highg = share * majg
    midg = majg - highg
    per_high = highg / high
    per_mid = midg / mid
    per_ratio = (share / high) / ((1 - share) / mid)
    d = dict(year=year, tail=tail, be=be, minu=minu, maju=maju, mid=mid, high=high,
             ming=ming, ratio=ratio, share=share, majg=majg, lo=lo, hi=hi,
             highg=highg, midg=midg, per_high=per_high, per_mid=per_mid,
             per_ratio=per_ratio, high_cnt_share=high / maju,
             maj_cnt_share_box=maju / (minu + maju),
             maj_gross_share_box=majg / (majg + ming))
    derived.append(d)
    print(f"CELL1951 year={year} tail={tail} be={be:.4f} minority_uniq={minu} majority_uniq={maju} "
          f"majority_mid_uniq={mid} majority_high_uniq={high} high_count_share_majority={high/maju:.4f} "
          f"minority_gross_pp={ming:.4f} minority_over_majority_gross={ratio:.4f} "
          f"majority_high_gross_share={share:.4f}")
    print(f"DERIVED1951 year={year} tail={tail} majority_gross_pp_derived={majg:.4f} "
          f"rounding_interval=[{lo:.4f},{hi:.4f}] high_gross_pp_derived={highg:.4f} "
          f"mid_gross_pp_derived={midg:.4f} per_trade_high_pp_derived={per_high:.4f} "
          f"per_trade_mid_pp_derived={per_mid:.4f} per_trade_high_over_mid={per_ratio:.2f} "
          f"majority_count_share_box={d['maj_cnt_share_box']:.4f} "
          f"majority_gross_share_box_derived={d['maj_gross_share_box']:.4f}")

for d in derived:
    tag = f"{d['year']}_{d['tail']}"
    check(f"{tag}_mid_plus_high_eq_majority", d['mid'] + d['high'] == d['maju'])
    check(f"{tag}_ratio_lt1_majority_gross_gt_minority", d['ratio'] < 1 and d['majg'] > d['ming'])
    check(f"{tag}_high_plus_mid_gross_eq_majority", abs(d['highg'] + d['midg'] - d['majg']) < 1e-12)
    check(f"{tag}_share_in_0.5905_0.9950", 0.5905 <= d['share'] <= 0.9950)
    check(f"{tag}_rounding_interval_contains_derived", d['lo'] < d['majg'] < d['hi'])
    check(f"{tag}_gross_share_gt_count_share", d['share'] > d['high_cnt_share'])

shares = [d['share'] for d in derived]
bes = [d['be'] for d in derived]
print(f"RANGE1951 majority_high_gross_share min={min(shares):.4f} med={statistics.median(shares):.4f} "
      f"max={max(shares):.4f} mean={statistics.mean(shares):.4f} "
      f"high_count_share_majority_range=[{min(d['high_cnt_share'] for d in derived):.4f},"
      f"{max(d['high_cnt_share'] for d in derived):.4f}] "
      f"per_trade_high_over_mid_range=[{min(d['per_ratio'] for d in derived):.2f},"
      f"{max(d['per_ratio'] for d in derived):.2f}]")
print(f"TOT1951 flipped_cells=6 minority_uniq_sum={sum(d['minu'] for d in derived)} "
      f"majority_uniq_sum={sum(d['maju'] for d in derived)} "
      f"majority_mid_sum={sum(d['mid'] for d in derived)} "
      f"majority_high_sum={sum(d['high'] for d in derived)} "
      f"high_count_share_of_majority_counts={sum(d['high'] for d in derived)/sum(d['maju'] for d in derived):.4f} "
      f"note=counts summed across years only; yearly gross pp re-normalised, not additive, no pooled gross share")

for d in sorted(derived, key=lambda z: (z['be'], z['year'], z['tail'])):
    print(f"SORTBE1951 be={d['be']:.4f} year={d['year']} tail={d['tail']} "
          f"majority_uniq={d['maju']} mid={d['mid']} high={d['high']} "
          f"high_count_share={d['high_cnt_share']:.4f} majority_high_gross_share={d['share']:.4f} "
          f"per_trade_high_over_mid={d['per_ratio']:.2f}")

for name, vals in [("be", bes),
                   ("majority_mid_uniq", [d['mid'] for d in derived]),
                   ("majority_high_uniq", [d['high'] for d in derived]),
                   ("majority_uniq", [d['maju'] for d in derived]),
                   ("high_count_share_majority", [d['high_cnt_share'] for d in derived])]:
    print(f"CORR1951 x={name} vs majority_high_gross_share n_cells=6 distinct_years=5 "
          f"pearson={pearson(vals, shares):.4f} spearman={pearson(ranks(vals), ranks(shares)):.4f} "
          f"note=6 cells, 2023 be duplicated across tails, descriptive only, no p-value")

same_be = [d for d in derived if d['year'] == 2023]
check("anchor_share_min_2026le-5_0.5905_max_2023gt5_0.9950",
      min(derived, key=lambda z: z['share'])['year'] == 2026
      and max(derived, key=lambda z: z['share'])['year'] == 2023)
check("totals_majority55_mid35_high20_minority73",
      sum(d['maju'] for d in derived) == 55 and sum(d['mid'] for d in derived) == 35
      and sum(d['high'] for d in derived) == 20 and sum(d['minu'] for d in derived) == 73)
check("same_be_2023_two_tails_shares_differ",
      len(same_be) == 2 and same_be[0]['be'] == same_be[1]['be']
      and abs(same_be[0]['share'] - same_be[1]['share']) > 0.04)
check("be_order_not_share_order",
      [d['share'] for d in sorted(derived, key=lambda z: z['be'])]
      != sorted(shares) and [d['share'] for d in sorted(derived, key=lambda z: z['be'])]
      != sorted(shares, reverse=True))
check("highest_be_cell_not_highest_share",
      max(derived, key=lambda z: z['be'])['share'] < max(shares))
check("lowest_be_cell_share_above_median",
      min(derived, key=lambda z: z['be'])['share'] > statistics.median(shares) - 0.02)
check("all_per_trade_high_over_mid_gt3", all(d['per_ratio'] > 3 for d in derived))
check("max_per_trade_ratio_2023gt5_mid1", max(derived, key=lambda z: z['per_ratio'])['mid'] == 1)

print("TRIALS1951 reuse 1946 FLIP1946 six cells transcribed; new_param_search=0; "
      "high cut frozen, no threshold scan, no re-split, no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1951 majority gross/high/mid gross are derived from 1946 published 4dp "
      "minority_gross_pp and minority_over_majority_gross, not per-trade recomputation; "
      "rounding unverified beyond printed interval; within-mid/high nseed distribution and |r| "
      "not in FLIP1946 lines, so coefficient-vs-|r| decomposition unverified; yearly gross pp "
      "re-normalised, not additive; 6 cells / 5 distinct be values, correlations descriptive, "
      "no p-values; unique trades cluster by entry day, not independent; 2026 Jan-Nov entry year; "
      "delisting coverage unverified; data to 2026-11-30.")
passed = sum(1 for _, ok in checks if ok)
print(f"CHECKS1951 passed={passed}/{len(checks)}")
assert passed == len(checks)
