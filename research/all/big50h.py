import numpy as np
d=np.load('cache/full.npz',allow_pickle=True)
O,C,H,L=[d[k].T for k in 'OCHL']
n,T=C.shape
C=np.nan_to_num(C,nan=0);pc=np.roll(C,1,1)+1e-9; lim=(C/pc-1)>0.098; lim[:,0]=False
for name,lo,hi,first in [('涨停次日开盘-3~0%',-.03,0,False),('涨停次日低开>3%',-1,-.03,False),('首板次日开盘-3~0%',-.03,0,True),('涨停次日平开0~2%',0,.02,False)]:
    rs=[];ts=[];hit=0
    for i in range(n):
        for t in np.where(lim[i,25:T-13])[0]+25:
            if first and lim[i,t-1]: continue
            e=O[i,t+1]
            if not e>0: continue
            g=e/C[i,t]-1
            if not(lo<=g<hi) or e/C[i,t]>1.098: continue
            r=None
            for k in range(t+1,t+11):
                if L[i,k]<=e*0.92: r=-0.08;break
                if H[i,k]>=e*1.5: r=0.5;break
            if r is None: r=C[i,t+10]/e-1
            if not np.isfinite(r): continue
            rs.append(r-0.003);ts.append(t);hit+=H[i,t+1:t+11].max()>=e*1.5
    rs=np.array(rs);ts=np.array(ts);h=np.median(ts)
    print(name,len(rs),f"命中{hit/len(rs)*100:.2f}% 均{rs.mean()*100:.2f}% 胜率{(rs>0).mean()*100:.0f}% t={rs.mean()/rs.std()*len(rs)**.5:.1f} 前/后{rs[ts<h].mean()*100:.2f}/{rs[ts>=h].mean()*100:.2f}")
