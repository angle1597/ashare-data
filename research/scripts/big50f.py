import numpy as np
d=np.load('cache/full.npz',allow_pickle=True)
O,C,H,L=d['O'],d['C'],d['H'],d['L']
O,C,H,L=O.T,C.T,H.T,L.T
n,T=C.shape
C=np.nan_to_num(C,nan=0);pc=np.roll(C,1,1)+1e-9; lim=(C/pc-1)>0.098; lim[:,0]=False
res=[]
for name,cond in [('首板',lambda i,t:lim[i,t] and not lim[i,t-1] and not lim[i,t-2]),
                  ('首板+前20日涨幅<10%',lambda i,t:lim[i,t] and not lim[i,t-1] and C[i,t-1]/C[i,t-21]<1.10 and lim[i,t-20:t].sum()==0),
                  ('二板',lambda i,t:lim[i,t] and lim[i,t-1] and not lim[i,t-2])]:
    rs=[];ts=[];hit=0
    for i in range(n):
        for t in range(25,T-12):
            if not cond(i,t) or np.isnan(C[i,t]): continue
            e=O[i,t+1]
            if not e>0 or e/C[i,t]>1.098: continue  # 高开涨停买不进
            r=None
            for k in range(t+1,t+11):
                if L[i,k]<=e*0.92: r=-0.08;break
                if H[i,k]>=e*1.5: r=0.5;break
            if r is None: r=C[i,t+10]/e-1
            if not np.isfinite(r): continue
            rs.append(r-0.003);ts.append(t);hit+=H[i,t+1:t+11].max()>=e*1.5
    if not rs: print(name,0);continue
    rs=np.array(rs);ts=np.array(ts);h=np.median(ts)
    print(name,len(rs),f"命中{hit/len(rs)*100:.2f}% 均{rs.mean()*100:.2f}% 胜率{(rs>0).mean()*100:.0f}% t={rs.mean()/rs.std()*len(rs)**.5:.1f} 前/后{rs[ts<h].mean()*100:.2f}/{rs[ts>=h].mean()*100:.2f}")
