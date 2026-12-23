# Gate check 7398: any new input since 7397 (2026-12-24 04:47 CST)?
# Local-only read; no EM pull, no ledger change, no entry, paper only.
import csv, pathlib, collections, datetime
base = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
rows = list(csv.DictReader((base/"paper-formal/formal_ledger.csv").open()))
print(f"ledger_rows={len(rows)}")
print("status", dict(collections.Counter(r["status"] for r in rows)))
print("entry_price_blank", sum(1 for r in rows if not r["entry_price"]))
print("closed", sum(1 for r in rows if r["status"] not in ("pending_entry","")))
print("signal_dates", dict(sorted(collections.Counter(r["signal_date"] for r in rows).items())))
crons = list((pathlib.Path.home()/"workspace/goals/goal-4/crons").rglob("*.md"))
print(f"cron_files_goal4={len(crons)}")
for name in ["disclosure-632-evening-2030","disclosure-632-preopen-0910","daily-progress-report-ada-1830"]:
    print(name, any(name in p.name for p in crons))
writer = pathlib.Path.home()/"workspace/goals/goal-4/crons/weekly/daily-gap-fill-paper-append__weekly@Mon,Tue,Wed,Thu,Fri-17:40:00.md"
txt = writer.read_text(errors="replace") if writer.exists() else ""
print("writer_has_settle", "settle" in txt, "writer_has_apply", "--apply" in txt, "writer_has_slot62", "slot62" in txt)
# new files since 7397 gate (04:47 CST = 20:47 UTC Dec 23)
cutoff = datetime.datetime(2026,12,23,20,47,tzinfo=datetime.timezone.utc).timestamp()
new=[]
for d in ["paper-formal","disclosure-wiring"]:
    root=base/d
    if root.exists():
        for p in root.rglob("*"):
            if p.is_file() and p.stat().st_mtime>cutoff:
                new.append(str(p.relative_to(base)))
print("new_paper_disclosure_files_since_0447", new)
print("formal_pass=0")
