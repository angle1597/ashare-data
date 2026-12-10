import pandas as pd,numpy as np
d=pd.read_parquet('cache/daily_bs.parquet')
d=d[d.code.str[3:6].isin(['600','601','603','605','000','001','002','003'])&(d.tradestatus==1)]
d=d.sort_values(['code','date']).reset_index(drop=True)
f=pd.read_parquet('cache/fin_bs.parquet')[['code','pubDate','totalShare']]
f['ts']=pd.to_numeric(f.totalShare,errors='coerce');f=f.dropna(subset=['ts']).sort_values('pubDate')
d['dt']=pd.to_datetime(d.date);f['dt']=pd.to_datetime(f.pubDate);f=f.sort_values('dt')
d=d.sort_values('dt');d=pd.merge_asof(d,f[['code','dt','ts']],on='dt',by='code')
d=d.sort_values(['code','date']).reset_index(drop=True)
d['mc']=d.close*d.ts
g=d.groupby('code')
H=5
d['o1']=g.open.shift(-1)
d['hmax']=pd.concat([g.high.shift(-k) for k in range(1,H+1)],axis=1).max(axis=1)
d['lmin']=pd.concat([g.low.shift(-k) for k in range(1,H+1)],axis=1).min(axis=1)
d['cH']=g.close.shift(-H)
d['lim']=d.o1>=d.close*1.095
d['amt20']=g.amount.transform(lambda s:s.rolling(20).mean())
days=sorted(d.date.unique());wk=days[60::5]
d=d[d.date.isin(wk)&d.mc.notna()&d.cH.notna()&(d.isST==0)&~d.lim&(d.amt20>3e6)]
d['r']=d.cH/d.o1-1-0.004;d['mx']=d.hmax/d.o1-1;d['mn']=d.lmin/d.o1-1
def st(x,n):
    print(f"{n}: 周数{x.date.nunique()} 笔{len(x)} 均{x.r.mean()*100:.2f}% 中位{x.r.median()*100:.2f}% 周内最高≥+20%:{(x.mx>=.2).mean()*100:.1f}% 周末收≥+20%:{(x.r>=.2).mean()*100:.2f}% 周内最低≤-10%:{(x.mn<=-.1).mean()*100:.1f}%")
d['rk']=d.groupby('date').mc.rank(pct=True)
d['n']=d.groupby('date').mc.rank()
S=d[d.n<=100];st(d,'全主板');st(S,'最小100')
st(d[d.rk<0.2],'最小20%')
for y in range(2019,2027):
    x=S[S.date.str[:4]==str(y)];
    if len(x):st(x,f' 最小100 {y}')
pw=S.groupby('date').r.mean();print('最小100等权周收益 均%.2f%% 周>=+10%%:%.1f%% 周>=+20%%:%.1f%% 最差周%.1f%% 累计%.2f倍'%(pw.mean()*100,(pw>=.1).mean()*100,(pw>=.2).mean()*100,pw.min()*100,(1+pw).prod()))
S2=S[S.close<S.groupby('date').close.transform('median')];st(S2,'最小100∩低价')
st(S[S.date>='2025'],'最小100 样本外2025-26')
