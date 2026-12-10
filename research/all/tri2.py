exec(open('gdhs_regime.py').read().split("S0=S.copy()")[0])
import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
d=np.load('cache/full5.npz',allow_pickle=True);H=d['H'].astype(float);L=d['L'].astype(float)
Tn=C.shape[0];F=np.load('cache/triF.npy');seg=15
def sm(A,f):
    o=np.full_like(A,np.nan)
    for t in range(seg,Tn):o[t]=f(A[t-seg+1:t+1],axis=0)
    return o
HM=sm(H,np.nanmax);LM=sm(L,np.nanmin)
rows=[]
for i in np.where(main)[0]:
    last=-99
    for t in np.where(F[:,i])[0]:
        if t-last<40: continue
        last=t;up=HM[t,i];dn=LM[t,i]
        for k in range(t+1,min(t+21,Tn-1)):
            typ='向上破位' if C[k,i]>up else ('向下破位' if C[k,i]<dn else None)
            if typ:
                b=O[k+1,i];rec=[typ,days[k][:4]]
                for h in (20,60):
                    rec.append(C[k+h,i]/b-1-np.nanmean((C[k+h]/O[k+1]-1)[main]) if k+h<Tn else np.nan)
                rows.append(rec);break
        else: rows.append(['20日内未破位',days[t][:4],np.nan,np.nan])
E=pd.DataFrame(rows,columns=['typ','y','r20','r60'])
for k,g in E.groupby('typ'):
    if g.r20.notna().sum()==0: print(k,len(g));continue
    yr=g.groupby('y').r20.mean()
    print(f"{k}: n={len(g)} 20日{g.r20.mean()*100:+.1f}% 中位{g.r20.median()*100:+.1f}% 60日{g.r60.mean()*100:+.1f}% 正年份{(yr>0).sum()}/{len(yr)}",dict(yr.mul(100).round(1)))
U=R[(R.n<1e4)&(R.chg<-10)&R.dv].copy()
print('冷门池全部户数期样本 n=',len(U),'期数',U.t0.nunique() if 't0' in U else '')
