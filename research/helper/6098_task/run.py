import pandas as pd
nulls={};tot=0
for ch in pd.read_csv('/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz',usecols=['date','isST'],chunksize=400000):
 tot+=len(ch)
 for k,v in ch[ch.isST.isna()].groupby('date').size().items(): nulls[k]=nulls.get(k,0)+int(v)
print('rows',tot,'isST_null',sum(nulls.values()),sorted(nulls.items()))
print('verdict=HOLD_no_backfill')
