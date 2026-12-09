import numpy as np
d=np.load('cache/full5.npz',allow_pickle=True)
C=d['C'].astype(float);V=d['V'].astype(float);days=d['days']
print(C.shape)
A=C*V
T,N=C.shape if C.shape[0]==len(days) else C.T.shape
if C.shape[0]!=len(days): C=C.T;A=A.T
yrs=np.array([str(x)[:4] for x in days])
res={}
for t in range(25,len(days)-21,20):
    a=np.nanmean(A[t-20:t],0);r5=C[t]/C[t-20]-1
    f=C[t+21]/C[t+1]-1  # buy next close approx
    ok=np.isfinite(a)&np.isfinite(f)&(C[t]>0)&(a>0)
    if ok.sum()<500: continue
    q=np.quantile(a[ok],[.2]);lo=ok&(a<=q[0])
    # composite: low amount + 20d weak (reversal)
    z=lambda x:(x-np.nanmean(x[ok]))/np.nanstd(x[ok])
    s=-z(np.log(a+1))-0.5*z(r5)
    top=ok&(s>=np.nanquantile(s[ok],.9))
    f=np.clip(f,-.5,1)
    res.setdefault(yrs[t],[]).append((np.nanmean(f[ok]),np.nanmean(f[lo]),np.nanmean(f[top])))
for y,v in sorted(res.items()):
    v=np.array(v)*100;print(y,len(v),'all %.2f lowamt %.2f composite %.2f'%tuple(v.mean(0)))
