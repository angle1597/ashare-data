import csv, hashlib, os, re
from collections import Counter
from datetime import datetime, timezone, timedelta
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
ledger=f"{base}/paper-formal/formal_ledger.csv"
slot=f"{base}/paper-formal/slot_manifest.csv"
todo=f"{base}/helper-20261224-2007/HELPER_TODO.md"
rows=list(csv.DictReader(open(ledger)))
slots=list(csv.DictReader(open(slot)))
sha=hashlib.sha256(open(ledger,'rb').read()).hexdigest()
print(f"checked_at_cst={datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds')}")
print(f"ledger_rows={len(rows)} status={dict(Counter(r['status'] for r in rows))} line={dict(Counter(r['line'] for r in rows))}")
print(f"entry_price_blank={sum(1 for r in rows if not r['entry_price'])} signal_days={len(set(r['signal_date'] for r in rows))} closed={sum(1 for r in rows if r['status']=='closed')}")
print(f"slot_rows={len(slots)} slot_cols={list(slots[0]) if slots else []}")
# selected slots: count truthy selected-like field if present
for k in (slots[0] if slots else {}):
    vals=Counter(s[k] for s in slots)
    if len(vals)<=4: print(f"slot_{k}={dict(vals)}")
print(f"ledger_sha256={sha}")
for d in ["paper-formal","disclosure-wiring"]:
    files=[(os.path.getmtime(f"{base}/{d}/{f}"),f) for f in os.listdir(f"{base}/{d}") if os.path.isfile(f"{base}/{d}/{f}")]
    mt,name=max(files)
    print(f"latest_{d}={name} mtime_cst={datetime.fromtimestamp(mt,timezone(timedelta(hours=8))).isoformat(timespec='seconds')}")
lines=open(todo).read().splitlines()
unchecked=[l for l in lines if re.match(r"^\d+\. ",l) and "✅" not in l]
print(f"unchecked_numbered={len(unchecked)} ids={[l.split('.')[0] for l in unchecked]}")
print("next_gate=2026-12-24 20:30 632 provisional preview (not yet due at check)")
print("formal_pass=0")
