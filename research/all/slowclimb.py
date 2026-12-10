import numpy as np,pickle
d=np.load('cache/full5.npz',allow_pickle=True);C=d['C'].astype(float);V=d['V'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1]);LU=R>0.095
mkt=np.nanmean(np.where(np.abs(R)<0.25,R,np.nan)[:,main],1);mkt=np.nan_to_num(mkt);MI=np.cumprod(1+mkt)
k=list(s[-6:] for s in syms).index('600977') if any(s.endswith('600977') for s in syms) else None
if k is not None:
  t1=T-1;print('上海电影近期：',[(days[t][5:],round(R[t,k]*100,1)) for t in range(T-60,T) if abs(R[t,k])>0.05][-15:])
def sim(exitrule,maxH=120):
  tr=[]
  for i in np.where(main)[0]:
    t=130
    while t<T-3:
      g=C[t,i]/C[t-60,i]-1 if np.isfinite(C[t-60,i]) else np.nan
      if np.isfinite(g) and g>=0.3 and C[t,i]>=3 and LU[t-59:t+1,i].sum()==0 and np.nanmax(R[t-59:t+1,i])<0.07:
        e=t+1;x=None;run=0
        for u in range(e+1,min(e+maxH,T-1)+1):
          run=run+1 if LU[u,i] else (0 if True else run)
          if exitrule=='连板后开板卖' and LU[u-1,i] and LU[u-2,i] and not LU[u,i]: x=u;break
          if exitrule=='首个涨停次日卖' and LU[u-1,i] and not LU[u,i]: x=u;break
          if exitrule in('跌破20日线卖','连板后开板或跌破20日线'):
            if C[u,i]<np.nanmean(C[u-19:u+1,i]): x=u;break
            if exitrule=='连板后开板或跌破20日线' and LU[u-1,i] and LU[u-2,i] and not LU[u,i]: x=u;break
          if exitrule=='拿满120日': pass
        if x is None: x=min(e+maxH,T-1)
        if np.isfinite(C[x,i]) and np.isfinite(C[e,i]):
          r=C[x,i]/C[e,i]-1;b=MI[x]/MI[e]-1;tr.append((r,r-b,x-e,days[e][:4]))
        t=x+1
      else: t+=1
  a=np.array([z[0] for z in tr]);ex=np.array([z[1] for z in tr]);h=np.array([z[2] for z in tr]);y=np.array([z[3] for z in tr])
  print(f"{exitrule:14s} 笔{len(a)} 每笔均{a.mean()*100:+.1f}% 中位{np.median(a)*100:+.1f}% 超额均{ex.mean()*100:+.1f}% 超额中位{np.median(ex)*100:+.1f}% 胜率{np.mean(a>0)*100:.0f}% 平均持{h.mean():.0f}日 |"," ".join(f"{yy[2:]}:{ex[y==yy].mean()*100:+.1f}" for yy in sorted(set(y))))
for r in ('拿满120日','连板后开板卖','首个涨停次日卖','跌破20日线卖','连板后开板或跌破20日线'): sim(r)
