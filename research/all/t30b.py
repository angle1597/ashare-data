import pandas as pd,numpy as np
d=pd.read_parquet('cache/daily_bs.parquet',columns=['date','code','open','close','amount','tradestatus','isST'])
d=d[d.code.str[3:6].isin(['600','601','603','605','000','001','002','003'])]
f=pd.read_parquet('cache/fin_bs.parquet')
for c in ['epsTTM','netProfit','MBRevenue','totalShare']: f[c]=pd.to_numeric(f[c],errors='coerce')
f['pub']=pd.to_datetime(f.pubDate)
f=f.dropna(subset=['totalShare']).sort_values(['code','pub'])
d['dt']=pd.to_datetime(d.date)
days=sorted(d.dt.unique())
piv=lambda c:d.pivot(index='dt',columns='code',values=c)
O,C,A,ST,TS=[piv(c) for c in ['open','close','amount','isST','tradestatus']]
res=[]
reb=days[60::20];idx={t:i for i,t in enumerate(days)}
for t in reb:
    i=idx[t]
    if i+22>=len(days): break
    ff=f[f.pub<=t].groupby('code').tail(1).set_index('code')
    s=pd.DataFrame({'c':C.iloc[i],'o':O.iloc[i+1],'amt':A.iloc[i-19:i+1].mean(),'st':ST.iloc[i],'ts':TS.iloc[i+1]})
    s=s.join(ff[['totalShare','epsTTM','netProfit','MBRevenue']])
    lastc=C.iloc[i+1:i+22].ffill().iloc[-1]
    s['x']=O.iloc[i+21].fillna(lastc)
    s['mc']=s.c*s.totalShare
    s=s[(s.st==0)&(s.ts==1)&s.o.notna()&s.mc.notna()&s.x.notna()].copy()
    s['r']=s.x/s.o-1-0.004
    s['t']=t;s['mcr']=s.mc.rank(pct=True);s['mcn']=s.mc.rank()
    s['loss']=(s.epsTTM<=0);s['ar']=s.amt.rank(pct=True)
    res.append(s.reset_index().rename(columns={'index':'code'}))
R=pd.concat(res);R['y']=R.t.dt.year
R.to_pickle('cache/t30b.pkl')
def rep(name,m):
    x=R[m];g=x.groupby('t').r.mean()
    print(name,'n票',len(x),'期数',len(g),'每期均%.2f%%'%(g.mean()*100),'分年',(x.groupby('y').r.mean()*100).round(1).to_dict(),'期胜率%.0f%%'%((g>0).mean()*100),'单票<-30%%:%.1f%%'%((x.r<-.3).mean()*100))
rep('全市场',R.mcr>=0)
for q in [.1,.2]:
    rep(f'小市值{q}含亏损',R.mcr<=q)
    rep(f'小市值{q}亏损',(R.mcr<=q)&R.loss)
    rep(f'小市值{q}排雷',(R.mcr<=q)&~R.loss)
    rep(f'小市值{q}排雷+营收>3亿',(R.mcr<=q)&~R.loss&(R.MBRevenue>3e8))
    rep(f'小市值{q}排雷+低成交额后半',(R.mcr<=q)&~R.loss&(R.ar<.5))
rep('最小100只-排雷',(R.mcn<=100)&~R.loss)
rep('最小100只-含亏',(R.mcn<=100))
