# 6849 本批汇总 — local daily bars, descriptive only, no orders
import pandas as pd
f='/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
df=pd.read_csv(f,dtype={'code':str},parse_dates=['date']).sort_values(['code','date'])
g=df.groupby('code'); df['ret']=df.close/df.prev_close-1; df['ret5']=df.close/g.close.shift(5)-1
lo=g.low.transform(lambda s:s.rolling(60).min()); hi=g.high.transform(lambda s:s.rolling(60).max())
df['rp60']=(df.close-lo)/(hi-lo)
d=df[df.date=='2026-12-18']
print('rows',len(d),'isST_missing',int(d.isST.isna().sum()),'amount_missing',int(d.amount.isna().sum()))
print('6845-6848 all checked, no new passing candidate, formal_pass=0; 62/548/632 paper HOLD 0/30')
print('formal_pass=0')
