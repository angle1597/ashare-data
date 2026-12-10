import numpy as np,pickle
exec(open('slowclimb.py').read().split("k=list")[0])
fl=pickle.load(open('cache/float.pkl','rb'));FL=np.array([fl.get(s[-6:],np.nan) for s in syms])
tr=[]
for i in np.where(main&np.isfinite(FL))[0]:
  t=130
  while t<T-3:
    g=C[t,i]/C[t-60,i]-1 if np.isfinite(C[t-60,i]) else np.nan
    if np.isfinite(g) and g>=0.3 and C[t,i]>=3 and LU[t-59:t+1,i].sum()==0 and np.nanmax(R[t-59:t+1,i])<0.07:
      e=t+1;x=None
      for u in range(e+1,min(e+120,T-1)+1):
        if LU[u-1,i] and not LU[u,i]: x=u;break
      if x is None: x=min(e+120,T-1)
      if np.isfinite(C[x,i]) and np.isfinite(C[e,i]):
        tu=np.nanmean(V[t-19:t+1,i])/FL[i];vr=np.nanmean(V[t-19:t+1,i])/np.nanmean(V[t-119:t-19,i])
        tr.append((C[x,i]/C[e,i]-1-(MI[x]/MI[e]-1),C[x,i]/C[e,i]-1,tu,vr));t=x+1
      else: t+=1
    else: t+=1
a=np.array(tr)
for j,n in ((2,'入场前20日换手'),(3,'入场前20日量能/前100日')):
  q=np.quantile(a[:,j],[1/3,2/3]);g=np.digitize(a[:,j],q)
  print(n,' | '.join(f"{['低','中','高'][k]}:笔{(g==k).sum()} 超额均{a[g==k,0].mean()*100:+.1f}% 中位{np.median(a[g==k,0])*100:+.1f}% 绝对中位{np.median(a[g==k,1])*100:+.1f}%" for k in range(3)))
