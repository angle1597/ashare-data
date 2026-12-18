# 6847 12-18大跌池五日涨幅实查 — local daily bars, descriptive only, no orders
import pandas as pd
f='/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
df=pd.read_csv(f,dtype={'code':str},parse_dates=['date']).sort_values(['code','date'])
g=df.groupby('code'); df['ret']=df.close/df.prev_close-1; df['ret5']=df.close/g.close.shift(5)-1
lo=g.low.transform(lambda s:s.rolling(60).min()); hi=g.high.transform(lambda s:s.rolling(60).max())
df['rp60']=(df.close-lo)/(hi-lo)
d=df[df.date=='2026-12-18']
print('rows',len(d),'isST_missing',int(d.isST.isna().sum()),'amount_missing',int(d.amount.isna().sum()))
p=d[d.ret<=-0.098]; r=d[~d.code.isin(p.code)]; print('down n',len(p),'ret5_med',round(p.ret5.median(),6),'le-20',int((p.ret5<=-0.2).sum()),'rest_med',round(r.ret5.median(),6))
print('formal_pass=0')
