import numpy as np
d=np.load('cache/full.npz',allow_pickle=True)
O,C,H,L=[d[k].T for k in 'OCHL'];days=d['days']
import datetime
wd=np.array([datetime.date.fromisoformat(str(x)[:10]).weekday() for x in days])
n,T=C.shape
C=np.nan_to_num(C,nan=0);pc=np.roll(C,1,1)+1e-9;lim=(C/pc-1)>0.098;lim[:,0]=False
def run(name,cond):
    rs=[];ts=[];hit=0
    for i in range(0,n):
        for t in np.where(cond(i))[0]:
            if t<25 or t>T-13: continue
            e=O[i,t+1]
            if not e>0 or e/C[i,t]>1.098: continue
            r=None
            for k in range(t+1,t+11):
                if L[i,k]<=e*0.92:r=-.08;break
                if H[i,k]>=e*1.5:r=.5;break
            if r is None:r=C[i,t+10]/e-1
            if not np.isfinite(r):continue
            rs.append(r-.003);ts.append(t);hit+=H[i,t+1:t+11].max()>=e*1.5
    rs=np.array(rs);ts=np.array(ts);h=np.median(ts)
    print(name,len(rs),f"命中{hit/len(rs)*100:.2f}% 均{rs.mean()*100:.2f}% t={rs.mean()/rs.std()*len(rs)**.5:.1f} 前/后{rs[ts<h].mean()*100:.2f}/{rs[ts>=h].mean()*100:.2f}")
for w,nm in enumerate('周一 周二 周三 周四 周五'.split()):
    run('首板信号日'+nm,lambda i,w=w:np.where(lim[i]&~np.roll(lim[i],1)&(wd==w),True,False))
