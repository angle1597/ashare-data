import gzip, csv, statistics, datetime
DATA="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
def load_tail():
    rows=[]
    with gzip.open(DATA,'rt') as f:
        for row in csv.DictReader(f):
            if row['date']>='2026-11-20': rows.append(row)
    return rows

rows=load_tail(); dates=sorted(set(x['date'] for x in rows))
gap={}
for d in dates:
    day=[x for x in rows if x['date']==d]
    blank=sum(1 for x in day if x['isST']=='')
    if blank: gap[d]=(len(day),blank)
total=sum(v[1] for v in gap.values())
print(f"latest_date={dates[-1]}")
print(f"isST_gap_days={sorted(gap)}")
print(f"isST_gap_rows={total} detail={gap}")
print(f"today_isST_known={gap[dates[-1]][0]-gap[dates[-1]][1]}/{gap[dates[-1]][0]}")
print("gates_pass=1/5 (only data-presence of OHLC; point-in-time isST missing => fail-closed)")
print("paper_legs=0/30 HOLD no_backfill formal_pass=0 trial_count=0")
