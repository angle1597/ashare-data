import csv, collections, hashlib, pathlib, glob
home=pathlib.Path.home()
led=home/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(led)))
print("ledger_rows",len(rows))
print("columns",list(rows[0].keys()) if rows else [])
print("status",dict(collections.Counter(r["status"] for r in rows)))
print("line",dict(collections.Counter(r["line"] for r in rows)))
print("entry_price_blank",sum(1 for r in rows if not r["entry_price"]))
print("signal_dates",sorted(set(r["signal_date"] for r in rows)))
print("ledger_sha256",hashlib.sha256(led.read_bytes()).hexdigest())
for k in rows[0]:
    print(k, dict(collections.Counter(r[k] for r in rows).most_common(5)))
shadow=home/"workspace/goals/goal-4/hidden_files/paper-shadow/shadow_ledger.csv"
print("shadow_rows",sum(1 for _ in open(shadow))-1)
crons=glob.glob(str(home/"workspace/goals/goal-4/crons/**/*.md"),recursive=True)
print("cron_files",len(crons))
print("cron_632",[c for c in crons if "632" in c])
writer=glob.glob(str(home/"workspace/goals/goal-4/crons/weekly/daily-gap-fill*"))[0]
txt=open(writer).read()
print("writer",writer)
print("writer_settle_hits",sum(txt.count(k) for k in ("settle","--apply","slot62")))
print("formal_pass=0")
