import csv, collections, hashlib, pathlib, glob, os, datetime
home=pathlib.Path.home()
led=home/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(led)))
print("ledger_rows",len(rows))
print("status",dict(collections.Counter(r["status"] for r in rows)))
print("line",dict(collections.Counter(r["line"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"]))
print("signal_dates",sorted(set(r["signal_date"] for r in rows)))
print("ledger_sha256",hashlib.sha256(led.read_bytes()).hexdigest())
shadow=home/"workspace/goals/goal-4/hidden_files/paper-shadow/shadow_ledger.csv"
print("shadow_rows",sum(1 for _ in open(shadow))-1)
crons=glob.glob(str(home/"workspace/goals/goal-4/crons/**/*.md"),recursive=True)
print("cron_files",len(crons))
print("cron_632",[c for c in crons if "632" in c])
writer=glob.glob(str(home/"workspace/goals/goal-4/crons/weekly/daily-gap-fill*"))[0]
txt=open(writer).read()
print("writer_settle_hits",sum(txt.count(k) for k in ("settle","--apply","slot62")))
# 20:30 evening步证据:20:27后paper/disclosure目录有无新文件
cutoff=datetime.datetime(2026,12,23,20,27).timestamp()
new=[]
for d in ("paper-formal","paper-shadow","disclosure-wiring"):
    for p in (home/"workspace/goals/goal-4/hidden_files"/d).rglob("*"):
        if p.is_file() and p.stat().st_mtime>cutoff:
            new.append(str(p))
print("files_after_2027",new)
print("formal_pass=0")
