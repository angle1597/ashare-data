import os
d=os.path.expanduser("~/workspace/data-3y")
for f in ["gap_20261218.csv","gap_20261218_done.txt","gap_20261218_failures.txt"]:
    p=os.path.join(d,f); print(f,"lines",sum(1 for _ in open(p)) if os.path.exists(p) else "MISSING")
main=os.path.join(d,"ashare_mainboard_daily_20231212_20261211.csv.gz")
import datetime
print("main_mtime_cst",datetime.datetime.fromtimestamp(os.path.getmtime(main),datetime.timezone(datetime.timedelta(hours=8))).isoformat(),"size",os.path.getsize(main))
man=open(os.path.join(d,"manifest.md")).read()
print("manifest_has_2026-12-18_record","增量记录 2026-12-18" in man)
print("bak_20261217_exists",os.path.exists(main+".bak-20261217"))
log=os.path.expanduser("~/workspace/goals/goal/hidden_files/daily-increment-2026-12-18.log")
print("log_tail",open(log).read().strip().splitlines()[-1] if os.path.exists(log) else "MISSING")
print("formal_pass=0")
