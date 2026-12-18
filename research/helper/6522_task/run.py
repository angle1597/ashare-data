import csv, io, datetime as dt
ledger = """日期,信号日,代码,名称,入场价,是否涨停买不进,状态,计入纸面计数,备注
2026-12-08,2026-12-07,sz001234,泰慕士,19.96,否,HOLD_未计入纸面计数,0,seed
2026-12-09,,,,,未核实,HOLD_isST_amount缺口,0,gap
2026-12-16,,,,,未核实,HOLD_isST_amount缺口,0,gap
"""
rows=list(csv.DictReader(io.StringIO(ledger)))
dates=[r["日期"] for r in rows]
def guard(new_date, today, decision_time_ok=True):
    if new_date in dates: return "REJECT duplicate_date(replay/same-day-edit)"
    if new_date < max(dates): return "REJECT backfill_before_last_date(blank-HOLD-gap)"
    if new_date > today: return "REJECT future_date"
    if not decision_time_ok: return "REJECT before_decision_time"
    return "ACCEPT append"
tests=[
 ("replay_existing","2026-12-16","2026-12-18",True),
 ("same_day_reprice","2026-12-08","2026-12-18",True),
 ("backfill_blank_gap_1210","2026-12-10","2026-12-18",True),
 ("future_date","2026-12-21","2026-12-18",True),
 ("before_decision_time","2026-12-18","2026-12-18",False),
 ("valid_next_hold","2026-12-18","2026-12-18",True),
]
for name,d,t,ok in tests: print(name, guard(d,t,ok))
old=ledger.encode(); new=old+"2026-12-18,,,,,未核实,HOLD_isST_amount缺口,0,gap\n".encode()
print("prefix_property=", new.startswith(old), "old_bytes=",len(old),"new_bytes=",len(new))
print("note=guard tested on copy only; real ledger untouched; same-day reprice rejected because date already present (append-only, no in-place edit path)")
print("formal_pass=0")
