"""508 冷门池与大盘beta: 周收益对主板等权代理回归alpha/beta/t, 剔beta超额 (497干净口径62冷门池). 沪深300本地无序列, 未核实, 用472 PIT主板等权作大盘代理."""

import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
G=[elig&(pr>0.6),elig&(pa<=0.2),elig&(po<=0.2)]
mask=G[0]&G[1]&G[2]
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
ma120=pd.Series(lvl).rolling(120).mean().values; bull=lvl>ma120  # regime known at day close; weekly label uses prior trading day
di={x:i for i,x in enumerate(days)}
S,E=di["2021-01-04"],di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
base_n=int(elig[S-1:E-1].sum())
print(f"FUNNEL elig_signal_stockdays={base_n} per_day={base_n/(E-S-1):.1f}")
for i,nm in enumerate(["G1_r20>0.6","G2_amt20<=0.2","G3_off60<=0.2"]):
    pas=int(G[i][S-1:E-1].sum()); print(f"FUNNEL {nm} pass={pas} share={pas/base_n:.4f}")
print(f"FUNNEL mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} zero_cand_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1}")
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
gone=main&(last_tr<E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (delisted vs long-suspension not distinguished, unverified)")
cand=[None]*T; cand_rand=[None]*T; gate=np.zeros(T,bool); gate[S:E]=above[S-1:E-1]
skip=0; denom=0
for t in range(S,E):
    if above[t-1]:
        b=mask[t-1]&traded[t]; denom+=int(b.sum())
        idx=np.where(b&~luS[t])[0]; skip+=int(b.sum()-len(idx))
        if len(idx): cand[t]=idx
        rb=elig[t-1]&traded[t]&~luS[t]
        ridx=np.where(rb)[0]
        if len(ridx): cand_rand[t]=ridx
tot=sum(len(c) for c in cand if c is not None)
print(f"FUNNEL CLEAN cand_total={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} cand_from_gone={sum(int(gone[c].sum()) for c in cand if c is not None)}")
print(f"FUNNEL RANDOM elig_pool_gate_days_cells={sum(len(c) for c in cand_rand if c is not None)}")

def run_port(cand_,gate_,seeds,start=S,end=E,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01),banned=None):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1)); alltrades=[]; expos=np.zeros((len(seeds),end-start+1))
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; ban=[False]*K
        eq=np.zeros((end-start+1,nc)); tl=0; trades=[]
        bset=banned[si] if banned is not None else set()
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    gross=P[t,i]/P[ent[j],i]
                    mult=np.ones(nc) if ban[j] else (gross-costs)
                    cap[j]*=mult; tl+=1
                    trades.append(dict(entry=ent[j],exit=t,sym=i,slot=j,gross=float(gross),banned=bool(ban[j])))
                    hold[j]=-1; ban[j]=False
            if t<end and gate_[t] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; ban[j]=(t,int(i)) in bset
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0 and not ban[j]: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0); expos[si,t-start]=(v.sum(0)[2]-sum(cap[j,2] for j in range(K) if hold[j]<0))/max(v.sum(0)[2],1e-12)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        curves.append(eq); ntr[si]=tl; alltrades.append(trades)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,trades=alltrades,expos=expos)
COSTS=["0%","0.25%","0.5%","1%"]
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
# 472 baseline
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1)
r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
months={}
for t in range(S,E):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1.0/len(idx))*(1+R[t,idx])/(1+r_b[t])
    tgt=np.zeros(N); tgt[nxt]=1.0/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def base_curve(rate):
    eq=np.ones(E-S+1); v=1.0
    for i,t in enumerate(range(S,E+1)):
        v*=(1+r_b[t])
        if t==E or days[t+1][:7]!=days[t][:7]: v*=(1-rate*months.get(days[t][:7],0.0))
        eq[i]=v
    return eq
yrs=np.array([int(x[:4]) for x in days])
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate); pk=np.maximum.accumulate(eq); s1=eq[di["2023-12-29"]-S]
    yr=" ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021,2027)) if rate==0 else ""
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} term_excl_first={eq[-1]/eq[0]:.4f} {yr}")
def weekly(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
    return out
dd=days[S+1:E+1]
def wk_seedmean(curves_ci):
    lr=np.diff(np.log(np.maximum(curves_ci,1e-12)),axis=1)
    wk=np.array([list(weekly(dd,lr[i]).values()) for i in range(lr.shape[0])])
    keys=list(weekly(dd,lr[0]).keys())
    return keys,wk.mean(0),wk
def wk_base(rate):
    lr=np.diff(np.log(base_curve(rate)))
    return np.array(list(weekly(dd,lr).values()))
def tline(label,ex):
    if len(ex)<3 or np.std(ex,ddof=1)==0:
        print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% t=NA"); return
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
full=run_port(cand,gate,range(30))
for ci,c in enumerate(COSTS):
    print(f"FULL CLEAN cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f}",flush=True)
rand=run_port(cand_rand,gate,range(1000,1030))
for ci,c in enumerate(COSTS):
    print(f"FULL RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}",flush=True)
keys,wk,wk_all=wk_seedmean(full["curves"][:,:,2])
_,wk_rand,_=wk_seedmean(rand["curves"][:,:,2])
for lab,wb in (("BASE_gross",wk_base(0.0)),("BASE_0.5%",wk_base(0.005)),("RANDOM_0.5%",wk_rand)):
    print(f"WEEKLY CLEAN@0.5% vs {lab} strat_wk_mean={wk.mean()*100:.4f}% ctrl_wk_mean={wb.mean()*100:.4f}%")
    tline(f"WEEKLY CLEAN@0.5% vs {lab}",wk-wb)
# trade count / independent weeks
all_e=[tr["entry"] for trs in full["trades"] for tr in trs]
print(f"TRADES total_all_seeds={len(all_e)} per_seed_med={int(np.median(full['ntr']))} entry_weeks_unique={len(set(dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in all_e))} signal_gate_days={int(gate[S:E].sum())}")

print("TRIALS 1 clean calibre x3 costs + yearly/half standalone + regime split (descriptive, no search/selection); random control 30 seeds")
# standalone segments / years / halves
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30"),("2024-25","2024-01-02","2025-12-31")):
    s0,e0=seg_bounds(a,b); o=run_port(cand,gate,range(30),start=s0,end=e0)
    print(f"SEGMENT {seg} {days[s0]}..{days[e0]} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS)))
for y in range(2021,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
    o=run_port(cand,gate,range(30),start=s0,end=e0)
    print(f"YEAR {y} {days[s0]}..{days[e0]} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS))+f" occ={o['occ'].mean():.2f}",flush=True)
    for h,(ha,hb) in enumerate(((f"{y}-01-01",f"{y}-06-30"),(f"{y}-07-01",f"{y}-12-31")),1):
        hs,he=seg_bounds(ha,hb); hs=max(hs,S); he=min(he,E)
        if he-hs<20: continue
        oh=run_port(cand,gate,range(30),start=hs,end=he)
        print(f"HALF {y}H{h} {days[hs]}..{days[he]} standalone: "+" | ".join(f"{c} {summ(oh,ci)}" for ci,c in enumerate(COSTS))+f" occ={oh['occ'].mean():.2f}",flush=True)
# continuous attribution: per-seed daily log increments grouped (0.5%)
curves=full["curves"][:,:,2]
lr=np.diff(np.log(np.maximum(curves,1e-12)),axis=1)  # cols = days S+1..E
attr_dates=days[S+1:E+1]
def attr(label,sel):
    per=lr[:,sel].sum(1)
    print(f"ATTR {label}: ndays={int(sel.sum())} log_med={np.median(per):.4f} exp_med={np.exp(np.median(per)):.4f} log_p10={np.percentile(per,10):.4f} log_p90={np.percentile(per,90):.4f}")
    return per
tot=lr.sum(1); print(f"ATTR TOTAL log_med={np.median(tot):.4f} exp_med={np.exp(np.median(tot)):.4f} (vs terminal med ratio, first-day excl)")
per_year={}
for y in range(2021,2027):
    sel=np.array([x.startswith(str(y)) for x in attr_dates]); per_year[y]=attr(f"YEAR{y}",sel)
    print(f"ATTR_SHARE YEAR{y} share_of_total_log_med={np.median(per_year[y]/np.where(np.abs(tot)>1e-9,tot,np.nan)):.4f}")
for lab,ys in (("2021-23",(2021,2022,2023)),("2024-25",(2024,2025)),("2024-26",(2024,2025,2026)),("2026",(2026,)),("EXCL_2024-25",(2021,2022,2023,2026))):
    sel=np.array([int(x[:4]) in ys for x in attr_dates]); per=attr(lab,sel)
    print(f"ATTR_SHARE {lab} share_of_total_log_med={np.median(per/np.where(np.abs(tot)>1e-9,tot,np.nan)):.4f}")
for y in range(2021,2027):
    for h,ms in ((1,range(1,7)),(2,range(7,13))):
        sel=np.array([(int(x[:4])==y and int(x[5:7]) in ms) for x in attr_dates])
        if sel.sum()>20: attr(f"{y}H{h}",sel)
# regime attribution by prior-day bull (lvl>ma120 at t-1)
bull_prior=bull[S:E]  # for return day S+1..E, prior day index S..E-1
for lab,sel in (("BULL_prior_lvl>ma120",bull_prior),("BEAR_prior_lvl<=ma120",~bull_prior)):
    per=attr(lab,sel)
    print(f"ATTR_SHARE {lab} share_of_total_log_med={np.median(per/np.where(np.abs(tot)>1e-9,tot,np.nan)):.4f} day_share={sel.mean():.4f}")
# baseline yearly/half gross for context
for y in range(2021,2027):
    sel=(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)
    print(f"BASE_YEAR {y} gross={np.prod(1+r_b[sel]):.4f} ndays={int(sel.sum())}")
# weekly t by year / segment / regime (vs base gross, base 0.5, random)
wb_g,wb_c=wk_base(0.0),wk_base(0.005)
# week regime: majority bull_prior within week
wk_bull={}
for x,bv in zip(dd,bull_prior):
    kk=dt.date.fromisoformat(x).isocalendar()[:2]; wk_bull.setdefault(kk,[]).append(bool(bv))
is_bull=np.array([np.mean(wk_bull[k])>=0.5 for k in keys])
for lab,wb in (("BASE_gross",wb_g),("BASE_0.5%",wb_c),("RANDOM_0.5%",wk_rand)):
    ex=wk-wb
    for y in range(2021,2027):
        sel=np.array([k[0]==y for k in keys]); tline(f"WEEKLY_YEAR {y} vs {lab}",ex[sel])
    for seg,ys in (("2021-23",(2021,2022,2023)),("2024-25",(2024,2025)),("2024-26",(2024,2025,2026)),("2026",(2026,))):
        sel=np.array([k[0] in ys for k in keys]); tline(f"WEEKLY_SEG {seg} vs {lab}",ex[sel])
    tline(f"WEEKLY_BULL vs {lab}",ex[is_bull]); tline(f"WEEKLY_BEAR vs {lab}",ex[~is_bull])
    print(f"WEEKLY_REGIME_COUNTS bull_weeks={int(is_bull.sum())} bear_weeks={int((~is_bull).sum())}")

# ===== 508 alpha/beta regression (weekly log returns) =====
print("INDEX_CHECK local panel syms are stocks only, no HS300 series found in cache_full5_v2/bs_aligned_v2; HS300 unverified, market proxy = 472 PIT main-board equal-weight")
print(f"EXPOSURE invested_frac_mean={full['expos'].mean():.4f} median={np.median(full['expos']):.4f} occ_mean={full['occ'].mean():.2f}/8")
def ols(y,x,label):
    n=len(y); X=np.column_stack([np.ones(n),x])
    b,res,_,_=np.linalg.lstsq(X,y,rcond=None); a,beta=b
    e=y-X@b; dof=n-2; s2=(e@e)/dof
    cov=s2*np.linalg.inv(X.T@X); se=np.sqrt(np.diag(cov))
    # Newey-West HAC lag=4
    XtXi=np.linalg.inv(X.T@X); S=np.zeros((2,2))
    for lag in range(0,5):
        w=1.0 if lag==0 else 1-lag/5.0
        G=(X[lag:]*e[lag:,None]).T@(X[:n-lag]*e[:n-lag,None]) if lag else (X*e[:,None]).T@(X*e[:,None])
        S+= w*G if lag==0 else w*(G+G.T)
    cov_h=XtXi@S@XtXi; se_h=np.sqrt(np.maximum(np.diag(cov_h),0))
    r2=1-(e@e)/(((y-y.mean())**2).sum())
    hedged=y-beta*x
    th,ph=stats.ttest_1samp(hedged,0)
    print(f"REG {label}: n={n} alpha_wk={a*100:.4f}% alpha_ann_log={a*52*100:.4f}% t_alpha={a/se[0]:.2f} t_alpha_HAC4={a/se_h[0]:.2f} p_alpha={2*stats.t.sf(abs(a/se[0]),dof):.4f} beta={beta:.4f} se_beta={se[1]:.4f} t_beta={beta/se[1]:.2f} t_beta_HAC4={beta/se_h[1]:.2f} R2={r2:.4f} corr={np.corrcoef(y,x)[0,1]:.4f} resid_std_wk={e.std(ddof=2)*100:.4f}% strat_std_wk={y.std(ddof=1)*100:.4f}% mkt_std_wk={x.std(ddof=1)*100:.4f}% strat_mean_wk={y.mean()*100:.4f}% mkt_mean_wk={x.mean()*100:.4f}%")
    print(f"HEDGED {label}: ex_beta_mean_wk={hedged.mean()*100:.4f}% t={th:.2f} p={ph:.4f} cum_log={hedged.sum():.4f} cum_exp={np.exp(hedged.sum()):.4f} alpha_cum_exp={np.exp(a*n):.4f} win={int((hedged>0).sum())}/{n} hedged_std_wk={hedged.std(ddof=1)*100:.4f}%")
    return a,beta,e
yrs_wk=np.array([k[0] for k in keys])
for ci,c in enumerate(COSTS):
    _,wkc,_=wk_seedmean(full["curves"][:,:,ci])
    ols(wkc,wb_g,f"CLEAN@{c} vs BASE_gross FULL")
ols(wk,wb_c,"CLEAN@0.5% vs BASE_0.5% FULL")
# per-seed alpha/beta distribution (0.5% vs base gross)
alphas=[];betas=[]
for i in range(wk_all.shape[0]):
    X=np.column_stack([np.ones(len(wb_g)),wb_g]); b=np.linalg.lstsq(X,wk_all[i],rcond=None)[0]
    alphas.append(b[0]);betas.append(b[1])
alphas=np.array(alphas);betas=np.array(betas)
print(f"PERSEED CLEAN@0.5% vs BASE_gross: alpha_wk_med={np.median(alphas)*100:.4f}% p10={np.percentile(alphas,10)*100:.4f}% p90={np.percentile(alphas,90)*100:.4f}% beta_med={np.median(betas):.4f} p10={np.percentile(betas,10):.4f} p90={np.percentile(betas,90):.4f} seeds_alpha_pos={int((alphas>0).sum())}/30")
for seg,ys in (("2021-23",(2021,2022,2023)),("2024-26",(2024,2025,2026))):
    sel=np.isin(yrs_wk,ys); ols(wk[sel],wb_g[sel],f"CLEAN@0.5% vs BASE_gross {seg}")
for y in range(2021,2027):
    sel=yrs_wk==y; ols(wk[sel],wb_g[sel],f"CLEAN@0.5% vs BASE_gross YEAR{y}")
# up/down market weeks
for lab,sel in (("MKT_UP",wb_g>0),("MKT_DOWN",wb_g<=0)):
    ols(wk[sel],wb_g[sel],f"CLEAN@0.5% vs BASE_gross {lab}")
# simple-return sensitivity
def wk_simple(curves_ci):
    r=np.diff(curves_ci,axis=1)/curves_ci[:,:-1]
    return np.array([np.prod(1+np.array([v for x,v in zip(dd,r[i]) if dt.date.fromisoformat(x).isocalendar()[:2]==k]))-1 for i in range(r.shape[0]) for k in [keys[0]]]) if False else None
# build simple weekly properly
def weekly_simple_from_daily(dates,daily_r):
    out={}
    for x,v in zip(dates,daily_r):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,1.0)*(1+v)
    return np.array([out[k]-1 for k in keys])
lr_s=np.diff(full["curves"][:,:,2],axis=1)/full["curves"][:,:-1,2]
y_simple=np.mean([weekly_simple_from_daily(dd,lr_s[i]) for i in range(lr_s.shape[0])],axis=0)
bc=base_curve(0.0); x_simple=weekly_simple_from_daily(dd,np.diff(bc)/bc[:-1])
ols(y_simple,x_simple,"CLEAN@0.5% vs BASE_gross FULL simple_ret_sensitivity")
# rolling OOS beta: estimate on prior years, apply next year (hedged, no refit within year)
print("ROLLING_OOS_BETA estimate beta on all prior years in window, apply next calendar year; hedged=y-beta_prior*x")
cum=0.0; all_h=[]
for y in range(2024,2027):
    tr=yrs_wk<y; te=yrs_wk==y
    X=np.column_stack([np.ones(tr.sum()),wb_g[tr]]); b=np.linalg.lstsq(X,wk[tr],rcond=None)[0]
    h=wk[te]-b[1]*wb_g[te]; all_h.extend(h.tolist()); cum+=h.sum()
    tt,pp=stats.ttest_1samp(h,0)
    print(f"ROLLING_OOS test{y}: train_n={int(tr.sum())} alpha_prior_wk={b[0]*100:.4f}% beta_prior={b[1]:.4f} test_n={int(te.sum())} hedged_mean_wk={h.mean()*100:.4f}% t={tt:.2f} p={pp:.4f} cum_exp={np.exp(h.sum()):.4f} strat_cum_exp={np.exp(wk[te].sum()):.4f} mkt_cum_exp={np.exp(wb_g[te].sum()):.4f}")
all_h=np.array(all_h); tt,pp=stats.ttest_1samp(all_h,0)
print(f"ROLLING_OOS pooled2024-26: n={len(all_h)} hedged_mean_wk={all_h.mean()*100:.4f}% t={tt:.2f} p={pp:.4f} cum_exp={np.exp(all_h.sum()):.4f}")
# beta-implied market contribution decomposition (full, 0.5%)
a,beta,e=ols(wk,wb_g,"DECOMP CLEAN@0.5% vs BASE_gross FULL")
print(f"DECOMP strat_cum_log={wk.sum():.4f} exp={np.exp(wk.sum()):.4f} alpha_part_log={a*len(wk):.4f} beta_mkt_part_log={beta*wb_g.sum():.4f} mkt_cum_log={wb_g.sum():.4f} mkt_exp={np.exp(wb_g.sum()):.4f} resid_sum={e.sum():.4f} beta_per_unit_exposure_approx={beta/full['expos'].mean():.4f} (descriptive, cash dilution)")
print("TRIALS508 1 clean calibre; regressions: 4 costs vs base_gross + 1 vs base_0.5 + 2 segments + 6 years + up/down + simple-ret sensitivity + rolling OOS beta; no parameter search/selection for trading")
print("NOTE HS300 unverified (no local index series); proxy=main-board EW incl small caps, beta vs HS300 would differ, direction unverified. Weekly log returns, seed-mean curve; alpha t classic+HAC4. In-sample hedged mean=alpha by construction; rolling OOS beta is the honest ex-beta test. Cash dilution: occ/exposure above. Slippage beyond cost unverified; Cf split-adjusted only, dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
