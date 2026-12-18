from pathlib import Path
import csv, gzip
root=Path.home()/"workspace"
led=root/"5611_task/paper_ledger.csv"
rows=list(csv.DictReader(led.open(encoding="utf-8")))
for r in rows: print(r["日期"],r["状态"],"counted",r["计入纸面计数"],"code",r["代码"] or "-")
hold=[r for r in rows if r["日期"]>="2026-12-14"]
print("ledger_rows_from_1214",len(hold),"counted_sum",sum(int(r["计入纸面计数"]) for r in rows))
p=root/"data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
gap=0; maxd=""
with gzip.open(p,"rt") as f:
    for r in csv.DictReader(f):
        maxd=max(maxd,r["date"])
        if r["date"]>="2026-12-09" and r["isST"]=="": gap+=1
print("daily_max_date",maxd,"isST_gap_from_1209",gap)
print("window 2026-12-14..~2027-03-14 (3 months); elapsed trading days on disk 12-14,15,16,17 =4, 12-18 in progress no daily row")
print("candidate_count unverified (isST/amount gap, HOLD rows blank, not backfilled); exhaustion_ratio unverified (HOLD day != exhausted day)")
print("verdict: 99项62纸面0计入,候选数/枯竭占比因isST缺口不可判,未满3个月只报进度不改规则")
print("formal_pass=0")
