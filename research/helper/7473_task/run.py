import pathlib, hashlib, csv, json, datetime, re
from collections import Counter
home=pathlib.Path.home()
root=home/"workspace/goals/goal-4/hidden_files"
ledger=root/"paper-formal/formal_ledger.csv"
data=ledger.read_bytes()
rows=list(csv.DictReader(data.decode('utf-8-sig').splitlines()))
slot=list(csv.DictReader((root/"paper-formal/slot_manifest.csv").read_text(encoding='utf-8-sig').splitlines()))
todo=(root/"helper-2026-12-24-1917/HELPER_TODO.md").read_text(encoding='utf-8',errors='ignore')
unchecked=[int(m.group(1)) for l in todo.splitlines() if (m:=re.match(r'^(\d+)\.',l)) and '✅' not in l]
latest=[]
for d in ["paper-formal","disclosure-wiring"]:
    for p in (root/d).rglob("*"):
        if p.is_file(): latest.append((p.stat().st_mtime,str(p)))
latest.sort(reverse=True)
print(json.dumps({
 "checked_at_cst": "2026-12-24 19:17",
 "todo_tail_item": 7472,
 "unchecked_old_items": unchecked,
 "ledger_sha256_prefix": hashlib.sha256(data).hexdigest()[:8],
 "ledger_mtime_utc": datetime.datetime.fromtimestamp(ledger.stat().st_mtime,datetime.timezone.utc).isoformat(),
 "rows": len(rows),
 "status": dict(Counter(r["status"] for r in rows)),
 "signal_dates": sorted(set(r["signal_date"] for r in rows)),
 "entry_price_blank": sum(1 for r in rows if not r["entry_price"]),
 "entry_dates": dict(Counter(r["entry_date"] for r in rows)),
 "exit_price_filled": sum(1 for r in rows if r["exit_price"]),
 "closed": sum(1 for r in rows if r["status"]=="closed"),
 "line": dict(Counter(r["line"] for r in rows)),
 "slot_rows": len(slot),
 "slot_selected": sum(1 for r in slot if r["slot_selected"]=="1"),
 "slot_status": dict(Counter(r["status"] for r in slot)),
 "latest_input_mtime_utc": datetime.datetime.fromtimestamp(latest[0][0],datetime.timezone.utc).isoformat(),
 "latest_input_file": latest[0][1].split("hidden_files/")[-1],
 "formal_pass": 0,
 "next_gate": "2026-12-24 20:30 632 preview"
}, ensure_ascii=False, indent=2))
