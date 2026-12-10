import numpy as np
d=np.load('/workspace/work/ashare/cache/full5.npz',allow_pickle=True)
C=d['C'].astype(float);H=d['H'].astype(float);O=d['O'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
C[:,~main]=np.nan
R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1])
VAL=np.isfinite(C)
LU=np.nan_to_num(R,nan=0)>0.095; LD=np.nan_to_num(R,nan=0)<-0.095
BAD=np.abs(np.nan_to_num(R,nan=0))>0.25
mkt=np.nanmean(np.where(np.abs(R)<0.25,R,np.nan),1);mkt=np.nan_to_num(mkt);MI=np.cumprod(1+mkt)
YR=np.array([int(x[:4]) for x in days])
W=61  # max path length after entry
def nan_roll_mean(X,k):
  out=np.full_like(X,np.nan)
  for t in range(k-1,len(X)): out[t]=np.nanmean(X[t-k+1:t+1],0) if True else 0
  return out
def ffill(X):
  X=X.copy()
  for t in range(1,len(X)):
    m=~np.isfinite(X[t]);X[t,m]=X[t-1,m]
  return X
CF=ffill(C)
MA={k:None for k in (3,5,10)}
def ma(k):
  if MA.get(k) is None:
    cs=np.nancumsum(np.nan_to_num(CF),0);m=np.full_like(CF,np.nan);m[k-1:]=(cs[k-1:]-np.vstack([np.zeros((1,N)),cs[:-k]]))/k;MA[k]=m
  return MA[k]

def dedupe(sig,gap):
  """first signal per stock after `gap` days without signal"""
  out=np.zeros_like(sig)
  for i in np.where(sig.any(0))[0]:
    ts=np.where(sig[:,i])[0];last=-10**9
    for t in ts:
      if t-last>gap: out[t,i]=True
      last=t
  return out

def build(entries):
  """entries: list of (e,i) entry day (buy at close e). returns path dict"""
  e=np.array([x[0] for x in entries]);i=np.array([x[1] for x in entries])
  idx=e[:,None]+np.arange(W)[None,:];ok=idx<T;idx2=np.minimum(idx,T-1)
  P=CF[idx2,i[:,None]];V_=VAL[idx2,i[:,None]]&ok
  L=LU[idx2,i[:,None]]&ok;D=LD[idx2,i[:,None]]&ok
  B=BAD[idx2,i[:,None]]&ok
  M={k:ma(k)[idx2,i[:,None]] for k in (3,5,10)}
  return dict(e=e,i=i,P=P,V=V_,L=L,D=D,B=B,M=M,ok=ok,idx=idx2)

def first_true(cond):
  """cond [n,W] -> first index with True (>=1), else -1"""
  c=cond.copy();c[:,0]=False
  has=c.any(1);f=np.argmax(c,1);f[~has]=-1;return f

def settle(p,want,cap):
  """apply cap and make exit sellable: must be valid day & not limit-down close (unless last avail)"""
  n=len(want);want=np.where((want<0)|(want>cap),cap,want)
  sellable=p['V']&~p['D']&p['ok']
  x=np.full(n,-1)
  for j in range(n):
    w=want[j]
    s=np.where(sellable[j,w:])[0]
    x[j]=w+s[0] if len(s) else -1
  return x

def rules(p,v=None):
  """returns dict name->(want index array, cap)"""
  P=p['P'];V=p['V'];L=p['L']
  out={}
  for k in (1,3,5,10): out[f'固定持{k}日']=(np.full(len(P),k),k)
  def dyn(name,want,cap=60):
    out[name]=(want,cap);out[name+'·≤5日']=(want,5)
  dyn('首个不涨停日卖',first_true(~L&V))
  for k in (3,5,10):
    dyn(f'跌破{k}日线卖',first_true((P<p['M'][k])&V))
  runmax=np.maximum.accumulate(np.where(V,P,-np.inf),1)
  for dd in (0.06,0.08,0.10,0.12,0.15):
    dyn(f'高点回落{int(dd*100)}%卖',first_true((P<=runmax*(1-dd))&V))
  # 涨停开板次日卖: after a limit-up during holding (day>=1), first non-LU day u, sell u+1; cap 20
  Lh=L.copy();Lh[:,0]=False
  seen=np.maximum.accumulate(Lh,1)
  open_=seen&~L&V;open_[:,0]=False
  f=first_true(open_);w=np.where(f>=0,f+1,-1)
  out['涨停开板次日卖(无涨停则20日)']=(w,20);out['涨停开板次日卖·≤5日']=(w,5)
  for act,dd in ((0.15,0.05),(0.20,0.03),(0.20,0.05),(0.20,0.08),(0.25,0.05)):
    actd=np.maximum.accumulate((P>=P[:,:1]*(1+act))&V,1)
    dyn(f'涨{int(act*100)}%后回落{int(dd*100)}%卖',first_true(actd&(P<=runmax*(1-dd))&V))
  return out

def evaluate(p,name,want,cap,cost=0.0025):
  x=settle(p,want,cap);n=len(x);j=np.arange(n)
  okx=x>0
  r=np.full(n,np.nan);h=np.full(n,np.nan)
  r[okx]=p['P'][j[okx],x[okx]]/p['P'][j[okx],0]-1;h[okx]=x[okx]
  # exclude trades with abnormal >25% day within [0..x]
  bad=np.array([p['B'][jj,:x[jj]+1].any() if x[jj]>0 else True for jj in range(n)])
  keep=okx&~bad
  ed=p['e'][keep];xd=ed+h[keep].astype(int)
  bm=MI[xd]/MI[ed]-1
  return dict(name=name,r=r[keep]-cost,g=r[keep],h=h[keep],y=YR[ed],ex=r[keep]-bm,ed=ed)

def summ(z):
  r,h,y=z['r'],z['h'],z['y']
  if len(r)==0: return None
  dly=r.sum()/h.sum()
  s=dict(n=len(r),mean=r.mean()*100,med=np.median(r)*100,win=(r>0).mean()*100,hold=h.mean(),
         daily_bp=dly*1e4,ann=((1+dly)**250-1)*100,exmean=z['ex'].mean()*100,
         p1=r[(y>=2021)&(y<=2023)].mean()*100 if ((y>=2021)&(y<=2023)).any() else np.nan,
         p2=r[y>=2024].mean()*100 if (y>=2024).any() else np.nan,
         m1=np.median(r[(y>=2021)&(y<=2023)])*100 if ((y>=2021)&(y<=2023)).any() else np.nan,
         m2=np.median(r[y>=2024])*100 if (y>=2024).any() else np.nan)
  s['years']={int(yy):round(r[y==yy].mean()*100,2) for yy in sorted(set(y))}
  s['ydaily']={int(yy):round(r[y==yy].sum()/h[y==yy].sum()*1e4,1) for yy in sorted(set(y))}
  s['pos_years']=sum(v>0 for v in s['years'].values())
  return s
