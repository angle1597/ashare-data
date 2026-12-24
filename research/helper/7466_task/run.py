import csv, hashlib, os, re, collections
todo='HELPER_TODO.md'
ledger=os.path.expanduser('~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv')
lines=open(todo,encoding='utf-8').read().splitlines()
unchecked=[int(m.group(1)) for l in lines if (m:=re.match(r'^(\d+)\.\s',l)) and '✅' not in l]
print('unchecked',len(unchecked),unchecked)
print('last_numbered',max(int(m.group(1)) for l in lines if (m:=re.match(r'^(\d+)\.\s',l))))
data=open(ledger,'rb').read()
print('ledger_sha256',hashlib.sha256(data).hexdigest())
rows=list(csv.DictReader(data.decode('utf-8-sig').splitlines()))
print('ledger_rows',len(rows))
print('status',dict(collections.Counter(r['status'] for r in rows)))
print('line',dict(collections.Counter(r['line'] for r in rows)))
print('signal_dates',dict(sorted(collections.Counter(r['signal_date'] for r in rows).items())))
print('entry_price_blank',sum(not r['entry_price'].strip() for r in rows))
print('closed',sum(r['status']=='closed' for r in rows))
print('formal_pass=0')
