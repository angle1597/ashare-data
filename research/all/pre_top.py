import numpy as np,pickle,pandas as pd
d=np.load('cache/full5.npz',allow_pickle=True);C=d['C'].astype(float);H=d['H'].astype(float);L=d['L'].astype(float);V=d['V'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
fl=pickle.load(open('cache/float.pkl','rb'));FL=np.array([fl.get(s[-6:],np.nan) for s in syms])
R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1])
out=[]
for t in range(260,T-12,5):
    ok=main&np.isfinite(C[t])&np.isfinite(C[t-250])&np.isfinite(C[t+10])&(C[t]>=3)&np.isfinite(FL)
    idx=np.where(ok)[0];f10=C[t+10,idx]/C[t,idx]-1
    lab=np.zeros(len(idx),bool);lab[np.argsort(-f10)[:30]]=True
    hi=np.nanmax(H[t-250:t+1,idx],0);lo=np.nanmin(L[t-250:t+1,idx],0)
    df=pd.DataFrame(dict(t=t,yr=days[t][:4],lab=lab,f10=f10,
      r20=C[t,idx]/C[t-20,idx]-1,r60=C[t,idx]/C[t-60,idx]-1,r250=C[t,idx]/C[t-250,idx]-1,
      pos=(C[t,idx]-lo)/(hi-lo),off_hi=C[t,idx]/hi-1,
      vol20=np.nanstd(R[t-19:t+1,idx],0),volratio=np.nanstd(R[t-19:t+1,idx],0)/np.nanstd(R[t-119:t+1,idx],0),
      turn20=np.nanmean(V[t-19:t+1,idx],0)/FL[idx],vchg=np.nanmean(V[t-4:t+1,idx],0)/np.nanmean(V[t-59:t-4,idx],0),
      cap=FL[idx]*C[t,idx],price=C[t,idx],lu60=np.sum(R[t-59:t+1,idx]>0.095,0),
      ma60=C[t,idx]/np.nanmean(C[t-59:t+1,idx],0)-1))
    out.append(df)
df=pd.concat(out);df.to_pickle('cache/pre_top.pkl')
base=df.lab.mean();print('样本',len(df),'未来10日进前30的基准概率',round(base*100,2),'%')
names=dict(r20='前20日涨幅',r60='前60日涨幅',r250='前一年涨幅',pos='一年区间位置',off_hi='距一年高点',vol20='近20日波动',volratio='波动收缩比',turn20='近20日换手',vchg='近5日量比',cap='流通市值',price='股价',lu60='前60日涨停数',ma60='偏离60日线')
for f,n in names.items():
    if f=='lu60': q=pd.cut(df[f],[-1,0,1,2,99],labels=['0','1','2','3+'])
    else: q=pd.qcut(df[f].rank(method='first'),5,labels=['最低','较低','中','较高','最高'])
    g=df.groupby(q,observed=True).lab.mean()/base
    tr=df[df.yr<='2023'];te=df[df.yr>='2024']
    g1=tr.groupby(q[df.yr<='2023'],observed=True).lab.mean()/tr.lab.mean();g2=te.groupby(q[df.yr>='2024'],observed=True).lab.mean()/te.lab.mean()
    print(f"{n:8s}"," ".join(f"{k}:{v:.1f}x({a:.1f}/{b:.1f})" for (k,v),a,b in zip(g.items(),g1.values,g2.values)))
