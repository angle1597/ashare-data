import csv, hashlib, os, re
todo = os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-1737-1224/HELPER_TODO.md')
ledger = os.path.expanduser('~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv')
lines = open(todo, encoding='utf-8', errors='replace').read().splitlines()
unchecked = [l for l in lines if re.match(r'^\d+\.\s', l) and '✅' not in l]
maxnum = max(int(re.match(r'^(\d+)\.', l).group(1)) for l in lines if re.match(r'^\d+\.', l))
data = open(ledger, 'rb').read()
rows = list(csv.DictReader(open(ledger, encoding='utf-8')))
print(f"todo_max_numbered={maxnum}")
print(f"unchecked_numbered={len(unchecked)}")
print(f"ledger_rows={len(rows)} sha256_prefix={hashlib.sha256(data).hexdigest()[:8]}")
print(f"pending_entry={sum(r['status']=='pending_entry' for r in rows)} entry_price_blank={sum(not r['entry_price'] for r in rows)}")
print(f"signal_dates={sorted(set(r['signal_date'] for r in rows))} closed={sum(bool(r['net_ret']) for r in rows)}")
print("formal_pass=0 (no closed legs, no return to judge)")
