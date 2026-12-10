import numpy as np
d=np.load('cache/full5.npz',allow_pickle=True)
C=d['C'].astype(float);days=d['days'];T,N=C.shape
res=[]
for j in range(N):
    c=C[:,j]; last=-99
    for t in range(60,T-61):
        if not np.isfinite(c[t]) or not np.isfinite(c[t-20]) or t-last<20: continue
        if c[t]/c[t-20]-1<-0.35 and np.isfinite(c[t+1]):
            last=t; b=c[t+1]; pl=np.nanmax(c[t-60:t-19])
            r20=c[t+20]/b-1; r60=c[t+60]/b-1
            mn=np.nanmin(c[t+1:t+21])/b-1; mx=np.nanmax(c[t+1:t+21])/b-1
            res.append((days[t][:4],r20,r60,mn<-0.15,mx>0.15,np.nanmax(c[t+1:t+61])>=pl*0.8,c[t+1]/c[t]-1))
import pandas as pd
D=pd.DataFrame(res,columns='y r20 r60 newlow15 up15 back80 g'.split());print(len(D))
print(D[['r20','r60']].describe().T[['50%','mean']]);print('r20>0',(D.r20>0).mean(),'再跌15%',D.newlow15.mean(),'20日内+15%',D.up15.mean(),'60日回到前平台80%',D.back80.mean())
print(D.groupby('y').agg(n=('r20','size'),m20=('r20','median'),m60=('r60','median'),nl=('newlow15','mean'),up=('up15','mean')))
