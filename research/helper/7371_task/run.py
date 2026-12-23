import csv,glob,os,time
from collections import Counter
root=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
rows=list(csv.DictReader(open(f"{root}/paper-formal/formal_ledger.csv")))
print("formal",len(rows),Counter(r["line"] for r in rows),Counter(r["status"] for r in rows),"entry_blank",sum(not r["entry_price"] for r in rows))
print("548",len(list(csv.DictReader(open(f"{root}/paper-548/ledger.csv")))))
print("shadow",len(list(csv.DictReader(open(f"{root}/paper-shadow/shadow_ledger.csv")))))
crons=[f for f in glob.glob(os.path.expanduser("~/workspace/goals/goal-4/crons/**/*"),recursive=True) if os.path.isfile(f)]
print("cron_files",len(crons),"632_crons",[f for f in crons if "632" in os.path.basename(f)])
cut=time.mktime(time.strptime("2026-12-23 23:47","%Y-%m-%d %H:%M"))
new=[f for pat in ("paper*/**","disclosure-wiring/**") for f in glob.glob(f"{root}/{pat}",recursive=True) if os.path.isfile(f) and os.path.getmtime(f)>cut]
print("new_after_2347",new)
print("formal_pass=0")
