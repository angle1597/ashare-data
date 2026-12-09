import numpy as np
d=np.load('cache/full.npz',allow_pickle=True);O,C,H,L,V=[d[k] for k in 'OCHLV'];syms=d['syms']
T,N=C.shape
main=np.array([s[-6:].startswith(('600','601','603','605','000','001','002','003')) for s in syms])
R=np.full_like(C,np.nan);R[1:]=C[1:]/C[:-1]-1
lim=(R>=0.095)
res={'A开盘买次日收卖':[],'B打二板次日开卖':[],'C打二板次日收卖':[],'D低位A':[],'E低位B':[]}
for t in range(250,T-3):
    with np.errstate(all='ignore'):
        first=main&lim[t]&(np.abs(C[t]-H[t])<1e-6)&(np.nansum(lim[t-20:t],0)==0)&(C[t]/C[t-20]-1<0.25)
        low=C[t]/np.nanmax(H[t-250:t],0)-1<-0.3
    for i in np.where(first)[0]:
        pc=C[t,i];o=O[t+1,i];lp=round(pc*1.1,2)
        if not np.isfinite(o): continue
        yizi=L[t+1,i]>=lp*0.999
        if not yizi and o<pc*1.095:
            r=C[t+2,i]/o-1-0.003; res['A开盘买次日收卖'].append((t,r))
            if low[i]: res['D低位A'].append((t,r))
        if not yizi and H[t+1,i]>=lp*0.999:
            rb=O[t+2,i]/lp-1-0.003; rc=C[t+2,i]/lp-1-0.003
            res['B打二板次日开卖'].append((t,rb)); res['C打二板次日收卖'].append((t,rc))
            if low[i]: res['E低位B'].append((t,rb))
h=T//2+125
for k,v in res.items():
    if not v: continue
    a=np.array(v);x=a[:,1];x=x[np.isfinite(x)];a=a[np.isfinite(a[:,1])]
    print(k,'n',len(x),'每笔%.2f%%'%(x.mean()*100),'胜率%.1f%%'%((x>0).mean()*100),'t%.2f'%(x.mean()/x.std()*len(x)**.5),'前%.2f%% 后%.2f%%'%(a[a[:,0]<h,1].mean()*100,a[a[:,0]>=h,1].mean()*100))
