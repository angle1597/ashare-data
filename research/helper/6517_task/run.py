import csv
from pathlib import Path
led=Path.home()/"workspace/5611_task/paper_ledger.csv"
rows=list(csv.DictReader(led.open(encoding="utf-8")))
print("ledger",led,"rows",len(rows),"last",max(r["日期"] for r in rows),"columns",list(rows[0].keys()))
checklist=[
 "script: workspace/6511_task dry-run logic -> append mode, single writer, date-level guard (reject any date already present, reject past/future, only today after decision time)",
 "trigger: trading-day 16:40 (after 16:30 crawl), skip non-trading days via daily-bar date presence, not weekday guess",
 "row: isST/amount gap unresolved -> HOLD blank candidate counted=0; resolved -> frozen 62 rule candidate row counted per spec; never backfill 2026-12-17/18 or any missed date",
 "idempotence: append-if-absent by date; rerun same day = no-op; old bytes exact prefix of new file (preflight ledger guard)",
 "failure trace: non-zero exit or missing daily bar -> write HOLD row if trading day confirmed else log line with reason, never silent skip",
 "not done here: no cron/workflow changed by this item (checklist only)"]
for c in checklist: print("wiring",c)
print("verdict: 62账本16:40接线最小清单已列(单写者/日期守卫/不回填/失败留痕)未改定时任务,formal_pass=0")
print("formal_pass=0")
