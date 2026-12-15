import gzip, csv, statistics, datetime
DATA="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
def load_tail():
    rows=[]
    with gzip.open(DATA,'rt') as f:
        for row in csv.DictReader(f):
            if row['date']>='2026-11-20': rows.append(row)
    return rows

rows=load_tail(); dates=sorted(set(x['date'] for x in rows))
latest,base=dates[-1],dates[-11]
b={x['code']:x for x in rows if x['date']==base}
g=[]
for x in rows:
    if x['date']==latest and x['code'] in b:
        try: c=float(x['close']); bc=float(b[x['code']]['close'])
        except: continue
        if bc>0 and c>=3: g.append((c/bc-1,x['code']))
g.sort(reverse=True)
print(f"latest={latest} base10={base} pool_price_ge3={len(g)} note=isST_missing_recent_ST_filter_unverified")
print(f"top1={g[0][1]} gain10={g[0][0]:.4f} top20_threshold={g[19][0]:.4f} top20_median={statistics.median([x[0] for x in g[:20]]):.4f}")
print("top20="+",".join(f"{c}:{v:.4f}" for v,c in g[:20]))
print("H1_H4_out_of_sample_judgeable=0/4 same_day_consistency_not_validation chase=0 formal_pass=0 trial_count=0")
