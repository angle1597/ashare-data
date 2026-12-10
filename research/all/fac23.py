import numpy as np,pandas as pd
z=np.load('cache/bs_arr.npz',allow_pickle=True);C,RC,V,ST,days=z['C'],z['RC'],z['V'],z['ST'],z['days']
T,N=C.shape;yr=pd.to_datetime(days).year.values
amt=pd.DataFrame(RC*V).rolling(20,min_periods=16).mean().values
r=np.full_like(C,np.nan);r[1:]=C[1:]/C[:-1]-1
lim=(r>0.095)
cost=0.004
for lab,minamt in [('无下限',0),('日均额>2000万',2e7),('日均额>5000万',5e7)]:
  for dec in [0,1]:
    res=[]
    for t in range(260,T-21,20):
        ok=~np.isnan(amt[t])&~np.isnan(C[t])&(ST[t]!=1)&(RC[t]>=2)&~np.isnan(C[t+1])&~np.isnan(C[t+21])&~lim[t]
        if ok.sum()<500:continue
        fr=np.clip(C[t+21]/C[t+1]-1,-0.6,2)
        idx=np.where(ok)[0]
        q=pd.qcut(pd.Series(amt[t][idx]),10,labels=False,duplicates='drop').values
        sel=idx[(q<=dec)&(amt[t][idx]>=minamt)]
        if len(sel)<10:continue
        res.append((yr[t],fr[sel].mean()-cost,fr[idx].mean(),len(sel)))
    d=pd.DataFrame(res,columns=['y','p','b','n'])
    print(lab,'十分位<=%d'%dec,'期',len(d),'均选股',int(d.n.mean()),'净收益/20日 %.2f%% 基准 %.2f%% 超额 %.2f%% 正期%.0f%%'%(d.p.mean()*100,d.b.mean()*100,(d.p.mean()-d.b.mean())*100,((d.p-d.b)>0).mean()*100))
    print('  分年超额',((d.p-d.b).groupby(d.y).mean()*100).round(2).to_dict())
