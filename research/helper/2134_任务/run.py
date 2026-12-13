# 2134 readiness checklist (no fetching, no orders)
items=[
 ("signal_data_latest","2026-12-11","PASS_WITH_GAP","data-3y manifest: 3191 rows on 12-11, 255 no-row unverified; 12-09~11 isST/amount/turnover blank"),
 ("signal_data_isst_1209_1211","blank","GAP","Sina fill has no isST; eligibility check for 12-14 signals using 12-11 close cannot verify ST from this file"),
 ("recorder_2127_patch","checks23/23","PASS_WITH_GAP","bar_label=end default, HF start hard-reject; realtime reachability unverified (2122)"),
 ("partition_2128","checks16/16","PASS","single-count partition canonical"),
 ("judge_table_2132_rerun","checks20/20","PASS","exec10/12 fill7/10 slippage median +0.1000% n=6"),
 ("shadow_fields_2129","31 fields checks16/16","PASS_WITH_GAP","2027-01 template PENDING, counted sample 0"),
 ("melt_shadow_2131","7 lines","GAP","ledger prereg not yet done -> 2135"),
 ("w4_92_middle_zone","undecided","GAP","2130 options costed, no ruling; draft -> 2136"),
 ("judge_table_final_2128_2133","not yet","GAP","-> 2137"),
 ("real_paper_sample","0","PASS","no compliant records yet (2117/2128)"),
]
checks=[]
for name,val,st,note in items:
    print(f"ITEM {name} value={val} status={st} note={note}")
from collections import Counter
c=Counter(s for _,_,s,_ in items)
print(f"COUNT total={len(items)} pass={c['PASS']} pass_with_gap={c['PASS_WITH_GAP']} gap={c['GAP']}")
checks.append(("total10",len(items)==10))
checks.append(("gap4",c['GAP']==4))
checks.append(("pass3",c['PASS']==3))
checks.append(("pwg3",c['PASS_WITH_GAP']==3))
checks.append(("not_ready_for_unattended",c['GAP']>0))
for k,v in checks: print(f"CHECK {k} {'PASS' if v else 'FAIL'}")
print(f"SUMMARY checks={len(checks)} pass={sum(v for _,v in checks)} fail={sum(not v for _,v in checks)}")
print("VERDICT not_fully_ready gaps=4(isST_1209_1211,melt_ledger,w4_middle_zone,judge_final) recorder_realtime_unverified no_fetch no_order no_pass_claim")
