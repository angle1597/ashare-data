lines=[
 "batch=6525-6528 all_checked=1 formal_pass=0",
 "6525 matched_vol_unit=lots median_ratio=0.893 n=3328 unmatched_vol=unverified",
 "6526 w4_checkpoint_ledger first_row n=0/50 funnel=55/1/0 no_return_fields guard5=pass",
 "6527 guard_integration_dryrun 3scenarios=pass real_ledger_hash_unchanged=1",
 "6528 scoreboard lt60_main 1218=36 vs 1216=26 overlap=1 new=35 exit=25 gap1217_no_backfill",
 "candidates 62/548/632 paper HOLD 0/30 no_new_pass",
]
out="\n".join(lines)+"\n"
open("output.txt","w").write(out)
print(out,end="")
