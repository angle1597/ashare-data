#!/usr/bin/env python3
"""HELPER_TODO 1536: performance inside market down weeks (EW weekly ret < -3%).
Base = cold-pool candidate, item62 selected D+gate lag1 definition as reproduced
in 1525_1/report.md + cold-pool-final-draft.md sec1:
 main board, price>=3, point-in-time isST excluded, no |daily ret|>25% in 60d;
 candidate = r20 cross-section top40% & amt20 lowest20% & drawdown-from-60d-high
 deepest20%; 8 slots equal weight, no TP/SL; market gate = entry-day main-board
 equal-weight level > its 20d MA; signal T close, buy T+1 close (lag1),
 sell after H trading days at close, defer if limit-down-close/suspended.
This item: hold fixed 10d; weeks = W-FRI resample of strategy/EW NAV; down week
 = main-board equal-weight index proxy weekly return < -3% (task-given threshold,
 no external index data used, labelled proxy). Compare down vs non-down weeks:
 weekly return / excess vs EW / win rates / worst week, for cold + EW + random
 same-shape control. W4/panic: no local NAV series in inputs -> unverified, skipped.
 Costs {0.25,0.5,1}% x 30 seeds; median-seed curve is primary, per-seed medians shown.
Data: local 3y daily only (task instruction), 2023-12-12..2026-12-11.
 Deviations vs item62 (labelled, not hidden): panel starts 2023-12-12 so
 listing-age>=120d unverifiable -> require >=60 traded days in panel (feature
 warmup); amt20 = close*volume proxy (amount missing 2026-12-09..11);
 turnover unit taken as % per manifest (unverified); isST missing last 3 days
 -> those rows ineligible at entry; unadjusted prices.
Trials: 1 pre-fixed threshold, no new scan; base rule itself from ~15,000 prior sets.
"""
import os, json
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(F, usecols=["date","symbol","open","high","low","close","volume","isST","turnover"])
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
def mat(col):
    m = np.full((T,N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O,H,L,C,V,TURN = mat("open"),mat("high"),mat("low"),mat("close"),mat("volume"),mat("turnover")
ISST = mat("isST")  # 1/0, nan last 3 days
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}")
print(f"turnover nonnull={np.isfinite(TURN).sum()} median={np.nanmedian(TURN):.4f} "
      f"p10={np.nanpercentile(TURN,10):.4f} p90={np.nanpercentile(TURN,90):.4f} (unit % assumed, unverified)")

main = np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x,w):
    cs = np.cumsum(x,0,dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT,20)/20
# 20d mean turnover, require >=15 observed days in window
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok,TURN,0.0),20)/np.maximum(rsum(turn_ok,20),1)
turn20[rsum(turn_ok,20) < 15] = np.nan
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
elig = main & traded & (nhist>=60) & (Cf>=3) & (ISST==0) & (bad60==0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20>0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P[t,idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p>0.6) & (amtp<=0.2) & (offp<=0.2)
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0) & (ISST==0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl>ma


COSTS = np.array([0.0025,0.005,0.01])
S = 61; E = T-1
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days) gate_open_days={int(above[S:E].sum())}/{E-S}")
elig_cnt = elig[S-1:E].sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} mean={elig_cnt.mean():.1f}")
cand_days = base_mask[S-1:E-1].sum(1)
print(f"FUNNEL cold cand_stockdays={int(cand_days.sum())} cand/day median={np.median(cand_days):.1f} mean={cand_days.mean():.2f} zero_days={int((cand_days==0).sum())}/{len(cand_days)}")

def run(mask_, Hd=10, nsim=30, seed0=0):
    cands=[None]*T
    for t in range(S,E):
        if not above[t]: continue
        idx=np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t]=idx
    nc=len(COSTS); curves=np.zeros((nsim,E-S+1,nc)); ntr=np.zeros(nsim); expo=np.zeros((nsim,E-S+1))
    for k in range(nsim):
        rng=np.random.default_rng(seed0+k)
        cap=np.full((8,nc),1.0/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8; ntl=0
        for t in range(S,E+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-COSTS); hold[j]=-1; ntl+=1
            if t<E and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}
                    cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            eq=cap.sum(0).copy(); inv=0.0
            for j in range(8):
                if hold[j]>=0:
                    eq+=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1); inv+=cap[j,1]*(P[t,hold[j]]/P[ent[j],hold[j]])
            curves[k,t-S]=eq; expo[k,t-S]=inv/max(eq[1],1e-9)
        ntr[k]=ntl
    return curves,ntr,expo

curves,ntr,expo = run(base_mask)
rcurves,rntr,rexpo = run(elig.copy())
idx_dates=pd.to_datetime(days[S:E+1])
def weekly(series_vals):
    return pd.Series(series_vals,index=idx_dates).resample("W-FRI").last().dropna()
ew_w = weekly(lvl[S:E+1]/lvl[S-1]); ew_ret = ew_w.pct_change().dropna()
down = ew_ret < -0.03
print(f"WEEKS total={len(ew_ret)} down(<-3%)={int(down.sum())} non_down={int((~down).sum())} share={down.mean():.4f}")
print("DOWN_WEEK_LIST "+" ".join(f"{d.date()}:{v:.4f}" for d,v in ew_ret[down].items()))
# exposure weekly (mean of daily median-seed exposure within week, aligned to week-end label)
expo_med=np.median(expo,axis=0)
expo_w=pd.Series(expo_med,index=idx_dates).resample("W-FRI").mean().reindex(ew_ret.index)
print(f"EXPOSURE cold median-seed weekly-mean down={expo_w[down].mean():.4f} non_down={expo_w[~down].mean():.4f} overall={expo_w.mean():.4f}")

def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    if len(x)<3 or x.std(ddof=1)==0: return None
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))

def analyse(curves,label):
    out={}
    for ci,c in enumerate(COSTS):
        med=np.median(curves[:,:,ci],axis=0)
        w=weekly(med); r=w.pct_change().reindex(ew_ret.index)
        # per-seed weekly rets
        seed_r=np.zeros((curves.shape[0],len(ew_ret)))
        for k in range(curves.shape[0]):
            seed_r[k]=weekly(curves[k,:,ci]).pct_change().reindex(ew_ret.index).values
        for name,mask in [("down",down.values),("non_down",(~down).values),("all",np.ones(len(ew_ret),bool))]:
            rr=r.values[mask]; ee=ew_ret.values[mask]; exc=rr-ee
            sr=seed_r[:,mask]
            out[f"{label}_{c}_{name}"]=dict(n=int(mask.sum()),mean=round(float(rr.mean()),5),
                median=round(float(np.median(rr)),5),ew_mean=round(float(ee.mean()),5),
                excess_mean=round(float(exc.mean()),5),excess_t=None if tstat(exc) is None else round(tstat(exc),3),
                win_pos=round(float((rr>0).mean()),4),win_vs_ew=round(float((exc>0).mean()),4),
                worst=round(float(rr.min()),5),worst_week=str(ew_ret.index[mask][int(np.argmin(rr))].date()),
                best=round(float(rr.max()),5),
                seed_mean_median=round(float(np.median(sr.mean(1))),5),
                seed_worst_median=round(float(np.median(sr.min(1))),5),
                cum_in_regime=round(float(np.prod(1+rr)-1),5),
                ew_cum_in_regime=round(float(np.prod(1+ee)-1),5))
            d=out[f"{label}_{c}_{name}"]
            print(f"{label} cost={c} {name}: n={d['n']} mean={d['mean']} median={d['median']} ew_mean={d['ew_mean']} "
                  f"excess={d['excess_mean']} t={d['excess_t']} win_pos={d['win_pos']} win_vs_ew={d['win_vs_ew']} "
                  f"worst={d['worst']}@{d['worst_week']} best={d['best']} cum_regime={d['cum_in_regime']} ew_cum={d['ew_cum_in_regime']} "
                  f"seed_mean_med={d['seed_mean_median']} seed_worst_med={d['seed_worst_median']}")
    # down vs non-down excess difference (median curve, 0.5%)
    med=np.median(curves[:,:,1],axis=0); r=weekly(med).pct_change().reindex(ew_ret.index)
    exc=(r-ew_ret)
    a,b=exc[down].values,exc[~down].values
    se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    print(f"{label} excess down-minus-nondown (0.5%) diff={a.mean()-b.mean():.5f} welch_t={(a.mean()-b.mean())/se:.3f}")
    out[f"{label}_excess_diff"]=dict(diff=round(float(a.mean()-b.mean()),5),welch_t=round(float((a.mean()-b.mean())/se),3))
    # segments & years: down weeks only + all weeks, 0.5%
    for seg,mask_t in [("2024-2025",ew_ret.index<="2025-12-31"),("2026",ew_ret.index>"2025-12-31")]+[(str(y),ew_ret.index.year==y) for y in (2024,2025,2026)]:
        m=np.asarray(mask_t); dm=m&down.values
        if dm.sum():
            print(f"{label} seg {seg}: weeks={int(m.sum())} down={int(dm.sum())} cold_down_mean={r.values[dm].mean():.5f} "
                  f"ew_down_mean={ew_ret.values[dm].mean():.5f} excess_down={exc.values[dm].mean():.5f} "
                  f"cold_all_mean={r.values[m].mean():.5f} ew_all_mean={ew_ret.values[m].mean():.5f}")
        else:
            print(f"{label} seg {seg}: weeks={int(m.sum())} down=0 cold_all_mean={r.values[m].mean():.5f} ew_all_mean={ew_ret.values[m].mean():.5f}")
    # terminal / mdd summary 0.5%
    fin=curves[:,-1,:]
    for ci,c in enumerate(COSTS):
        print(f"{label} terminal cost={c} med={np.median(fin[:,ci]):.4f} p10={np.percentile(fin[:,ci],10):.4f} p90={np.percentile(fin[:,ci],90):.4f}")
    mdds=[(curves[k,:,1]/np.maximum.accumulate(curves[k,:,1])-1).min() for k in range(curves.shape[0])]
    print(f"{label} mdd_05 seed_median={np.median(mdds):.4f} ntr_med={np.median(ntr if label=='cold' else rntr):.0f}")
    return out

res={}
res.update(analyse(curves,"cold"))
res.update(analyse(rcurves,"random"))
ew_curve=lvl[S:E+1]/lvl[S-1]
print(f"CONTROL equal_weight fin={ew_curve[-1]:.4f} mdd={(ew_curve/np.maximum.accumulate(ew_curve)-1).min():.4f} "
      f"down_mean={ew_ret[down].mean():.5f} down_worst={ew_ret[down].min():.5f}@{ew_ret[down].idxmin().date()} "
      f"nondown_mean={ew_ret[~down].mean():.5f} all_mean={ew_ret.mean():.5f}")
# gate state at down-week starts: fraction down weeks where gate closed on first trading day of week
print("JSON "+json.dumps(res,ensure_ascii=False))
print("TRIALS 1 pre-fixed threshold -3% (task-given), 1 cold rule + random control, 3 costs x 30 seeds; no new parameter scan; base rule prior ~15000 sets")
print("UNVERIFIED W4/panic: no local NAV series in task inputs -> not computed, not fabricated")
