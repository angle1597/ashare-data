def disposition(action, *, is_next_day=False, same_date=False):
    if action=="next_day_new_row" and is_next_day and not same_date: return "ALLOW"
    if action in ("replay_reconcile","backfill_rejudge","manual_fix","supplement_registry"): return "REJECT"
    if action=="keep_invalid_trace": return "ALLOW"
    return "REJECT"
cases=[("INVALID只留痕",disposition("keep_invalid_trace"),"ALLOW"),
("单边多出次日新行",disposition("next_day_new_row",is_next_day=True),"ALLOW"),
("同日冒充次日新行",disposition("next_day_new_row",is_next_day=True,same_date=True),"REJECT"),
("非次日新行",disposition("next_day_new_row"),"REJECT"),
("重放对账",disposition("replay_reconcile"),"REJECT"),
("回填改判",disposition("backfill_rejudge"),"REJECT"),
("手工改账",disposition("manual_fix"),"REJECT"),
("补登记",disposition("supplement_registry"),"REJECT")]

ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
assert ok==len(cases)
