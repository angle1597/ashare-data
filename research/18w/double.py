import numpy as np
d=np.load('cache/full5.npz',allow_pickle=True);C=d['C'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
t0=days.index(next(x for x in days if x>='2021-12-01'))
R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1]);W=[]
for t in range(t0,T-6,5):
  ok=main&np.isfinite(C[t])&np.isfinite(C[t+5])&np.isfinite(C[t-5])&(C[t]>=3)&(R[t]<0.095)
  f=C[t+5]/C[t]-1;ok&=(f<0.62)&(f>-0.5);idx=np.where(ok)[0]
  top=set(idx[np.argsort(-f[idx])[:30]]);g=C[t]/C[t-5]-1;st=idx[np.argsort(-g[idx])[:30]]
  W.append((f[list(top)],f[[i for i in st if i not in top]],days[t]))
nat=np.mean([1-len(w[1])/30 for w in W]);print('强势股自然命中率',round(nat*100,1),'%')
rng=np.random.default_rng(1);cost=0.0025;yr=[i for i,w in enumerate(W) if w[2]>='2025-12-01']
for p in (0.18,0.19,0.20,0.22):
  fin=[];fin1=[];dd=[];lose=[]
  for s in range(1000):
    e=1;pk=1;m=0;ls=0;cur=0
    for i,w in enumerate(W):
      hit=rng.random()<p;r=rng.choice(w[0]) if hit else rng.choice(w[1])
      cur=0 if hit else cur+1;ls=max(ls,cur)
      e*=1+r-cost;pk=max(pk,e);m=min(m,e/pk-1)
    fin.append(e);dd.append(m);lose.append(ls)
  fin=np.array(fin);print(f"p={p:.0%}（约{1/p:.0f}周1次）：4.7年中位{np.median(fin):.2f}倍，翻倍概率{np.mean(fin>=2)*100:.0f}%，亏钱概率{np.mean(fin<1)*100:.0f}%，回撤中位{np.median(dd)*100:.0f}%，最长连续没挑中中位{np.median(lose):.0f}周")
