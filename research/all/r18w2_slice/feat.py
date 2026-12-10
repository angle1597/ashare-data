# 日度候选面板：每个交易日 t（2021-01-04 起），主板可买候选（t收盘未涨停、价>=3），
# 特征只用 t 收盘及以前；标签 = 未来5/10日收益（t收盘起算）与 t+1 收盘起算的可交易版。
import numpy as np, pandas as pd, pickle
d=np.load('/workspace/work/ashare/cache/full5.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV']
syms=np.array([str(s) for s in d['syms']]);days=np.array([str(x)[:10] for x in d['days']]);T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
R=np.full_like(C,np.nan);R[1:]=C[1:]/C[:-1]-1
bad=np.abs(np.nan_to_num(R))>0.25
LU=np.nan_to_num(R)>=0.095
AMT=C*V
DF=lambda x:pd.DataFrame(x)
def roll(x,w,f,minp=None):
    r=getattr(DF(x).rolling(w,min_periods=minp or w),f)();return r.values
def lag(x,k):
    y=np.full_like(x,np.nan);y[k:]=x[:-k];return y
def lead(x,k):
    if k==0: return x
    y=np.full_like(x,np.nan);y[:-k]=x[k:];return y
F={}
for w in (5,20,60,120): F[f'r{w}']=C/lag(C,w)-1
F['vol20']=roll(R,20,'std')
F['amtr5']=roll(AMT,5,'mean')/lag(roll(AMT,60,'mean'),5)          # 近5日成交额/之前60日
F['amt20']=roll(AMT,20,'mean')
hi120=roll(H,120,'max');lo120=roll(L,120,'min');lo20=roll(L,20,'min');lo60=roll(L,60,'min')
F['off_hi120']=C/hi120-1; F['off_lo120']=C/lo120-1
F['dd120']=lo60/hi120-1                                            # 120日高点到近60日低点的跌幅
F['reb20']=C/lo20-1                                                # 距20日低点反弹
F['rng_pre']=lag(roll(H,120,'max'),5)/lag(roll(L,120,'min'),5)-1   # t-124..t-5 振幅
LUf=LU.astype(float)
F['lu5']=roll(LUf,5,'sum');F['lu10']=roll(LUf,10,'sum');F['lu20']=roll(LUf,20,'sum')
F['lu_pre']=lag(roll(LUf,120,'sum'),5)                             # t-124..t-5 涨停数
F['gap']=O/lag(C,1)-1
ma20=roll(C,20,'mean');ma60=roll(C,60,'mean')
F['trend']=((C>ma20)&(ma20>ma60)).astype(float)
F['r1']=R
badpast=roll(bad.astype(float),121,'max')>0
# 行业（当前成分，覆盖有限）
bk=pickle.load(open('/workspace/work/ashare/cache/bk_members.pkl','rb'));s2i={s:i for i,s in enumerate(syms)}
ind=np.full(N,-1)
for j,k in enumerate(bk):
    for s in bk[k]:
        if s in s2i and ind[s2i[s]]<0: ind[s2i[s]]=j
r5=F['r5'];lu5=F['lu5']
IR=np.full((T,len(bk)),np.nan);ILU=np.full((T,len(bk)),np.nan)
for j in range(len(bk)):
    m=(ind==j)&main
    x=np.where(np.abs(r5[:,m])<1,r5[:,m],np.nan)
    IR[:,j]=np.nanmean(x,1) if m.sum() else np.nan
    ILU[:,j]=(np.nan_to_num(lu5[:,m])>0).sum(1)
IRK=DF(IR).rank(axis=1,ascending=False).values   # 1=当日最强行业
F['ind_r5']=np.where(ind>=0,IR[:,np.maximum(ind,0)],np.nan)
F['ind_rk']=np.where(ind>=0,IRK[:,np.maximum(ind,0)],np.nan)
F['ind_lu']=np.where(ind>=0,ILU[:,np.maximum(ind,0)],np.nan)
for k in list(F): F[k]=F[k].astype(np.float32)
del hi120,lo120,lo20,lo60,ma20,ma60,IR,ILU,IRK,LUf
import gc;gc.collect()
# 标签
f5=lead(C,5)/C-1;f10=lead(C,10)/C-1
f5b=lead(C,6)/lead(C,1)-1;f10b=lead(C,11)/lead(C,1)-1
badfut=np.zeros_like(bad)
for k in range(1,11): badfut|=np.roll(bad,-k,0)
gapsum=np.zeros_like(C);gapmax=np.full_like(C,-9.)
for k in range(1,6):
    g=np.log(lead(O,k)/lead(C,k-1));gapsum+=np.nan_to_num(g);gapmax=np.maximum(gapmax,np.nan_to_num(g,nan=-9))
S0=np.where(days>='2021-01-04')[0][0]
TT=[];II=[];RK=[];NN=[];FO=[]
for t in range(S0,T-6):
    okp=main&np.isfinite(C[t])&(C[t]>=3)&~LU[t]&(V[t]>0)&~badpast[t]&np.isfinite(C[t-120])   # 只用过去信息（信号/组合用）
    fo=np.isfinite(f5[t])&~badfut[t]                                                          # 标签可用（仅用于描述统计）
    idx=np.where(okp)[0]
    if (okp&fo).sum()<300: continue
    f=f5[t,idx];fok=fo[idx];m=int(fok.sum())
    rk=np.full(len(f),-1,np.int32);ii=np.where(fok)[0];o=np.argsort(-f[ii]);rr=np.empty(m,np.int32);rr[o]=np.arange(m);rk[ii]=rr
    TT.append(np.full(len(idx),t,np.int16));II.append(idx.astype(np.int16));RK.append(rk);NN.append(np.full(len(idx),m,np.int16));FO.append(fok)
tt=np.concatenate(TT);ii=np.concatenate(II)
cols=dict(t=tt,i=ii,rank=np.concatenate(RK),n=np.concatenate(NN),fut_ok=np.concatenate(FO))
del TT,II,RK,NN,FO
for nm,x in [('f5',f5),('f10',f10),('f5b',f5b),('f10b',f10b),('gapmax',gapmax)]: cols[nm]=x[tt,ii].astype(np.float32)
del f5,f10,f5b,f10b,gapmax,gapsum,badfut;gc.collect()
for k in [k for k in F if k not in ('off_lo120','r1')]:
    cols[k]=F[k][tt,ii];del F[k]
del F;gc.collect()
df=pd.DataFrame(cols);del cols;gc.collect()
df['yr']=pd.Series(days[df.t.values]).str[:4].astype(int).values
df['top30']=(df['rank']>=0)&(df['rank']<30);df['bot30']=(df['rank']>=0)&(df['rank']>=df['n']-30)
df.to_pickle('panel_daily.pkl')
np.savez_compressed('arr.npz',days=days,syms=syms,main=main)
print(len(df),df.fut_ok.mean(),df.t.nunique(),days[df.t.min()],days[df.t.max()],'ind cov',df.ind_r5.notna().mean())
print(df.groupby('yr').agg(n=('f5','size'),days=('t','nunique'),top=('top30','sum')))
