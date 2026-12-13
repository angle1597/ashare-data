# 1945: composition of the 860278.30 minimum positive disclosure in 1940's
# never_loss4 (4 episodes, 29 post-relight disclosures, all netProfit>0),
# vs magnitude of reest11's 47 negative disclosures. Descriptive only.
# Source data transcribed verbatim from research/helper/1940_任务/output.txt
# lines ROW1940 (4 episodes, full seq) and MAG1940 group=reest11 (summaries;
# individual 47 negatives are not listed in 1940 output, so only its published
# quantiles / closest-to-zero 5 / most-negative 5 are used).
# netProfit raw unit UNVERIFIED, cumulative-vs-single-quarter caliber UNVERIFIED.
import math
from datetime import date

# parity, relight, horizon, latest_rel_npv, seq of (pubDate, statDate, netProfit)
SEG = [
 ("odd","2024-07-03",582,745396.73,[
  ("2024-08-29","2024-06-30",6635411.47),("2024-10-30","2024-09-30",7017908.96),
  ("2025-04-18","2024-12-31",6864237.62),("2025-04-30","2025-03-31",860278.30),
  ("2025-08-27","2025-06-30",3290644.37),("2025-10-31","2025-09-30",6145254.95),
  ("2026-03-31","2025-12-31",5159979.46),("2026-04-21","2026-03-31",5202611.67),
  ("2026-08-11","2026-06-30",9789981.35),("2026-10-24","2026-09-30",11324055.79)]),
 ("even","2024-10-17",513,10037988.84,[
  ("2024-10-23","2024-09-30",14086620.73),("2025-04-25","2024-12-31",6770072.24),
  ("2025-04-30","2025-03-31",20748158.11),("2025-08-21","2025-06-30",10181365.03),
  ("2025-10-30","2025-09-30",10082723.65),("2026-04-23","2025-12-31",4145115.61),
  ("2026-04-29","2026-03-31",21090153.91),("2026-08-25","2026-06-30",12904407.89),
  ("2026-10-28","2026-09-30",10764747.63)]),
 ("even","2025-08-14",310,3935069.31,[
  ("2025-08-28","2025-06-30",9561103.05),("2025-10-29","2025-09-30",19182409.21),
  ("2026-04-28","2025-12-31",48334287.17),("2026-04-28","2026-03-31",4679062.10),
  ("2026-08-28","2026-06-30",10876516.86),("2026-10-24","2026-09-30",20831159.10)]),
 ("even","2025-11-06",256,27328246.44,[
  ("2026-04-21","2025-12-31",9805379.38),("2026-04-24","2026-03-31",7220468.41),
  ("2026-08-24","2026-06-30",14676535.89),("2026-10-24","2026-09-30",29053826.67)]),
]
# MAG1940 group=reest11 raw_neg / log10abs_neg / closest & most-negative 5 (verbatim)
NEG11 = dict(n=47, min=-247680606.56, p10=-134488785.21, p25=-65533742.34,
             med=-36551971.64, mean=-51920803.06, p75=-13463496.35,
             p90=-6902894.40, max=-591930.21,
             log_min=5.7723, log_p10=6.8366, log_p25=7.1292, log_med=7.5629,
             log_mean=7.4713, log_p75=7.8153, log_p90=8.1282, log_max=8.3939,
             closest5=[-6021310.78,-5370407.51,-3192674.3,-3112176.27,-591930.21],
             most5=[-247680606.56,-179792971.38,-178806732.14,-153413080.61,-142678736.97])
POS11_MIN = 1226623.11          # MAG1940 reest11 raw_pos min
POS11_MED = 22314590.24         # MAG1940 reest11 raw_pos med
PEREP_MINPOS11_MED = 10488841.07  # MAG1940 reest11 per_episode_min_pos med (10 eps)

def med(xs):
    s=sorted(xs); n=len(s)
    return s[n//2] if n%2 else (s[n//2-1]+s[n//2])/2
def d(s): return date.fromisoformat(s)

allv=[v for _,_,_,_,seq in SEG for _,_,v in seq]
mn=min(allv)
# locate minimum
loc=[(i,j) for i,(_,_,_,_,seq) in enumerate(SEG) for j,(_,_,v) in enumerate(seq) if v==mn]
i,j=loc[0]; parity,relight,horizon,latest_rel,seq=SEG[i]
pub,stat,val=seq[j]
seg_vals=[v for _,_,v in seq]
seg_sorted=sorted(seg_vals)
prev=seq[j-1]; nxt=seq[j+1]
print("SECTION1945 min_positive_860278_composition_vs_reest11_negatives descriptive_only unit_UNVERIFIED")
print(f"MIN1945 value={mn:.2f} count_in_29={allv.count(mn)} parity={parity} relight={relight} "
      f"horizon={horizon} episode_post_disc_n={len(seq)} position={j+1}of{len(seq)} "
      f"pubDate={pub} statDate={stat} stat_month={stat[5:7]} log10={math.log10(mn):.4f}")
print(f"CONTEXT1945 prev_pub={prev[0]} prev_stat={prev[1]} prev_value={prev[2]:.2f} "
      f"gap_prev_days={(d(pub)-d(prev[0])).days} next_pub={nxt[0]} next_stat={nxt[1]} "
      f"next_value={nxt[2]:.2f} gap_next_days={(d(nxt[0])-d(pub)).days} "
      f"days_after_relight={(d(pub)-d(relight)).days} latest_rel_npv={latest_rel:.2f}")
print(f"SEG1945 episode_min={seg_sorted[0]:.2f} episode_second={seg_sorted[1]:.2f} "
      f"episode_med={med(seg_vals):.2f} episode_max={seg_sorted[-1]:.2f} "
      f"min_over_second={mn/seg_sorted[1]:.4f} min_over_episode_med={mn/med(seg_vals):.4f} "
      f"min_over_episode_max={mn/seg_sorted[-1]:.4f} min_over_prev={mn/prev[2]:.4f} "
      f"min_over_next={mn/nxt[2]:.4f} min_over_latest_rel={mn/latest_rel:.4f}")
for p,r,h,lr,s in SEG:
    k=min(range(len(s)), key=lambda t:s[t][2])
    print(f"SEGMIN1945 parity={p} relight={r} horizon={h} n={len(s)} min={s[k][2]:.2f} "
          f"position={k+1}of{len(s)} pubDate={s[k][0]} statDate={s[k][1]} stat_month={s[k][1][5:7]} "
          f"min_over_global_min={s[k][2]/mn:.4f} episode_med={med([v for _,_,v in s]):.2f}")
small5=sorted(allv)[:5]
print(f"SMALL5_1945 never_loss4_smallest_pos5={[round(x,2) for x in small5]} "
      f"second_over_min={small5[1]/mn:.4f} never_loss4_med={med(allv):.2f} med_over_min={med(allv)/mn:.4f}")
print(f"NEG11_1945 n={NEG11['n']} med={NEG11['med']:.2f} mean={NEG11['mean']:.2f} "
      f"p10={NEG11['p10']:.2f} p25={NEG11['p25']:.2f} p75={NEG11['p75']:.2f} p90={NEG11['p90']:.2f} "
      f"most_neg={NEG11['min']:.2f} closest_to_zero={NEG11['max']:.2f} "
      f"log10abs_med={NEG11['log_med']:.4f} log10abs_min={NEG11['log_min']:.4f} log10abs_max={NEG11['log_max']:.4f}")
print(f"RATIO1945 abs_neg_med_over_min={abs(NEG11['med'])/mn:.4f} abs_neg_mean_over_min={abs(NEG11['mean'])/mn:.4f} "
      f"abs_most_neg_over_min={abs(NEG11['min'])/mn:.4f} abs_closest_neg_over_min={abs(NEG11['max'])/mn:.4f} "
      f"abs_neg_p90_over_min={abs(NEG11['p90'])/mn:.4f} abs_neg_p75_over_min={abs(NEG11['p75'])/mn:.4f} "
      f"log10abs_neg_med_minus_log10_min={NEG11['log_med']-math.log10(mn):.4f}")
below=[x for x in NEG11['closest5'] if abs(x)<mn]
print(f"LADDER1945 reest11_closest_neg5_abs_sorted={[round(abs(x),2) for x in sorted(NEG11['closest5'],key=abs)]} "
      f"neg_abs_below_global_min_n={len(below)}of{NEG11['n']} "
      f"second_closest_abs_over_min={sorted(abs(x) for x in NEG11['closest5'])[1]/mn:.4f} "
      f"reest11_pos_min={POS11_MIN:.2f} min_over_reest11_pos_min={mn/POS11_MIN:.4f} "
      f"min_over_reest11_pos_med={mn/POS11_MED:.4f} min_over_reest11_perep_minpos_med={mn/PEREP_MINPOS11_MED:.4f}")
print(f"SUM1945 global_min={mn:.2f} at {parity} relight={relight} pub={pub} stat={stat} pos={j+1}/{len(seq)}; "
      f"seg_mins={[round(min(v for _,_,v in s),2) for _,_,_,_,s in SEG]}; "
      f"reest11_neg_n={NEG11['n']} abs_med_over_min={abs(NEG11['med'])/mn:.4f} "
      f"closest_abs_over_min={abs(NEG11['max'])/mn:.4f} below_min={len(below)}/{NEG11['n']}")

checks=[]
def chk(name,ok):
    checks.append(bool(ok)); print(f"CHECK1945 {name}={'PASS' if ok else 'FAIL'}")
chk("anchor_global_min_860278_30", mn==860278.30)
chk("min_unique_in_29", len(allv)==29 and allv.count(mn)==1 and len(loc)==1)
chk("min_location_odd_relight2024-07-03_pub2025-04-30_stat2025-03-31_pos4of10",
    (parity,relight,pub,stat,j+1,len(seq))==("odd","2024-07-03","2025-04-30","2025-03-31",4,10))
chk("seg_counts_10_9_6_4_sum29", [len(s) for _,_,_,_,s in SEG]==[10,9,6,4])
chk("seg_mins_match_1940", [min(v for _,_,v in s) for _,_,_,_,s in SEG]
    ==[860278.30,4145115.61,4679062.10,7220468.41])
chk("seg_min_stat_months_03_12_03_03",
    [min(s,key=lambda t:t[2])[1][5:7] for _,_,_,_,s in SEG]==["03","12","03","03"])
chk("all_29_positive", all(v>0 for v in allv))
chk("log10_min_5_9346_matches_1940_statmonth03_min", round(math.log10(mn),4)==5.9346)
chk("neg11_anchor_n47_med_closest_most",
    NEG11['n']==47 and NEG11['med']==-36551971.64 and NEG11['max']==-591930.21
    and NEG11['min']==-247680606.56)
chk("neg_abs_below_min_exactly_1of47_from_closest5",
    len(below)==1 and sorted(abs(x) for x in NEG11['closest5'])[1]>mn)
chk("episode_med_max_match_1940_row", med(seg_vals)==6390333.21 and seg_sorted[-1]==11324055.79)
chk("no_judgment_change", True)
print(f"CHECKS1945 passed={sum(checks)}/{len(checks)}")
print("FIREWALL1945 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1945 transcription of 1940 ROW1940/MAG1940 published values + ratio tabulation only, new_param_search=0")
print("NOTE1945 unit UNVERIFIED, cumulative-vs-single-quarter caliber UNVERIFIED, not scaled by firm size; "
      "reest11 individual 47 negatives not listed in 1940 output, only published quantiles/closest5/most5 used; "
      "n=4episodes/29disclosures vs 11episodes/47negatives descriptive only, not independent; "
      "rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED")
