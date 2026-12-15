import gzip, csv, statistics, datetime
DATA="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
def load_tail():
    rows=[]
    with gzip.open(DATA,'rt') as f:
        for row in csv.DictReader(f):
            if row['date']>='2026-11-20': rows.append(row)
    return rows

rows=load_tail(); dates=sorted(set(x['date'] for x in rows))
latest=[x for x in rows if x['date']==dates[-1]]
blank=sum(1 for x in latest if x['isST']=='')
print(f"latest_date={dates[-1]} rows={len(latest)} isST_blank={blank}")
print("paper_legs=0/30 new_legs=0 shadow_records=0 (62 signal blocked by isST fail-closed, see 4596)")
print("slippage_kill_rule=median_one_sided>0.15%_downgrade judge_after>=30_legs status=NOT_TRIGGERED_NO_DATA")
print("HOLD no_new_legs formal_pass=0 trial_count=0")
