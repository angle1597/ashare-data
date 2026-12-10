import numpy as np
D=np.load('/workspace/work/ashare/cache/full5.npz',allow_pickle=True)
O=D['O'].astype(float);C=D['C'].astype(float);H=None;L=None;V=D['V'].astype(float)
syms=[str(s) for s in D['syms']];days=np.array([str(x)[:10] for x in D['days']]);T,N=C.shape
for X in (O,C): X[X<=0]=np.nan
del H,L,D
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
Cf=C.copy()
for _t in range(1,T):
    _m=~np.isfinite(Cf[_t]);Cf[_t,_m]=Cf[_t-1,_m]
PC=np.vstack([np.full((1,N),np.nan),Cf[:-1]])   # 上一个交易日收盘（跨停牌）
R=C/PC-1
bad=np.abs(R)>0.25           # 仅23例（多为复牌巨幅波动），收益照算，只用于信号排除
Rc=np.where(np.isfinite(R),R,0.0)
# 疑似ST：过去120日内 |涨跌|落在4.75%~5.25% 的天数>=3 且最大|涨跌|<5.6%
absR=np.where(np.isfinite(R)&~bad,np.abs(R),np.nan)
near5=((absR>0.0475)&(absR<0.0525)).astype(float)
cs=np.cumsum(near5,0);n5=np.zeros_like(cs);n5[120:]=cs[120:]-cs[:-120];n5[:120]=cs[:120]
mxa=np.full_like(C,np.nan)
from numpy.lib.stride_tricks import sliding_window_view as swv
pad=np.vstack([np.full((119,N),np.nan),absR])
mxa=np.nanmax(swv(pad,120,axis=0),axis=2) if False else None
def rolling_nanmax(X,w):
    out=np.full_like(X,np.nan)
    for t in range(X.shape[0]):
        out[t]=np.nanmax(X[max(0,t-w+1):t+1],0) if t>=0 else np.nan
    return out
import warnings;warnings.filterwarnings('ignore')
mxa=rolling_nanmax(absR,120)
ST=(n5>=3)&(mxa<0.056)
LIM=np.where(ST,0.0475,0.095)
LU=R>=LIM; LD=R<=-LIM            # 收盘涨/跌停（近似）
LUf=np.where(np.isfinite(C),LU,np.nan)
for _t in range(1,T):
    _m=~np.isfinite(LUf[_t]);LUf[_t,_m]=LUf[_t-1,_m]
LUprev=np.vstack([np.zeros((1,N),bool),np.nan_to_num(LUf[:-1])>0])   # 上一个交易日是否涨停
A=C*V                             # 成交额（粗略复权价×量，仅作截面排序）
def rmean(X,w):
    Z=np.nan_to_num(X);cs=np.cumsum(Z,0);cn=np.cumsum(np.isfinite(X),0)
    out=np.full_like(X,np.nan);out[w:]=(cs[w:]-cs[:-w])/np.maximum(cn[w:]-cn[:-w],1);return out
A20=rmean(A,20)
def lag(X,k):
    out=np.full_like(X,np.nan);out[k:]=X[:-k];return out
def ret_k(k):
    # 收益指数（去掉坏日）
    return None
LI=np.cumprod(1+Rc,0)            # 个股连续收益指数（复权断点处置零）
def kret(k): return LI/lag(LI,k)-1
valid=np.isfinite(C)
UNIV=main[None,:]&valid&~ST&(C>=3)
nDN=(LD&main[None,:]&~ST&valid).sum(1); nUP=(LU&main[None,:]&~ST&valid).sum(1)
mkt=np.array([Rc[t,main&valid[t]].mean() if (main&valid[t]).any() else 0 for t in range(T)])
yrs=np.array([d[:4] for d in days])
