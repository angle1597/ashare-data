import numpy as np
d=np.load('cache/full5.npz',allow_pickle=True);C=d['C'].astype(float);O=d['O'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
t0=days.index(next(x for x in days if x>='2021-12-01'))
R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1])
cost=0.0025;ranks=[1,3,10,30,100,300];eq={k:1.0 for k in ranks};path={k:[] for k in ranks};picks=[];allavg=1.0
for t in range(t0,T-6,5):
  ok=main&np.isfinite(C[t])&np.isfinite(C[t+5])&(C[t]>=3)&(R[t]<0.095)   # 当天收盘没封涨停=买得进
  f=C[t+5]/C[t]-1;ok&=(f<0.62)&(f>-0.5)                                  # 主板一周最多5个涨停，剔除复权错误
  idx=np.where(ok)[0];o=idx[np.argsort(-f[idx])]
  for k in ranks: eq[k]*=1+f[o[k-1]]-cost;path[k].append(eq[k])
  allavg*=1+np.mean(f[idx]);picks.append((days[t],syms[o[0]][-6:],f[o[0]]))
nw=len(picks);yrs=nw/52
print(f"{days[t0]}起 {nw}周（约{yrs:.1f}年），每周五收盘买、下周五收盘卖，只选当天没封涨停、买得进的主板股，扣0.25%成本")
for k in ranks:
  p=np.array(path[k]);dd=np.min(p/np.maximum.accumulate(p)-1)
  print(f"每周都买到第{k}名：最终{eq[k]:.3g}倍  最大回撤{dd*100:.0f}%")
print(f"主板等权同期：{allavg:.2f}倍")
f1=np.array([x[2] for x in picks]);print('第1名每周涨幅中位',round(np.median(f1)*100,1),'% 最小',round(f1.min()*100,1),'%')
rng=np.random.default_rng(0)
print('\n现实版：每周从“上周涨幅前30、本周还买得进”的强势股里挑一只（龙头选手常见做法）；以概率p挑中本周真正的前30，否则随机挑中其他强势股')
for p in (0,0.05,0.1,0.2,0.3,0.5):
  res=[];dds=[]
  for s in range(200):
    e=1.0;pk=1;dd=0
    for t in range(t0,T-6,5):
      ok=main&np.isfinite(C[t])&np.isfinite(C[t+5])&np.isfinite(C[t-5])&(C[t]>=3)&(R[t]<0.095)
      f=C[t+5]/C[t]-1;ok&=(f<0.62)&(f>-0.5);idx=np.where(ok)[0]
      top30=idx[np.argsort(-f[idx])[:30]]
      g=C[t]/C[t-5]-1;strong=idx[np.argsort(-g[idx])[:30]]
      if rng.random()<p: r=f[rng.choice(top30)]
      else: r=f[rng.choice(strong)]
      e*=1+r-cost;pk=max(pk,e);dd=min(dd,e/pk-1)
    res.append(e);dds.append(dd)
  res=np.array(res);print(f"p={p:>4.0%}：最终中位{np.median(res):.3g}倍（10%分位{np.quantile(res,0.1):.3g}，90%分位{np.quantile(res,0.9):.3g}），回撤中位{np.median(dds)*100:.0f}%")
