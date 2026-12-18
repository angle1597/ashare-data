
import csv
from pathlib import Path
led=Path.home()/"workspace/5611_task/paper_ledger.csv"
rows=list(csv.DictReader(led.open(encoding="utf-8"))); dates={r["日期"] for r in rows}
print("ledger_last",max(dates),"rows",len(rows))
for day in ["2026-12-17","2026-12-18","2026-12-19"]:
    print("dry_run would_append",day,"HOLD_isST_amount缺口 counted=0 blank_candidate" if day not in dates else "already_present_skip")
print("dry_run only: ledger not written, past missing rows not backfilled; wiring = daily 16:40 append-if-absent for that trading day only")
print("verdict: 62账本逐日落行dry-run通过只打印不写账不回填,接线口径16:40当日append-if-absent")
print("formal_pass=0")
