# 第1步：持仓数×持有期×入场日×信号滞后 网格（2021-01～2026-11，随机抽样100次）
import core,numpy as np,pandas as pd,sys
F=core.load();m=core.cand_mask(F);rows=[]
for lag in (0,1):
  for K in (1,2,3,5):
    for Hd in (3,5,10):
      for en in ('0','1','2','3','4','all'):
        o=core.run(F,m,K=K,Hd=Hd,entry=en,lag=lag,nsim=100,seed=1)
        a=core.summ(o,0);b=core.summ(o,1)
        rows.append(dict(lag=lag,K=K,H=Hd,entry=en,ntr=a['ntr'],med25=a['med'],med50=b['med'],p10_50=b['p10'],p90_50=b['p90'],cagr50=b['cagr'],mdd50=b['mdd_med']))
        print(rows[-1],flush=True)
pd.DataFrame(rows).round(3).to_csv('grid.csv',index=False)
