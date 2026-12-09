import numpy as np
d=np.load('cache/full.npz',allow_pickle=True);O,C,H,L=[d[k] for k in 'OCHL'];days=[str(x) for x in d['days']];syms=[s[-6:] for s in d['syms']]
main=np.array([s[:2] in('60','00') for s in syms]);T,N=C.shape
pc=np.vstack([np.full((1,N),np.nan),C[:-1]]);up=np.round(pc*1.1,2)
with np.errstate(all='ignore'):
  lu=(C>=up-0.005)&main&(np.round(pc*1.1,2)/pc>1.09)
  hit=(H>=up-0.005)
cb=np.zeros((T,N),int)
for t in range(1,T): cb[t]=np.where(lu[t],cb[t-1]+1,0)
def stats(name,rs,ds):
  rs=np.array(rs);ds=np.array(ds)
  if len(rs)==0: print(name,'无');return
  eq=np.prod(1+rs)
  ys={y:f"{np.mean(rs[[x[:4]==y for x in ds]]>0):.0%}/{np.sum([x[:4]==y for x in ds])}笔/{np.prod(1+rs[[x[:4]==y for x in ds]])-1:+.0%}" for y in sorted(set(x[:4] for x in ds))}
  print(f"{name}: {len(rs)}笔 胜{np.mean(rs>0):.0%} 每笔{rs.mean():+.2%} 中位{np.median(rs):+.2%}",ys)
# A 唯一最高标：次日若触板且非一字，涨停价买入；继续涨停收盘锁仓，断板当日收盘卖
for minb in (2,3):
 rs=[];ds=[];t=260
 while t<T-2:
  m=cb[t].max()
  if m>=minb and (cb[t]==m).sum()==1:
    i=int(np.argmax(cb[t]));u=up[t+1,i]
    if hit[t+1,i] and L[t+1,i]<u-0.005:
      k=t+1
      while k+1<T and lu[k,i]: k+=1   # 买入当天涨停则持有，直到某天不再涨停，当天收盘卖
      if k==t+1: k=t+2  # T+1
      k=min(k,T-1)
      # 卖出：第一个非涨停日收盘
      j=t+2
      while j<T-1 and lu[j,i]: j+=1
      r=C[j,i]/u-1-0.002;rs.append(r);ds.append(days[t+1]);t=j;continue
  t+=1
 stats(f"唯一最高标(≥{minb}板)打板",rs,ds)
# B 首板回调：T日首板(前10日无涨停)，T+1回调收在 -7%~+3% 且收盘位置<0.8，T+2开盘买、T+2收盘卖 / T+3收盘卖
for hold in (0,1):
  rs=[];ds=[]
  for t in range(260,T-4):
    ids=np.where(lu[t]&(lu[t-10:t].sum(0)==0))[0]
    for i in ids:
      r1=C[t+1,i]/C[t,i]-1;pos=(C[t+1,i]-L[t+1,i])/(H[t+1,i]-L[t+1,i]+1e-9)
      if -0.07<=r1<=0.03 and pos<0.8 and np.isfinite(O[t+2,i]):
        rs.append(C[t+2+hold,i]/O[t+2,i]-1-0.002);ds.append(days[t])
  rs=np.array(rs);ds=np.array(ds)
  ys={y:f"{np.mean(rs[ds.astype('U4')==y]>0):.0%}/{rs[ds.astype('U4')==y].mean():+.2%}" for y in sorted(set(x[:4] for x in ds))}
  print(f"首板回调 持{hold+1}天: {len(rs)}笔 胜{np.mean(rs>0):.0%} 每笔{rs.mean():+.2%}",ys)
