import csv, hashlib, os, collections
base=os.path.expanduser('~/workspace/goals/goal-4/hidden_files')
led=f'{base}/paper-formal/formal_ledger.csv'
rows=list(csv.DictReader(open(led)))
slots=list(csv.DictReader(open(f'{base}/paper-formal/slot_manifest.csv')))
print('ledger_rows',len(rows))
print('status',dict(collections.Counter(r['status'] for r in rows)))
print('lines',dict(collections.Counter(r['line'] for r in rows)))
print('blank_entry_price',sum(1 for r in rows if not r['entry_price']))
print('signal_days',sorted(set(r['signal_date'] for r in rows)))
print('slot_selected',sum(1 for r in slots if r['slot_selected']=='1'))
print('ledger_sha256',hashlib.sha256(open(led,'rb').read()).hexdigest())
for d in ('paper-formal','disclosure-wiring'):
    newest=max((os.path.getmtime(os.path.join(r,f)) for r,_,fs in os.walk(f'{base}/{d}') for f in fs),default=0)
    print(d,'newest_mtime_utc_epoch',int(newest))
