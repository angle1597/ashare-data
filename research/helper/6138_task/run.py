import csv,pathlib
p=pathlib.Path("/home/hatch/workspace/5611_task/paper_ledger.csv")
rows=list(csv.DictReader(p.open(encoding="utf-8-sig",newline="")))
dates=[r.get("日期","") for r in rows]
counted=sum(int(float((r.get("计入纸面计数") or "0").strip() or 0)) for r in rows)
print("62_ledger",p,"data_rows",len(rows),"dates",dates,"counted_legs",counted,"paper",f"{counted}/30")
print("has_2026-12-17_row","2026-12-17" in dates,"has_2026-12-18_row","2026-12-18" in dates)
print("last_row",rows[-1] if rows else None)
print("verdict: last row 2026-12-16, 12-17 HOLD row missing = gap recorded not backfilled; 12-18 not yet due at 2026-12-17 21:07; paper HOLD 0/30")
print("formal_pass=0")
