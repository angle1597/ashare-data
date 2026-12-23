# Gate check 7396: verify no new input since 7395 changed queue gate.
# Local-only read; no EM pull, no ledger change, no entry.
import csv, pathlib, collections
base = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
led = base/"paper-formal/formal_ledger.csv"
rows = list(csv.DictReader(led.open()))
print(f"ledger_rows={len(rows)}")
print("status", dict(collections.Counter(r["status"] for r in rows)))
print("entry_price_blank", sum(1 for r in rows if not r["entry_price"]))
print("closed", sum(1 for r in rows if r["status"] not in ("pending_entry","")))
print("signal_dates", dict(sorted(collections.Counter(r["signal_date"] for r in rows).items())))
crons = list((pathlib.Path.home()/"workspace/goals/goal-4/crons").rglob("*.md"))
print(f"cron_files_goal4={len(crons)}")
hits=[str(p.name) for p in crons if "09:10" in p.name or "20:30" in p.name]
print("cron_0910_2030_files", hits)
writer = pathlib.Path.home()/"workspace/goals/goal-4/crons/weekly/daily-gap-fill-paper-append__weekly@Mon,Tue,Wed,Thu,Fri-17:40:00.md"
txt = writer.read_text(errors="replace") if writer.exists() else ""
print("writer_has_settle", "settle" in txt, "writer_has_apply", "--apply" in txt, "writer_has_slot62", "slot62" in txt)
print("formal_pass=0")
