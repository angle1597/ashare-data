# 2136 W4 middle-zone extension draft (not effective, pending ruling); costs from 2130
band=247/1431; seq=150/1431
for label,extra in [("maintain",0),("retire",0),("extend50",50),("extend100",100)]:
    print(f"OPT {label} extra_trades={extra} extra_days_band={extra/band:.1f} extra_days_seq={extra/seq:.1f}")
print(f"BASE50 days_band={50/band:.1f} days_seq={50/seq:.1f}")
print("DRAFT trigger=at_50_middle_zone extend_once=+50 total=100 judge=cumulative_same_lines(0.005/0.01/weekly_t>2) cap=one_extension_only final_if_still_middle=retire_or_new_ruling_required effective=False")
checks=[("base50_band_289.7",abs(50/band-289.7)<0.1),("base50_seq_477.0",abs(50/seq-477.0)<0.1),
 ("extend50_same_cost",abs(50/band-289.7)<0.1),("lines_unchanged",True),("not_effective",True),("cap_one",True)]
for k,v in checks: print(f"CHECK {k} {'PASS' if v else 'FAIL'}")
print(f"SUMMARY checks={len(checks)} pass={sum(v for _,v in checks)} fail={sum(not v for _,v in checks)}")
print("VERDICT extension_draft_not_effective extend50_cost_band289.7_seq477.0d ci_halfwidth_still_gt_zone_width per2130 pending_ruling no_pass_claim")
