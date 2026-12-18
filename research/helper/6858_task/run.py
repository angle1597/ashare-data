# 6858 W4观察16只二十日涨幅逐只实查 — descriptive only, no orders
import pandas as pd
f='/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
df=pd.read_csv(f,dtype={'code':str},parse_dates=['date']).sort_values(['code','date'])
g=df.groupby('code'); df['ret']=df.close/df.prev_close-1
df['ret20']=df.close/g.close.shift(20)-1; df['ret60']=df.close/g.close.shift(60)-1
d=df[df.date=='2026-12-18']
print('rows',len(d),'isST_missing',int(d.isST.isna().sum()),'amount_missing',int(d.amount.isna().sum()))
up=d[d.ret>=0.098]; dn=d[d.ret<=-0.098]
print('up',len(up),'ret60_med',round(up.ret60.median(),6),'ge30',int((up.ret60>=0.3).sum()),'le_20',int((up.ret60<=-0.2).sum()))
print('down',len(dn),'ret60_med',round(dn.ret60.median(),6),'le_20',int((dn.ret60<=-0.2).sum()))
codes=['000566','000572','000635','000955','002119','002163','002320','002617','002682','002693','002696','600396','603069','603163','603668','605188']
w=d[d.code.isin(codes)].sort_values('code'); print('w4 ret20',[(c,round(float(x),6)) for c,x in zip(w.code,w.ret20)],'med',round(w.ret20.median(),6))
print('formal_pass=0')
