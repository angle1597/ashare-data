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
log=open(f"{base}/paper-append-log.md",encoding='utf-8').read()
seg=log.split("## 2026-12-24 09:10 632 preopen confirm")[-1] if "## 2026-12-24 09:10 632 preopen confirm" in log else ""
print("preopen_0910_logged",bool(seg))
for k in ("mode=preopen apply=True exit=0","candidates rows=0","No formal new leg","No 403/429"):
    print(k, k in seg)
cut=datetime.datetime(2026,12,24,9,7,tzinfo=ZoneInfo("Asia/Shanghai")).timestamp()
new=[p.replace(base+'/','') for d in ('paper-formal','disclosure-wiring') for p in glob.glob(f"{base}/{d}/**",recursive=True) if os.path.isfile(p) and os.path.getmtime(p)>cut]
print("new_ledger_files_since_0907_cst",new)
print("formal_pass=0")
