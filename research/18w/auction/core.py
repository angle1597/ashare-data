# 竞价信号检验：公共数据。决策只用 t-1 收盘及以前 + t 开盘价；t 开盘价买入。
import numpy as np
d=np.load('/workspace/work/ashare/cache/full5.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV']
days=np.array([str(x)[:10] for x in d['days']]);syms=[str(s) for s in d['syms']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
P=np.full_like(C,np.nan);P[1:]=C[:-1]           # 前收
R=C/P-1                                          # 日涨幅
G=O/P-1                                          # 竞价（开盘）涨幅
HR=H/P-1
LU=R>=0.095; LD=R<=-0.095
bad=np.abs(R)>0.25
def roll_any(m,a,b):  # 对每个t，m[t+a..t+b] 任一
    out=np.zeros_like(m,bool)
    for k in range(a,b+1):
        if k>=0: out[:T-k]|=m[k:]
        else: out[-k:]|=m[:T+k]
    return out
badw=roll_any(np.nan_to_num(bad),-5,5)
# 退出价（相对 t 开盘买入价）
def sh(x,k):
    o=np.full_like(x,np.nan)
    if k>0:o[:-k]=x[k:]
    else:o[:]=x
    return o
EX={'当日收(参考)':C/O-1,'次日开':sh(O,1)/O-1,'次日收':sh(C,1)/O-1,'持3日收':sh(C,3)/O-1,'持5日收':sh(C,5)/O-1}
yr=np.array([int(x[:4]) for x in days])
period=(days>='2021-01-04')&(days<='2026-11-30')
# 可买：主板、t日开盘价>=3、开盘未涨停、无坏数据、有开盘
buy=main[None,:]&np.isfinite(O)&np.isfinite(P)&(O>=3)&(G<0.095)&~badw&(V>0)&period[:,None]
# 市场竞价情绪：昨日涨停股（主板）今日平均竞价涨幅；t开盘可得
yLUm=np.vstack([np.zeros((1,N),bool),LU[:-1]])&main[None,:]
with np.errstate(all='ignore'):
    aucS=np.array([np.nanmean(G[t][yLUm[t]&np.isfinite(G[t])]) if yLUm[t].any() else np.nan for t in range(T)])
nDN=(LD&main[None,:]).sum(1); nLU=(LU&main[None,:]).sum(1)
nDNy=np.r_[0,nDN[:-1]]; nLUy=np.r_[0,nLU[:-1]]
# ST 近似（只用 t-1 及以前）：近120日出现过“±5%附近且收在最高/最低”的日子，且近20日无|涨跌|>5.3%
lim5=((np.abs(np.abs(R)-0.05)<=0.003)&((np.abs(C-H)<1e-6)|(np.abs(C-L)<1e-6)))
big=np.abs(R)>0.053
def rsum(m,w):
    c=np.cumsum(np.nan_to_num(m).astype(int),0);o=c.copy();o[w:]=c[w:]-c[:-w];return o
st_raw=(rsum(lim5,120)>=1)&(rsum(big,20)==0)
ST=np.zeros_like(st_raw);ST[1:]=st_raw[:-1]   # 截至 t-1
buy_all=buy.copy()
buy=buy&~ST
