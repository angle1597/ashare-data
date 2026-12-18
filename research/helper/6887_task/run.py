# 6887 12-18大涨池开盘跳空实查 — descriptive only, no orders, formal_pass=0
import pandas as pd
f='/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
df=pd.read_csv(f,dtype={'code':str},parse_dates=['date'],usecols=['date','code','open','close','prev_close','isST'])
d=df[df.date=='2026-12-18'].copy(); d['ret']=d.close/d.prev_close-1; d['gap']=d.open/d.prev_close-1
print('rows',len(d),'isST_missing',int(d.isST.isna().sum()))
codes=['000566','000572','000635','000955','002119','002163','002320','002617','002682','002693','002696','600396','603069','603163','603668','605188']
w=d[d.code.isin(codes)].sort_values('code')
up=d[d.ret>=0.098]; dn=d[d.ret<=-0.098]
g=up.gap; print('up',len(up),'gap_med',round(float(g.median()),4),'min',round(float(g.min()),4),'max',round(float(g.max()),4),'neg',int((g<0).sum()),'ge3',int((g>=0.03).sum()),'ge5',int((g>=0.05).sum()))
print('formal_pass=0')
