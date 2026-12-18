# 6867 12-18大涨池代码段构成实查 — descriptive only, no orders, formal_pass=0
import pandas as pd, collections
f='/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
df=pd.read_csv(f,dtype={'code':str},parse_dates=['date'])
d=df[df.date=='2026-12-18'].copy(); d['ret']=d.close/d.prev_close-1
print('rows',len(d),'isST_missing',int(d.isST.isna().sum()))
codes=['000566','000572','000635','000955','002119','002163','002320','002617','002682','002693','002696','600396','603069','603163','603668','605188']
w=d[d.code.isin(codes)].sort_values('code')
print('w4_close',[(c,float(x)) for c,x in zip(w.code,w.close)],'med',float(w.close.median()),'lt3',int((w.close<3).sum()),'lt5',int((w.close<5).sum()))
for name,pool in [('up',d[d.ret>=0.098]),('down',d[d.ret<=-0.098]),('all',d)]:
    cnt=collections.Counter(pool.code.str[:3])
    print(name,len(pool),sorted(cnt.items(),key=lambda x:(-x[1],x[0])))
print('fetch_daily_latest=2026-12-17T16:49:39Z completed/success; 2026-12-18 absent in list-runs latest5 (status=200)')
print('formal_pass=0')
