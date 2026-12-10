import numpy as np
exec(open('t27a.py').read().split("# big winners")[0])
nl=lim.sum(axis=1)
def evalbuy(j,t):
  if t+1>=T-20: return None
  eo=O[t+1,j]
  if not np.isfinite(eo) or eo>=C[t,j]*1.095: return None
  lo=L[t+1:t+21,j]; hh=H[t+1:t+21,j]
  stop=np.where(lo<=eo*0.92)[0]; tgt=np.where(hh>=eo*1.20)[0]
  s=stop[0] if len(stop) else 99; g=tgt[0] if len(tgt) else 99
  return (g<s, s<=g and s<99, hh.max()/eo-1)
res={'A回踩不破+放量上攻':[],'B破位后放量上攻(对照)':[],'C断板次日买(无条件)':[]}
meta={k:[] for k in res}
for j in range(N):
  c=C[:,j]
  if np.isnan(c).sum()>T*0.5: continue
  t=30
  while t<T-25:
    # run end: lim[t-1] true, lim[t-2] true, lim[t] false
    if lim[t-1,j] and lim[t-2,j] and not lim[t,j]:
      k=t-1
      while k>0 and lim[k-1,j]: k-=1
      start=C[k-1,j]  # pre-first-board close
      if not np.isfinite(start): t+=1; continue
      # C: buy next open after break day
      r=evalbuy(j,t)
      if r: res['C断板次日买(无条件)'].append(r); meta['C断板次日买(无条件)'].append(yr[t])
      # scan pullback 2..10 days
      end=min(t+10,T-22); done=False
      for u in range(t+2,end+1):
        if lim[u,j]: break
        mn=C[t:u,j].min()
        shrink=V[u-1,j]<V[k:t,j].max()*0.6 if t>k else False
        up=C[u,j]>H[u-1,j] and V[u,j]>V[u-1,j]*1.3 and not lim[u,j] and C[u,j]>O[u,j]
        if up and shrink:
          key='A回踩不破+放量上攻' if mn>=start*1.0 else 'B破位后放量上攻(对照)'
          r=evalbuy(j,u)
          if r: res[key].append(r); meta[key].append(yr[u])
          break
      t+=10
    t+=1
for k,v in res.items():
  n=len(v)
  if n==0: print(k,0); continue
  print(f'{k}: n={n} 先+20%={np.mean([x[0] for x in v]):.1%} 先-8%={np.mean([x[1] for x in v]):.1%} 20日最高中位={np.median([x[2] for x in v]):.1%}')
  ys=np.array(meta[k])
  for y in range(2020,2027):
    s=[x for x,yy in zip(v,ys) if yy==y]
    if len(s)>=10: print(f'   {y} n={len(s)} {np.mean([x[0] for x in s]):.1%}/{np.mean([x[1] for x in s]):.1%}')
