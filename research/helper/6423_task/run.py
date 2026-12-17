import gzip,csv,pathlib,hashlib
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print("input",p); print("asof 2026-12-18 06:17 Asia/Shanghai")
dates={}; gap={}
with gzip.open(p,"rt") as f:
 for r in csv.DictReader(f):
  if r["date"]>="2026-12-08":
   dates[r["date"]]=dates.get(r["date"],0)+1
   if r["isST"].strip()=="": gap[r["date"]]=gap.get(r["date"],0)+1
for d in sorted(dates): print(d,"rows",dates[d],"isST_gap",gap.get(d,0))
has1218="2026-12-18" in dates
total_gap=sum(v for k,v in gap.items() if k>="2026-12-09")
print("max_date",max(dates),"has_2026-12-18",has1218,"total_gap_from_1209",total_gap)
BOOKS=[("62","/home/hatch/workspace/5611_task/paper_ledger.csv","计入纸面计数","日期"),("632","/home/hatch/workspace/5631_task/paper_ledger_632.csv","counted_in_paper","signal_date")]
ledger_has1218={}
for name,path,col,dc in BOOKS:
 pp=pathlib.Path(path); rows=list(csv.DictReader(pp.open(encoding="utf-8-sig",newline="")))
 ds=[r.get(dc,"") for r in rows]; counted=sum(int(float((r.get(col) or "0").strip() or 0)) for r in rows)
 ledger_has1218[name]="2026-12-18" in ds
 print(name,"rows",len(rows),"dates",ds,"counted",counted,"paper",f"{counted}/30","has_1218",ledger_has1218[name],"sha256",hashlib.sha256(pp.read_bytes()).hexdigest())
if not has1218 and not any(ledger_has1218.values()):
 print(f"verdict: 2026-12-18 daily not on disk at 2026-12-18 06:17+, isST gap {total_gap} rows from 2026-12-09, ledgers no 12-18 HOLD row yet due, HOLD 0/30, no backfill")
else:
 print(f"verdict: has_2026-12-18={has1218} ledger_has_1218={ledger_has1218} isST_gap_from_1209={total_gap}, HOLD check required, no backfill")
print("formal_pass=0")
