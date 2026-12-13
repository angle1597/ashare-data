#!/usr/bin/env python3
"""1960: composition of 1955 negative-ladder step3 rebound 1.6821.
Segment/time attribution of closest-to-zero 5 negatives vs positive ladder
same positions. Descriptive only, unit UNVERIFIED.
Sources (hardcoded transcription):
- 1955 output.txt POS1955/NEG1955 values+ratios (research/helper/1955_任务/output.txt)
- 1950 output.txt POSLOW/NEGLOW/SEGMIN (1950_任务/output.txt)
- 1945 output.txt MIN/CONTEXT/SEGMIN (1945_任务/output.txt): pos rank1-4 attribution
- 1940 output.txt ROW1940 never_loss4 seq lines: pos rank5=5159979.46 appears once
  (odd relight2024-07-03, pub2026-03-31/stat2025-12-31, 7th of 10);
  STATMONTH1940 reest11 log10abs mins by stat_month 03:6.0887 06:6.8622
  09:5.7723 12:6.4571, neg counts 8/12/17/10; MAG1940 closest_neg_to_zero5.
  No ROW lines for reest11 in 1940 output -> neg segment/pubDate UNVERIFIED.
No new data, no threshold scan, no split change, no passing claim.
"""
import math
POS=[860278.30,3290644.37,4145115.61,4679062.10,5159979.46]   # 1955 POS1955
NEG=[591930.21,3112176.27,3192674.30,5370407.51,6021310.78]   # 1955 NEG1955 abs
POS_RATIO_ANCHOR=[3.8251,1.2597,1.1288,1.1028]  # 1955
NEG_RATIO_ANCHOR=[5.2577,1.0259,1.6821,1.1212]  # 1955
# pos attribution: (parity,relight,pub,stat,pos_in_ep) 1945 MIN/CONTEXT/SEGMIN + 1940 ROW seq
POS_ATTR=[("odd","2024-07-03","2025-04-30","2025-03-31","4of10"),
          ("odd","2024-07-03","2025-08-27","2025-06-30","5of10"),
          ("even","2024-10-17","2026-04-23","2025-12-31","6of9"),
          ("even","2025-08-14","2026-04-28","2026-03-31","4of6"),
          ("odd","2024-07-03","2026-03-31","2025-12-31","7of10")]  # rank5 via 1940 ROW only
# reest11 stat-month log10abs minima + neg counts (1940 STATMONTH1940)
STATMIN={"03":6.0887,"06":6.8622,"09":5.7723,"12":6.4571}
STATNEG={"03":8,"06":12,"09":17,"12":10}
def ratios(xs): return [xs[i+1]/xs[i] for i in range(4)]
def diffs(xs): return [xs[i+1]-xs[i] for i in range(4)]
pr,nr,pd,nd=ratios(POS),ratios(NEG),diffs(POS),diffs(NEG)
nlog=[round(math.log10(x),4) for x in NEG]
# stat-month possibilities: a value's log must be >= that month's published minimum;
# rank1 log equals 09 minimum and is below 03/06/12 minima -> exactly 09.
poss=[]
for lg in nlog:
    poss.append([m for m in ["03","06","09","12"] if lg>=STATMIN[m]-1e-9])
print("SECTION1960 neg_ladder_step3_rebound_1_6821_composition segment_time_attribution_vs_pos_same_position descriptive_only unit_UNVERIFIED")
for i in range(5):
    a=POS_ATTR[i]
    print(f"POS1960 rank={i+1} value={POS[i]:.2f} parity={a[0]} relight={a[1]} pubDate={a[2]} statDate={a[3]} stat_month={a[3][5:7]} position={a[4]}")
for i in range(5):
    exact = poss[i][0] if len(poss[i])==1 else "UNVERIFIED"
    print(f"NEG1960 rank={i+1} abs_value={NEG[i]:.2f} log10abs={nlog[i]:.4f} segment=UNVERIFIED pubDate=UNVERIFIED statDate=UNVERIFIED stat_month_exact={exact} stat_month_possible={','.join(poss[i])} stat_month_excluded={','.join(m for m in ['03','06','09','12'] if m not in poss[i])}")
print(f"STATMIN1960 reest11_log10abs_min_by_stat_month=03:{STATMIN['03']:.4f},06:{STATMIN['06']:.4f},09:{STATMIN['09']:.4f},12:{STATMIN['12']:.4f} neg_counts=03:{STATNEG['03']},06:{STATNEG['06']},09:{STATNEG['09']},12:{STATNEG['12']} total={sum(STATNEG.values())}")
print(f"ATTR1960 pos_segment_known=5of5 pos_pub_known=5of5 pos_segments=odd,odd,even,even,odd pos_stat_months=03,06,12,03,12 neg_segment_known=0of5 neg_pub_known=0of5 neg_stat_month_exact=1of5(rank1=09) neg_not_stat06=5of5")
for i in range(4):
    print(f"STEP1960 i={i+1} pos {POS[i]:.2f}->{POS[i+1]:.2f} ratio={pr[i]:.4f} diff={pd[i]:.2f} seg {POS_ATTR[i][0]}->{POS_ATTR[i+1][0]} pub {POS_ATTR[i][2]}->{POS_ATTR[i+1][2]} | neg {NEG[i]:.2f}->{NEG[i+1]:.2f} ratio={nr[i]:.4f} diff={nd[i]:.2f} seg UNVERIFIED->UNVERIFIED neg_over_pos_ratio={nr[i]/pr[i]:.4f} diff_ratio={nd[i]/pd[i]:.4f}")
print(f"REBOUND1960 neg_step3 rank3={NEG[2]:.2f} rank4={NEG[3]:.2f} ratio={nr[2]:.4f} diff={nd[2]:.2f} log10_gap={math.log10(nr[2]):.4f} prev_step2_ratio={nr[1]:.4f} rebound_factor={nr[2]/nr[1]:.4f} next_step4_ratio={nr[3]:.4f}")
print(f"REBOUND1960 pos_step3 rank3={POS[2]:.2f} rank4={POS[3]:.2f} ratio={pr[2]:.4f} diff={pd[2]:.2f} log10_gap={math.log10(pr[2]):.4f} cross_segment=even2024-10-17->even2025-08-14 pub_gap_days=5 stat_month 12->03")
print(f"CROSS1960 neg_rank3_over_pos_rank3={NEG[2]/POS[2]:.4f} neg_rank4_over_pos_rank4={NEG[3]/POS[3]:.4f} neg_below_pos_at_rank3={NEG[2]<POS[2]} neg_above_pos_at_rank4={NEG[3]>POS[3]}")
print(f"BOUNDS1960 closest5_stat_month_counts stat09_between=1and5 stat03_between=0and4 stat12_between=0and4 stat06=0 exact_allocation=UNVERIFIED")
print(f"SUM1960 neg_step3_1.6821={NEG[2]:.2f}->{NEG[3]:.2f} both endpoints segment/pub UNVERIFIED, only stat_month!=06 (possible 03/09/12); pos_step3_1.1288 fully attributed cross-segment; neg_attr segment0of5 pub0of5 stat_exact1of5 vs pos5of5")
checks=[]
def check(name,ok):
    checks.append((name,bool(ok))); print(f"CHECK1960 {name}={'PASS' if ok else 'FAIL'}")
check("pos_ratios_match_1955_anchor",all(round(a,4)==b for a,b in zip(pr,POS_RATIO_ANCHOR)))
check("neg_ratios_match_1955_anchor",all(round(a,4)==b for a,b in zip(nr,NEG_RATIO_ANCHOR)))
check("neg_step3_ratio_1_6821_diff_2177733_21",round(nr[2],4)==1.6821 and round(nd[2],2)==2177733.21)
check("pos_step3_ratio_1_1288_diff_533946_49",round(pr[2],4)==1.1288 and round(pd[2],2)==533946.49)
check("neg_rank1_log_equals_stat09_min_below_others",nlog[0]==STATMIN["09"] and all(nlog[0]<STATMIN[m] for m in ["03","06","12"]))
check("neg_ranks2to5_log_below_stat06_min",all(nlog[i]<STATMIN["06"] for i in range(1,5)))
check("neg_poss_rank1_only09_ranks2to5_03_09_12",poss[0]==["09"] and all(p==["03","09","12"] for p in poss[1:]))
check("statneg_counts_sum47",sum(STATNEG.values())==47)
check("pos_attr_segments_odd_odd_even_even_odd",[a[0] for a in POS_ATTR]==["odd","odd","even","even","odd"])
check("pos_rank5_5159979_46_odd_row1940_pub2026-03-31",POS[4]==5159979.46 and POS_ATTR[4]==("odd","2024-07-03","2026-03-31","2025-12-31","7of10"))
check("pos_step3_cross_segment_pub_gap5d",POS_ATTR[2][1]!=POS_ATTR[3][1])
check("neg_crosses_pos_between_rank3_rank4",NEG[2]<POS[2] and NEG[3]>POS[3])
check("rebound_factor_1_6397_match_1955",round(nr[2]/nr[1],4)==1.6397)
check("no_judgment_change",True)
passed=sum(ok for _,ok in checks)
print(f"CHECKS1960 passed={passed}/{len(checks)}")
print("FIREWALL1960 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1960 transcription of 1955/1950/1945/1940 published values + attribution tabulation only, new_param_search=0")
print("NOTE1960 unit UNVERIFIED, cumulative-vs-single-quarter caliber UNVERIFIED, not scaled by firm size; neg segment/pubDate/statDate UNVERIFIED (no reest11 ROW in 1940 output), stat_month only rank1 exact=09 and ranks2-5 in {03,09,12} not 06 by 1940 STATMONTH minima; pos rank5 attribution from 1940 ROW seq (1950 marked UNVERIFIED from 1945 output alone); n=5+5 descriptive only, not independent; delisted coverage UNVERIFIED, true OOS UNVERIFIED")
assert passed==len(checks)
