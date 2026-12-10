# 数据准备：主板等权指数、市场状态、冷门反弹池（每日信号，只用t日收盘及以前）、低波动大盘篮子
import numpy as np, warnings; warnings.filterwarnings('ignore')
D=np.load('/workspace/work/ashare/cache/full5.npz',allow_pickle=True)
C=D['C'].astype(float);H=D['H'].astype(float);V=D['V'].astype(float)
for X in (C,H): X[X<=0]=np.nan
syms=[str(s) for s in D['syms']];days=np.array([str(x)[:10] for x in D['days']]);T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
PC=np.vstack([np.full((1,N),np.nan),C[:-1]]);R=C/PC-1
bad=np.abs(R)>0.25; bad=np.where(np.isfinite(R),bad,False)
Rc=np.where(np.isfinite(R)&~bad,R,0.0)
absR=np.where(np.isfinite(R)&~bad,np.abs(R),np.nan)
near5=((absR>0.0475)&(absR<0.0525)).astype(float)
def rsum(X,w):
    cs=np.cumsum(np.nan_to_num(X),0);o=cs.copy();o[w:]=cs[w:]-cs[:-w];return o
n5=rsum(near5,120)
big56=rsum((absR>0.056).astype(float),120)
ST=(n5>=3)&(big56==0)
LIM=np.where(ST,0.0475,0.095)
valid=np.isfinite(C)&(V>0)
LU=valid&(R>=LIM);LD=valid&(R<=-LIM)
M=main[None,:]&valid&~ST
LI=np.cumprod(1+Rc,0)
A=C*V
def rmean(X,w):
    Z=np.nan_to_num(X);cs=np.cumsum(Z,0);cn=np.cumsum(np.isfinite(X),0)
    o=np.full_like(X,np.nan);o[w:]=(cs[w:]-cs[:-w])/np.maximum(cn[w:]-cn[:-w],1);return o
A20=rmean(A,20)
# 主板等权指数（含ST以外全部主板有效股）
mv=main[None,:]&valid
mret=np.array([Rc[t,mv[t]].mean() if mv[t].any() else 0 for t in range(T)]);mret[0]=0
IDX=np.cumprod(1+mret)
# 状态原料
adv=(M&(R>0)).sum(1);dec=(M&(R<0)).sum(1)
nUP=(LU&M).sum(1);nDN=(LD&M).sum(1)
amt=np.nansum(np.where(mv,A,0),1)
S=np.load('/workspace/work/ashare/r18w_dragon/sentiment.npz',allow_pickle=True)
assert (np.array([str(x)[:10] for x in S['days']])==days).all()
yLU=S['yLU'];maxH=S['maxH']
# 冷门反弹池：每日 t 截面
hi60=np.full_like(C,np.nan)
from numpy.lib.stride_tricks import sliding_window_view as swv
pad=np.vstack([np.full((59,N),np.nan),H]);hi60=np.nanmax(swv(pad,60,axis=0),axis=2)
badc=rsum(bad.astype(float),61)
POOL=np.zeros((T,N),bool)
def pct(x,m):
    r=np.full(len(x),np.nan);idx=np.where(m)[0]
    if len(idx): o=np.argsort(np.argsort(x[idx]));r[idx]=(o+0.5)/len(idx)
    return r
LV=np.zeros((T,N),bool)  # 低波动大盘：成交额前300中60日波动最低50只
vol60=np.sqrt(np.maximum(rmean(Rc**2,60)-rmean(Rc,60)**2,0))
for t in range(61,T):
    u=M[t]&(C[t]>=3)&~LU[t]&(badc[t]==0)&np.isfinite(C[t-60])&np.isfinite(A20[t])
    if u.sum()<300: continue
    r20=LI[t]/LI[t-20]-1;off=C[t]/hi60[t]-1
    pr=pct(r20,u);pa=pct(A20[t],u);po=pct(off,u&np.isfinite(off))
    POOL[t]=u&(pr>=0.6)&(pa<=0.2)&(po<=0.2)
    v60=np.nanstd(np.where(np.isfinite(R[max(1,t-59):t+1])&~bad[max(1,t-59):t+1],R[max(1,t-59):t+1],np.nan),0)
    u2=M[t]&(C[t]>=3)&np.isfinite(A20[t])&np.isfinite(v60)
    idx=np.where(u2)[0];top=idx[np.argsort(-A20[t,idx])[:300]];lv=top[np.argsort(v60[top])[:50]]
    LV[t,lv]=True
np.savez_compressed('prep.npz',days=days,LI=LI,IDX=IDX,mret=mret,adv=adv,dec=dec,nUP=nUP,nDN=nDN,amt=amt,yLU=yLU,maxH=maxH,POOL=POOL,LV=LV,main=main,M=M,LU=LU,LD=LD,valid=valid)
print('pool size per day',np.percentile(POOL.sum(1)[100:],[10,50,90]))
y=np.array([d[:4] for d in days])
for yr in sorted(set(y)): s=y==yr; print(yr,'idx',round(IDX[s][-1]/IDX[s][0]-1,3),'nDN>=50 days',(nDN[s]>=50).sum())
print('IDX 2021-01-04..2026-11-30', IDX[np.searchsorted(days,'2026-11-30')]/IDX[np.searchsorted(days,'2020-12-31')])
