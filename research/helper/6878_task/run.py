# 6878 12-18大跌池601/001/605/003代码段缺席实查 — descriptive only, no orders, formal_pass=0
import pandas as pd, collections
f='/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
df=pd.read_csv(f,dtype={'code':str},parse_dates=['date'],usecols=['date','code','open','close','prev_close','isST'])
d=df[df.date=='2026-12-18'].copy(); d['ret']=d.close/d.prev_close-1; d['gap']=d.open/d.prev_close-1
print('rows',len(d),'isST_missing',int(d.isST.isna().sum()))
codes=['000566','000572','000635','000955','002119','002163','002320','002617','002682','002693','002696','600396','603069','603163','603668','605188']
w=d[d.code.isin(codes)].sort_values('code')
print('w4_lt5',[(c,float(x)) for c,x in zip(w.code,w.close) if x<5],'w4_gap_med',round(float(w.gap.median()),4),'w4_gap_min',round(float(w.gap.min()),4),'w4_gap_max',round(float(w.gap.max()),4),'w4_gap_neg',int((w.gap<0).sum()))
for name,pool in [('up',d[d.ret>=0.098]),('down',d[d.ret<=-0.098]),('all',d)]:
    cnt=collections.Counter(pool.code.str[:3])
    print(name,len(pool),sorted(cnt.items()),'ge20',int((pool.close>=20).sum()),'ge10',int((pool.close>=10).sum()))
print('fetch_daily_latest=2026-12-17T16:49:39Z completed/success; 2026-12-18 absent in list-runs latest5 (status=200)')
print('formal_pass=0')
