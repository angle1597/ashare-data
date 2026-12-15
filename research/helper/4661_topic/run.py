#!/usr/bin/env python3
"""4661: 62 ledger v2 migration dry-run (synthetic old 20-col row -> 31-col header).
Missing 11 new fields stay explicitly empty; validator rejects posting; no backfill; paper 0/30."""
OLD=['date','discrimination_id','rule_version','candidate_count','gate_state','signal_code','fill_status','fill_price','open_ratio','rp60','pledge_ratio_total','notional_cny','auction_snapshot_0925','slippage_bps','cost_assumption','net_return_after_0p5pct','weekly_t','terminal_value','max_drawdown','notes']
NEW=['burst_day_flag_candidates_gt20','isST_verified_point_in_time','entry_date_Tplus1','exit_date','exit_price','holding_days','slot_occupancy','kill_rule_leg_count_buys_sells','kill_rule_median_one_sided_slippage','candidate_list_snapshot','sealed_limitup_unfillable_flag']
HEADER=OLD+NEW
old_row={c:('synthetic' if c not in ('candidate_count',) else 5) for c in OLD}
migrated={**old_row,**{c:'' for c in NEW}}
missing=[c for c in NEW if migrated[c]=='']
errors=[f'missing_required:{c}' for c in missing]
print(f"old_columns={len(OLD)} new_columns={len(NEW)} total_columns={len(HEADER)} migrated_columns={len(migrated)}")
print("missing_new_fields="+",".join(missing))
print("posting_decision=REJECT errors=",errors)
assert len(HEADER)==31 and len(missing)==11 and errors
print("self_test=PASS synthetic_only=1 backfill_history=0 paper_62=0/30 trial_count_this_run=0 formal_pass=0")
