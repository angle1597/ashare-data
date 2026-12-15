#!/usr/bin/env python3
"""4473 全主板等权基线K2复跑并与候选对比(含退市). 复用472 PIT规范口径, 区间延至面板最大日.
elig[t]=main & valid[t-1] & ~isST[t-1] & Cf[t-1]>=3 & valid[t]; valid=finite C & |R|<=0.25.
注: cache_full5_v2.npz本身无isST字段, isST取同轴bs_aligned_v2.npz(与472同法); 面板止2026-12-08,
12-09后isST缺失故不外推. 另报2021-01-04..2026-11-30窗与472对账. 成本=K2月度单向换手法.
涨跌停敏感性: EXEC_SEALED仅剔除t-1封涨停近似(C涨>=9.5%且C>=H*0.999)且t-1不在合格集的新进股日(存量持有不受限,T+1下t日可卖).
候选终值为既有记录常数(来源见CAND行), 口径不同不可直接比. formal_pass=0. 纸面only."""
import os, hashlib, math
from datetime import date
import numpy as np
from scipy import stats
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("TRIALS 1 canonical PIT baseline rerun + predeclared controls(K2_FILT/K2_ALL/EXEC_SEALED), no search")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
print(f"CACHE_FIELDS {list(d.files)} has_isST={'isST' in d.files}")
C=d["C"].astype(float); H=d["H"].astype(float)
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} isST_lastday={int(ISST[-1].sum())}")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(Cf); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25)
last_valid=np.array([np.max(np.where(valid[:,j])[0]) if valid[:,j].any() else -1 for j in range(N)])
print(f"DELISTED_PROXY last_valid< panel_end count={int((last_valid<T-1).sum())} never_valid={int((last_valid<0).sum())} (含长期停牌,退市真值未核实)")
def ew(elig):
    cnt=elig.sum(1); return np.where(cnt>0,np.where(elig,R,0).sum(1)/np.maximum(cnt,1),0.0),cnt
def report(r,cnt,label,S,E):
    seg=r[S:E+1]; term=float(np.prod(1+seg)); eq=np.cumprod(1+seg)
    mdd=float((eq/np.maximum.accumulate(eq)-1).min())
    yr={y:float(np.prod(1+r[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)])) for y in range(2021,2027)}
    s1=float(np.prod(1+r[S:di["2023-12-29"]+1])); wk={}
    for t in range(S,E+1):
        k=date(*map(int,days[t].split("-"))).isocalendar()[:2]; wk[k]=wk.get(k,0.0)+math.log1p(r[t])
    wv=np.array(list(wk.values())); tt,pp=stats.ttest_1samp(wv,0)
    print(f"BASE {label} win={days[S]}..{days[E]} ndays={E-S+1} term_gross={term:.4f} mdd={mdd:.4f} seg21-23={s1:.4f} seg24-26={term/s1:.4f} "+" ".join(f"y{y}={yr[y]:.4f}" for y in yr))
    print(f"BASE {label} stockdays={int(cnt[S:E+1].sum())} per_day mean={cnt[S:E+1].mean():.1f} min={cnt[S:E+1].min()} max={cnt[S:E+1].max()} weekly_log n={len(wv)} mean={wv.mean()*100:.4f}% std={wv.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f}")
    return term
def cost(elig,r,label,S,E):
    months={}
    for t in range(S,E):
        idx=np.where(elig[t])[0]; nxt=np.where(elig[t+1])[0]
        w=np.zeros(N); w[idx]=(1/len(idx))*(1+R[t,idx])/(1+r[t]); tgt=np.zeros(N); tgt[nxt]=1/len(nxt)
        months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
    out=[]
    for rate in (0.0025,0.005,0.01):
        eq=peak=1.0; mdd=0.0
        for t in range(S,E+1):
            eq*=(1+r[t])
            if t==E or days[t+1][:7]!=days[t][:7]: eq*=(1-rate*months.get(days[t][:7],0.0))
            peak=max(peak,eq); mdd=min(mdd,eq/peak-1)
        out.append(f"cost{rate:.2%} term={eq:.4f} mdd={mdd:.4f}")
    print(f"COST {label} total_oneway_turnover={sum(months.values()):.4f} months={len(months)} "+" ".join(out))
S=di["2021-01-04"]; E1130=di["2026-11-30"]; E=T-1
print(f"WINDOW main {days[S]}..{days[E]} ndays={E-S+1} base_close={days[S-1]}; reconcile_to={days[E1130]}")
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
for lab,Ee in (("to2026-11-30",E1130),("to_panel_max",E)):
    print(f"FUNNEL[{lab}] main_stockdays={int(main.sum())*(Ee-S+1)} valid_t={int((valid[S:Ee+1]&main).sum())} ST_tminus1_excl={int((valid[S-1:Ee]&main&ISST[S-1:Ee]).sum())} price_lt3_tminus1_excl={int((valid[S-1:Ee]&main&~ISST[S-1:Ee]&(Cf[S-1:Ee]<3)).sum())} susp_or_bad_t_excl={int((valid[S-1:Ee]&main&~ISST[S-1:Ee]&(Cf[S-1:Ee]>=3)&~valid[S:Ee+1]).sum())} elig={int(elig[S:Ee+1].sum())}")
r_can,c_can=ew(elig)
t1130=report(r_can,c_can,"CANON_PIT_reconcile472",S,E1130); cost(elig,r_can,"CANON_PIT_reconcile472",S,E1130)
print(f"RECONCILE472 expected_gross=1.3380 got={t1130:.4f} diff={t1130-1.3380:+.4f}")
t_can=report(r_can,c_can,"CANON_PIT_panelmax",S,E); cost(elig,r_can,"CANON_PIT_panelmax",S,E)
# rolling 252d (descriptive, no fitting)
seg=r_can[S:E+1]; roll=np.array([np.prod(1+seg[i:i+252]) for i in range(len(seg)-251)])
print(f"ROLL252 n={len(roll)} median={np.median(roll):.4f} p10={np.percentile(roll,10):.4f} p90={np.percentile(roll,90):.4f} frac_gt1={(roll>1).mean():.4f}")
# controls extended
e_filt=main&valid&~ISST&(Cf>=3); r_f,c_f=ew(e_filt); t_f=report(r_f,c_f,"K2_FILT_contemp",S,E); cost(e_filt,r_f,"K2_FILT",S,E)
e_all=main&valid; r_a,c_a=ew(e_all); t_a=report(r_a,c_a,"K2_ALL_validonly",S,E); cost(e_all,r_a,"K2_ALL",S,E)
sealed=np.zeros_like(valid); sealed[1:]=(R[1:]>=0.095)&np.isfinite(H[1:])&(C[1:]>=H[1:]*0.999)
e_exec=elig.copy(); entrant=np.zeros_like(valid); entrant[2:]=elig[2:]&~elig[1:-1]; e_exec[1:]=elig[1:]&~(sealed[:-1]&entrant[1:]); r_e,c_e=ew(e_exec)
print(f"SEALED t-1 sealed_stockdays_in_elig={int((elig[1:]&sealed[:-1]).sum())} sealed_new_entrant_excl={int((elig[1:]&sealed[:-1]&entrant[1:]).sum())}")
t_e=report(r_e,c_e,"EXEC_SEALED_excl_tminus1_limitup",S,E); cost(e_exec,r_e,"EXEC_SEALED",S,E)
for name,rr,tt_ in (("K2_FILT",r_f,t_f),("K2_ALL",r_a,t_a),("EXEC_SEALED",r_e,t_e)):
    diff=r_can[S:E+1]-rr[S:E+1]; td,pd_=stats.ttest_1samp(diff,0)
    wk={}
    for i,t in enumerate(range(S,E+1)):
        k=date(*map(int,days[t].split("-"))).isocalendar()[:2]; wk[k]=wk.get(k,0.0)+diff[i]
    wv=np.array(list(wk.values())); tw,pw=stats.ttest_1samp(wv,0)
    print(f"PAIRED canon-{name} daily_mean={diff.mean()*100:+.4f}%/day t={td:.2f} weekly_diff_t={tw:.2f} p_w={pw:.4g} term_ratio={t_can/tt_:.4f} term_diff={t_can-tt_:+.4f}")
print("CAND 62_burst_variant term=2.7307 cost=0.5pct source=HELPER3071/4002记录 in_sample=1 paper=0/30 weekly_t=1.3381(ns) interval_detail=未核实(本项未重跑62) vs_canon_gross_ratio=%.4f"%(2.7307/t_can))
print("CAND 548_qturn_lowcold term_median=1.9259 cost=0.5pct source=topic-qturn-lowcold.md win=2021-01-04..2026-11-30 hold5_single_stock_basket_median_seeds0-29 vs_canon1130_gross_ratio=%.4f vs_canon_panelmax_ratio=%.4f"%(1.9259/t1130,1.9259/t_can))
print("CAND formal_mainline=0; W4/292 observation_only term=未核实(本项未重跑,不引数)")
print("CAVEAT candidate terms are single-stock sequential basket medians net 0.5% vs baseline daily-EW index gross/cost-turnover: 不同组合构造/仓位/闲置现金,比值仅量级对照不可作超额收益; 62区间与构造细节未核实")
print("formal_pass=0")
print("DONE")
