import csv, hashlib, pathlib
home = pathlib.Path.home()
ledger = home/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
b = ledger.read_bytes()
rows = list(csv.DictReader(b.decode().splitlines()))
writer = list((home/"workspace/goals/goal-4/crons").rglob("daily-gap-fill-paper-append*.md"))[0].read_text()
cron_files = list((home/"workspace/goals/goal-4/crons").rglob("*"))
cron_files = [p for p in cron_files if p.is_file()]
checks = []
checks.append(("ledger_rows_33", len(rows)==33))
checks.append(("all_pending_entry", all(r["status"]=="pending_entry" for r in rows)))
checks.append(("entry_price_blank", all(r["entry_price"]=="" for r in rows)))
checks.append(("ledger_sha_unchanged", hashlib.sha256(b).hexdigest().startswith("64e8619729c12ea0")))
checks.append(("writer_still_old_no_settle", all(k not in writer for k in ("settle","--apply","slot62"))))
checks.append(("cron_33_no_632_timer", len(cron_files)==33 and not any("632" in p.name for p in cron_files)))
for name, ok in checks:
    print(name, "PASS" if ok else "FAIL")
print(f"{sum(ok for _,ok in checks)}/{len(checks)}")
print("ledger_sha256", hashlib.sha256(b).hexdigest())
print("formal_pass=0")
