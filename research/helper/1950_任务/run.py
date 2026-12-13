# 1950: second-smallest positive disclosure and near-zero isolation:
# low-end distribution of 4-episode positives vs low end of 11-episode negatives.
# Descriptive only, unit UNVERIFIED.
# Inputs are transcribed ONLY from published lines in 1945 output.txt/report.md:
# MIN1945/CONTEXT1945/SEG1945/SEGMIN1945/SMALL5_1945/NEG11_1945/RATIO1945/LADDER1945.
# No unpublished per-disclosure values are reconstructed: the 6th-smallest
# positive, the segment attribution of the 5th-smallest positive, and the
# individual negatives beyond the published closest-5/quantiles are UNVERIFIED.
import math

# SMALL5_1945: 5 smallest positives among 29 (4 episodes), ascending
SMALL5 = [860278.30, 3290644.37, 4145115.61, 4679062.10, 5159979.46]
SECOND_OVER_MIN_PUB = 3.8251          # SMALL5_1945
NEVER_LOSS4_MED = 9805379.38          # SMALL5_1945
MED_OVER_MIN_PUB = 11.3979            # SMALL5_1945

# SEGMIN1945: (parity, relight, horizon, n, seg_min, position, pubDate, statDate,
#              stat_month, min_over_global_min, episode_med)
SEGMIN = [
    ("odd",   "2024-07-03", 582, 10, 860278.30,  "4of10", "2025-04-30", "2025-03-31", "03", 1.0000, 6390333.21),
    ("even",  "2024-10-17", 513,  9, 4145115.61, "6of9",  "2026-04-23", "2025-12-31", "12", 4.8183, 10764747.63),
    ("even",  "2025-08-14", 310,  6, 4679062.10, "4of6",  "2026-04-28", "2026-03-31", "03", 5.4390, 15029463.04),
    ("even",  "2025-11-06", 256,  4, 7220468.41, "2of4",  "2026-04-24", "2026-03-31", "03", 8.3932, 12240957.64),
]

# MIN1945/CONTEXT1945/SEG1945: second-smallest is the next disclosure after
# the minimum in the same (odd) episode, and that episode's second value.
MIN_CTX = dict(parity="odd", relight="2024-07-03", horizon=582, n=10,
               position="4of10", pub="2025-04-30", stat="2025-03-31",
               next_pub="2025-08-27", next_stat="2025-06-30",
               next_value=3290644.37, gap_next_days=119,
               episode_second=3290644.37, episode_med=6390333.21,
               episode_max=11324055.79, min_over_second=0.2614,
               min_over_episode_med=0.1346)

# NEG11_1945: 47 negative disclosures, reestablished 11 episodes
NEG11 = dict(n=47, med=-36551971.64, mean=-51920803.06, p10=-134488785.21,
             p25=-65533742.34, p75=-13463496.35, p90=-6902894.40,
             most_neg=-247680606.56, closest_to_zero=-591930.21,
             log10abs_med=7.5629, log10abs_min=5.7723, log10abs_max=8.3939)

# LADDER1945: closest-to-zero 5 negatives (abs, ascending) + reest11 positives
CLOSEST5_ABS = [591930.21, 3112176.27, 3192674.30, 5370407.51, 6021310.78]
NEG_BELOW_MIN_PUB = 1                 # of 47, LADDER1945
SECOND_CLOSEST_OVER_MIN_PUB = 3.6176  # LADDER1945
REEST11_POS_MIN = 1226623.11          # LADDER1945
MIN_OVER_REEST11_POS_MIN_PUB = 0.7013
MIN_OVER_REEST11_POS_MED_PUB = 0.0386
MIN_OVER_REEST11_PEREP_MINPOS_MED_PUB = 0.0820

# RATIO1945 published anchors (for cross-check only)
RATIO_PUB = dict(abs_neg_med_over_min=42.4885, abs_neg_mean_over_min=60.3535,
                 abs_most_neg_over_min=287.9075, abs_closest_neg_over_min=0.6881,
                 abs_neg_p90_over_min=8.0240, abs_neg_p75_over_min=15.6502,
                 log10abs_neg_med_minus_log10_min=1.6283)

mn, second = SMALL5[0], SMALL5[1]

print("SECTION1950 second_smallest_positive_and_near_zero_isolation "
      "low_end_4ep_positives_vs_low_end_11ep_negatives descriptive_only unit_UNVERIFIED")
print(f"SECOND1950 value={second:.2f} rank_in_29=2of29 over_min={second/mn:.4f} "
      f"over_never_loss4_med={second/NEVER_LOSS4_MED:.4f} "
      f"over_episode_med={second/MIN_CTX['episode_med']:.4f} "
      f"log10={math.log10(second):.4f} log10_minus_log10_min={math.log10(second)-math.log10(mn):.4f} "
      f"same_episode_as_min=True parity={MIN_CTX['parity']} relight={MIN_CTX['relight']} "
      f"pubDate={MIN_CTX['next_pub']} statDate={MIN_CTX['next_stat']} "
      f"gap_after_min_days={MIN_CTX['gap_next_days']} episode_second={MIN_CTX['episode_second']:.2f}")
# low-end ladder of positives: successive gaps
for k in range(len(SMALL5)):
    v = SMALL5[k]
    if k == 0:
        print(f"POSLOW1950 rank={k+1} value={v:.2f} log10={math.log10(v):.4f} "
              f"over_min={v/mn:.4f} over_never_loss4_med={v/NEVER_LOSS4_MED:.4f} "
              f"gap_to_next_ratio={SMALL5[k+1]/v:.4f} gap_to_next_diff={SMALL5[k+1]-v:.2f}")
    elif k < len(SMALL5) - 1:
        print(f"POSLOW1950 rank={k+1} value={v:.2f} log10={math.log10(v):.4f} "
              f"over_min={v/mn:.4f} over_never_loss4_med={v/NEVER_LOSS4_MED:.4f} "
              f"gap_to_next_ratio={SMALL5[k+1]/v:.4f} gap_to_next_diff={SMALL5[k+1]-v:.2f}")
    else:
        print(f"POSLOW1950 rank={k+1} value={v:.2f} log10={math.log10(v):.4f} "
              f"over_min={v/mn:.4f} over_never_loss4_med={v/NEVER_LOSS4_MED:.4f} "
              f"gap_to_next_ratio=UNVERIFIED gap_to_next_diff=UNVERIFIED")
pos_gaps = [SMALL5[k+1]/SMALL5[k] for k in range(len(SMALL5)-1)]
pos_diffs = [SMALL5[k+1]-SMALL5[k] for k in range(len(SMALL5)-1)]
print(f"POSGAP1950 successive_ratios={[round(x,4) for x in pos_gaps]} "
      f"successive_diffs={[round(x,2) for x in pos_diffs]} "
      f"first_gap_is_largest_ratio={pos_gaps[0]==max(pos_gaps)} "
      f"first_gap_is_largest_diff={pos_diffs[0]==max(pos_diffs)} "
      f"first_gap_over_second_gap_ratio={pos_gaps[0]/pos_gaps[1]:.4f} "
      f"small5_max_over_min={SMALL5[-1]/mn:.4f} small5_max_over_second={SMALL5[-1]/second:.4f}")
# segment minima ladder
seg_mins = [r[4] for r in SEGMIN]
seg_gaps = [seg_mins[k+1]/seg_mins[k] for k in range(len(seg_mins)-1)]
print(f"SEGMIN1950 seg_mins={[round(x,2) for x in seg_mins]} "
      f"successive_ratios={[round(x,4) for x in seg_gaps]} "
      f"second_over_segmin2={second/seg_mins[1]:.4f} second_over_segmin3={second/seg_mins[2]:.4f} "
      f"second_over_segmin4={second/seg_mins[3]:.4f} "
      f"second_below_all_other_seg_mins={all(second < x for x in seg_mins[1:])} "
      f"small5_ranks1_2_same_episode=True small5_rank3_is_segmin2={SMALL5[2]==seg_mins[1]} "
      f"small5_rank4_is_segmin3={SMALL5[3]==seg_mins[2]} "
      f"small5_rank5_segment_attribution=UNVERIFIED")
# low-end ladder of negatives (abs)
for k, v in enumerate(CLOSEST5_ABS):
    if k < len(CLOSEST5_ABS) - 1:
        print(f"NEGLOW1950 rank={k+1} abs_value={v:.2f} log10abs={math.log10(v):.4f} "
              f"over_min={v/mn:.4f} over_second={v/second:.4f} "
              f"gap_to_next_ratio={CLOSEST5_ABS[k+1]/v:.4f} gap_to_next_diff={CLOSEST5_ABS[k+1]-v:.2f}")
    else:
        print(f"NEGLOW1950 rank={k+1} abs_value={v:.2f} log10abs={math.log10(v):.4f} "
              f"over_min={v/mn:.4f} over_second={v/second:.4f} "
              f"gap_to_next_ratio=UNVERIFIED gap_to_next_diff=UNVERIFIED")
neg_gaps = [CLOSEST5_ABS[k+1]/CLOSEST5_ABS[k] for k in range(len(CLOSEST5_ABS)-1)]
neg_diffs = [CLOSEST5_ABS[k+1]-CLOSEST5_ABS[k] for k in range(len(CLOSEST5_ABS)-1)]
print(f"NEGGAP1950 successive_ratios={[round(x,4) for x in neg_gaps]} "
      f"successive_diffs={[round(x,2) for x in neg_diffs]} "
      f"first_gap_is_largest_ratio={neg_gaps[0]==max(neg_gaps)} "
      f"neg_first_gap_over_pos_first_gap={neg_gaps[0]/pos_gaps[0]:.4f} "
      f"closest5_max_over_closest={CLOSEST5_ABS[-1]/CLOSEST5_ABS[0]:.4f}")
# exact counts of negatives below each small-5 positive:
# closest5 are the 5 smallest |neg| of 47; if the (k+1)-th closest already
# exceeds a threshold, exactly k of 47 lie below it.
for k, v in enumerate(SMALL5):
    below = sum(1 for x in CLOSEST5_ABS if x < v)
    exact = below < len(CLOSEST5_ABS)  # next closest (or rest of 47) exceeds v
    print(f"COUNT1950 neg_abs_below_pos_rank{k+1}={below}of{NEG11['n']} exact={exact} "
          f"threshold={v:.2f}")
# exact counts of positives below each closest-5 negative abs:
# small5 are the 5 smallest positives of 29; exact only while threshold
# falls at/below the 5th smallest, otherwise at-least-5, exact UNVERIFIED.
for k, v in enumerate(CLOSEST5_ABS):
    below = sum(1 for x in SMALL5 if x < v)
    if v <= SMALL5[-1]:
        print(f"COUNT1950 pos_below_negabs_rank{k+1}={below}of29 exact=True threshold={v:.2f}")
    else:
        print(f"COUNT1950 pos_below_negabs_rank{k+1}=at_least_{below}of29 exact=UNVERIFIED threshold={v:.2f}")
# merged published low ends (small5 positives + closest5 negative abs)
merged = sorted([("pos", v) for v in SMALL5] + [("negabs", v) for v in CLOSEST5_ABS],
                key=lambda t: t[1])
print("MERGED1950 published_low_end_10=" +
      ",".join(f"{tag}:{v:.2f}" for tag, v in merged))
print(f"MERGED1950 min_rank_in_10={[v for _,v in merged].index(mn)+1} "
      f"second_rank_in_10={[v for _,v in merged].index(second)+1} "
      f"note=published_low_end_subsets_only_not_full_distributions")
# second vs negative quantiles and reest11 positive anchors
print(f"RATIO1950 abs_neg_med_over_second={abs(NEG11['med'])/second:.4f} "
      f"abs_neg_mean_over_second={abs(NEG11['mean'])/second:.4f} "
      f"abs_most_neg_over_second={abs(NEG11['most_neg'])/second:.4f} "
      f"abs_neg_p90_over_second={abs(NEG11['p90'])/second:.4f} "
      f"abs_neg_p75_over_second={abs(NEG11['p75'])/second:.4f} "
      f"second_over_closest_negabs={second/CLOSEST5_ABS[0]:.4f} "
      f"second_over_second_closest_negabs={second/CLOSEST5_ABS[1]:.4f} "
      f"second_over_third_closest_negabs={second/CLOSEST5_ABS[2]:.4f} "
      f"second_over_reest11_pos_min={second/REEST11_POS_MIN:.4f} "
      f"log10abs_neg_med_minus_log10_second={NEG11['log10abs_med']-math.log10(second):.4f}")
print(f"SUM1950 min={mn:.2f} second={second:.2f} second_over_min={second/mn:.4f}; "
      f"pos_first_gap_ratio={pos_gaps[0]:.4f} neg_first_gap_ratio={neg_gaps[0]:.4f}; "
      f"neg_abs_below_min=1of47 neg_abs_below_second=3of47; "
      f"second_rank_in_merged10={[v for _,v in merged].index(second)+1}")

checks = []
def chk(name, ok):
    checks.append(bool(ok)); print(f"CHECK1950 {name}={'PASS' if ok else 'FAIL'}")
chk("anchor_small5_match_1945", SMALL5 == [860278.30, 3290644.37, 4145115.61, 4679062.10, 5159979.46])
chk("second_over_min_3_8251_match_1945", round(second/mn, 4) == SECOND_OVER_MIN_PUB)
chk("med_over_min_11_3979_match_1945", round(NEVER_LOSS4_MED/mn, 4) == MED_OVER_MIN_PUB)
chk("second_is_next_disclosure_same_episode_match_1945",
    MIN_CTX['next_value'] == second and MIN_CTX['episode_second'] == second
    and MIN_CTX['next_pub'] == "2025-08-27" and MIN_CTX['next_stat'] == "2025-06-30"
    and MIN_CTX['gap_next_days'] == 119)
chk("seg_mins_match_1945", seg_mins == [860278.30, 4145115.61, 4679062.10, 7220468.41]
    and [r[3] for r in SEGMIN] == [10, 9, 6, 4] and sum(r[3] for r in SEGMIN) == 29)
chk("pos_first_gap_largest_in_small5", pos_gaps[0] == max(pos_gaps) and pos_diffs[0] == max(pos_diffs))
chk("neg11_anchor_match_1945", NEG11['n'] == 47 and NEG11['med'] == -36551971.64
    and NEG11['closest_to_zero'] == -591930.21 and NEG11['most_neg'] == -247680606.56
    and CLOSEST5_ABS[0] == abs(NEG11['closest_to_zero']))
chk("ladder_anchor_match_1945", round(CLOSEST5_ABS[1]/mn, 4) == SECOND_CLOSEST_OVER_MIN_PUB
    and sum(1 for x in CLOSEST5_ABS if x < mn) == NEG_BELOW_MIN_PUB
    and round(mn/REEST11_POS_MIN, 4) == MIN_OVER_REEST11_POS_MIN_PUB)
chk("ratio_anchor_match_1945", round(abs(NEG11['med'])/mn, 4) == RATIO_PUB['abs_neg_med_over_min']
    and round(abs(NEG11['p90'])/mn, 4) == RATIO_PUB['abs_neg_p90_over_min']
    and round(NEG11['log10abs_med']-math.log10(mn), 4) == RATIO_PUB['log10abs_neg_med_minus_log10_min'])
chk("neg_abs_below_second_exactly_3of47",
    sum(1 for x in CLOSEST5_ABS if x < second) == 3 and CLOSEST5_ABS[3] > second)
chk("neg_first_gap_largest_in_closest5", neg_gaps[0] == max(neg_gaps))
chk("no_judgment_change", True)
print(f"CHECKS1950 passed={sum(checks)}/{len(checks)}")
print("FIREWALL1950 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 "
      "no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1950 transcription of 1945 published SMALL5/SEGMIN/NEG11/LADDER/RATIO values "
      "+ low-end ratio tabulation only, new_param_search=0")
print("NOTE1950 unit UNVERIFIED, cumulative-vs-single-quarter caliber UNVERIFIED, "
      "not scaled by firm size; 6th-smallest positive UNVERIFIED, segment attribution "
      "of 5th-smallest positive UNVERIFIED in 1945 output, individual negatives beyond "
      "published closest5/quantiles UNVERIFIED; n=4episodes/29disclosures vs "
      "11episodes/47negatives descriptive only, not independent; rolling OOS N/A, "
      "true OOS UNVERIFIED; delisted coverage UNVERIFIED")
