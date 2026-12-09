import numpy as np
d=np.load('cache/full5.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV']; days=d['days']; syms=d['syms']
T,N=C.shape
pc=np.vstack([np.full((1,N),np.nan),C[:-1]])
ret=C/pc-1
lim=ret>=0.097
yr=np.array([int(x[:4]) for x in days])
# big winners: 20d forward close/close >=2 with first-in-episode
big=0;
types={'A横盘妖股':[], 'B趋势':[], 'C其他':[]}
rows=[]
for j in range(N):
  c=C[:,j]
  if np.isnan(c).sum()>T*0.5: continue
  t=260
  while t<T-25:
    if lim[t,j] and not lim[t-1,j] and np.isfinite(c[t-250:t+1]).all():
      # signal: first limit-up
      pr=c[t-250:t]
      rng=pr.max()/pr.min()
      r60=c[t-1]/c[t-61]-1
      ma120=c[t-120:t].mean()
      vr=V[t,j]/max(V[t-20:t,j].mean(),1)
      if t+1>=T: break
      eo=O[t+1,j]
      # unbuyable if next open ≥ limit (open>=pc*1.095)
      buyable= eo<c[t]*1.095
      fut=slice(t+1,t+21)
      hi=H[fut,j].max()/eo-1
      # stop first
      lo=L[fut,j]; hh=H[fut,j]
      stop=np.where(lo<=eo*0.92)[0]; tgt=np.where(hh>=eo*1.20)[0]
      s=stop[0] if len(stop) else 99; g=tgt[0] if len(tgt) else 99
      win= g<s; stp= s<=g and s<99
      cls='A横盘妖股' if (rng<1.8 and abs(r60)<0.25) else ('B趋势' if (c[t-1]>ma120 and r60>0.2) else 'C其他')
      rows.append((cls,yr[t],buyable,vr,hi,win,stp,c[t]/c[t-1]-1,j,t))
      t+=20
    t+=1
import collections
def rep(sel,name):
  if not sel: return
  n=len(sel); w=np.mean([r[5] for r in sel]); s=np.mean([r[6] for r in sel]); h=np.median([r[4] for r in sel])
  print(f'{name}: n={n} 先+20%={w:.1%} 先-8%={s:.1%} 20日最高中位={h:.1%}')
b=[r for r in rows if r[2]]
print('总信号',len(rows),'可买',len(b))
for k in types: rep([r for r in b if r[0]==k],k)
for k in types:
  for y in range(2021,2027): rep([r for r in b if r[0]==k and r[1]==y],f'  {k}{y}')
print('A类 放量>=3倍'); rep([r for r in b if r[0]=='A横盘妖股' and r[3]>=3],'A放量3x'); rep([r for r in b if r[0]=='A横盘妖股' and r[3]<3],'A放量<3x')
rep([r for r in b if r[0]=='B趋势' and r[3]>=3],'B放量3x')
# winners >100% in 20d
