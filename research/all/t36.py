import pandas as pd,numpy as np
R=pd.read_pickle('cache/t30b.pkl')
d=pd.read_parquet('cache/daily_bs.parquet')
print(list(d.columns)) if 'turn' not in d.columns else None
d=d[['date','code','close']+(['turn'] if 'turn' in d.columns else [])]
d['dt']=pd.to_datetime(d.date)
C=d.pivot(index='dt',columns='code',values='close')
vol=C.pct_change().rolling(20).std()
R['vol']=[vol.at[t,c] if (t in vol.index and c in vol.columns) else np.nan for t,c in zip(R.t,R.code)]
if 'turn' in d.columns:
    T=d.pivot(index='dt',columns='code',values='turn').apply(pd.to_numeric,errors='coerce').rolling(20).mean()
    R['tn']=[T.at[t,c] if c in T.columns else np.nan for t,c in zip(R.t,R.code)]
else: R['tn']=R.amt/R.mc
def rep(name,sel):
    g=R[sel].groupby('t').r.mean();x=R[sel]
    print(name,'n',len(x),'期均%.2f%%'%(g.mean()*100),'胜率%.0f%%'%((g>0).mean()*100),'分年',(x.groupby('y').r.mean()*100).round(1).to_dict(),'OOS25-26 %.2f%%'%(x[x.y>=2025].r.mean()*100),'<-30%%:%.1f%%'%((x.r<-.3).mean()*100))
b=R.mcn<=100
rep('最小100',b)
for nm,col,asc in [('低价',"c",True),('低波动','vol',True),('低换手','tn',True),('高换手','tn',False),('高波动','vol',False)]:
    rk=R[b].groupby('t')[col].rank(ascending=asc)
    m=pd.Series(False,index=R.index);m[b]=rk<=30
    rep('最小100内'+nm+'前30',m)
