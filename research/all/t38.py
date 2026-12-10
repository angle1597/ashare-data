import pandas as pd,numpy as np
R=pd.read_pickle('cache/t30b.pkl')
f=pd.read_parquet('cache/fin_bs.parquet')
for c in ['roeAvg','netProfit']: f[c]=pd.to_numeric(f[c],errors='coerce')
f['pub']=pd.to_datetime(f.pubDate);f['sd']=pd.to_datetime(f.statDate)
p=f[['code','sd','netProfit']].copy();p['sd']=p.sd+pd.DateOffset(years=1);p=p.rename(columns={'netProfit':'np0'})
f=f.merge(p,on=['code','sd'],how='left')
f['g']=np.where(f.np0>0,f.netProfit/f.np0-1,np.nan)
f=f.dropna(subset=['pub']).sort_values(['code','pub'])
out=[]
for t,g in R.groupby('t'):
    ff=f[f.pub<=t].groupby('code').tail(1).set_index('code')[['roeAvg','g']]
    out.append(g.join(ff,on='code'))
R=pd.concat(out)
def rep(n,m):
    x=R[m];g=x.groupby('t').r.mean()
    print(n,'n',len(x),'期均%.2f%%'%(g.mean()*100),'分年',(x.groupby('y').r.mean()*100).round(1).to_dict(),'OOS25-26 %.2f%%'%(x[x.y>=2025].r.mean()*100),'<-30%%:%.1f%%'%((x.r<-.3).mean()*100))
b=(R.mcn<=100)&~R.loss
rep('全市场',R.mcn>0);rep('最小100排雷',b)
rep('+利润同比>0',b&(R.g>0));rep('+利润同比>30%',b&(R.g>.3));rep('+利润同比<=0',b&(R.g<=0)&R.g.notna())
rep('+ROE>0.02',b&(R.roeAvg>.02));rep('+ROE<=0.02',b&(R.roeAvg<=.02))
q=(R.mcr<=.2)&~R.loss
rep('最小20%排雷',q);rep('最小20%+同比>0',q&(R.g>0));rep('最小20%+同比>30%',q&(R.g>.3));rep('最小20%+同比<=0',q&(R.g<=0)&R.g.notna())
