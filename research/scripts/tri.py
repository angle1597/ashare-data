exec(open('gdhs_regime.py').read().split("S0=S.copy()")[0])
import numpy as np, pandas as pd
d=np.load('cache/full5.npz',allow_pickle=True); V=d['V'].astype(float)
H=d['H'];L=d['L']
Tn=C.shape[0]
def tri_at(t,i,seg=15):
    if t<3*seg: return False
    hs=[np.nanmax(H[t-3*seg+k*seg+1:t-3*seg+(k+1)*seg+1,i]) for k in range(3)]
    ls=[np.nanmin(L[t-3*seg+k*seg+1:t-3*seg+(k+1)*seg+1,i]) for k in range(3)]
    return hs[0]<hs[1]<hs[2] and ls[0]>ls[1]>ls[2] and (hs[2]-ls[2])>1.3*(hs[0]-ls[0])
# vectorised full-market tri flag
seg=15
def segmax(A,f):
    out=np.full_like(A,np.nan)
    for t in range(seg,Tn): out[t]=f(A[t-seg+1:t+1],axis=0)
    return out
import warnings;warnings.filterwarnings('ignore')
HM=segmax(H,np.nanmax);LM=segmax(L,np.nanmin)
F=np.zeros(C.shape,bool)
for t in range(3*seg,Tn):
    h0,h1,h2=HM[t-2*seg],HM[t-seg],HM[t];l0,l1,l2=LM[t-2*seg],LM[t-seg],LM[t]
    F[t]=(h0<h1)&(h1<h2)&(l0>l1)&(l1>l2)&((h2-l2)>1.3*(h2-l2+0)*0+1.3*(h0-l0))
names={'金晶科技':'sh600586','皇氏集团':'sz002329','江苏有线':'sh600959'}
sl=list(d['syms'])
for nm,c in names.items():
    i=sl.index(c);ts=np.where(F[:,i])[0]
    # first fire of each cluster
    fs=[t for k,t in enumerate(ts) if k==0 or t-ts[k-1]>20]
    out=[]
    for t in fs:
        r=[C[min(t+h,Tn-1),i]/C[t,i]-1 for h in (20,60)]
        out.append(f"{days[t]} 20日{r[0]*100:+.0f}% 60日{r[1]*100:+.0f}%")
    print(nm,len(fs),'次:',' | '.join(out[-6:]))
# market-wide event study: first fire per 40 days
mk=np.nanmean(C[1:]/C[:-1]-1,axis=1)
rows=[]
for i in np.where(main)[0]:
    ts=np.where(F[:,i])[0];last=-99
    for t in ts:
        if t-last<40: continue
        last=t
        if t+1>=Tn: continue
        rec=[days[t][:4]]
        for h in (20,60,120):
            if t+h<Tn:
                rec.append(C[t+h,i]/C[t,i]-1-np.nanmean((C[t+h]/C[t]-1)[main]))
            else: rec.append(np.nan)
        rows.append([i,t]+rec)
E=pd.DataFrame(rows,columns=['i','t','y','r20','r60','r120'])
print('全主板扩散三角形 n=',len(E))
print(E[['r20','r60','r120']].mean().mul(100).round(2).to_dict(),'中位120:',round(E.r120.median()*100,2))
print(E.groupby('y')[['r20','r60','r120']].mean().mul(100).round(1))
# within cold pool signals
U=R[(R.n<1e4)&(R.chg<-10)&R.dv].copy()
U['tri']=[F[max(t-20,0):t+1,i].any() for t,i in zip(U.t0,U.i)]
for hz in (60,120):
    U[f'r{hz}']=[C[t+hz,i]/O[t,i]-1-np.nanmean((C[t+hz]/O[t]-1)[main]) if t+hz<Tn else np.nan for t,i in zip(U.t0,U.i)]
for k,g in U.groupby('tri'): print('冷门池 近20日扩散三角形' if k else '冷门池 无',len(g),'60日',round(g.r60.mean()*100,1),'120日',round(g.r120.mean()*100,1),'中位120',round(g.r120.median()*100,1))
np.save('cache/triF.npy',F)
