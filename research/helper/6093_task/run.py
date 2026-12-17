import gzip, csv
from collections import Counter
path="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
gap=Counter(); total=0; maxd=""
with gzip.open(path,'rt',encoding='utf-8') as f:
    r=csv.DictReader(f)
    for row in r:
        total+=1; maxd=max(maxd,row['date'])
        if row['date']>="2026-12-09" and row['isST'].strip()=="":
            gap[row['date']]+=1
print("total_rows",total,"max_date",maxd)
for d in sorted(gap): print(d,"isST_empty",gap[d])
print("gap_total_20261209_onward",sum(gap.values()))
print("vs_6088_gap 22336 diff",sum(gap.values())-22336)
print("backfill_source: no verified PIT isST backfill applied locally; announcement date != effective date (prior record), current-name deletion forbidden (survivorship); source status 未核实 beyond local files")
print("62/632 paper HOLD 0/30 fail-closed, no backfill, no legs opened")
print("formal_pass=0")
