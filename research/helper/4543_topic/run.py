#!/usr/bin/env python3
"""4543 62冷门池入选规则参数邻域逐点稳健性审计(只判定不采纳).
事前写死扰动点(运行前固定,不事后挑),共9个扰动点+1基准复现:
 价格阈值: floor=2.5 / 3.5 / 4.0 (基准3.0;改elig宇宙,分位随之重算;对照基准固定>=3不变)
 财报不亏: 基准引擎无财报过滤(4533 elig仅价/ST/bad60/上市>=120+分位);扰动=elig层加PIT
   最新已披露(pubDate<=信号日t-1) epsTTM>0 / netProfit>0 / roeAvg>0,无财报fail-closed剔除
 封死判定: 基准 lu=R>=9.5%&C>=H*0.999(入场剔),dn=R<=-9.5%&C<=L*1.001(离场顺延);
   loose=R>=9%剔/R<=-9%顺延(不看H/L); strict=R>=9.8%&C>=H*0.9995 / R<=-9.8%&C<=L*1.0005;
   noseal=不剔封涨停入场、不因跌停顺延(仅停牌顺延)
其余冻结: 主板/点时isST/含退市/上市>=120/bad60=0/pr>0.6/pa<=0.2/po<=0.2/爆发日raw>20弃权/
 8槽30种子/t收盘入场->t+10收盘/成本0.25/0.5/1%/段分割2023-12-29.
邻域结果不升级为新规则,不扫阈值救活,formal_pass=0.
复跑: python3 run.py > output.txt (只读本地18w-work面板+fin_bs.csv.gz)
"""
import pathlib, datetime, warnings
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} K=8 seeds=30 costs=0.25/0.5/1% neighbourhood_points=9+base (audit only, no adoption)")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31'); L_=e-s+1
assert days[t23]=='2023-12-29'
print(f"WINDOW {days[s]}..{days[e]} days={L_} seg_split={days[t23]} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")
print("PREREGISTERED points: price_floor=[2.5,3.5,4.0] fin=[epsTTM>0,netProfit>0,roeAvg>0 PIT elig fail-closed] seal=[loose9.0,strict9.8,noseal] base=floor3.0/nofin/seal9.5HL trials=9_perturbation+1_base")

# PIT fin matrices: latest pubDate<=day value per stock
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",usecols=['code','pubDate','epsTTM','netProfit','roeAvg'])
fin['code']=fin['code'].str.replace('.','',regex=False)
fin=fin.dropna(subset=['pubDate']).sort_values(['code','pubDate'])
day_arr=np.array(days)
sym_idx={s:i for i,s in enumerate(syms)}
FIN={}
for col in ('epsTTM','netProfit','roeAvg'):
    M=np.full((T,N),np.nan)
    for code,g in fin.groupby('code'):
        if code not in sym_idx: continue
        j=sym_idx[code]; pub=g['pubDate'].astype(str).str[:10].values; val=g[col].values.astype(float)
        k=np.searchsorted(pub,day_arr,side='right')-1
        ok=k>=0; M[ok,j]=val[k[ok]]
    FIN[col]=M
    cov=np.isfinite(M[s:e+1][:,main]).mean()
    print(f"FIN_COVERAGE col={col} mainboard_stockday_finite_share={cov:.4f} latest_pubDate={fin['pubDate'].max()}")

# benchmark fixed (price>=3) as control, canonical 4533
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=(main[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
cnt_b=elig_b.sum(1); r_b=np.where(cnt_b>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt_b,1),0.0)
months={}
for t in range(s,e):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1/len(idx))*(1+R[t,idx])/(1+r_b[t]); tgt=np.zeros(N); tgt[nxt]=1/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def bench_nav(rate):
    nav=np.zeros(L_); eq=1.0
    for k,t in enumerate(range(s,e+1)):
        eq*=(1+r_b[t])
        if t==e or days[t+1][:7]!=days[t][:7]: eq*=(1-rate*months.get(days[t][:7],0.0))
        nav[k]=eq
    return nav
COSTS=(0.0025,0.005,0.01); K=8
bench={r:bench_nav(r) for r in (0.0,)+COSTS}
for rate in (0.0,)+COSTS:
    b=bench[rate]; print(f"BENCH rate={rate:.4f} term={b[-1]:.4f} dd={np.min(b/np.maximum.accumulate(b)-1):.4f} seg1={b[t23-s]:.4f} seg2={b[-1]/b[t23-s]:.4f}")
assert abs(bench[0.0][-1]-1.3380)<5e-5 and abs(bench[0.005][-1]-1.2434)<5e-5
print(f"REPLICA_OK bench gross={bench[0.0][-1]:.4f} cost05={bench[0.005][-1]:.4f}")

wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_endk); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk); wk_yr=np.array([int(days[s+k][:4]) for k in wk_endk[1:]])
def weekly_log(nav): return np.diff(np.log(nav[wk_endk]))
def ols(y,x):
    n=len(y); X=np.column_stack([np.ones(n),x]); coef,_,_,_=np.linalg.lstsq(X,y,rcond=None)
    resid=y-X@coef; s2=float(resid@resid/(n-2)); cov=s2*np.linalg.inv(X.T@X); se=np.sqrt(np.diag(cov))
    return float(coef[0]*52),float(coef[0]/se[0])
def tstat(v): return float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
bench_wk={r:weekly_log(b) for r,b in bench.items()}
print(f"WEEKS n_ret={len(wk_endk)-1} seg1={int((wk_yr<=2023).sum())} seg2={int((wk_yr>=2024).sum())}")

SEALS={
 'base':(traded&(R>=0.095)&(Cf>=Hf*0.999), traded&(R<=-0.095)&(Cf<=Lf*1.001)),
 'loose':(traded&(R>=0.09), traded&(R<=-0.09)),
 'strict':(traded&(R>=0.098)&(Cf>=Hf*0.9995), traded&(R<=-0.098)&(Cf<=Lf*1.0005)),
 'noseal':(np.zeros_like(traded), np.zeros_like(traded)),
}
def build_cv(price_floor=3.0, fin_col=None, seal='base'):
    elig=main&traded&(nhist>=120)&(Cf>=price_floor)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    if fin_col: elig=elig&(FIN[fin_col]>0)  # NaN>0 False = fail-closed
    def pct(x):
        Pp=np.full_like(x,np.nan)
        for t in range(T):
            ii=np.where(elig[t])[0]
            if len(ii)<300: continue
            o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
        return Pp
    pr,pa,po=pct(r20),pct(amt20),pct(off60)
    mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
    luS,dnS=SEALS[seal]; cv={}; raw_days=0; burst=0
    for t in range(s,e):
        raw=int(mask[t-1].sum())
        if raw>0: raw_days+=1
        if raw>20: burst+=1; continue
        ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
        if len(ii): cv[t]=ii
    funnel=dict(elig_stockdays=int(elig[s:e+1].sum()),raw_cand=int(mask[s-1:e].sum()),
                burst_days=burst,cand_days=len(cv),cand_total=sum(len(v) for v in cv.values()))
    return cv,dnS,funnel
def run62(cv,dnS,seed,cost):
    rng=np.random.default_rng(seed); cap=np.full(K,1.0/K)
    hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); legs=0; defer=0
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j]:
                if (traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e:
                    cap[j]*=float(P[t,hold_i[j]]/ent_f[j]-cost); legs+=1; hold_i[j]=-1
                else: defer+=1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]; held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    return eq,legs,defer

POINTS=[('base',dict()),('price2.5',dict(price_floor=2.5)),('price3.5',dict(price_floor=3.5)),
        ('price4.0',dict(price_floor=4.0)),('fin_epsTTM',dict(fin_col='epsTTM')),
        ('fin_netProfit',dict(fin_col='netProfit')),('fin_roeAvg',dict(fin_col='roeAvg')),
        ('seal_loose',dict(seal='loose')),('seal_strict',dict(seal='strict')),('seal_noseal',dict(seal='noseal'))]
base_term05=None
for name,kw in POINTS:
    cv,dnS,fn=build_cv(**kw)
    print(f"FUNNEL point={name} elig_stockdays={fn['elig_stockdays']} raw_cand={fn['raw_cand']} burst_days={fn['burst_days']} cand_days={fn['cand_days']} cand_total={fn['cand_total']}")
    if name=='base': assert fn['cand_total']==6258 and fn['cand_days']==1182
    for cost in COSTS:
        rr=[run62(cv,dnS,sd,cost) for sd in range(30)]
        eqs=np.array([x[0] for x in rr]); legs=np.median([x[1] for x in rr]); defer=np.median([x[2] for x in rr])
        med=np.median(eqs,axis=0); y=weekly_log(med); x=bench_wk[cost]
        a1,t1=ols(y[wk_yr<=2023],x[wk_yr<=2023]); a2,t2=ols(y[wk_yr>=2024],x[wk_yr>=2024])
        term=np.median(eqs[:,-1])
        if name=='base' and cost==0.005: base_term05=term
        print(f"POINT point={name} cost={cost:.4f} term_med={term:.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
              f"dd_med={np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]):.4f} seg1_term={np.median(eqs[:,t23-s]):.4f} seg2_term={np.median(eqs[:,-1]/eqs[:,t23-s]):.4f} "
              f"week_t={tstat(y):.3f} excess_t={tstat(y-x):.3f} seg1_alpha={a1:.4f} seg1_t={t1:.2f} seg2_alpha={a2:.4f} seg2_t={t2:.2f} legs_med={legs:.0f} defer_med={defer:.0f}")
assert base_term05 is not None and abs(base_term05-2.7307)<5e-5, base_term05
print(f"REPLICA_OK base term_med_cost05={base_term05:.4f} cand=6258/1182 (4533)")
print("TRIALS perturbation_points=9 (price3+fin3+seal3) + base_replica=1; each 30seeds x 3costs; no threshold scan, no adoption")
print("NOTE fin filter absent in frozen engine; fin points ADD PIT filter at elig level (ranks recomputed), missing fin fail-closed; price points recompute ranks; bench control fixed >=3")
print("formal_pass=0 (neighbourhood sensitivity audit only; no new parameter adopted, frozen 62 unchanged, paper 0/30)")
