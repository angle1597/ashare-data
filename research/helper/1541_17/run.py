#!/usr/bin/env python3
"""HELPER_TODO 1541: random same-shape control, 1000 seeds, terminal percentiles.
Base = cold-pool candidate, item62 D+gate lag1 as reproduced in 1534_10
(engine reused verbatim; baseline cell must replicate 1534 cap=inf x H10):
 main board, price>=3, point-in-time isST excluded, no |daily ret|>25% in 60d,
 >=60 traded days in panel, finite 20d mean turnover (1534 elig, kept for
 replication); candidate = r20 top40% & amt20 (close*vol proxy) lowest20% &
 drawdown-from-60d-high deepest20%; 8 slots equal weight, signal T close,
 buy T+1 close (lag1), hold 10d close sell, defer limit-down/suspended,
 market gate = entry-day main-board EW level > 20d MA.
This item only: rerun excluding each industry in turn (candidate-level
exclusion; eligibility/percentiles/gate unchanged), report full table.
INDUSTRY FIELD (unverified): local 3y daily has NO industry column; repo
angle1597/ashare-data has no industry mapping file (checked 346/318 reports
via PAT get-file 2026-12-13: both state SW-L1 PIT unverified). Only existing
mapping = Sina 48-industry CURRENT snapshot 2026-12-11 (helper-45 csv, excl.
xingu), as used in items 45/270/318/346: static, non-PIT, survivorship bias,
NOT Shenwan. Unmapped is NOT an industry: kept in baseline, and its exclusion
run is labelled stratum-diagnostic only. No code-prefix pseudo-industry.
Trials: 50 configs (baseline + 48 industries + unmapped stratum) x 3 costs x
30 seeds, all reported, no peak picking, no new parameter search; base rule
itself from ~15,000 prior sets (item62/1525).
Data: local 3y daily 2023-12-12..2026-12-11, unadjusted; isST missing last
3 days -> ineligible at entry (as 1534).
"""
import os, json, hashlib
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
IND_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
df = pd.read_csv(F, usecols=["date","symbol","open","high","low","close","volume","isST","turnover"])
print(f"COLUMNS {list(df.columns)} industry_column_present="
      f"{any(c in df.columns for c in ('industry','sector','sw','申万'))}")
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
def mat(col):
    m = np.full((T,N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O,H,L,C,V,TURN = mat("open"),mat("high"),mat("low"),mat("close"),mat("volume"),mat("turnover")
ISST = mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}")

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

COSTS = np.array([0.0025,0.005,0.01]); Hd = 10
S = 61; E = T-1
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days) gate_open_days={int(above[S:E].sum())}/{E-S}")
elig_cnt = elig[S-1:E].sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} mean={elig_cnt.mean():.1f}")
cand_days = base_mask[S-1:E-1].sum(1)
print(f"FUNNEL baseline cand_stockdays={int(cand_days.sum())} cand/day median={np.median(cand_days):.1f} "
      f"mean={cand_days.mean():.2f} zero_days={int((cand_days==0).sum())}/{len(cand_days)}")
def run(mask_, nsim=30, seed0=0):
    cands = [None]*T
    for t in range(S,E):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); curves = np.zeros((nsim,E-S+1,nc)); ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(seed0+k)
        cap = np.full((8,nc),1.0/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8; ntl=0
        for t in range(S,E+1):
            for j in range(8):
                i = hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    r = P[t,i]/P[ent[j],i]-1; cap[j] *= (1+r-COSTS); hold[j]=-1; ntl+=1
            if t<E and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}
                    cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j]>=0: eq += cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1)
            curves[k,t-S] = eq
        ntr[k]=ntl
    return curves, ntr

def summ(curves):
    fin = curves[:,-1,:]; out = {}
    for ci,c in enumerate(COSTS):
        v = fin[:,ci]
        out[str(c)] = dict(med=round(float(np.median(v)),4),
                           p10=round(float(np.percentile(v,10)),4),
                           p90=round(float(np.percentile(v,90)),4))
    med_curve = np.median(curves[:,:,1],axis=0)
    mdds=[(curves[k,:,1]/np.maximum.accumulate(curves[k,:,1])-1).min()
          for k in range(curves.shape[0])]
    out["mdd_seedmed_05"] = round(float(np.median(mdds)),4)
    def ratio(d0,d1):
        i0 = max(i for i,d in enumerate(days) if d<=d0)-S
        i1 = max(i for i,d in enumerate(days) if d<=d1)-S
        base = np.ones(curves.shape[0]) if i0<0 else curves[:,i0,1]
        return round(float(np.median(curves[:,i1,1]/base)),4)
    out["seg_2024_2025_05"] = round(float(np.median(
        curves[:,max(i for i,d in enumerate(days) if d<="2025-12-31")-S,1])),4)
    out["seg_2026_05"] = ratio("2025-12-31",days[E])
    out["year_2024_partial_05"] = round(float(np.median(
        curves[:,max(i for i,d in enumerate(days) if d<="2024-12-31")-S,1])),4)
    out["year_05"] = {str(y): ratio(f"{y-1}-12-31", f"{y}-12-31") for y in (2025,2026)}
    wk = pd.Series(med_curve,index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    ew = pd.Series(lvl[S:E+1],index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    d = (wk.pct_change()-ew.pct_change()).dropna()
    out["weekly_t_vs_ew"] = round(float(d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))),3) \
        if len(d)>2 and d.std(ddof=1)>0 else None
    out["weeks"] = int(len(d)); out["wk_excess_mean"] = round(float(d.mean()),5)
    return out

ew_fin = float(lvl[E]/lvl[S-1]); ew_curve = lvl[S:E+1]/lvl[S-1]
ew_mdd = float((ew_curve/np.maximum.accumulate(ew_curve)-1).min())
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={ew_mdd:.4f} window {days[S]}..{days[E]} (gross)")

import sys, time
NSIM = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
PCTS = [1,5,10,25,50,75,90,95,99]
def pcts(v): return {f"p{p}": round(float(np.percentile(v,p)),4) for p in PCTS}
def pctile_of(dist, x): return round(float((dist < x).mean()*100),2)  # % of random strictly below x
def ge_share(dist, x): return round(float((dist >= x).mean()),4)

# cold baseline, 30 seeds exactly as 1534/1535 (replication check)
t0=time.time(); curves_b, ntr_b = run(base_mask, nsim=30, seed0=0); sb = summ(curves_b)
print(f"\nBASELINE cold nsim=30 ntr_med={np.median(ntr_b):.0f} ({int(ntr_b.min())}-{int(ntr_b.max())}) "
      f"fin_med 0.25/0.5/1% = {sb['0.0025']['med']}/{sb['0.005']['med']}/{sb['0.01']['med']} "
      f"p10_05={sb['0.005']['p10']} p90_05={sb['0.005']['p90']} mdd05={sb['mdd_seedmed_05']} "
      f"seg24-25={sb['seg_2024_2025_05']} seg26={sb['seg_2026_05']} wk_t={sb['weekly_t_vs_ew']} "
      f"(1534 replication check: 2.4993/2.2559/1.8370, wk_t 1.916) elapsed={time.time()-t0:.1f}s")
cold_fin = curves_b[:,-1,:]; cold_med = np.median(cold_fin,axis=0)

# random same-shape control: elig pool random 8 slots, same gate/hold/costs, NSIM seeds
t0=time.time(); curves_r, ntr_r = run(elig.copy(), nsim=NSIM, seed0=0); el=time.time()-t0
sr = summ(curves_r); fin_r = curves_r[:,-1,:]
print(f"\nRANDOM elig_same_shape nsim={NSIM} seeds=0..{NSIM-1} elapsed={el:.1f}s "
      f"ntr_med={np.median(ntr_r):.0f} ({int(ntr_r.min())}-{int(ntr_r.max())}) "
      f"fin_med {sr['0.0025']['med']}/{sr['0.005']['med']}/{sr['0.01']['med']} mdd05_med={sr['mdd_seedmed_05']} "
      f"seg24-25_med={sr['seg_2024_2025_05']} seg26_med={sr['seg_2026_05']}")

res = {"nsim_random": NSIM, "ew_fin": round(ew_fin,4), "ew_mdd": round(ew_mdd,4),
       "baseline_cold_30": sb, "baseline_ntr_med": float(np.median(ntr_b)),
       "random_summ_median_curve": sr, "random_ntr_med": float(np.median(ntr_r)),
       "random_ntr_min": int(ntr_r.min()), "random_ntr_max": int(ntr_r.max())}
for ci,c in enumerate(COSTS):
    v = fin_r[:,ci]
    d = dict(pcts(v), mean=round(float(v.mean()),4), sd=round(float(v.std(ddof=1)),4),
             min=round(float(v.min()),4), max=round(float(v.max()),4),
             cold_med=float(cold_med[ci]),
             cold_med_pctile_in_random=pctile_of(v, cold_med[ci]),
             random_ge_cold_med_share=ge_share(v, cold_med[ci]),
             random_ge_1_share=round(float((v>=1).mean()),4),
             random_ge_ew_share=round(float((v>=ew_fin).mean()),4),
             random_ge_2_share=round(float((v>=2).mean()),4),
             cold_seed_pctile_median=round(float(np.median(
                 [(v < x).mean()*100 for x in cold_fin[:,ci]])),2),
             cold_seed_pctile_min=round(float(np.min(
                 [(v < x).mean()*100 for x in cold_fin[:,ci]])),2))
    res[f"random_fin_cost_{c}"] = d
    print(f"RANDOM_FIN cost={c}: " + " ".join(f"{k}={d[k]}" for k in
          ["p1","p5","p10","p25","p50","p75","p90","p95","p99","mean","sd","min","max"]))
    print(f"  cold_med={cold_med[ci]:.4f} cold_pctile={d['cold_med_pctile_in_random']} "
          f"random_ge_cold_share={d['random_ge_cold_med_share']} ge1={d['random_ge_1_share']} "
          f"geEW={d['random_ge_ew_share']} ge2={d['random_ge_2_share']} "
          f"cold_seed_pctile_med={d['cold_seed_pctile_median']} min={d['cold_seed_pctile_min']}")

# drawdown distribution (0.5% cost; also 0.25/1 medians)
for ci,c in enumerate(COSTS):
    cv = curves_r[:,:,ci]
    mdds = (cv/np.maximum.accumulate(cv,axis=1)-1).min(axis=1)
    cold_mdds = (curves_b[:,:,ci]/np.maximum.accumulate(curves_b[:,:,ci],axis=1)-1).min(axis=1)
    d = dict(pcts(mdds), mean=round(float(mdds.mean()),4),
             cold_mdd_med=round(float(np.median(cold_mdds)),4),
             cold_mdd_pctile_in_random=pctile_of(mdds, np.median(cold_mdds)))
    res[f"random_mdd_cost_{c}"] = d
    print(f"RANDOM_MDD cost={c}: " + " ".join(f"{k}={d[k]}" for k in
          ["p1","p5","p25","p50","p75","p95","p99","mean"]) +
          f" cold_mdd_med={d['cold_mdd_med']} cold_pctile={d['cold_mdd_pctile_in_random']} "
          f"(pctile = % random with deeper mdd than cold)")

# segments & yearly (0.5%): distribution of per-seed ratios + cold median-curve values from summ
def idx_le(d): return max(i for i,x in enumerate(days) if x<=d)-S
seg_defs = {"seg_2024_2025": (None, idx_le("2025-12-31")),
            "seg_2026": (idx_le("2025-12-31"), idx_le(days[E])),
            "year_2024_partial": (None, idx_le("2024-12-31")),
            "year_2025": (idx_le("2024-12-31"), idx_le("2025-12-31")),
            "year_2026": (idx_le("2025-12-31"), idx_le(days[E]))}
cold_seg = {"seg_2024_2025": sb["seg_2024_2025_05"], "seg_2026": sb["seg_2026_05"],
            "year_2024_partial": sb["year_2024_partial_05"],
            "year_2025": sb["year_05"]["2025"], "year_2026": sb["year_05"]["2026"]}
for name,(i0,i1) in seg_defs.items():
    base_r = np.ones(NSIM) if i0 is None else curves_r[:,i0,1]
    v = curves_r[:,i1,1]/base_r
    base_b = np.ones(30) if i0 is None else curves_b[:,i0,1]
    vb = curves_b[:,i1,1]/base_b
    d = dict(pcts(v), mean=round(float(v.mean()),4),
             cold_medcurve=cold_seg[name], cold_perseed_med=round(float(np.median(vb)),4),
             cold_perseed_med_pctile=pctile_of(v, np.median(vb)),
             random_ge_cold_perseed_med_share=ge_share(v, np.median(vb)))
    res[f"random_{name}_05"] = d
    print(f"RANDOM_SEG {name} cost=0.005: " + " ".join(f"{k}={d[k]}" for k in
          ["p5","p25","p50","p75","p95"]) +
          f" cold_medcurve={d['cold_medcurve']} cold_perseed_med={d['cold_perseed_med']} "
          f"cold_pctile={d['cold_perseed_med_pctile']} random_ge_cold={d['random_ge_cold_perseed_med_share']}")

# weekly paired t vs EW: per-seed distribution (0.5%)
wk_idx = pd.Series(np.arange(E-S+1), index=pd.to_datetime(days[S:E+1])) \
           .resample("W-FRI").last().dropna().values.astype(int)
ew_wk = ew_curve[wk_idx]; ew_wr = ew_wk[1:]/ew_wk[:-1]-1
cvw = curves_r[:,wk_idx,1]; wr = cvw[:,1:]/cvw[:,:-1]-1
diff = wr - ew_wr[None,:]
tvals = diff.mean(1)/(diff.std(1,ddof=1)/np.sqrt(diff.shape[1]))
d = dict(pcts(tvals), mean=round(float(tvals.mean()),4), weeks=int(diff.shape[1]),
         cold_wk_t_median_curve=sb["weekly_t_vs_ew"],
         cold_pctile=pctile_of(tvals, sb["weekly_t_vs_ew"]),
         random_t_ge_cold_share=ge_share(tvals, sb["weekly_t_vs_ew"]),
         random_t_ge_2_share=round(float((tvals>=2).mean()),4))
res["random_weekly_t_05"] = d
print(f"RANDOM_WK_T cost=0.005 weeks={d['weeks']}: " + " ".join(f"{k}={d[k]}" for k in
      ["p5","p25","p50","p75","p95","p99","mean"]) +
      f" cold_t={d['cold_wk_t_median_curve']} cold_pctile={d['cold_pctile']} "
      f"random_ge_cold={d['random_t_ge_cold_share']} random_t_ge2={d['random_t_ge_2_share']}")

print("\nJSON " + json.dumps(res, ensure_ascii=False))
print(f"TRIALS cold_baseline 30 seeds x 3 costs (replication, no new search) + "
      f"random_same_shape {NSIM} seeds x 3 costs (same paths, 3 cost columns); "
      f"1 config each, all percentiles reported, no peak picking; "
      f"base rule itself from ~15,000 prior sets (item62/1525)")
