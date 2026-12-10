import numpy as np
d=np.load('cache/full5.npz',allow_pickle=True);C=d['C'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
t0=days.index(next(x for x in days if x>='2021-01-04'))
R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1])
rows=[]
for t in range(t0,T-26,5):
  ok=main&np.isfinite(C[t])&np.isfinite(C[t+5])&(C[t]>=3)&(R[t]<0.095)
  f=C[t+5]/C[t]-1;ok&=(f<0.62)&(f>-0.5);idx=np.where(ok)[0]
  mk=np.nanmean(np.where(ok,C[t+25]/C[t+5]-1,np.nan))
  for i in idx[np.argsort(-f[idx])[:30]]:
    w=C[t+1:t+6,i]/C[t,i]-1;pk=int(np.nanargmax(w))+1
    nx=C[t+6:t+26,i]/C[t+5,i]-1
    lu=np.sum(R[t+1:t+6,i]>0.095)
    rows.append((f[i],pk,nx[4],nx[19],nx[19]-mk,lu,R[t+5,i]>0.095,np.nanmax(nx),days[t][:4]))
a=np.array([r[:8] for r in rows],float);yr=np.array([r[8] for r in rows])
print('样本',len(a),'周涨幅中位',np.median(a[:,0]))
print('周内最高点在第几天：',np.bincount(a[:,1].astype(int))[1:])
for lab,m in [('全部',np.ones(len(a),bool)),('周五收在涨停',a[:,6]==1),('周五没涨停',a[:,6]==0),('周内涨停0-1次',a[:,5]<=1),('周内涨停≥3次',a[:,5]>=3)]:
  print(f"{lab} n={m.sum()}：再拿1周中位{np.nanmedian(a[m,2])*100:.1f}% 均{np.nanmean(a[m,2])*100:.1f}%；再拿4周中位{np.nanmedian(a[m,3])*100:.1f}% 超额均{np.nanmean(a[m,4])*100:.1f}%；之后4周内还能再涨20%的比例{np.mean(a[m,7]>0.2)*100:.0f}%")
for y in sorted(set(yr)):
  m=yr==y;print(y,'再拿1周中位',round(np.nanmedian(a[m,2])*100,1),'4周超额均',round(np.nanmean(a[m,4])*100,1))
