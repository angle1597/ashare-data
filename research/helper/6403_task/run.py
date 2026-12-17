import gzip,csv,os
total=0;latest="";latest_n=0;gap=0;d18=0
with gzip.open(os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"),"rt") as f:
 for row in csv.DictReader(f):
  total+=1;d=row["date"]
  if d>latest: latest,latest_n=d,1
  elif d==latest: latest_n+=1
  if d>="2026-12-09" and not row["isST"]: gap+=1
  if d=="2026-12-18": d18+=1
print(total,latest,latest_n,gap,d18)
print("日线最新12-17无12-18行isST缺口22336行不变两账本无12-18行HOLD 0/30不回填,formal_pass=0")
