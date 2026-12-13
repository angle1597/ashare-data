#!/usr/bin/env python3
"""2060 W42 landing-share historical distribution (descriptive only).
Frozen 2055口径: entry t, signal s=t-1; U=main&valid[s]&PIT non-ST&Cf[s]>=3
&rp60 finite; low=U&rp60<=0.5; cand=fresh LU (LU[s]>=9.5%, no LU s-1/s-2)&low.
Extend to entry days 2021-01-01..panel end, ISO week of entry t, pooled
stock-days per week: share=LU_low/LU_U, r_low=cand/low, rpLow pooled
mean/median/quantiles. Historical distribution, W42=0.0522 percentile,
rpLow shallowness (higher rpLow) vs low share co-occurrence (corr/groups).
No scan/selection/returns. trials=0.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz"""
import os,hashlib,time,datetime
import numpy as np,pandas as pd
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive weekly landing-share history 2021-2026, frozen 2055口径, ISO week of entry t, pooled stock-days, no scan/no selection/no returns")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]];syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool);T,N=C.shape;di={x:i for i,x in enumerate(days)}
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]);Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C);R[1:]=Cf[1:]/Cf[:-1]-1;R[~np.isfinite(R)]=0;R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25);LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan;L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"):
    rp60=(Cf-L60)/(H60-L60)
def iso_week(ds):
    y,w,_=datetime.date.fromisoformat(ds).isocalendar();return f"{y}-W{w:02d}"
def q(x,p): return float(np.quantile(x,p)) if len(x) else float('nan')
# daily rows entry 2021-01-01..end; keep low rp60 arrays per week for pooled quantiles
rows=[];rp_by_week={}
start=di[[x for x in days if x>="2021-01-01"][0]]
for t in range(start,T):
    s=t-1;wk=iso_week(days[t])
    base=main&valid[s]&~ISST[s]&(Cf[s]>=3)&np.isfinite(rp60[s])
    low=base&(rp60[s]<=0.5)
    fresh=LU[s]&~LU[s-1]&~LU[s-2];cand=fresh&low
    rows.append(dict(entry=days[t],signal=days[s],ym=days[t][:7],year=int(days[t][:4]),wk=wk,
        U=int(base.sum()),low=int(low.sum()),LU_U=int((base&LU[s]).sum()),
        LU_low=int((low&LU[s]).sum()),cand=int(cand.sum())))
    rp_by_week.setdefault(wk,[]).append(rp60[s][low])
D=pd.DataFrame(rows)
print(f"DAYS entry {D.entry.iloc[0]}..{D.entry.iloc[-1]} n_entry_days={len(D)}")
# weekly pooled
wk_rows=[]
for wk,g in D.groupby("wk",sort=True):
    rp=np.concatenate(rp_by_week[wk])
    wk_rows.append(dict(wk=wk,year=int(g.year.iloc[0]),last_day=g.entry.iloc[-1],first_day=g.entry.iloc[0],
        days=len(g),U=int(g.U.sum()),low=int(g.low.sum()),LU_U=int(g.LU_U.sum()),
        LU_low=int(g.LU_low.sum()),cand=int(g.cand.sum()),
        share=g.LU_low.sum()/g.LU_U.sum() if g.LU_U.sum() else np.nan,
        r_low=g.cand.sum()/g.low.sum(),low_share_U=g.low.sum()/g.U.sum(),
        LU_U_rate=g.LU_U.sum()/g.U.sum(),
        rpLow_mean=float(rp.mean()),rpLow_med=q(rp,.5),rpLow_p10=q(rp,.1),
        rpLow_p90=q(rp,.9),rpLow_le01=float((rp<=0.1).mean()),rpLow_le02=float((rp<=0.2).mean())))
WK=pd.DataFrame(wk_rows)
print(f"WEEKS n={len(WK)} {WK.wk.iloc[0]}..{WK.wk.iloc[-1]} weeks_LU_U_zero={int((WK.LU_U==0).sum())} "
      f"days_per_week_min={WK.days.min()} max={WK.days.max()} weeks_days_lt3={int((WK.days<3).sum())}")
# anchors (2055)
def pooled(sub): return sub.LU_low.sum()/sub.LU_U.sum(),sub.cand.sum()/sub.low.sum()
A=D[(D.ym>="2026-01")&(D.ym<="2026-05")];a_share,a_r=pooled(A)
w42=WK[WK.wk=="2026-W42"].iloc[0];w44=WK[WK.wk=="2026-W44"].iloc[0]
print(f"ANCHOR W42 share={w42.share:.6f} (4dp {w42.share:.4f}) r_low={w42.r_low:.6f} low={int(w42.low)} cand={int(w42.cand)} LU_low={int(w42.LU_low)} LU_U={int(w42.LU_U)} days={int(w42.days)}")
print(f"ANCHOR A_2026-01_05 share={a_share:.6f} (4dp {a_share:.4f}) r_low={a_r:.6f} low={int(A.low.sum())} cand={int(A.cand.sum())} LU_low={int(A.LU_low.sum())} LU_U={int(A.LU_U.sum())} days={len(A)}")
print(f"ANCHOR W44 share={w44.share:.6f} (4dp {w44.share:.4f}) r_low={w44.r_low:.6f} low={int(w44.low)} cand={int(w44.cand)}")
checks=[("anchor_W42_share_0.0522",round(float(w42.share),4)==0.0522),
 ("anchor_A_share_0.1228",round(float(a_share),4)==0.1228),
 ("anchor_W44_share_0.2336",round(float(w44.share),4)==0.2336),
 ("anchor_A_r_low_0.003962",round(float(a_r),6)==0.003962),
 ("anchor_W42_r_low_0.001333",round(float(w42.r_low),6)==0.001333)]
for n,ok in checks: print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks),"anchor mismatch - stop"
# distribution helper
PCTS=[0,1,5,10,25,50,75,90,95,99,100]
def dist(label,sub,col="share"):
    v=sub[col].dropna().to_numpy()
    print(f"DIST {label} {col} n_weeks={len(v)} mean={v.mean():.6f} sd={v.std(ddof=1):.6f} "
          +" ".join(f"p{p}={np.quantile(v,p/100):.6f}" for p in PCTS))
    return v
print("\n== HISTORICAL DISTRIBUTION (weekly pooled share=LU_low/LU_U) ==")
dist("ALL_2021-2026",WK)
dist("SEG_2021-2023",WK[WK.year<=2023]);dist("SEG_2024-2026",WK[WK.year>=2024])
# truncated to Oct-2026 (2055 week truncation) as stated sensitivity of universe window
WK_oct=WK[WK.last_day<="2026-10-31"];dist("ALL_thru_2026-10-31",WK_oct)
for y,g in WK.groupby("year"):
    dist(f"YEAR_{y}",g)
    print(f"YEARPOOL {y} weeks={len(g)} days={int(g.days.sum())} U={int(g.U.sum())} low={int(g.low.sum())} "
          f"LU_U={int(g.LU_U.sum())} LU_low={int(g.LU_low.sum())} cand={int(g.cand.sum())} "
          f"pooled_share={g.LU_low.sum()/g.LU_U.sum():.6f} pooled_r_low={g.cand.sum()/g.low.sum():.6f} "
          f"low/U={g.low.sum()/g.U.sum():.4f} wk_rpLow_mean_med={g.rpLow_mean.median():.4f} wk_rpLow_med_med={g.rpLow_med.median():.4f}")
for lab,g in [("SEG_2021-2023",WK[WK.year<=2023]),("SEG_2024-2026",WK[WK.year>=2024]),("ALL",WK)]:
    print(f"SEGPOOL {lab} weeks={len(g)} days={int(g.days.sum())} pooled_share={g.LU_low.sum()/g.LU_U.sum():.6f} "
          f"pooled_r_low={g.cand.sum()/g.low.sum():.6f} low/U={g.low.sum()/g.U.sum():.4f}")
print("\n== W42 PERCENTILE ==")
for lab,sub in [("ALL_2021-2026",WK),("ALL_thru_2026-10-31",WK_oct),
                ("SEG_2024-2026",WK[WK.year>=2024]),("YEAR_2026",WK[WK.year==2026])]:
    v=sub.share.dropna().to_numpy();x=float(w42.share)
    print(f"W42PCT {lab} n_weeks={len(v)} share={x:.6f} weeks_le={int((v<=x).sum())} weeks_lt={int((v<x).sum())} "
          f"pct_le={100*(v<=x).mean():.2f} pct_lt={100*(v<x).mean():.2f} rank_asc={int((v<x).sum())+1}")
# lowest weeks list
print("\n== LOWEST 15 WEEKS by share ==")
for r in WK.nsmallest(15,"share").itertuples():
    print(f"LOW {r.wk} {r.first_day}..{r.last_day} days={r.days} share={r.share:.6f} LU_low={r.LU_low} LU_U={r.LU_U} "
          f"r_low={r.r_low:.6f} low/U={r.low_share_U:.4f} rpLow_mean={r.rpLow_mean:.4f} rpLow_med={r.rpLow_med:.4f} rpLow_le02={r.rpLow_le02:.4f}")
print("== HIGHEST 5 WEEKS by share ==")
for r in WK.nlargest(5,"share").itertuples():
    print(f"HIGH {r.wk} {r.first_day}..{r.last_day} days={r.days} share={r.share:.6f} LU_low={r.LU_low} LU_U={r.LU_U} r_low={r.r_low:.6f} rpLow_mean={r.rpLow_mean:.4f}")
# rpLow distribution + W42 percentile
print("\n== rpLow WEEKLY DISTRIBUTION + W42 ==")
for col in ["rpLow_mean","rpLow_med","rpLow_le02","low_share_U","r_low","LU_U_rate"]:
    dist("ALL_2021-2026",WK,col)
    v=WK[col].dropna().to_numpy();x=float(w42[col])
    print(f"W42PCT {col} value={x:.6f} pct_le={100*(v<=x).mean():.2f} n={len(v)}")
# correlation / groups (descriptive)
print("\n== CORRELATION weekly (Pearson/Spearman, descriptive) ==")
for col in ["rpLow_mean","rpLow_med","rpLow_le01","rpLow_le02","low_share_U","LU_U_rate","r_low"]:
    sub=WK[["share",col]].dropna()
    print(f"CORR share_vs_{col} n={len(sub)} pearson={sub.share.corr(sub[col]):.4f} spearman={sub.share.corr(sub[col],method='spearman'):.4f}")
print("\n== GROUP by rpLow_mean quintile (Q1 deepest .. Q5 shallowest) ==")
WK["rpq"]=pd.qcut(WK.rpLow_mean,5,labels=["Q1_deep","Q2","Q3","Q4","Q5_shallow"])
for lab,g in WK.groupby("rpq",observed=True):
    print(f"GROUP {lab} n_weeks={len(g)} rpLow_mean_range={g.rpLow_mean.min():.4f}..{g.rpLow_mean.max():.4f} "
          f"share_med={g.share.median():.6f} share_mean={g.share.mean():.6f} share_p10={g.share.quantile(.1):.6f} share_p90={g.share.quantile(.9):.6f} "
          f"pooled_share={g.LU_low.sum()/g.LU_U.sum():.6f} r_low_med={g.r_low.median():.6f} low/U_med={g.low_share_U.median():.4f}")
print("\n== GROUP by share decile bottom vs rest / top ==")
thr10,thr25=WK.share.quantile(.1),WK.share.quantile(.25)
for lab,g in [("share_bottom_decile",WK[WK.share<=thr10]),("share_bottom_quartile",WK[WK.share<=thr25]),
              ("share_top_quartile",WK[WK.share>=WK.share.quantile(.75)]),("share_rest_above_p25",WK[WK.share>thr25])]:
    print(f"GROUP {lab} thr_p10={thr10:.6f} thr_p25={thr25:.6f} n_weeks={len(g)} share_med={g.share.median():.6f} "
          f"rpLow_mean_med={g.rpLow_mean.median():.4f} rpLow_mean_mean={g.rpLow_mean.mean():.4f} "
          f"rpLow_med_med={g.rpLow_med.median():.4f} rpLow_le02_med={g.rpLow_le02.median():.4f} "
          f"low/U_med={g.low_share_U.median():.4f} LU_U_rate_med={g.LU_U_rate.median():.6f} r_low_med={g.r_low.median():.6f}")
# W42 neighbourhood in rpLow: weeks with rpLow_mean within +-0.01 of W42 (fixed descriptive band)
band=WK[(WK.rpLow_mean>=w42.rpLow_mean-0.01)&(WK.rpLow_mean<=w42.rpLow_mean+0.01)]
print(f"\nW42_RPLOW_BAND rpLow_mean={w42.rpLow_mean:.4f} +-0.01 n_weeks={len(band)} share_med={band.share.median():.6f} "
      f"share_p10={band.share.quantile(.1):.6f} share_p90={band.share.quantile(.9):.6f} "
      f"W42_pct_le_in_band={100*(band.share<=w42.share).mean():.2f}")
# yearly rpLow
print("\n== YEARLY rpLow (weekly median) ==")
for y,g in WK.groupby("year"):
    print(f"YEARRP {y} rpLow_mean_wkmed={g.rpLow_mean.median():.4f} rpLow_med_wkmed={g.rpLow_med.median():.4f} "
          f"rpLow_le02_wkmed={g.rpLow_le02.median():.4f} share_wkmed={g.share.median():.6f}")
checks2=[("weekly_days_sum",int(WK.days.sum())==len(D)),
 ("weekly_low_sum",int(WK.low.sum())==int(D.low.sum())),
 ("share_bounds",bool(WK.share.between(0,1).all())),
 ("rpLow_le_half_mean",bool((WK.rpLow_mean<=0.5).all())),
 ("quintile_n",int(WK.groupby('rpq',observed=True).size().sum())==len(WK))]
for n,ok in checks2: print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks2)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE descriptive only; percentile/correlation/group are accounting description, not causal, no threshold selection; no returns/pass claim; paper only.")
