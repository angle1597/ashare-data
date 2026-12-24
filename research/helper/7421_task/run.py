import csv, collections, os, glob, datetime, hashlib
from zoneinfo import ZoneInfo
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
ledger=f"{base}/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(ledger,encoding='utf-8-sig')))
print("formal_rows",len(rows))
print("status",dict(collections.Counter(r['status'] for r in rows)))
print("line",dict(collections.Counter(r['line'] for r in rows)))
print("signal_dates",dict(sorted(collections.Counter(r['signal_date'] for r in rows).items())))
print("entry_price_blank",sum(1 for r in rows if not r['entry_price']),"exit_blank",sum(1 for r in rows if not r['exit_date']),"net_ret_blank",sum(1 for r in rows if not r['net_ret']))
print("ledger_sha256",hashlib.sha256(open(ledger,'rb').read()).hexdigest())
print("shadow_rows",sum(1 for _ in open(f"{base}/paper-shadow/shadow_ledger.csv",encoding='utf-8-sig'))-1)
crons=glob.glob(os.path.expanduser("~/workspace/goals/goal-4/crons/**/*.md"),recursive=True)
print("cron_files",len(crons))
w=[c for c in crons if 'daily-gap-fill-paper-append' in c][0]
t=open(w,encoding='utf-8').read()
print("writer_settle",t.count('settle'),"apply",t.count('--apply'),"slot62",t.count('slot62'))
print("cron_632",sorted(os.path.basename(c) for c in crons if 'disclosure-632' in c))
print("cron_1830",[os.path.basename(c) for c in crons if '1830' in c])
cut=datetime.datetime(2026,12,24,8,57,tzinfo=ZoneInfo("Asia/Shanghai")).timestamp()
new=[p for d in ('paper-formal','disclosure-wiring') for p in glob.glob(f"{base}/{d}/**",recursive=True) if os.path.isfile(p) and os.path.getmtime(p)>cut]
print("new_files_since_0857_cst",new)
print("formal_pass=0")
