import numpy as np
d=np.load('cache/full.npz',allow_pickle=True);O,C,H,L,V=[d[k] for k in 'OCHLV'];days=[str(x) for x in d['days']];syms=[s[-6:] for s in d['syms']]
main=np.array([s[:2] in('60','00') for s in syms]);T=len(C)
R=[]
with np.errstate(all='ignore'):
  pc=np.roll(C,1,0);lu=(C>=pc*1.095)
  r20=C/np.roll(C,20,0)-1
  for t in range(260,T-12,2):
    x=np.where(main&np.isfinite(r20[t]),r20[t],-9);top=np.argsort(-x)[:30]
    for rk,i in enumerate(top):
      if not np.isfinite(O[t+1,i]) or O[t+1,i]>=C[t,i]*1.095: continue
      f=dict(rank=rk,r20=r20[t,i],r5=C[t,i]/C[t-5,i]-1,r1=C[t,i]/C[t-1,i]-1,
        lu20=lu[t-19:t+1,i].sum(),lu5=lu[t-4:t+1,i].sum(),
        dd=C[t,i]/np.nanmax(H[t-19:t+1,i])-1,   # 距20日高点回撤
        hi250=C[t,i]/np.nanmax(H[t-250:t-20,i]),  # 相对前一年高点
        vr=np.nanmean(V[t-4:t+1,i])/np.nanmean(V[t-59:t-19,i]),
        vtoday=V[t,i]/np.nanmean(V[t-5:t,i]),
        pos=(C[t,i]-L[t,i])/(H[t,i]-L[t,i]+1e-9),price=C[t,i],
        base=C[t-20,i]/np.nanmax(H[t-250:t-20,i]))  # 起涨点在一年区间位置
      r10=C[t+10,i]/O[t+1,i]-1-0.003; mx=np.nanmax(H[t+1:t+21 if t+21<T else T,i])/O[t+1,i]-1
      R.append((days[t],f,r10,mx))
import collections
print('样本',len(R))
keys=list(R[0][1])
for k in keys:
  for half,cond in (('IS',lambda d:d<'20250701'),('OOS',lambda d:d>='20250701')):
    sub=[(f[k],r,m) for d_,f,r,m in R if cond(d_) and np.isfinite(f[k]) and np.isfinite(r)]
    a=np.array(sub);q=np.quantile(a[:,0],[.2,.4,.6,.8]);b=np.digitize(a[:,0],q)
    s=' '.join(f"{np.mean(a[b==j,1]>0):.0%}/{np.mean(a[b==j,1]):+.1%}/{np.mean(a[b==j,2]>=.5):.0%}" for j in range(5))
    print(f"{k:7s}{half:4s} {s}")
