#!/usr/bin/env python3
"""4653 Audit 62 paper-ledger template fields vs frozen-spec needs.
Template = research/helper/127_paper_ledger ledger_template.csv header (20 cols, read 2026-12-16).
No numbers invented; paper 0/30."""
TEMPLATE = "date,discrimination_id,rule_version,candidate_count,gate_state,signal_code,fill_status,fill_price,open_ratio,rp60,pledge_ratio_total,notional_cny,auction_snapshot_0925,slippage_bps,cost_assumption,net_return_after_0p5pct,weekly_t,terminal_value,max_drawdown,notes".split(",")
REQUIRED = {  # need -> template column or None
 "signal_date":"date","candidate_count":"candidate_count","gate_state":"gate_state",
 "signal_code":"signal_code","entry_price(fill_price)":"fill_price","slippage_bps":"slippage_bps",
 "cost_assumption":"cost_assumption","net_return":"net_return_after_0p5pct",
 "burst_day_flag_candidates_gt20":None,"isST_verified_point_in_time":None,
 "entry_date_Tplus1":None,"exit_date":None,"exit_price":None,"holding_days":None,
 "slot_occupancy":None,"kill_rule_leg_count_buys_sells":None,
 "kill_rule_median_one_sided_slippage":None,"candidate_list_snapshot":None,
 "sealed_limitup_unfillable_flag":None}
print(f"template_columns={len(TEMPLATE)} {TEMPLATE}")
present=[k for k,v in REQUIRED.items() if v and v in TEMPLATE]
missing=[k for k,v in REQUIRED.items() if not v]
print(f"required={len(REQUIRED)} present={len(present)} {present}")
print(f"missing={len(missing)} {missing}")
print("verdict=template covers signal/candidate/gate/entry/slippage basics but lacks burst-day, isST-verified, exit, slot and kill-rule aggregate fields; add columns before first 62 paper entry, do not backfill")
print("trial_count_this_run=0 formal_pass=0 paper_62=0/30")
