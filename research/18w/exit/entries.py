import numpy as np
from core import *
def pick(sig,lag,gap):
  s=dedupe(sig,gap);out=[]
  for t,i in zip(*np.where(s)):
    e=t+lag
    if e>=T-1 or not VAL[e,i] or LU[e,i] or BAD[e,i] or C[e,i]<3: continue
    out.append((e,i))
  return sorted(out)
listed=np.zeros((T,N),bool);listed[60:]=VAL[:-60]&VAL[60:]
Rn=np.nan_to_num(R)
def lu_before(k):
  cs=np.cumsum(LU,0);prev=np.zeros_like(cs);prev[k+1:]=cs[k:-1]-cs[:-k-1];prev[1:k+1]=cs[:k]  # count LU in t-k..t-1
  return prev
def sig_a(look=20):
  return LU&(lu_before(look)==0)&listed&(C>=3)&~BAD
def sig_b(top=30):
  r5=np.full((T,N),np.nan);r5[5:]=C[5:]/C[:-5]-1
  bad5=np.zeros((T,N),bool)
  for k in range(5): bad5[5:]|=BAD[5-k:T-k]
  s=np.zeros((T,N),bool)
  for t in range(65,T):
    ok=np.isfinite(r5[t])&(C[t]>=3)&~bad5[t]&listed[t]
    idx=np.where(ok)[0]
    if len(idx)<top: continue
    s[t,idx[np.argsort(-r5[t,idx])[:top]]]=True
  return s&~LU   # close not at limit
def sig_c(g=0.30,maxd=0.07):
  s=np.zeros((T,N),bool)
  cs=np.cumsum(LU,0)
  for t in range(130,T):
    gg=C[t]/C[t-60]-1
    nlu=cs[t]-cs[t-60]
    mx=np.nanmax(R[t-59:t+1],0)
    s[t]=np.isfinite(gg)&(gg>=g)&(C[t]>=3)&(nlu==0)&(mx<maxd)
  return s
