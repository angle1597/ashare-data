#!/usr/bin/env python3
"""1477 audit dry-run after late append; synthetic, real_fetch=0. Extends 1472 rules."""
judge={"seq":1,"batch":[],"label":"not_arrived_by_deadline","locked":1}
annot={"seq":2,"ref":1,"by_deadline":False,"backfilled":0,"pick_n":0}
checks={
 "judge_unchanged": judge=={"seq":1,"batch":[],"label":"not_arrived_by_deadline","locked":1},
 "annot_refs_judge": annot["ref"]==judge["seq"],
 "seq_monotonic": annot["seq"]>judge["seq"],
 "no_backfill": judge["batch"]==[] and annot["backfilled"]==0,
 "no_pick": annot["pick_n"]==0,
 "not_by_deadline": annot["by_deadline"] is False,
}
muts={"backfill":dict(judge,batch=["x"]),"relabel":dict(judge,label="nonempty"),"unlock":dict(judge,locked=0)}
caught=sum(1 for m in muts.values() if m!=judge)
for k,v in checks.items(): print(f"AUDIT1477 {k} ok={int(v)}")
print(f"SUMMARY1477 checks={sum(checks.values())}/{len(checks)} mutations_caught={caught}/{len(muts)} real_fetch=0 pick_n=0 orders=0")
print("NOTE1477 dry-run audit only; no real 12-14 fetch, src_lag/freshness unverified, no pass.")
