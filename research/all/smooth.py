import numpy as np
d=np.load('cache/full5.npz',allow_pickle=True);C=d['C'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1]);LU=R>0.095
for W in (20,60):
 res={};yrs=[];cnt=[]
 for t in range(130,T-22,20):
  e=C[t+1];fr=C[t+21]/e-1
  ok=main&np.isfinite(C[t-W])&np.isfinite(fr)&(C[t]>=3)&~LU[t]
  idx=np.where(ok)[0];base=np.mean(fr[idx]);g=C[t,idx]/C[t-W,idx]-1
  mx=np.nanmax(R[t-W+1:t+1,idx],0);nlu=LU[t-W+1:t+1,idx].sum(0)
  t30=np.argsort(-g)[:30];cnt.append((nlu[t30]==0).sum())
  for k,m in {'涨幅前30里无涨停':nlu==0,'无涨停且单日最大<7%':mx<0.07,'无涨停且单日最大<5%':mx<0.05}.items():
    s=np.where(m,g,-9);top=np.argsort(-s)[:30];res.setdefault(k+'(取前30)',[]).append(np.mean(fr[idx[top]])-base)
  res.setdefault('前30里无涨停的(原组)',[]).append(np.mean(fr[idx[t30[nlu[t30]==0]]])-base if (nlu[t30]==0).any() else np.nan)
  yrs.append(days[t][:4])
 yrs=np.array(yrs);print(f'== {W}日涨幅，持20日；原始前30里无涨停的平均{np.mean(cnt):.1f}只')
 for k,v in res.items():
  v=np.array(v);by={y:np.nanmean(v[yrs==y])*100 for y in sorted(set(yrs))}
  print(f"{k:20s} 每期{np.nanmean(v)*100:+.2f}% 中位{np.nanmedian(v)*100:+.2f}% 胜率{np.nanmean(v>0)*100:.0f}% 正年{sum(x>0 for x in by.values())}/6 |"," ".join(f"{y[2:]}:{x:+.1f}" for y,x in by.items()))
