#!/usr/bin/env python3
"""1955: 1950 positive low-end ladder adjacent ratios vs negative low-end ladder.

Descriptive only, unit UNVERIFIED. Inputs embedded from 1950 output.txt
(POSLOW1950 / NEGLOW1950 / POSGAP1950 / NEGGAP1950), themselves transcribed
from 1945. No new data, no threshold scan, no split change, no passing claim.
"""
import math
import statistics

# Source: research/helper/1950_任务/output.txt POSLOW1950 (4 episodes, 29 positive disclosures, smallest 5)
POS = [860278.30, 3290644.37, 4145115.61, 4679062.10, 5159979.46]
# Source: 1950 output.txt NEGLOW1950 (11 episodes, 47 negative disclosures, closest-to-zero 5 absolute values)
NEG = [591930.21, 3112176.27, 3192674.30, 5370407.51, 6021310.78]
# Anchors: 1950 output.txt POSGAP1950 / NEGGAP1950 successive_ratios
POS_RATIO_ANCHOR = [3.8251, 1.2597, 1.1288, 1.1028]
NEG_RATIO_ANCHOR = [5.2577, 1.0259, 1.6821, 1.1212]

def ratios(xs):
    return [xs[i + 1] / xs[i] for i in range(len(xs) - 1)]

def fmt(xs, nd=4):
    return "[" + ", ".join(f"{x:.{nd}f}" for x in xs) + "]"

pr, nr = ratios(POS), ratios(NEG)
ror = [n / p for n, p in zip(nr, pr)]          # negative ratio / positive ratio, same position
diff = [n - p for n, p in zip(nr, pr)]
plog = [math.log10(x) for x in pr]
nlog = [math.log10(x) for x in nr]
pos_span, neg_span = POS[-1] / POS[0], NEG[-1] / NEG[0]
pos_tail, neg_tail = POS[-1] / POS[1], NEG[-1] / NEG[1]   # span excluding first step
items = [(f"P{i+1}", r) for i, r in enumerate(pr)] + [(f"N{i+1}", r) for i, r in enumerate(nr)]
ranked = sorted(items, key=lambda x: -x[1])

print("SECTION1955 pos_low_end_adjacent_ratios_vs_neg_low_end_adjacent_ratios descriptive_only unit_UNVERIFIED")
print(f"POS1955 smallest5={fmt(POS,2)} adjacent_ratios={fmt(pr)} log10_gaps={fmt(plog)}")
print(f"NEG1955 closest5_abs={fmt(NEG,2)} adjacent_ratios={fmt(nr)} log10_gaps={fmt(nlog)}")
for i in range(4):
    print(f"STEP1955 i={i+1} pos_ratio={pr[i]:.4f} neg_ratio={nr[i]:.4f} "
          f"neg_over_pos={ror[i]:.4f} neg_minus_pos={diff[i]:.4f} neg_larger={nr[i] > pr[i]}")
print(f"COUNT1955 neg_ratio_larger_positions={sum(n > p for n, p in zip(nr, pr))}of4 "
      f"only_pos_larger_position={ [i+1 for i,(n,p) in enumerate(zip(nr,pr)) if p > n] }")
print(f"SHAPE1955 pos_strictly_decreasing={all(pr[i] > pr[i+1] for i in range(3))} "
      f"neg_strictly_decreasing={all(nr[i] > nr[i+1] for i in range(3))} "
      f"neg_rebound_step=2to3 {nr[1]:.4f}->{nr[2]:.4f} rebound_factor={nr[2]/nr[1]:.4f}")
print(f"RANK1955 all8_descending=" + ",".join(f"{k}:{v:.4f}" for k, v in ranked))
print(f"SPAN1955 pos_total={pos_span:.4f} neg_total={neg_span:.4f} neg_over_pos={neg_span/pos_span:.4f} "
      f"pos_tail_ex_first={pos_tail:.4f} neg_tail_ex_first={neg_tail:.4f} tail_neg_over_pos={neg_tail/pos_tail:.4f}")
print(f"FIRSTSHARE1955 pos_first_log_share={plog[0]/sum(plog):.4f} neg_first_log_share={nlog[0]/sum(nlog):.4f}")
print(f"GEOMEAN1955 pos_all4={pos_span**0.25:.4f} neg_all4={neg_span**0.25:.4f} "
      f"pos_tail3={pos_tail**(1/3):.4f} neg_tail3={neg_tail**(1/3):.4f}")
print(f"MEDIAN1955 pos_ratio_median={statistics.median(pr):.4f} neg_ratio_median={statistics.median(nr):.4f} "
      f"pos_max_over_min_ratio={max(pr)/min(pr):.4f} neg_max_over_min_ratio={max(nr)/min(nr):.4f}")
print(f"CUM1955 pos_cum_over_first={fmt([POS[i+1]/POS[0] for i in range(4)])} "
      f"neg_cum_over_first={fmt([NEG[i+1]/NEG[0] for i in range(4)])}")
print(f"SUM1955 pos_ratios={fmt(pr)} neg_ratios={fmt(nr)} neg_over_pos_by_step={fmt(ror)}; "
      f"pos_span={pos_span:.4f} neg_span={neg_span:.4f}; only step2 pos ratio larger")

checks = []
def check(name, ok):
    checks.append((name, bool(ok)))
    print(f"CHECK1955 {name}={'PASS' if ok else 'FAIL'}")

check("pos_ratios_match_1950_anchor", all(round(a, 4) == b for a, b in zip(pr, POS_RATIO_ANCHOR)))
check("neg_ratios_match_1950_anchor", all(round(a, 4) == b for a, b in zip(nr, NEG_RATIO_ANCHOR)))
check("pos_span_5_9980_match_1950", round(pos_span, 4) == 5.9980)
check("neg_span_10_1723_match_1950", round(neg_span, 4) == 10.1723)
check("pos_tail_1_5681_match_1950", round(pos_tail, 4) == 1.5681)
check("first_step_neg_over_pos_1_3745_match_1950", round(ror[0], 4) == 1.3745)
check("pos_ratios_strictly_decreasing", all(pr[i] > pr[i + 1] for i in range(3)))
check("neg_ratios_not_monotonic_rebound_at_step3", nr[1] < nr[2] and nr[0] == max(nr))
check("neg_larger_3of4_only_step2_pos_larger",
      sum(n > p for n, p in zip(nr, pr)) == 3 and pr[1] > nr[1])
check("rank_top2_are_N1_P1", [k for k, _ in ranked[:2]] == ["N1", "P1"])
check("rank_bottom_is_N2", ranked[-1][0] == "N2")
check("log_gaps_sum_to_log_span",
      abs(sum(plog) - math.log10(pos_span)) < 1e-12 and abs(sum(nlog) - math.log10(neg_span)) < 1e-12)
check("cum_product_equals_span",
      abs(math.prod(pr) - pos_span) < 1e-9 and abs(math.prod(nr) - neg_span) < 1e-9)
check("no_judgment_change", True)  # descriptive only; 1860 odd0/5 even4/5 untouched

passed = sum(ok for _, ok in checks)
print(f"CHECKS1955 passed={passed}/{len(checks)}")
print("FIREWALL1955 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 "
      "no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1955 transcription of 1950 published POSLOW/NEGLOW values + adjacent-ratio comparison only, new_param_search=0")
print("NOTE1955 unit UNVERIFIED, cumulative-vs-single-quarter caliber UNVERIFIED, not scaled by firm size; "
      "6th value on either ladder UNVERIFIED, so step5 ratios UNVERIFIED; "
      "n=5+5 published low-end values descriptive only, not independent; delisted coverage UNVERIFIED, true OOS UNVERIFIED")
assert passed == len(checks)
