# 7448 门核验: 只读核账本与新文件,不改账不入账
import csv,hashlib,pathlib,datetime
base=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
ledger=base/"paper-formal/formal_ledger.csv"
b=ledger.read_bytes()
rows=list(csv.DictReader(b.decode('utf-8-sig').splitlines()))
print(f"ledger_rows={len(rows)} sha256_8={hashlib.sha256(b).hexdigest()[:8]}")
print(f"status_pending_entry={sum(r['status']=='pending_entry' for r in rows)} entry_price_blank={sum(not r['entry_price'] for r in rows)} closed={sum(bool(r['net_ret']) for r in rows)}")
print(f"signal_dates={sorted(set(r['signal_date'] for r in rows))} lines={sorted(set(r['line'] for r in rows))}")
cut=datetime.datetime(2026,12,24,14,47,tzinfo=datetime.timezone(datetime.timedelta(hours=8))).timestamp()
for d in ["paper-formal","disclosure-wiring"]:
    new=[str(p) for p in (base/d).rglob("*") if p.is_file() and p.stat().st_mtime>cut]
    print(f"new_after_1447cst_{d}={len(new)} {new}")
print("formal_pass=0 next_gate=2026-12-24 17:40 settlement first-run")
