import numpy as np,pandas as pd
z=np.load('cache/bs_arr.npz',allow_pickle=True);C,RC,V,ST,days=z['C'],z['RC'],z['V'],z['ST'],z['days']
T,N=C.shape;yr=pd.to_datetime(days).year.values
r=np.full_like(C,np.nan);r[1:]=C[1:]/C[:-1]-1;r[np.abs(r)>0.11]=np.nan
def roll(a,w,f):
    return pd.DataFrame(a).rolling(w,min_periods=int(w*.8)).agg(f).values
vol60=roll(r,60,'std');ret20=np.full_like(C,np.nan);ret20[20:]=C[20:]/C[:-20]-1
mom=np.full_like(C,np.nan);mom[250:]=C[230:T-20]/C[:T-250]-1
amt=roll(RC*V,20,'mean');maxr=roll(r,20,'max')
F={'低波动60d':-vol60,'反转20d':-ret20,'动量12-1':mom,'低成交额':-amt,'20日最大单日涨幅低':-maxr,'低价':-RC}
for name,f in F.items():
    res=[]
    for t in range(260,T-20,20):
        ok=~np.isnan(f[t])&~np.isnan(C[t])&~np.isnan(C[t+20])&(ST[t]!=1)&(RC[t]>=2)
        if ok.sum()<500:continue
        fr=C[t+20][ok]/C[t][ok]-1;fr=np.clip(fr,-0.6,2)
        x=f[t][ok];q=pd.qcut(x,10,labels=False,duplicates='drop')
        res.append((yr[t],fr[q==9].mean()-fr.mean(),fr[q==0].mean()-fr.mean()))
    d=pd.DataFrame(res,columns=['y','top','bot'])
    print(name,'n期',len(d),'最优十分位超额/20日 %.2f%%'%(d.top.mean()*100),'最差 %.2f%%'%(d.bot.mean()*100),'正期占比%.0f%%'%((d.top>0).mean()*100))
    print('  分年',(d.groupby('y').top.mean()*100).round(2).to_dict())
