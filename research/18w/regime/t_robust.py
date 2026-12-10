# 稳健性：冷门反弹池参数±一档、成本、持有期；以及主板等权池叠加择时（不利时换低波动大盘）
import numpy as np,pandas as pd,engine
from engine import *
from rules import *
P0=np.load('prep.npz',allow_pickle=True)
D=np.load('/workspace/work/ashare/cache/full5.npz',allow_pickle=True)
C=D['C'].astype(float);H_=D['H'].astype(float);V=D['V'].astype(float);C[C<=0]=np.nan;H_[H_<=0]=np.nan
M=P0['M'];LUa=P0['LU'];LIa=P0['LI']
from numpy.lib.stride_tricks import sliding_window_view as swv
N=C.shape[1];R=np.vstack([np.full((1,N),np.nan),C[1:]/C[:-1]-1]);bad=np.where(np.isfinite(R),np.abs(R)>0.25,False)
cs=np.cumsum(bad,0);badc=cs.copy();badc[61:]=cs[61:]-cs[:-61]
A=C*V;Z=np.nan_to_num(A);ca=np.cumsum(Z,0);cn=np.cumsum(np.isfinite(A),0);A20=np.full_like(A,np.nan);A20[20:]=(ca[20:]-ca[:-20])/np.maximum(cn[20:]-cn[:-20],1)
hi60=np.nanmax(swv(np.vstack([np.full((59,N),np.nan),H_]),60,axis=0),axis=2)
def pct(x,m):
    r=np.full(len(x),np.nan);idx=np.where(m)[0]
    if len(idx): o=np.argsort(np.argsort(x[idx]));r[idx]=(o+0.5)/len(idx)
    return r
def mkpool(qr,qa,qo):
    Pl=np.zeros_like(M)
    for t in range(61,len(C)):
        u=M[t]&(C[t]>=3)&~LUa[t]&(badc[t]==0)&np.isfinite(C[t-60])&np.isfinite(A20[t])
        if u.sum()<300: continue
        r20=LIa[t]/LIa[t-20]-1;off=C[t]/hi60[t]-1
        Pl[t]=u&(pct(r20,u)>=qr)&(pct(A20[t],u)<=qa)&(pct(off,u&np.isfinite(off))<=qo)
    return Pl
always=lambda t:1.0
rows=[]
def rec(lab,st):
    d=fmt(st);rows.append(dict(版本=lab,**d));print(lab,d['终值中位'],d['终值p10'],d['翻倍率'],d['年化中位'],d['回撤中位'],d['段1中位'],d['段2中位'],d['两段都赚比例'],flush=True)
base=engine.POOL.copy()
for lab,q in [('基准 涨幅≥60%/成交额≤20%/距高≤20%',None),('涨幅≥50%',(0.5,0.2,0.2)),('涨幅≥70%',(0.7,0.2,0.2)),('成交额≤15%',(0.6,0.15,0.2)),('成交额≤25%',(0.6,0.25,0.2)),('距高≤15%',(0.6,0.2,0.15)),('距高≤25%',(0.6,0.2,0.25))]:
    engine.POOL=base if q is None else mkpool(*q)
    for k,H,ntr in [(5,10,1),(1,10,5)]:
        st,_,_=evaluate(always,k=k,H=H,ntr=ntr,sims=30);rec(f'{lab} k{k}×{ntr}批 H{H}',st)
engine.POOL=base
for H in [8,12,15]:
    st,_,_=evaluate(always,k=5,H=H,sims=30);rec(f'持有期H={H} k5',st)
for c in [0.003,0.007,0.01]:
    st,_,_=evaluate(always,k=5,H=10,sims=30,cS=c);rec(f'成本{c*100:.1f}% k5 H10',st)
# 主板等权池 + 择时（有利持主板等权，不利换低波动大盘）
for name in ['全时持股','涨停-跌停非0~30','波动分位非50~80%','涨停-跌停非0~30且波动非50~80%','均线:>MA20','涨跌比>1']:
    st,_,_=evaluate(mk(name,1,0),pool='idx',alt='lv',k=1,H=10,sims=1);rec(f'主板等权池 择时:{name}(不利→低波大盘)',st)
pd.DataFrame(rows).to_csv('robust.csv',index=False)
