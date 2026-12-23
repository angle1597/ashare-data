# Gate check 7406: any new input since 7405 (2026-12-24 06:17 CST)?
# Local-only read; no EM pull, no ledger change, no entry, paper only.
import csv, pathlib, collections, datetime, hashlib
base = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
rows = list(csv.DictReader((base/"paper-formal/formal_ledger.csv").open()))
print(f"ledger_rows={len(rows)}")
print("lines", dict(collections.Counter(r["line"] for r in rows)))
print("status", dict(collections.Counter(r["status"] for r in rows)))
print("entry_price_blank", sum(1 for r in rows if not r["entry_price"]))
print("closed", sum(1 for r in rows if r["status"] not in ("pending_entry","")))
print("signal_dates", dict(sorted(collections.Counter(r["signal_date"] for r in rows).items())))
# frozen 8-slot seed0 selection per signal day (62 only)
sel=[]
for d in sorted({r["signal_date"] for r in rows if r["line"]=="62"}):
    codes=[r["code"] for r in rows if r["line"]=="62" and r["signal_date"]==d]
    ranked=sorted(codes, key=lambda c: hashlib.sha256(f"62|seed0|{d}|{c}".encode()).hexdigest())
    sel += ranked[:8]
    print(f"selected_{d}", ranked[:8])
print(f"selected_slots={len(sel)} distinct={len(set(sel))}")
crons = list((pathlib.Path.home()/"workspace/goals/goal-4/crons").rglob("*.md"))
print(f"cron_files_goal4={len(crons)}")
for name in ["disclosure-632-evening-2030","disclosure-632-preopen-0910","daily-progress-report-ada-1830"]:
    print(name, any(name in p.name for p in crons))
writer = pathlib.Path.home()/"workspace/goals/goal-4/crons/weekly/daily-gap-fill-paper-append__weekly@Mon,Tue,Wed,Thu,Fri-17:40:00.md"
txt = writer.read_text(errors="replace") if writer.exists() else ""
print("writer_has_settle", "settle" in txt, "writer_has_apply", "--apply" in txt, "writer_has_slot62", "slot62" in txt)
# 06:17 CST = 22:17 UTC previous day
cutoff = datetime.datetime(2026,12,23,22,17,tzinfo=datetime.timezone.utc).timestamp()
new=[]
for d in ["paper-formal","disclosure-wiring"]:
    root=base/d
    if root.exists():
        for p in root.rglob("*"):
            if p.is_file() and p.stat().st_mtime>cutoff:
                new.append(str(p.relative_to(base)))
print("new_paper_disclosure_files_since_0617", new)
print("formal_pass=0")
