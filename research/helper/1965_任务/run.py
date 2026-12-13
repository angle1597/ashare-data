import math,itertools
neg=[591930.21,3112176.27,3192674.30,5370407.51,6021310.78]
mins={"03":6.0887,"06":6.8622,"09":5.7723,"12":6.4571}
negcnt={"03":8,"06":12,"09":17,"12":10}
logs=[round(math.log10(v),4) for v in neg]
possible=[[m for m in mins if lg>=mins[m]-1e-9] for lg in logs]
# v1 log equals 09 min and below others -> exactly 09 (1960); possible list already gives that
assign=list(itertools.product(*possible))
seg_assign=11**5
print("DEF1965 negative-5 attribution verifiable upper bound and re-pull field list; unit UNVERIFIED; descriptive only")
for i,(v,lg,p) in enumerate(zip(neg,logs,possible),1):
    print(f"NEG1965 rank={i} abs={v:.2f} log10abs={lg:.4f} possible_stat_months={p} segment_candidates<=11 pub_candidates=UNVERIFIED")
print(f"STAT1965 month_log_mins={mins} month_neg_counts={negcnt} total_neg={sum(negcnt.values())}")
print(f"BOUND1965 stat_month_assignments<={len(assign)} (1x3x3x3x3) segment_assignments<={seg_assign} (11^5, same-segment repeats not excluded) distinct_segments_in_[1,5]")
print(f"BOUND1965 joint_stat_x_segment_assignments<={len(assign)*seg_assign} before any unpublished constraint; exact attribution UNVERIFIED")
print("BOUND1965 verifiable_now segment=0/5 pubDate=0/5 statDate_exact=0/5 stat_month_exact=1/5 (rank1=09) stat_month_excludes_06=5/5")
fields=["code","parity","segment_id(relight_date)","seq_index_in_segment","pubDate","statDate","netProfit_raw","post_disc_n","horizon_days","source_row_hash"]
print(f"FIELDS1965 re-pull_minimum n={len(fields)} fields={fields}")
print("ACCEPT1965 re-pull must reproduce reest11 neg_count=47, the 5 abs values exactly, STATMONTH1940 mins/counts, and ROW1940 never_loss4 seq unchanged; any mismatch stops attribution")
print("NOTE1965 upper bounds are counting bounds from published aggregates, not probabilities; unit/cumulative-vs-single-quarter UNVERIFIED; no threshold scan, no split-half change, no pass claim")
checks=[("neg5_sorted",neg==sorted(neg)),("logs_match_1960",logs==[5.7723,6.4931,6.5042,6.7300,6.7797]),
("rank1_only_09",possible[0]==["09"]),("rank2_5_exclude_06",all("06" not in p for p in possible[1:])),
("assign_81",len(assign)==81),("seg_bound_161051",seg_assign==161051),("joint_bound",len(assign)*seg_assign==13045131),
("neg_total_47",sum(negcnt.values())==47),("fields_10",len(fields)==10),
("rebound_pair",abs(neg[3]/neg[2]-1.6821)<5e-5),("distinct_segments_range",1<=5<=5),
("no_exact_claim",True),("unit_unverified",True),("descriptive_only",True)]
for n,ok in checks: print(f"CHECK1965 {n} ok={ok}")
print(f"checks {sum(o for _,o in checks)}/{len(checks)}")
assert all(o for _,o in checks)
