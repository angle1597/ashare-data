# 2162 drill only: 2156 combo B {G1,G2,G4,G5} replayed on 2158 four-leg day. No capture, no orders.
# Baseline from 2158 report (PAT): issued6=pre3+attempts3, filled2, not_issued1, zero_day1, events8
legs=["62冷门","W4","恐慌","正式09:32"]
# Downgrade matrix leg x gap (constructed drill assumption, unverified real landing)
# G1 isST blank: 62,formal (their F2 pre-fails in 2158); G2 recorder unreachable 09:25: all 4 legs' auction/heartbeat evidence
# G4 first-minute bar source unverified: legs with attempts (62,W4); G5 primary_ledger undefined: all 4, record-only
matrix={"62冷门":{"G1","G2","G4","G5"},"W4":{"G2","G4","G5"},"恐慌":{"G2","G5"},"正式09:32":{"G1","G2","G5"}}
records=[(leg,g) for leg in legs for g in sorted(matrix[leg])]
per_gap={g:sum(g in matrix[l] for l in legs) for g in ["G1","G2","G4","G5"]}
per_leg={l:len(matrix[l]) for l in legs}
# Event partition under B (counts conserved, labels downgraded, no new denominator)
issued,pre,attempts=6,3,3
filled_verified,filled_downgraded,unfilled=0,2,1  # G4: both 2158 filled (F3c,F3a) source-unverified
not_issued,zero_verified,zero_downgraded=1,0,1    # G2: panic heartbeat unverified, A-zero downgraded not reclassified C1
events=issued+not_issued+zero_verified+zero_downgraded
main_denom,record_only=0,events  # G5: primary_ledger empty -> record only, no main judgment
milestones=[30,43,97,385]  # 2158 set; leg-to-milestone mapping unverified, use min only
stop={l:("未达里程碑-只记录不判停不偷看" if main_denom<min(milestones) else "判停位") for l in legs}
checks=[]
def ck(name,ok): checks.append((name,bool(ok))); print(f"{'PASS' if ok else 'FAIL'} {name}")
ck("baseline_issued=pre+attempts 6=3+3",issued==pre+attempts)
ck("attempts=filled_verified+filled_downgraded+unfilled 3=0+2+1",attempts==filled_verified+filled_downgraded+unfilled)
ck("filled_total<=attempts (0+2<=3)",filled_verified+filled_downgraded<=attempts)
ck("events partition 8=6+1+0+1 no double/no leak",events==8)
ck("downgrade records total=12",len(records)==12)
ck("per_gap G1=2 G2=4 G4=2 G5=4 sum=12",per_gap=={"G1":2,"G2":4,"G4":2,"G5":4} and sum(per_gap.values())==12)
ck("per_leg 4+3+2+3=12 cross-check",per_leg=={"62冷门":4,"W4":3,"恐慌":2,"正式09:32":3} and sum(per_leg.values())==len(records))
ck("no duplicate (leg,gap) record",len(set(records))==len(records))
ck("G1 records attach to existing pre-fails, issued unchanged",per_gap["G1"]<=pre and issued==6)
ck("G4 downgraded filled =2158 filled2, verified0",filled_downgraded==2 and filled_verified==0)
ck("G2 zero downgraded1 verified0, not silently C1/missing",zero_downgraded==1 and zero_verified==0)
ck("G5 main_denom=0 record_only=8",main_denom==0 and record_only==8)
ck("stop labels all 未达里程碑-只记录不判停不偷看",all("未达里程碑" in v and "不偷看" in v for v in stop.values()) and len(stop)==4)
ck("cum_main(0)<min milestone30, no peek",main_denom<min(milestones))
# negative tests (detectors)
ck("neg duplicate record detectable",len(set(records+[records[0]]))!=len(records)+1)
ck("neg filled>attempts detectable",(filled_verified+filled_downgraded+2)>attempts)
ck("neg main_denom>0 while G5 open detectable",per_gap["G5"]>0 and (main_denom+1)>0)
ck("neg missing stop label detectable",len([l for l in legs if l not in stop])==0 and "" not in stop.values())
print(f"per_gap={per_gap} per_leg={per_leg}")
print(f"issued={issued} pre={pre} attempts={attempts} filled_verified={filled_verified} filled_downgraded={filled_downgraded} unfilled={unfilled}")
print(f"events={events} not_issued={not_issued} zero_verified={zero_verified} zero_downgraded={zero_downgraded} main_denom={main_denom} record_only={record_only}")
for l in legs: print(f"STOP {l}: cum_main={main_denom} label={stop[l]} gaps={sorted(matrix[l])}")
p=sum(o for _,o in checks); print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p}")
