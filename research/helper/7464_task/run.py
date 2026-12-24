import csv, hashlib, os, re, datetime
base = os.path.expanduser('~/workspace/goals/goal-4/hidden_files')
todo = os.path.join(base, 'helper-20261224-1747/HELPER_TODO.md')
ledger = os.path.join(base, 'paper-formal/formal_ledger.csv')
lines = open(todo, encoding='utf-8', errors='replace').read().splitlines()
unchecked = [int(re.match(r'^(\d+)\.', l).group(1)) for l in lines if re.match(r'^\d+\.\s', l) and '✅' not in l]
maxnum = max(int(re.match(r'^(\d+)\.', l).group(1)) for l in lines if re.match(r'^\d+\.', l))
data = open(ledger, 'rb').read()
rows = list(csv.DictReader(open(ledger, encoding='utf-8')))
print(f"todo_max_numbered={maxnum}")
print(f"unchecked_numbered={len(unchecked)} {unchecked}")
print(f"ledger_rows={len(rows)} sha256_prefix={hashlib.sha256(data).hexdigest()[:8]}")
print(f"pending_entry={sum(r['status']=='pending_entry' for r in rows)} entry_price_blank={sum(not r['entry_price'] for r in rows)}")
print(f"signal_dates={sorted(set(r['signal_date'] for r in rows))} closed={sum(bool(r['net_ret']) for r in rows)}")
for d in ('paper-formal', 'disclosure-wiring'):
    newest = max(os.path.getmtime(os.path.join(base, d, f)) for f in os.listdir(os.path.join(base, d)) if os.path.isfile(os.path.join(base, d, f)))
    print(d, 'newest_mtime_utc=', datetime.datetime.utcfromtimestamp(newest).strftime('%Y-%m-%d %H:%M'))
print("formal_pass=0 (no closed legs, no return to judge)")
