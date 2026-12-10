import numpy as np
d=np.load('cache/full5.npz',allow_pickle=True);C=d['C'].astype(float);V=d['V'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1]);LU=R>0.095
lr=np.log1p(np.where(np.isfinite(R),R,0))
def run(W,Hh,step,label):
  res={};yrs=[]
  for t in range(130,T-Hh-2,step):
    e=C[t+1];fr=C[t+1+Hh]/e-1
    ok=main&np.isfinite(C[t-W])&np.isfinite(fr)&(C[t]>=3)&~LU[t]
    idx=np.where(ok)[0];base=np.mean(fr[idx])
    raw=lr[t-W+1:t+1,idx].sum(0);adj=np.where(LU[t-W+1:t+1,idx],0,lr[t-W+1:t+1,idx]).sum(0)
    nlu=LU[t-W+1:t+1,idx].sum(0)
    def top(s,k=30): return np.mean(fr[idx[np.argsort(-s)[:k]]])-base
    r={'原始动量前30':top(raw),'剔涨停日动量前30':top(adj),'剔涨停动量前30且期内无涨停':top(np.where(nlu==0,adj,-9)),
       '原始前30中涨停≥2的':np.nan,'原始前30中无涨停的':np.nan}
    t30=np.argsort(-raw)[:30];a=t30[nlu[t30]>=2];b=t30[nlu[t30]==0]
    r['原始前30中涨停≥2的']=np.mean(fr[idx[a]])-base if len(a) else np.nan
    r['原始前30中无涨停的']=np.mean(fr[idx[b]])-base if len(b) else np.nan
    r['剔涨停动量后30(对照)']=np.mean(fr[idx[np.argsort(adj)[:30]]])-base
    for k,v in r.items(): res.setdefault(k,[]).append(v)
    yrs.append(days[t][:4])
  yrs=np.array(yrs);print(f'== {label}')
  for k,v in res.items():
    v=np.array(v);m=np.isfinite(v);by={y:np.nanmean(v[(yrs==y)])*100 for y in sorted(set(yrs))}
    print(f"{k:16s} 每期超额{np.nanmean(v)*100:+.2f}% 胜率{np.mean(v[m]>0)*100:.0f}% 正年{sum(x>0 for x in by.values())}/6 |"," ".join(f"{y[2:]}:{x:+.1f}" for y,x in by.items()))
run(10,20,10,'10日动量，持20日')
run(20,20,20,'20日动量，持20日')
run(120,20,20,'120日动量(跳过近月不做)，持20日')
