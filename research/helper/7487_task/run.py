import csv, hashlib, re, collections, pathlib, datetime
base=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
ledger=base/"paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(ledger)))
print("ledger_rows",len(rows),"open",sum(r['status']=='open' for r in rows),
      "entry_blank",sum(not r['entry_price'] for r in rows),
      "closed",sum(r['status']!='open' for r in rows),
      "signal_days",len({r['signal_date'] for r in rows}),
      "lines",dict(collections.Counter(r['line'] for r in rows)))
print("ledger_sha256",hashlib.sha256(ledger.read_bytes()).hexdigest())
slot=list(csv.DictReader(open(base/"paper-formal/slot_manifest.csv")))
print("slot_rows",len(slot),"slot_selected",dict(collections.Counter(r['slot_selected'] for r in slot)),
      "slot_status",dict(collections.Counter(r['status'] for r in slot)))
# new files since 2026-12-25 09:17 CST in paper-formal + disclosure-wiring
cutoff=datetime.datetime(2026,12,25,9,17,tzinfo=datetime.timezone(datetime.timedelta(hours=8))).timestamp()
new=[]
for d in ("paper-formal","disclosure-wiring"):
    for f in (base/d).rglob("*"):
        if f.is_file() and f.stat().st_mtime>cutoff:
            new.append(str(f))
print("new_files_since_0917",len(new),new)
log=(base/"paper-append-log.md").read_text(encoding='utf-8')
heads=[l for l in log.splitlines() if l.startswith("## ")]
print("append_log_last_heading",heads[-1] if heads else "")
print("append_log_has_1225_0910_confirm","2026-12-25 09:10 632 preopen confirm" in log)
todo=(base/"helper-0947-1225/HELPER_TODO.md").read_text(encoding='utf-8').splitlines()
items=[(int(m.group(1)),l) for l in todo if (m:=re.match(r'^(\d+)\.\s',l))]
print("todo_max_numbered",max(n for n,_ in items),"unchecked",[n for n,l in items if '✅' not in l])
