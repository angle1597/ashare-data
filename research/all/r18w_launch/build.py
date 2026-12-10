# 启动特征：周面板构建。入场=每周最后一个交易日收盘(t)，出场=下一周最后一个交易日收盘。只用t及以前数据算特征。
import numpy as np,pandas as pd,pickle,datetime as dt,sys
OFF=int(sys.argv[1]) if len(sys.argv)>1 else 0
d=np.load('/workspace/work/ashare/cache/full5.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV']
syms=[str(s) for s in d['syms']];days=[str(x)[:10] for x in d['days']];T,N=C.shape
main=np.array([s[-6:][:3] in('600','601','603','605','000','001','002','003') for s in syms])
R=np.full_like(C,np.nan);R[1:]=C[1:]/C[:-1]-1
bad=np.abs(R)>0.25   # 复权错误/新股首日
LU=(R>0.095)
# 行业（当前成分，幸存者偏差）
bk=pickle.load(open('/workspace/work/ashare/cache/bk_members.pkl','rb'))
ind=np.full(N,-1);s2i={s:i for i,s in enumerate(syms)};bkn=list(bk)
for j,k in enumerate(bkn):
    for s in bk[k]:
        if s in s2i and ind[s2i[s]]<0: ind[s2i[s]]=j
# 周末交易日
wk=[dt.date.fromisoformat(x).isocalendar()[:2] for x in days]
ends=[t-OFF for t in range(T-1) if wk[t]!=wk[t+1]]   # 最后一周(未完)不算; OFF=1 即周四收盘入场(稳健性)
def pct(x,m):  # 周内截面分位(0-1)，仅在m内
    r=np.full(len(x),np.nan);idx=np.where(m&np.isfinite(x))[0]
    if len(idx): r[idx]=(pd.Series(x[idx]).rank(method='average').values-0.5)/len(idx)
    return r
AMT=C*V
rows=[];prevstreak=np.zeros(N);prevt=None
wr_hist={}
for k in range(len(ends)-1):
    t,e=ends[k],ends[k+1]
    # 连续强势周（本周涨幅>主板中位）——用 t 及以前
    if prevt is not None:
        wr=C[t]/C[prevt]-1;med=np.nanmedian(wr[main&np.isfinite(wr)])
        strong=np.nan_to_num(wr)>med
        prevstreak=np.where(strong,prevstreak+1,0)
    prevt=t
    if t<125: continue
    fwd=C[e]/C[t]-1
    winbad=bad[t-60:e+1].any(0)
    ok=main&np.isfinite(C[t])&np.isfinite(fwd)&(C[t]>=3)&~LU[t]&~winbad&np.isfinite(C[t-60])&(V[t]>0)
    idx=np.where(ok)[0]
    if len(idx)<300: continue
    f=fwd[idx];order=np.argsort(-f);rk=np.empty(len(f),int);rk[order]=np.arange(len(f))
    c=C[:t+1]
    r5=C[t]/C[t-5]-1;r20=C[t]/C[t-20]-1;r60=C[t]/C[t-60]-1
    lu20=LU[t-19:t+1].sum(0);lu5=LU[t-4:t+1].sum(0);lupre=LU[t-119:t-4].sum(0)
    hi60=np.nanmax(H[t-59:t+1],0);hi250=np.nanmax(H[max(t-249,0):t+1],0)
    vr5=np.nanmean(V[t-4:t+1],0)/np.nanmean(V[t-24:t-4],0)
    vr20=np.nanmean(V[t-19:t+1],0)/np.nanmean(V[t-79:t-19],0)
    vol20=np.nanstd(R[t-19:t+1],0)
    amt=np.nanmean(AMT[t-19:t+1],0)
    rng_=H[t]-L[t];clv=np.where(rng_>0,(C[t]-L[t])/np.where(rng_>0,rng_,1),0.5)
    # 行业：上周（入场前5日）行业等权涨幅、行业内5日内涨停股数
    indr=np.full(N,np.nan);indlu=np.full(N,np.nan);indsz=np.full(N,np.nan)
    m5=main&np.isfinite(r5)&(np.abs(r5)<1)
    for j in range(len(bkn)):
        mm=(ind==j)
        if mm.sum()==0: continue
        sel=mm&m5
        indr[mm]=np.nanmean(r5[sel]) if sel.any() else np.nan
        indlu[mm]=(lu5[mm&main]>0).sum();indsz[mm]=(mm&main).sum()
    pa=pct(amt,ok)
    df=pd.DataFrame(dict(t=t,date=days[t],yr=int(days[t][:4]),sym=[syms[i][-6:] for i in idx],
        fwd=f,rank=rk,n=len(idx),
        r5=r5[idx],r20=r20[idx],r60=r60[idx],lu20=lu20[idx],lu5=lu5[idx],
        first_lu=((lu5>0)&(lupre==0))[idx].astype(int),
        off60=(C[t]/hi60-1)[idx],off250=(C[t]/hi250-1)[idx],vr5=vr5[idx],vr20=vr20[idx],vol20=vol20[idx],
        price=C[t,idx],amt_pct=pa[idx],ind_r5=indr[idx],ind_lu=indlu[idx],ind_n=indsz[idx],
        streak=prevstreak[idx],fri=R[t,idx],clv=clv[idx],
        r5p=pct(r5,ok)[idx],r20p=pct(r20,ok)[idx]))
    rows.append(df)
df=pd.concat(rows,ignore_index=True)
df['top30']=df['rank']<30;df['top300']=df['rank']<300;df['bot30']=df['rank']>=df['n']-30
# 同周相对收益
df['exc']=df.fwd-df.groupby('t').fwd.transform('mean')
df.to_pickle('/workspace/work/ashare/r18w_launch/panel.pkl' if OFF==0 else f'/workspace/work/ashare/r18w_launch/panel_off{OFF}.pkl')
print(len(df),'行',df.t.nunique(),'周',df.date.min(),df.date.max(),'行业覆盖',df.ind_r5.notna().mean().round(3))
print(df.groupby('yr').agg(n=('fwd','size'),weeks=('t','nunique'),mean=('fwd','mean'),med=('fwd','median')))
