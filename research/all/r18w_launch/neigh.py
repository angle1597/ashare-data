# R6 参数邻域 + 成交额绝对水平
import numpy as np,pandas as pd
exec(open('validate.py').read().split('R={')[0])
for tag,p in [('周五','panel.pkl'),('周四','panel_off1.pkl')]:
    d=prep(p)
    for a in(.5,.6,.7):
      for b in(.15,.2,.3):
        for c in(.15,.2,.3):
          m=(d.r20_q>a)&(d.amt_q<=b)&(d.off60_q<=c);s=d[m];w=s.groupby('t').net.mean()
          A=s[s.yr<=2023];B=s[s.yr>=2024]
          print(tag,f'r20>{a} amt<={b} off60<={c} n={len(s)} 均{s.net.mean()*100:.2f} 中{s.net.median()*100:.2f} A{A.net.mean()*100:.2f}/{A.net.median()*100:.2f} B{B.net.mean()*100:.2f}/{B.net.median()*100:.2f} 周组合均{w.mean()*100:.2f} 中{w.median()*100:.2f} 前30率{s.top30.mean()*100:.2f}% 后30率{s.bot30.mean()*100:.2f}%')
d=np.load('/workspace/work/ashare/cache/full5.npz',allow_pickle=True);C=d['C'].astype(float);V=d['V'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']]
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
i=syms.index('sh600000');print('浦发 C,V 末日',C[-1,i],V[-1,i])
for y in ['2022','2024','2026']:
    t=max(k for k,x in enumerate(days) if x.startswith(y));amt=np.nanmean(C[t-19:t+1]*V[t-19:t+1],0)[main&(C[t]>=3)]
    print(y,'主板20日均C*V 20分位',np.nanpercentile(amt,20),'中位',np.nanpercentile(amt,50))
