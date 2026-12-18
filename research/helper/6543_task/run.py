#!/usr/bin/env python3
"""6543 dry-run: 2026-12-21 scoreboard ledger row, per 6538 S1-S8.
Copy-only, print-only. No collection, no real ledger write, no cron change.
Ledger base = research/helper/6533_task/scoreboard_ledger.csv (3 rows)."""
import csv, hashlib, io
LEDGER = ('版次日期,T日,行数,<60,<60主板,与上一在册版重叠,状态,备注\n'
 '2026-12-16,2026-12-15,42,28,26,,在册,"首版在册;无上一在册版,重叠不适用"\n'
 '2026-12-17,,,,,,缺版,"本地无此版,不补采不回填;T日/计数未核实留空"\n'
 '2026-12-18,2026-12-17,50,42,36,1,在册,"重叠600376首开股份;新增35退出25(对12-16版,间隔一版)"\n')
h0 = hashlib.sha256(LEDGER.encode()).hexdigest()
rows = list(csv.reader(io.StringIO(LEDGER)))[1:]
print(f"ledger_base=research/helper/6533_task/scoreboard_ledger.csv rows={len(rows)} sha256={h0}")
print("calendar=2026-12-19周六/2026-12-20周日非交易日不落行 首个适用版次日=2026-12-21周一(榜是否更新当日实查,未核实)")
def guard(rows, new_date, today, decision_ok=True):
    dates=[r[0] for r in rows]; status={r[0]:r[6] for r in rows}
    if new_date in ("2026-12-19","2026-12-20"): return "REJECT non_trading_day_weekend(S1)"
    if status.get(new_date)=="缺版": return "REJECT missing_day_backfill(no-backfill,S5/S6)"
    if new_date in dates: return "REJECT duplicate_date(replay/same-day-edit,S4/S6)"
    if new_date < max(dates): return "REJECT backfill_before_last_date(S6)"
    if new_date > today: return "REJECT future_date(S6)"
    if not decision_ok: return "REJECT before_decision_time(edition-day ~09:00 board update,S1/S6)"
    return "ACCEPT append(S4)"
def render(row):
    b=io.StringIO(); csv.writer(b,lineterminator="\n").writerow(row); return b.getvalue()
# Scenario A: 12-21 on-file. Counts/T/overlap NOT invented: pending S2 collection+S3 compute.
rowA=["2026-12-21","<S2实查T日未核实>","<S3现算>","<S3现算>","<S3现算>","<S3对12-18版现算>","在册","dry-run占位;真落行须09:00后采集现算,不手填"]
copyA=LEDGER+render(rowA)
print(f"scenarioA_onfile_1221 guard={guard(rows,'2026-12-21','2026-12-21',True)}")
print("scenarioA_would_append="+render(rowA).strip())
print(f"scenarioA_copy_rows={len(rows)+1} prefix_property={copyA.startswith(LEDGER)} old_bytes={len(LEDGER.encode())} copy_bytes={len(copyA.encode())}")
rowsA=rows+[rowA]
print(f"scenarioA_replay_1221 {guard(rowsA,'2026-12-21','2026-12-21',True)}")
# Scenario B: 12-21 missing edition (S5): blank counts, no backfill/carry-over, HOLD that day (S7)
rowB=["2026-12-21","","","","","","缺版","当日无版/采不到记时刻+原因(S7);不补采不回填不跨日沿用;排除线当日HOLD"]
copyB=LEDGER+render(rowB)
print(f"scenarioB_missing_1221 guard={guard(rows,'2026-12-21','2026-12-21',True)}")
print("scenarioB_would_append="+render(rowB).strip())
print(f"scenarioB_copy_rows={len(rows)+1} prefix_property={copyB.startswith(LEDGER)}")
rowsB=rows+[rowB]
print(f"scenarioB_backfill_1221_after_missing {guard(rowsB,'2026-12-21','2026-12-22',True)}")
# Reject battery on base copy (S6)
for name,d,t,ok in [("replay_1218","2026-12-18","2026-12-21",True),
 ("backfill_missing_1217","2026-12-17","2026-12-21",True),
 ("weekend_1219","2026-12-19","2026-12-21",True),
 ("weekend_1220","2026-12-20","2026-12-21",True),
 ("future_1222","2026-12-22","2026-12-21",True),
 ("before_0900_1221","2026-12-21","2026-12-21",False)]:
    print(name, guard(rows,d,t,ok))
h1=hashlib.sha256(LEDGER.encode()).hexdigest()
print(f"true_ledger_sha256_before={h0}")
print(f"true_ledger_sha256_after={h1} unchanged={h0==h1}")
print("dry_run_only=True collection_not_run=True real_ledger_not_written=True cron_not_changed=True")
print("use=exclusion_only_never_buy_signal(S8) returns_not_run")
print("formal_pass=0")
