import numpy as np,pickle,datetime as dt
d=np.load('../cache/full5.npz',allow_pickle=True);C=d['C'].astype(float);H=d['H'].astype(float)
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
code=[s[-6:] for s in syms]
main=np.array([c[:3] in('600','601','603','605','000','001','002','003') for c in code])
mem=pickle.load(open('../cache/bk_members.pkl','rb'));bn=list(mem)
s2i={c:i for i,c in enumerate(code)};ind=np.full(N,-1)
for k,b in enumerate(bn):
  for s in mem[b]:
    if s[-6:] in s2i and ind[s2i[s[-6:]]]<0: ind[s2i[s[-6:]]]=k
R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1])
bad=np.abs(R)>0.25
LU=(R>0.095)&(np.abs(C-H)<1e-6*np.maximum(C,1)+0.005)  # close at limit-up (approx, 10%)
LUany=R>0.095
iso=[dt.date.fromisoformat(x).isocalendar()[:2] for x in days]
W=[t for t in range(T-1) if iso[t]!=iso[t+1]]+[T-1]   # last trading day of each week
W=np.array(W);K=len(W)
nobs=np.cumsum(np.isfinite(C),0)
# weekly return k: W[k-1]->W[k]; valid if buyable at W[k-1]
WR=np.full((K,N),np.nan);VAL=np.zeros((K,N),bool);BAD=np.zeros((K,N),bool)
for k in range(1,K):
  a,b=W[k-1],W[k]
  r=C[b]/C[a]-1
  bd=np.nanmax(np.where(np.isfinite(R[a+1:b+1]),np.abs(R[a+1:b+1]),0),0)>0.25
  ok=main&np.isfinite(r)&(C[a]>=3)&~LU[a]&(nobs[a]>=60)&~bd&np.isfinite(R[a])
  WR[k]=r;VAL[k]=ok;BAD[k]=bd
TOP=np.zeros((K,N),bool)
for k in range(1,K):
  idx=np.where(VAL[k])[0]
  if len(idx)>200: TOP[k,idx[np.argsort(-WR[k,idx])[:30]]]=True
np.savez('/tmp/r18w.npz',W=W,WR=WR,VAL=VAL,TOP=TOP,ind=ind,main=main,LU=LU,LUany=LUany,R=R)
pickle.dump(dict(bn=bn,days=days,syms=syms),open('/tmp/r18w_meta.pkl','wb'))
print(K,'weeks',days[W[1]],days[W[-1]],'ind coverage among main',(ind[main]>=0).mean(),'valid/wk',VAL.sum(1)[1:].mean())
