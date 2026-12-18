# 6886 W4观察16只开盘跳空逐只实查 — descriptive only, no orders, formal_pass=0
import pandas as pd
f='/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
df=pd.read_csv(f,dtype={'code':str},parse_dates=['date'],usecols=['date','code','open','close','prev_close','isST'])
d=df[df.date=='2026-12-18'].copy(); d['ret']=d.close/d.prev_close-1; d['gap']=d.open/d.prev_close-1
print('rows',len(d),'isST_missing',int(d.isST.isna().sum()))
codes=['000566','000572','000635','000955','002119','002163','002320','002617','002682','002693','002696','600396','603069','603163','603668','605188']
w=d[d.code.isin(codes)].sort_values('code')
up=d[d.ret>=0.098]; dn=d[d.ret<=-0.098]
for _,r in w.iterrows(): print(r.code, round(float(r.open),3), round(float(r.prev_close),3), f"{r.gap*100:+.2f}%")
print('w4_gap_med',round(float(w.gap.median()),4))
print('formal_pass=0')
