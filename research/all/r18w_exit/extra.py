import numpy as np,json
SEL={"A":["固定持5日","涨15%后回落5%卖","涨停开板次日卖(无涨停则20日)","固定持10日"],"B":["首个不涨停日卖","固定持5日"],"C":["固定持10日","固定持5日","涨停开板次日卖(无涨停则20日)","涨20%后回落8%卖","固定持20日","涨15%后回落5%卖"]}
from entries import *
import core
def fixed_rules(p,ks):
  return {f'固定持{k}日':(np.full(len(p['P']),k),k) for k in ks}
def tstat_week(z,key='ex'):
  wk=z['ed']//5;u=np.unique(wk);m=np.array([z[key][wk==w].mean() for w in u])
  return m.mean()*100,m.mean()/m.std()*np.sqrt(len(m)),len(m)
def seq(z,seed,start=None):
  """one position at a time: when flat, take a random signal entering that day (or next available)."""
  rng=np.random.default_rng(seed);ed=z['ed'];xd=ed+z['h'].astype(int);r=z['r']
  order=np.argsort(ed);ed,xd,r=ed[order],xd[order],r[order]
  byday={}
  for j,e in enumerate(ed): byday.setdefault(e,[]).append(j)
  t=ed.min();eq=[1.0];dates=[t];free=t
  days_sorted=sorted(byday)
  k=0;nav=1.0;curve=[]
  import bisect
  while True:
    k=bisect.bisect_left(days_sorted,free)
    if k>=len(days_sorted): break
    d0=days_sorted[k];j=rng.choice(byday[d0])
    nav*=1+r[j];curve.append((xd[j],nav));free=xd[j]+1
  yrs=(curve[-1][0]-ed.min())/250
  nv=np.array([c[1] for c in curve]);dd=(nv/np.maximum.accumulate(nv)-1).min()
  return nav**(1/yrs)-1,dd,len(curve)
ENT={'A':pick(sig_a(20),1,20),'B':pick(sig_b(30),0,5),'C':pick(sig_c(),1,20)}
out={}
for en,lst in ENT.items():
  p=build(lst);rs=rules(p);rs.update(fixed_rules(p,(15,20)))
  for rn,(w,cap) in rs.items():
    z=evaluate(p,rn,w,cap);s=summ(z)
    mu,t,nw=tstat_week(z)
    sims=[seq(z,s0) for s0 in range(100)] if rn in SEL[en] else None
    out[f'{en}|{rn}']=dict(n=s['n'],mean=s['mean'],med=s['med'],daily=s['daily_bp'],ex_week=mu,t_ex=t,weeks=nw,years=s['years'],ydaily=s['ydaily'],
      seq=None if sims is None else dict(cagr_med=float(np.median([x[0] for x in sims]))*100,cagr_p10=float(np.percentile([x[0] for x in sims],10))*100,cagr_p90=float(np.percentile([x[0] for x in sims],90))*100,dd_med=float(np.median([x[1] for x in sims]))*100,trades=float(np.median([x[2] for x in sims]))))
    if sims: print(en,rn,out[f'{en}|{rn}']['seq'],flush=True)
json.dump(out,open('extra.json','w'),ensure_ascii=False,indent=1,default=float)
