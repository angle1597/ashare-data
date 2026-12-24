import pathlib, hashlib, csv, json, datetime
from collections import Counter
home=pathlib.Path.home()
root=home/"workspace/goals/goal-4/hidden_files"
ledger=root/"paper-formal/formal_ledger.csv"
data=ledger.read_bytes()
rows=list(csv.DictReader(data.decode('utf-8-sig').splitlines()))
slot=list(csv.DictReader((root/"paper-formal/slot_manifest.csv").read_text(encoding='utf-8-sig').splitlines()))
print(json.dumps({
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
}, ensure_ascii=False, indent=2))
log=(root/"paper-append-log.md").read_text(encoding='utf-8')
print("append_log_2026-12-24_settle_line_present", "settle: 第一遍entry_filled_now=50" in log)
print("append_log_burst_day_present", "候选27>20爆发日" in log)
