
from pathlib import Path
import csv
led=Path.home()/"workspace/5611_task/paper_ledger.csv"
rows=list(csv.DictReader(led.open(encoding="utf-8")))
for r in rows: print(r["日期"],r["状态"],"counted",r["计入纸面计数"],"code",r["代码"] or "-")
dates=[r["日期"] for r in rows]
print("ledger_last_date",max(dates),"has_2026-12-17","2026-12-17" in dates,"has_2026-12-18","2026-12-18" in dates)
print("guard: date-level, blank HOLD rows never backfilled (audit 2026-12-17); missing 12-17/18 rows = no daily append job wired to ledger, not a data verdict")
print("wiring_next: daily 16:40 job appends one row per trading day: isST gap unresolved -> HOLD blank counted=0; resolved -> candidate row; never rewrite past rows")
print("verdict: 62账本止于12-16无12-17/18行系逐日落行未接线不回填,后续16:40逐日落HOLD行接线,纸面HOLD 0/30")
print("formal_pass=0")
