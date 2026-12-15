import gzip, os, csv
DATA=os.environ.get("ASHARE_DAILY","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
required=["date","code","open","close","amount","isST","burst_day_flag_candidates_gt20","isST_verified_point_in_time","entry_date_Tplus1","exit_date","exit_price","slot_occupancy","candidate_list_snapshot","sealed_limitup_unfillable_flag","kill_rule_median_one_sided_slippage"]
if os.path.exists(DATA):
    with gzip.open(DATA,"rt") as f: header=next(csv.reader(f))
else:
    header=[]; print("HOLD data_missing")
print("daily_header="+",".join(header))
present=[x for x in required if x in header]; missing=[x for x in required if x not in header]
print(f"required={len(required)} present={len(present)} missing={len(missing)}")
print("missing_fields="+",".join(missing))
print("posting_decision=REJECT_HOLD reason=missing_ledger_fields_not_in_daily_bar paper_62=0/30 trial_count_this_run=0 formal_pass=0")
