import pandas as pd,numpy as np
d=pd.read_parquet('cache/daily_bs.parquet',columns=['date','code','close','amount','turn','isST','tradestatus'])
d['date']=pd.to_datetime(d.date)
last=d.groupby('code').date.max();first=d.groupby('code').date.min()
end=d.date.max()
dl=last[last<end-pd.Timedelta(days=40)]
print('候选退市/长停',len(dl),'总',len(last))
d['ym']=d.date.dt.to_period('M')
m=d.sort_values('date').groupby(['code','ym']).tail(1)
m=m.merge(last.rename('last'),left_on='code',right_index=True)
m['dl']=(m['last']<end-pd.Timedelta(days=40))
m['gap']=(m['last']-m.date).dt.days
m['y12']=m.dl&(m.gap<=365)
f=pd.read_parquet('cache/fin_bs.parquet');f['pub']=pd.to_datetime(f.pubDate);f['epsTTM']=pd.to_numeric(f.epsTTM,errors='coerce')
f=f.dropna(subset=['pub']).sort_values('pub')
m=m.sort_values('date')
m=pd.merge_asof(m,f[['code','pub','epsTTM']],left_on='date',right_on='pub',by='code')
m=m[(m.date>='2019-06-01')&(m.date<=end-pd.Timedelta(days=366))&(m.tradestatus==1)]
m['loss']=m.epsTTM<0
m['px']=pd.cut(m.close,[0,2,3,4,6,10,1e5])
base=m.y12.mean();print('样本',len(m),'基准12个月内退市%.2f%%'%(base*100))
def r(n,k):
    x=m[k];print(n,'n',len(x),'退市率%.1f%%'%(x.y12.mean()*100),'占全部退市样本%.0f%%'%(100*x.y12.sum()/m.y12.sum()))
r('ST',m.isST==1);r('非ST',m.isST==0);r('亏损',m.loss);r('close<3',m.close<3);r('close<2',m.close<2)
r('ST&亏损',(m.isST==1)&m.loss);r('非ST&亏损&close<3',(m.isST==0)&m.loss&(m.close<3));r('非ST&close<3',(m.isST==0)&(m.close<3))
r('非ST&亏损',(m.isST==0)&m.loss);r('非ST&盈利',(m.isST==0)&(m.epsTTM>0))
print(m.groupby('px').y12.agg(['mean','sum','count']))
ns=m[m.isST==0]
print('非ST 退市者 n',ns.y12.sum(),'其中亏损',ns[ns.y12].loss.mean(),'close<3',(ns[ns.y12].close<3).mean())
# 退市股最后价格
lp=d.sort_values('date').groupby('code').tail(1).set_index('code').loc[dl.index]
print('退市前最后收盘分位',lp.close.describe())
print('分年退市数',dl.dt.year.value_counts().sort_index().to_dict())
# 冷门池相关：最小20%成交额 的退市率
m['amt20']=m.groupby('ym').amount.rank(pct=True)
r('成交额最低20%',m.amt20<=.2);r('成交额最低20%&非ST&盈利',(m.amt20<=.2)&(m.isST==0)&(m.epsTTM>0))
r('成交额最低20%&非ST&close<3',(m.amt20<=.2)&(m.isST==0)&(m.close<3))
