import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
d=np.load('cache/full5.npz',allow_pickle=True);O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV'];days=d['days'];sy=d['syms']
main=np.array([s[2:5] in('600','601','603','605','000','001','002','003') for s in sy]);T=len(days)
va=np.full_like(V,np.nan)
cs=np.nancumsum(np.nan_to_num(V),0)
va[20:]=(cs[19:-1]-np.vstack([np.zeros((1,V.shape[1])),cs[:-20]])[:T-20])/20
rows=[]
for t in range(21,T-2):
    m=main&(V[t]>=3*va[t])&(C[t]>O[t])&(C[t]/C[t-1]-1>=0.05)&(O[t+1]>H[t])&(O[t+2]>H[t+1])&(O[t+2]<C[t+1]*1.095)
    for i in np.where(m)[0]:
        b=O[t+2,i];r=[days[t]]
        for h in (5,20,60):
            e=t+2+h
            r.append(C[e,i]/b-1-np.nanmean((C[e]/O[t+2]-1)[main]) if e<T else np.nan)
        e=min(t+22,T-1);r.append(np.nanmax(H[t+2:e+1,i])/b-1>=0.5)
        r.append(np.nanmin(L[t+2:min(t+12,T)+1,i])/b-1<=-0.10)
        r.append(V[t,i]/va[t,i]);r.append(C[t,i]/np.nanmax(C[max(0,t-250):t,i])-1)
        rows.append(r)
E=pd.DataFrame(rows,columns=['d','r5','r20','r60','hit50','dd10','vr','off'])
E['y']=E.d.str[:4]
f=lambda g:pd.Series({'n':len(g),'5日':g.r5.mean()*100,'20日':g.r20.mean()*100,'60日':g.r60.mean()*100,'20日中位':g.r20.median()*100,'20日涨50%':g.hit50.mean()*100,'10日内跌10%':g.dd10.mean()*100})
print('全部');print(f(E).round(1).to_dict())
print(E.groupby('y').apply(f).round(1))
print('低位(离年高<-30%)');print(f(E[E.off<-0.3]).round(1).to_dict())
print('高位(离年高>-10%)');print(f(E[E.off>-0.1]).round(1).to_dict())
print('巨量>=5倍');print(f(E[E.vr>=5]).round(1).to_dict())
E.to_pickle('cache/yhd.pkl')
