import pathlib, hashlib, csv, json, datetime
from collections import Counter
home=pathlib.Path.home()
root=home/"workspace/goals/goal-4/hidden_files"
ledger=root/"paper-formal/formal_ledger.csv"
data=ledger.read_bytes()
rows=list(csv.DictReader(data.decode('utf-8-sig').splitlines()))
print(json.dumps({
 "ledger_sha256_prefix": hashlib.sha256(data).hexdigest()[:8],
 "rows": len(rows),
 "status": dict(Counter(r["status"] for r in rows)),
 "signal_dates": sorted(set(r["signal_date"] for r in rows)),
 "entry_price_blank": sum(1 for r in rows if not r["entry_price"]),
 "closed": sum(1 for r in rows if r["status"]!="pending_entry"),
 "line": dict(Counter(r["line"] for r in rows)),
}, ensure_ascii=False, indent=2))
for d in ["paper-formal","disclosure-wiring"]:
    files=sorted([x for x in (root/d).rglob("*") if x.is_file()], key=lambda x:x.stat().st_mtime, reverse=True)
    if files:
        print(d,"latest",files[0].name,datetime.datetime.fromtimestamp(files[0].stat().st_mtime,datetime.timezone.utc).isoformat())
# 17:40 chain progress evidence: tencent gapfill + daily manifest
tf=home/"workspace/data-3y/gapfill_work/tencent_20261224_done.txt"
if tf.exists():
    print("tencent_20261224_done_lines",len(tf.read_text().splitlines()),
          "mtime_utc",datetime.datetime.fromtimestamp(tf.stat().st_mtime,datetime.timezone.utc).isoformat())
man=(home/"workspace/data-3y/manifest.md").read_text()
print("manifest_has_2026-12-24_increment","增量记录 2026-12-24" in man)
