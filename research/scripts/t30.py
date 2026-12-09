import numpy as np,pickle,bisect,datetime,collections
d=np.load('cache/full5.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV']; days=[str(x) for x in d['days']]; syms=[str(x) for x in d['syms']]
T,N=C.shape; c2i={s:i for i,s in enumerate(syms)}
ev=pickle.load(open('cache/events5.pkl','rb'))
def ev1(j,t):
  if t+21>=T: return None
  eo=O[t+1,j]
  if not np.isfinite(eo) or eo>=C[t,j]*1.095: return None
  lo=L[t+1:t+21,j];hh=H[t+1:t+21,j]
  s=np.where(lo<=eo*0.92)[0];g=np.where(hh>=eo*1.2)[0]
  s=s[0] if len(s) else 99;g=g[0] if len(g) else 99
  return g<s, s<=g and s<99, C[min(t+20,T-1),j]/eo-1-0.004
res=collections.defaultdict(list)
seen=set()
for code,nm,ts,typ,ti in ev:
  j=c2i.get(('sh' if code[0]=='6' else 'sz')+code)
  if j is None or 'ST' in nm: continue
  ds=(datetime.datetime.utcfromtimestamp(ts/1000)+datetime.timedelta(hours=8)).strftime('%Y-%m-%d')
  t=bisect.bisect_left(days,ds)
  if t<61 or t>=T or (code,typ,t//10) in seen: continue
  seen.add((code,typ,t//10))
  r=ev1(j,t)
  if r is None: continue
  dd=C[t,j]/np.nanmax(C[t-60:t+1,j])-1
  y=days[t][:4]
  for k in [typ,typ+('|跌>20%' if dd<-0.2 else '|跌<20%')]: res[(k)].append((r,y))
# baseline: random sample
rng=np.random.default_rng(0);base=[]
for _ in range(20000):
  t=rng.integers(61,T-25);j=rng.integers(0,N)
  if np.isfinite(C[t,j]) and np.isfinite(C[t-60,j]):
    r=ev1(j,t)
    if r: base.append((r,days[t][:4]))
res['基线随机日']=base
for k,v in sorted(res.items()):
  if len(v)<40: continue
  a=np.mean([x[0][0] for x in v]);b=np.mean([x[0][1] for x in v]);m=np.nanmean([x[0][2] for x in v]);md=np.nanmedian([x[0][2] for x in v])
  yy=collections.defaultdict(list)
  for x in v: yy[x[1]].append(float(x[0][0])-float(x[0][1]))
  print(f'{k} n={len(v)} 先+20% {a*100:.1f}% 先-8% {b*100:.1f}% 20日均{m*100:+.1f}% 中位{md*100:+.1f}% 分年(达标-止损pt)',{y:round(np.mean(z)*100) for y,z in sorted(yy.items())})
