exec(open('gdhs_regime.py').read().split("S0=S.copy()")[0])
import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
d=np.load('cache/full5.npz',allow_pickle=True);H=d['H'].astype(float);L=d['L'].astype(float);V=d['V'].astype(float)
Tn=C.shape[0];seg=15
def sm(A,f):
    o=np.full_like(A,np.nan)
    for t in range(seg,Tn):o[t]=f(A[t-seg+1:t+1],axis=0)
    return o
HM=sm(H,np.nanmax);LM=sm(L,np.nanmin)
va=np.full_like(V,np.nan)
for t in range(20,Tn): va[t]=np.nanmean(V[t-20:t],0)
SQ=np.zeros(C.shape,bool)
for t in range(3*seg,Tn):
    h0,h1,h2=HM[t-2*seg],HM[t-seg],HM[t];l0,l1,l2=LM[t-2*seg],LM[t-seg],LM[t]
    SQ[t]=(h0>h1)&(h1>h2)&(l0<l1)&(l1<l2)&((h2-l2)<0.6*(h0-l0))
lim=lambda t,i:C[t,i]>=C[t-1,i]*1.095
def stats(rows,nm):
    E=pd.DataFrame(rows,columns=['i','t','y','r20','r60','h50','lb2'])
    if len(E)==0: print(nm,0);return E
    print(f"{nm}: n={len(E)} 20日超额{E.r20.mean()*100:+.1f}% 中位{E.r20.median()*100:+.1f}% 60日{E.r60.mean()*100:+.1f}% 20日内涨50% {E.h50.mean()*100:.1f}% 20日内出现2连板 {E.lb2.mean()*100:.1f}%")
    print('  分年20日:',E.groupby('y').r20.mean().mul(100).round(1).to_dict())
    return E
def fwd(i,t):
    b=O[t,i]
    r=[days[t][:4]]
    for h in (20,60): r.append(C[t+h,i]/b-1-np.nanmean((C[t+h]/O[t]-1)[main]) if t+h<Tn else np.nan)
    e=min(t+20,Tn-1);r.append(np.nanmax(H[t:e+1,i])/b-1>=0.5)
    r.append(any(lim(k,i) and lim(k+1,i) for k in range(t,e)))
    return r
A=[];B=[];base=[]
idx=np.where(main)[0]
for i in idx:
    last=-99;lastb=-99
    for t in np.where(SQ[:,i])[0]:
        if t-last>=40 and t+1<Tn: A.append([i,t+1]+fwd(i,t+1));last=t
    # breakout: within 10 days after squeeze, close > squeeze-end high*1.0 with vol>=2x, buy next open non-limit
    for t in np.where(SQ[:,i])[0]:
        if t-lastb<40: continue
        top=HM[t,i]
        for k in range(t+1,min(t+11,Tn-1)):
            if C[k,i]>top and V[k,i]>=2*va[k,i]:
                if O[k+1,i]<C[k,i]*1.095: B.append([i,k+1]+fwd(i,k+1))
                lastb=t;break
for i in idx[::7]:
    for t in range(60,Tn-1,40): base.append([i,t]+fwd(i,t))
stats(base,'随机基准')
EA=stats(A,'收敛三角形(挤压完成次日买)')
EB=stats(B,'收敛三角形放量向上突破(次日开盘买)')
# within cold pool
U=R[(R.n<1e4)&(R.chg<-10)&R.dv].copy()
U['sq']=[SQ[max(t-20,0):t+1,i].any() for t,i in zip(U.t0,U.i)]
for hz in (60,120):
    U[f'r{hz}']=[C[t+hz,i]/O[t,i]-1-np.nanmean((C[t+hz]/O[t]-1)[main]) if t+hz<Tn else np.nan for t,i in zip(U.t0,U.i)]
for k,g in U.groupby('sq'): print('冷门池 近20日收敛三角形' if k else '冷门池 无',len(g),'60日',round(g.r60.mean()*100,1),'120日',round(g.r120.mean()*100,1),'中位120',round(g.r120.median()*100,1))
np.save('cache/sqF.npy',SQ)
