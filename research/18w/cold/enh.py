# 第3步：增强候选逐一检验（基础：5只、持有10日；入场 每日滚动/周四/周五；滞后0/1）
import core,numpy as np,pandas as pd
F=core.load();T=len(F['days'])
lvl=np.cumprod(1+F['mret']);ma=pd.Series(lvl).rolling(20).mean().values
above=lvl>ma;below=lvl<=ma
panic=F['nDN']>=50
base=core.cand_mask(F);nolu=core.cand_mask(F,nolu2=True)
var={'基础':(base,None),'+20日涨停<2次':(nolu,None),'+大盘在20日线上才入场':(base,{'and':above}),
     '+大盘在20日线下才入场':(base,{'and':below}),'+恐慌日(跌停≥50)额外入场':(base,{'or':panic}),
     '只在恐慌日后5日内入场':(base,{'and':pd.Series(panic).rolling(5,min_periods=1).max().values.astype(bool)})}
rows=[]
for lag in (0,1):
  for en in ('all','3','4'):
    for k,(m,al) in var.items():
      o=core.run(F,m,K=5,Hd=10,entry=en,lag=lag,allow=al,nsim=100,seed=2)
      a=core.summ(o,0);b=core.summ(o,1)
      A=core.summ(core.run(F,m,K=5,Hd=10,entry=en,lag=lag,allow=al,nsim=60,seed=3,end='2023-12-29'),1)
      B=core.summ(core.run(F,m,K=5,Hd=10,entry=en,lag=lag,allow=al,nsim=60,seed=3,start='2024-01-02'),1)
      rows.append(dict(lag=lag,entry=en,var=k,ntr=a['ntr'],med25=a['med'],med50=b['med'],p10_50=b['p10'],mdd50=b['mdd_med'],A50=A['med'],B50=B['med']))
      print(rows[-1],flush=True)
pd.DataFrame(rows).round(3).to_csv('enh.csv',index=False)
# 规则交易在恐慌日入场 vs 其他日（个股层面，持有10日，扣0.5%）
