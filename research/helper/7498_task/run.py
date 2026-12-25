import csv, hashlib, os, datetime
base = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
ledger = os.path.join(base, "paper-formal/formal_ledger.csv")
data = open(ledger, "rb").read()
rows = list(csv.DictReader(open(ledger, encoding="utf-8")))
slots = list(csv.DictReader(open(os.path.join(base, "paper-formal/slot_manifest.csv"), encoding="utf-8")))
cut = datetime.datetime(2026, 12, 25, 4, 58, tzinfo=datetime.timezone.utc).timestamp()  # 12:58 CST
new = {}
for d in ("paper-formal", "disclosure-wiring"):
    root = os.path.join(base, d)
    new[d] = [os.path.join(r, f) for r, _, fs in os.walk(root) for f in fs if os.path.getmtime(os.path.join(r, f)) > cut]
print(f"ledger_rows={len(rows)} open={sum(r['status']=='open' for r in rows)} entry_blank={sum(not r['entry_price'] for r in rows)} signal_days={len(set(r['signal_date'] for r in rows))}")
print(f"selected_slots={sum(r['slot_selected']=='1' for r in slots)} sha256_prefix={hashlib.sha256(data).hexdigest()[:8]}")
print(f"new_since_2026-12-25_12:58_CST paper-formal={len(new['paper-formal'])} disclosure-wiring={len(new['disclosure-wiring'])}")
print("formal_pass=0")
