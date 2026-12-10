import numpy as np,pickle
d=np.load('cache/full5.npz',allow_pickle=True);C=d['C'].astype(float);V=d['V'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
fl=pickle.load(open('cache/float.pkl','rb'));FL=np.array([fl.get(s[-6:],np.nan) for s in syms])
R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1]);Rc=np.where(np.isfinite(R)&(np.abs(R)<0.25),R,0);LU=R>0.095
mkt=np.mean(Rc[:,main],1)
# precompute signals
g60=C/np.roll(C,60,0)-1;g60[:60]=np.nan
nlu=np.zeros_like(C);cs=np.cumsum(LU,0);nlu[60:]=cs[60:]-cs[:-60]
mx=np.full_like(C,np.nan)
for t in range(60,T): mx[t]=np.nanmax(R[t-59:t+1],0)
turn=np.full_like(C,np.nan);cv=np.nancumsum(np.nan_to_num(V),0)
turn[20:]=(cv[20:]-cv[:-20])/20/FL
ma20=np.full_like(C,np.nan);cc=np.cumsum(np.nan_to_num(C),0);ma20[20:]=(cc[20:]-cc[:-20])/20
sig=main[None,:]&(g60>=0.3)&(nlu==0)&(mx<0.07)&(C>=3)&~LU&np.isfinite(turn)
def run(slots,exit_ma=False,minturn_q=None,cost=0.0025,start=130):
  eq=1.0;curve=[];pos={};trades=[]
  for t in range(start,T-1):
    # mark-to-market day t+1 returns happen below; first process exits decided at close t
    cash_w=1.0/slots
    # exits at close t
    for i in list(pos):
      e=pos[i]
      held=t-e
      if held>=1 and ((LU[t-1,i] and not LU[t,i]) or held>=120 or (exit_ma and C[t,i]<ma20[t,i]) or not np.isfinite(C[t,i])):
        trades.append(C[t,i]/C[e,i]-1 if np.isfinite(C[t,i]) else -0.2);del pos[i];eq*=1-cost/slots
    # entries at close t (signal at t-1)
    if len(pos)<slots:
      cand=np.where(sig[t-1])[0];cand=[i for i in cand if i not in pos and np.isfinite(C[t,i]) and not LU[t,i]]
      if minturn_q is not None and len(cand):
        thr=np.nanquantile(turn[t-1][sig[t-1]],minturn_q);cand=[i for i in cand if turn[t-1,i]>=thr]
      cand=sorted(cand,key=lambda i:-turn[t-1,i])
      for i in cand[:slots-len(pos)]: pos[i]=t
    # return t->t+1
    r=np.mean([Rc[t+1,i] for i in pos]) if pos else 0.0
    eq*=1+r*len(pos)/slots;curve.append(eq)
  cu=np.array(curve);yrs=np.array(days[start+1:T]);dd=np.min(cu/np.maximum.accumulate(cu)-1)
  bm=np.cumprod(1+mkt[start+1:T]);n=len(cu)/244
  ann=cu[-1]**(1/n)-1;bann=bm[-1]**(1/n)-1
  by={};prev=1;pb=1
  for y in sorted(set(s[:4] for s in yrs)):
    m=np.array([s[:4]==y for s in yrs]);by[y]=(cu[m][-1]/prev-1-(bm[m][-1]/pb-1));prev=cu[m][-1];pb=bm[m][-1]
  tr=np.array(trades)
  return f"年化{ann*100:+.1f}%(主板{bann*100:+.1f}%) 最大回撤{dd*100:.0f}% 笔{len(tr)} 每笔中位{np.median(tr)*100:+.1f}% 胜率{np.mean(tr>0)*100:.0f}% 每年超额 "+" ".join(f"{y[2:]}:{v*100:+.0f}" for y,v in by.items())
for s in (2,5):
  print(f"{s}只 首涨停次日卖        ",run(s))
  print(f"{s}只 +仅高换手1/3       ",run(s,minturn_q=2/3))
  print(f"{s}只 +破20日线也卖      ",run(s,exit_ma=True))
