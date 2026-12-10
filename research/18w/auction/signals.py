# 生成各信号掩码（形状 T×N，已与可买 buy 相与）。y=t-1 的条件统一用 lag()
from core import *
import pandas as pd
def lag(x):
    o=np.zeros_like(x) if x.dtype==bool else np.full_like(x,np.nan)
    o[1:]=x[:-1];return o
Ry,HRy=lag(R),lag(HR)
LUy=lag(LU);LUyy=lag(LUy);LUyyy=lag(LUyy)
body_y=lag(C/O-1)
ushadow_y=lag((H-np.fmax(O,C))/P)
zhaban_y=(HRy>=0.095)&(Ry<0.095)
dayin_y=(body_y<=-0.05)
chonggao_y=(ushadow_y>=0.04)&(HRy>=0.05)&~zhaban_y
first_y=LUy&~LUyy
second_y=LUy&LUyy&~LUyyy
# 稳涨池（y收盘）：60日涨≥30%、60日无涨停、60日单日最大<7%
def back(x,k):
    o=np.full_like(x,np.nan);o[k:]=x[:-k];return o
r60=C/back(C,60)-1
Rn=np.nan_to_num(R,nan=0)
mx60=np.full_like(C,np.nan);lu60=np.zeros_like(C)
cs=np.cumsum(LU,0)
lu60[60:]=cs[60:]-cs[:-60]
from numpy.lib.stride_tricks import sliding_window_view as swv
mx60[59:]=swv(Rn,60,axis=0).max(-1)
steady=(r60>=0.30)&(lu60==0)&(mx60<0.07)&main[None,:]&(C>=3)
steady_y=lag(steady)
# 冷门反弹 R6（y收盘截面分位，主板价≥3）：前20日涨幅高40% + 20日均成交额最低20% + 距60日高最远20%
r20=C/back(C,20)-1
AMT=C*V;ca=np.cumsum(np.nan_to_num(AMT),0);amt20=np.full_like(C,np.nan);amt20[20:]=(ca[20:]-ca[:-20])/20
hi60=np.full_like(C,np.nan);hi60[59:]=swv(np.nan_to_num(H,nan=0),60,axis=0).max(-1)
off60=C/hi60-1
def xpct(x,m):
    out=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(m[t]&np.isfinite(x[t]))[0]
        if len(idx)<50: continue
        out[t,idx]=(pd.Series(x[t,idx]).rank().values-0.5)/len(idx)
    return out
univ=main[None,:]&(C>=3)&np.isfinite(r60)&(V>0)&~LU
cold=(xpct(r20,univ)>=0.6)&(xpct(amt20,univ)<=0.2)&(xpct(off60,univ)<=0.2)
cold_y=lag(cold)
np.savez_compressed('sig.npz',zhaban_y=zhaban_y,dayin_y=dayin_y,chonggao_y=chonggao_y,first_y=first_y,second_y=second_y,steady_y=steady_y,cold_y=cold_y,LUy=LUy)
print('ok',[(k,int((v&period[:,None]).sum())) for k,v in dict(zhaban=zhaban_y,dayin=dayin_y,chonggao=chonggao_y,first=first_y,second=second_y,steady=steady_y,cold=cold_y).items()])
