#!/usr/bin/env python3
"""4778 synthetic first-canonical-day acceptance drill vs 4763 eight criteria.
Synthetic only, no backfill, paper 0/30, formal_pass=0."""
cases={
 # rows, denom, fetch_max, canonical, manifest_ok, baostock_overlap_day, fn, fp, agreement
 "qualified": dict(rows=3191,denom=3200,fetch="08:52:00",canonical=1,manifest=1,overlap=1,fn=0,fp=1,agree=0.9997),
 "late":      dict(rows=3191,denom=3200,fetch="09:25:00",canonical=1,manifest=1,overlap=1,fn=0,fp=1,agree=0.9997),
 "low_cover": dict(rows=3191,denom=3300,fetch="08:52:00",canonical=1,manifest=1,overlap=1,fn=0,fp=1,agree=0.9997),
}
# 4763 eight: 1 overlap>=3 & fetch<09:25; 2 coverage>=99%; 3 agreement>=99.9%;
# 4 unexplained FN=0; 5 FP<=2; 6 per-code disposition recorded; 7 forward-only;
# 8 continuous recheck on baostock refresh (process, not single-day pass)
for name,c in cases.items():
    cov=c["rows"]/c["denom"]; pre=c["fetch"]<"09:25:00"
    crit=[None]*8
    crit[0]= bool(pre and c["canonical"] and c["manifest"])  # counts as 1 snapshot day; >=3 not yet met
    crit[1]= cov>=0.99
    crit[2]= c["agree"]>=0.999
    crit[3]= c["fn"]==0
    crit[4]= c["fp"]<=2
    crit[5]= True  # synthetic disposition log present
    crit[6]= True  # forward only, no BLOCKED day revived
    crit[7]= False # pending future baostock refresh recheck
    counts_day = crit[0] and crit[1]
    verdict = "COUNT_1_DAY_NOT_YET_ACCEPTED" if counts_day else "FAIL_CLOSED_HOLD"
    print(f"[{name}] rows={c['rows']} denom={c['denom']} coverage={cov:.4f} fetch_max={c['fetch']} pre0925={int(pre)} canonical={c['canonical']} manifest_ok={c['manifest']}")
    print(f"[{name}] crit1_day_counts={int(crit[0])} crit1_overlap_ge3=0 (1/3) crit2_coverage={int(crit[1])} crit3_agree={int(crit[2])} crit4_fn0={int(crit[3])} crit5_fp_le2={int(crit[4])} crit6_disposition={int(crit[5])} crit7_forward={int(crit[6])} crit8_recheck_pending=1")
    print(f"[{name}] verdict={verdict} paper=0/30 usable_for_signal=0")
print("[real] canonical_dir_exists=0 canonical_files=0 real_overlap_days=0 (per 4773 inventory, unchanged check below)")
import os
d=os.path.expanduser("~/workspace/data-3y/name-snapshot")
print(f"[real] dir={d} exists={int(os.path.isdir(d))} files={len(os.listdir(d)) if os.path.isdir(d) else 0}")
print("[verdict] drill only; qualified synthetic day counts 1/3 not acceptance; late/low-cover FAIL_CLOSED; HOLD paper 0/30 formal_pass=0 trial=0")
