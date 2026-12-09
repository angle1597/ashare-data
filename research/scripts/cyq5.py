import numpy as np,pickle
d=np.load('cache/full5.npz',allow_pickle=True);O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV'];syms=[str(s) for s in d['syms']];days=[str(x) for x in d['days']]
T,N=C.shape;fl=pickle.load(open('cache/float.pkl','rb'))
F=np.array([fl.get(s[-6:],np.nan) for s in syms])
tr=np.clip(V*100/F,0,1);tr=np.nan_to_num(tr)
B=150
lo=np.nanmin(L,0)*0.95;hi=np.nanmax(H,0)*1.05
grid=np.exp(np.log(lo)[:,None]+(np.log(hi)-np.log(lo))[:,None]*np.linspace(0,1,B)[None,:])  # N,B
dist=np.zeros((N,B))
PR=np.full((T,N),np.nan);CONC=np.full((T,N),np.nan);PEAK=np.full((T,N),np.nan)
for t in range(T):
    l,h,c=L[t],H[t],C[t];ok=np.isfinite(l)&np.isfinite(h)&np.isfinite(c)&(tr[t]>0)
    a=(l+h+c)/3 if True else c
    # triangular on [l,h] peak at avg
    g=grid
    w=np.where(g<=a[:,None],(g-l[:,None])/np.maximum(a-l,1e-9)[:,None],(h[:,None]-g)/np.maximum(h-a,1e-9)[:,None])
    w=np.clip(np.nan_to_num(w),0,None);w[(g<l[:,None])|(g>h[:,None])]=0
    s=w.sum(1);nz=s==0
    # flat day: put at nearest bin
    idx=np.argmin(np.abs(g-np.nan_to_num(c)[:,None]),1);w[nz,idx[nz]]=1;s=w.sum(1)
    w=w/s[:,None]
    r=tr[t][:,None]
    first=dist.sum(1)==0
    dist=np.where(ok[:,None],np.where(first[:,None],w,dist*(1-r)+w*r),dist)
    tot=dist.sum(1)
    if t<60: continue
    cum=np.cumsum(dist,1)/np.maximum(tot,1e-12)[:,None]
    PR[t]=np.sum(dist*(g<=c[:,None]),1)/np.maximum(tot,1e-12)
    i5=np.argmax(cum>=0.05,1);i95=np.argmax(cum>=0.95,1)
    p5=g[np.arange(N),i5];p95=g[np.arange(N),i95]
    CONC[t]=(p95-p5)/(p95+p5)
    PEAK[t]=g[np.arange(N),np.argmax(dist,1)]
np.savez_compressed('cache/cyq5.npz',PR=PR,CONC=CONC,PEAK=PEAK)
print('ok',np.nanmedian(CONC[-1]),np.nanmedian(PR[-1]))
