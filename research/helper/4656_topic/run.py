#!/usr/bin/env python3
"""4656: 62 paper ledger v2 header (20 old + 11 missing from 4653) + validator self-test.
Synthetic rows only; no history backfill; paper 0/30."""
OLD=['date','discrimination_id','rule_version','candidate_count','gate_state','signal_code','fill_status','fill_price','open_ratio','rp60','pledge_ratio_total','notional_cny','auction_snapshot_0925','slippage_bps','cost_assumption','net_return_after_0p5pct','weekly_t','terminal_value','max_drawdown','notes']
NEW=['burst_day_flag_candidates_gt20','isST_verified_point_in_time','entry_date_Tplus1','exit_date','exit_price','holding_days','slot_occupancy','kill_rule_leg_count_buys_sells','kill_rule_median_one_sided_slippage','candidate_list_snapshot','sealed_limitup_unfillable_flag']
HEADER=OLD+NEW
def validate(r):
    e=[]
    if r['candidate_count']>20 and r['burst_day_flag_candidates_gt20'] is not True: e.append('burst_flag_missing')
    if r['candidate_count']>20 and r['fill_status']=='filled': e.append('burst_day_must_not_enter_slot')
    if r['isST_verified_point_in_time'] is not True: e.append('isST_unverified_fail_closed')
    if not (r['entry_date_Tplus1']>r['date']): e.append('entry_not_Tplus1')
    if r['exit_date'] and not (r['exit_date']>r['entry_date_Tplus1']): e.append('exit_not_after_entry')
    if r['sealed_limitup_unfillable_flag'] and r['fill_status']=='filled': e.append('sealed_unfillable_but_filled')
    if r['holding_days'] is not None and r['holding_days']<1: e.append('holding_days_lt1')
    return e
good=dict(date='2026-12-16',candidate_count=5,burst_day_flag_candidates_gt20=False,isST_verified_point_in_time=True,entry_date_Tplus1='2026-12-17',exit_date='2026-12-31',fill_status='filled',sealed_limitup_unfillable_flag=False,holding_days=10)
cases={'synthetic_good':good,
 'synthetic_burst_filled':{**good,'candidate_count':25,'burst_day_flag_candidates_gt20':True},
 'synthetic_isST_unverified':{**good,'isST_verified_point_in_time':False},
 'synthetic_same_day_entry':{**good,'entry_date_Tplus1':'2026-12-16'},
 'synthetic_sealed_filled':{**good,'sealed_limitup_unfillable_flag':True}}
print(f"old_columns={len(OLD)} new_columns={len(NEW)} total_columns={len(HEADER)}")
print("header="+",".join(HEADER))
for k,v in cases.items(): print(k,"errors=",validate(v))
assert validate(good)==[] and all(validate(v) for k,v in cases.items() if k!='synthetic_good')
print("self_test=PASS synthetic_only=1 backfill_history=0 paper_62=0/30 trial_count_this_run=0 formal_pass=0")
