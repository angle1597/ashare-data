import csv, hashlib, pathlib
from collections import Counter
base=pathlib.Path.home()/"workspace/goals/goal-4"
led=base/"hidden_files/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(led)))
man=base/"hidden_files/helper-0637-1223/7286_task/slot_manifest.csv"
mr=list(csv.DictReader(open(man)))
cron=list((base/"crons").rglob("*daily-gap*"))[0]; t=cron.read_text(errors="ignore")
cron_files=list((base/"crons").rglob("*")); cron_files=[p for p in cron_files if p.is_file()]
checks=[
 ("账本33行全pending_entry", len(rows)==33 and Counter(r["status"] for r in rows)=={"pending_entry":33}),
 ("入场价全空白未填", all(r["entry_price"]=="" for r in rows)),
 ("账本sha未变64e8619729c12ea0", hashlib.sha256(led.read_bytes()).hexdigest().startswith("64e8619729c12ea0")),
 ("manifest候选33入选16distinct13闭合0", len(mr)==33 and sum(r["slot_selected"]=="1" for r in mr)==16 and len({r["code"] for r in mr if r["slot_selected"]=="1"})==13),
 ("17:40写者无settle/--apply/slot62(V7未粘)", "settle" not in t and "--apply" not in t and "slot62" not in t.lower()),
 ("goal-4 cron33文件无632独立定时", len(cron_files)==33),
]
for n,ok in checks: print(("PASS " if ok else "FAIL ")+n)
print(f"TOTAL {sum(ok for _,ok in checks)}/{len(checks)}")
print("formal_pass=0")
