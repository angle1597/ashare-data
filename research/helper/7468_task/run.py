import pathlib, hashlib, csv, json, re
root=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
ledger=root/"paper-formal/formal_ledger.csv"
data=ledger.read_bytes()
rows=list(csv.DictReader(data.decode('utf-8-sig').splitlines()))
from collections import Counter
print(json.dumps({
 "ledger_sha256_prefix": hashlib.sha256(data).hexdigest()[:8],
 "rows": len(rows),
 "status": dict(Counter(r["status"] for r in rows)),
 "signal_dates": sorted(set(r["signal_date"] for r in rows)),
 "entry_price_blank": sum(1 for r in rows if not r["entry_price"]),
 "closed": sum(1 for r in rows if r["status"] not in ("pending_entry",)),
 "line": dict(Counter(r["line"] for r in rows)),
}, ensure_ascii=False, indent=2))
for d in ["paper-formal","disclosure-wiring"]:
    files=sorted([x for x in (root/d).rglob("*") if x.is_file()], key=lambda x:x.stat().st_mtime, reverse=True)
    if files:
        import datetime
        print(d, "latest", files[0].name, datetime.datetime.fromtimestamp(files[0].stat().st_mtime).isoformat())
