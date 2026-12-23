import csv,glob,os,hashlib
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo
root=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
rows=list(csv.DictReader(open(f"{root}/paper-formal/formal_ledger.csv")))
print("formal",len(rows),Counter(r["line"] for r in rows),Counter(r["status"] for r in rows),"entry_blank",sum(not r["entry_price"] for r in rows))
print("548",len(list(csv.DictReader(open(f"{root}/paper-548/ledger.csv")))))
print("shadow",len(list(csv.DictReader(open(f"{root}/paper-shadow/shadow_ledger.csv")))))
crons=[f for f in glob.glob(os.path.expanduser("~/workspace/goals/goal-4/crons/**/*"),recursive=True) if os.path.isfile(f)]
print("cron_files",len(crons),"632_crons",[os.path.basename(f) for f in crons if "632" in os.path.basename(f)])
for f in [f for f in crons if "daily-gap-fill-paper-append" in f]:
    t=open(f).read()
    print("writer",os.path.basename(f),"settle",("settle" in t),"apply",("--apply" in t),"slot62",("slot62" in t),"sha256",hashlib.sha256(t.encode()).hexdigest()[:12])
cut=datetime(2026,12,24,0,17,tzinfo=ZoneInfo("Asia/Shanghai")).timestamp()
new=[f for pat in ("paper*/**","disclosure-wiring/**") for f in glob.glob(f"{root}/{pat}",recursive=True) if os.path.isfile(f) and os.path.getmtime(f)>cut]
print("new_after_0017_cst",new)
print("next_gates 2026-12-24 09:10(632未排)/17:40/V7粘贴 未到")
print("formal_pass=0")
