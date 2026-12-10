# 线索2：稳涨（60日涨>=30%、60日无涨停、单日最大<7%）事件层：成交额分位分组、ST/低价过滤、两段
import numpy as np
from common import *
g60=kret(60)
csLU=np.cumsum(LU,0);nlu=np.zeros_like(C);nlu[60:]=csLU[60:]-csLU[:-60]
mx=np.full_like(C,np.nan)
from numpy.lib.stride_tricks import sliding_window_view as swv
Rn=np.where(np.isfinite(R)&~bad,R,-1.0)
mx[59:]=swv(Rn,60,axis=0).max(2)
csB=np.cumsum(bad,0);nb=np.zeros_like(C);nb[60:]=csB[60:]-csB[:-60]
A250=rmean(A,250)
qA=np.full_like(C,np.nan);qAr=np.full_like(C,np.nan)
for t in range(60,T):
    U=main&np.isfinite(A20[t])&np.isfinite(C[t])
    idx=np.where(U)[0];qA[t,idx]=(np.argsort(np.argsort(A20[t,idx]))+0.5)/len(idx)
    x=A20[t]/A250[t];idx=np.where(U&np.isfinite(x))[0];qAr[t,idx]=(np.argsort(np.argsort(x[idx]))+0.5)/len(idx)
SIG_RAW=main[None,:]&(g60>=0.3)&(nlu==0)&(mx<0.07)&(nb==0)&np.isfinite(C)
SIG=SIG_RAW&~ST&(C>=3)
np.savez_compressed('slow_sig.npz',SIG=SIG,SIG_RAW=SIG_RAW,qA=qA,qAr=qAr)
if __name__=='__main__':
    tr=[]
    for i in np.where(main)[0]:
        t=130
        while t<T-3:
            if SIG_RAW[t,i]:
                e=t+1
                if not np.isfinite(C[e,i]) or LU[e,i]: t+=1;continue
                x=None
                for u in range(e+1,min(e+120,T-1)+1):
                    if LUprev[u,i] and not LU[u,i] and not LD[u,i] and np.isfinite(C[u,i]): x=u;break
                if x is None: x=min(e+120,T-1)
                r=LI[x,i]/LI[e,i]-1;b=np.prod(1+mkt[e+1:x+1])-1
                tr.append((t,i,r,r-b,x-e,SIG[t,i],qA[t,i],qAr[t,i]));t=x+1
            else: t+=1
    a=np.array(tr,dtype=float);tt=a[:,0].astype(int);y=yrs[tt];keep=days[tt]>='2021-01-01'
    a=a[keep];y=y[keep];h1=y<='2023'
    def line(m,name):
        r=a[m,2];ex=a[m,3]
        print(f"{name:28s} 笔{m.sum():5d} 均{r.mean()*100:+.1f}% 中{np.median(r)*100:+.1f}% 超额均{ex.mean()*100:+.1f}% 胜{(r>0).mean()*100:.0f}% 持{a[m,4].mean():.0f}日 | 21-23均{a[m&h1,2].mean()*100 if (m&h1).any() else 0:+.1f} 24-26均{a[m&~h1,2].mean()*100 if (m&~h1).any() else 0:+.1f} |"+' '.join(f"{yy[2:]}:{a[m&(y==yy),2].mean()*100:+.1f}" for yy in sorted(set(y)) if (m&(y==yy)).any()))
    allm=np.ones(len(a),bool);flt=a[:,5]>0
    line(allm,'全部(含ST/低价)');line(~flt,'被ST/低价过滤掉的');line(flt,'过滤后')
    for nm,col in (('成交额截面分位',6),('成交额/250日均',7)):
        for lo,hi,lab in ((0,1/3,'低'),(1/3,2/3,'中'),(2/3,1.01,'高'),(0.8,1.01,'前20%')):
            line(flt&(a[:,col]>=lo)&(a[:,col]<hi),f'过滤后·{nm}{lab}')
