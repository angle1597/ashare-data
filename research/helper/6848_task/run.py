# 6848 W4观察16只rp60逐只实查 — local daily bars, descriptive only, no orders
import pandas as pd
f='/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
df=pd.read_csv(f,dtype={'code':str},parse_dates=['date']).sort_values(['code','date'])
g=df.groupby('code'); df['ret']=df.close/df.prev_close-1; df['ret5']=df.close/g.close.shift(5)-1
lo=g.low.transform(lambda s:s.rolling(60).min()); hi=g.high.transform(lambda s:s.rolling(60).max())
df['rp60']=(df.close-lo)/(hi-lo)
d=df[df.date=='2026-12-18']
print('rows',len(d),'isST_missing',int(d.isST.isna().sum()),'amount_missing',int(d.amount.isna().sum()))
codes=['000566', '000572', '000635', '000955', '002119', '002163', '002320', '002617', '002682', '002693', '002696', '600396', '603069', '603163', '603668', '605188']; p=d[d.code.isin(codes)].sort_values('code'); print(p[['code','rp60']].to_string(index=False)); print('rp60_med',round(p.rp60.median(),4),'le0.5',int((p.rp60<=0.5).sum()))
print('formal_pass=0')
