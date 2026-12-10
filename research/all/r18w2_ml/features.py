# 特征集（运行前固定，之后不再改）：全部只用 t 日收盘及以前数据；输出每日 T×N 截面分位特征（-0.5~0.5，缺失=0）
import numpy as np,pandas as pd,pickle,datetime as dt,time
t0=time.time()
d=np.load('/workspace/work/ashare/cache/full5.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV']
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
R=np.full_like(C,np.nan);R[1:]=C[1:]/C[:-1]-1
bad=np.abs(R)>0.25                       # 复权错误/新股
Rc=np.where(bad,0.0,R)                   # 回测用的清洗日收益（坏日按0）
LU=R>0.095; LD=R<-0.095
sealLU=LU&(C>=H*0.998); sealLD=LD&(C<=L*1.002)
AMT=C*V
DF=lambda a:pd.DataFrame(a)
def roll(a,w,f,mp=None): return getattr(DF(a).rolling(w,min_periods=mp or w),f)().values
lc=np.log(C)
def ret(k): out=np.full_like(C,np.nan); out[k:]=C[k:]/C[:-k]-1; return out
F={}
F['r1']=R; F['r5']=ret(5); F['r20']=ret(20); F['r60']=ret(60); F['r120']=ret(120)
F['vol5']=roll(Rc,5,'std'); F['vol20']=roll(Rc,20,'std'); F['vol60']=roll(Rc,60,'std')
a5=roll(AMT,5,'mean');a20=roll(AMT,20,'mean');a120=roll(AMT,120,'mean',60)
F['lamt20']=np.log(a20+1); F['amt5_20']=np.log((a5+1)/(a20+1)); F['amt20_120']=np.log((a20+1)/(a120+1))
F['off_hi60']=C/roll(H,60,'max')-1; F['off_hi250']=C/roll(H,250,'max',60)-1
F['off_lo60']=C/roll(L,60,'min')-1; F['off_lo250']=C/roll(L,250,'min',60)-1
F['lu5']=roll(LU.astype(float),5,'sum'); F['lu20']=roll(LU.astype(float),20,'sum'); F['ld20']=roll(LD.astype(float),20,'sum')
on=np.full_like(C,np.nan); on[1:]=np.log(O[1:]/C[:-1]); on=np.where(bad|~np.isfinite(on),0,on)
idr=np.log(C/O); idr=np.where(~np.isfinite(idr),0,idr)
F['on5']=roll(on,5,'sum'); F['id5']=roll(idr,5,'sum'); F['on20']=roll(on,20,'sum'); F['id20']=roll(idr,20,'sum')
rng_=H-L; F['clv']=np.where(rng_>0,(C-L)/np.where(rng_>0,rng_,1),0.5)
F['ma20dev']=C/roll(C,20,'mean')-1; F['lprice']=lc
F['maxr20']=roll(Rc,20,'max')
# 可交易/样本宇宙
hist=np.isfinite(DF(C).shift(120).values)
badrec=roll(bad.astype(float),120,'sum',1)>0
elig=main[None,:]&np.isfinite(C)&(C>=3)&(V>0)&hist&~badrec
buy=elig&~sealLU
# 行业（当前成分）
bk=pickle.load(open('/workspace/work/ashare/cache/bk_members.pkl','rb'))
s2i={s:i for i,s in enumerate(syms)};ind=np.full(N,-1)
for j,k in enumerate(bk):
    for s in bk[k]:
        if s in s2i and ind[s2i[s]]<0: ind[s2i[s]]=j
J=ind.max()+1;M=np.zeros((N,J));M[ind>=0,ind[ind>=0]]=1
def indmean(x):
    ok=elig&np.isfinite(x)&(np.abs(x)<2); s=np.where(ok,x,0)@M; c=ok.astype(float)@M
    im=np.where(c>=3,s/np.maximum(c,1),np.nan); out=im[:,np.maximum(ind,0)]; out[:,ind<0]=np.nan; return out
mk=lambda x:np.nanmean(np.where(elig&(np.abs(x)<2),x,np.nan),1)
m5=mk(F['r5']);m20=mk(F['r20'])
F['ind_r5']=indmean(F['r5'])-m5[:,None]; F['ind_r20']=indmean(F['r20'])-m20[:,None]
F['stk_vs_ind20']=F['r20']-indmean(F['r20'])
# 大盘状态（标量，过去250日z分），只以交互项进入截面模型
mret=np.nanmean(np.where(elig,Rc,np.nan),1); mret[0]=0
mr20=pd.Series(mret).rolling(20).sum(); mv20=pd.Series(mret).rolling(20).std()
nld=pd.Series((LD&main[None,:]).sum(1).astype(float)).rolling(5).mean()
z=lambda s:((s-s.rolling(250,min_periods=60).mean())/s.rolling(250,min_periods=60).std()).clip(-3,3).fillna(0).values
MK={'mkt_r20':z(mr20),'mkt_vol20':z(mv20),'mkt_ld5':z(np.log1p(nld))}
names=list(F)
def xrank(x,m):
    out=np.zeros_like(x,dtype=np.float32)
    for t in range(T):
        idx=np.where(m[t]&np.isfinite(x[t]))[0]
        if len(idx)<50: continue
        out[t,idx]=(pd.Series(x[t,idx]).rank().values-0.5)/len(idx)-0.5
    return out
X=np.zeros((len(names)+6,T,N),np.float32)
for i,k in enumerate(names): X[i]=xrank(F[k],elig)
# 交互：大盘状态×个股特征（固定6个）
inter=[('mkt_r20','r20'),('mkt_r20','vol20'),('mkt_vol20','r5'),('mkt_vol20','vol20'),('mkt_ld5','r5'),('mkt_ld5','lamt20')]
for j,(a,b) in enumerate(inter): X[len(names)+j]=X[names.index(b)]*MK[a][:,None].astype(np.float32)
names+= [f'{a}*{b}' for a,b in inter]
X[:,~elig]=0
np.save('X.npy',X)
np.savez('base.npz',Rc=Rc.astype(np.float32),C=C.astype(np.float32),elig=elig,buy=buy,sealLD=sealLD,days=np.array(days),syms=np.array(syms),names=np.array(names),mret=mret,
         **{k:v for k,v in MK.items()})
print('feat',len(names),X.shape,round(time.time()-t0),'s; elig/day',elig.sum(1)[[200,700,1499]])
