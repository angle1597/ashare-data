#!/usr/bin/env python3
"""HELPER_TODO 1534: turnover cap x holding period (3/5/10/20d) grid.
Base = cold-pool candidate, item62 selected D+gate lag1 definition as reproduced
in 1525_1/report.md + cold-pool-final-draft.md sec1:
 main board, price>=3, point-in-time isST excluded, no |daily ret|>25% in 60d;
 candidate = r20 cross-section top40% & amt20 lowest20% & drawdown-from-60d-high
 deepest20%; 8 slots equal weight, no TP/SL; market gate = entry-day main-board
 equal-weight level > its 20d MA; signal T close, buy T+1 close (lag1),
 sell after H trading days at close, defer if limit-down-close/suspended.
Added factor (this item only): 20d mean turnover at signal day <= cap.
 Grid pre-fixed: cap {0.5,1,1.5,2,3,5,inf}% x hold {3,5,10,20} = 28 cells,
 x costs {0.25,0.5,1}% x 30 seeds. Report plateau, never pick the peak.
Data: local 3y daily only (task instruction), 2023-12-12..2026-12-11.
 Deviations vs item62 (labelled, not hidden): panel starts 2023-12-12 so
 listing-age>=120d unverifiable -> require >=60 traded days in panel (feature
 warmup); amt20 = close*volume proxy (amount missing 2026-12-09..11);
 turnover unit taken as % per manifest (unverified); isST missing last 3 days
 -> those rows ineligible at entry; unadjusted prices.
Trials: 28 cells counted in full; base rule itself from ~15,000 prior sets.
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

CAPS = [0.5,1.0,1.5,2.0,3.0,5.0,np.inf]
HOLDS = [3,5,10,20]
COSTS = np.array([0.0025,0.005,0.01])
S = 61            # first entry index (signal S-1 has 60d features)
E = T-1           # force-close day 2026-12-11
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days) gate_open_days={int(above[S:E].sum())}/{E-S}")
elig_cnt = elig[S-1:E].sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} mean={elig_cnt.mean():.1f}")

def run(mask_, Hd, nsim=30, seed0=0):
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
    return curves, ntr, cands

def summ(curves):
    fin = curves[:,-1,:]
    out = {}
    for ci,c in enumerate(COSTS):
        v = fin[:,ci]
        out[str(c)] = dict(med=round(float(np.median(v)),4), p10=round(float(np.percentile(v,10)),4),
                           p90=round(float(np.percentile(v,90)),4))
    med_curve = np.median(curves[:,:,1],axis=0)
    peak = np.maximum.accumulate(med_curve)
    out["mdd_medcurve_05"] = round(float((med_curve/peak-1).min()),4)
    # per-seed mdd median
    mdds=[]
    for k in range(curves.shape[0]):
        cv=curves[k,:,1]; mdds.append((cv/np.maximum.accumulate(cv)-1).min())
    out["mdd_seedmed_05"] = round(float(np.median(mdds)),4)
    # segments / years from per-seed curve ratios at boundaries (0.5%)
    def ratio(d0,d1):
        i0 = max(i for i,d in enumerate(days) if d<=d0)-S
        i1 = max(i for i,d in enumerate(days) if d<=d1)-S
        if i0<0: i0=0; base=np.ones(curves.shape[0])
        else: base=curves[:,i0,1]
        return round(float(np.median(curves[:,i1,1]/base)),4)
    out["seg_2024_2025_05"] = ratio(days[S],"2025-12-31") if False else \
        round(float(np.median(curves[:,max(i for i,d in enumerate(days) if d<="2025-12-31")-S,1])),4)
    out["seg_2026_05"] = ratio("2025-12-31",days[E])
    out["year_05"] = {y: ratio(f"{y-1}-12-31", f"{y}-12-31") for y in (2025,2026)}
    out["year_2024_partial_05"] = round(float(np.median(
        curves[:,max(i for i,d in enumerate(days) if d<="2024-12-31")-S,1])),4)
    # weekly paired t vs equal weight (median curve, 0.5%)
    wk = pd.Series(med_curve,index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    ew = pd.Series(lvl[S:E+1],index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    d = (wk.pct_change()-ew.pct_change()).dropna()
    out["weekly_t_vs_ew"] = round(float(d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))),3) if len(d)>2 and d.std(ddof=1)>0 else None
    out["weeks"] = int(len(d)); out["wk_excess_mean"] = round(float(d.mean()),5)
    return out

# equal-weight control over same window
ew_fin = float(lvl[E]/lvl[S-1]); ew_curve = lvl[S:E+1]/lvl[S-1]
ew_mdd = float((ew_curve/np.maximum.accumulate(ew_curve)-1).min())
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={ew_mdd:.4f} window {days[S]}..{days[E]} (gross, no cost)")

results = {}
for cap_ in CAPS:
    mask_ = base_mask & (turn20 <= cap_)
    cand_days = mask_[S-1:E-1].sum(1)
    print(f"\nCAP {cap_}: cand_stockdays={int(cand_days.sum())} cand/day median={np.median(cand_days):.1f} "
          f"mean={cand_days.mean():.2f} zero_days={int((cand_days==0).sum())}/{len(cand_days)} "
          f"share_of_base={cand_days.sum()/max(base_mask[S-1:E-1].sum(),1):.4f}")
    for Hd in HOLDS:
        curves,ntr,cands = run(mask_,Hd)
        s = summ(curves); s["ntr_med"]=float(np.median(ntr)); s["ntr_min"]=int(ntr.min()); s["ntr_max"]=int(ntr.max())
        results[f"cap{cap_}_h{Hd}"] = s
        print(f"  H{Hd}: ntr_med={s['ntr_med']:.0f} fin_med 0.25/0.5/1% = "
              f"{s['0.0025']['med']}/{s['0.005']['med']}/{s['0.01']['med']} "
              f"p10_05={s['0.005']['p10']} p90_05={s['0.005']['p90']} mdd05={s['mdd_seedmed_05']} "
              f"seg24-25={s['seg_2024_2025_05']} seg26={s['seg_2026_05']} wk_t={s['weekly_t_vs_ew']}")

# random same-shape control for baseline cell (cap inf, H10): random elig picks
rand_mask = elig.copy()
curves_r,ntr_r,_ = run(rand_mask,10)
sr = summ(curves_r)
print(f"\nCONTROL random_elig_H10_gate ntr_med={np.median(ntr_r):.0f} fin_med "
      f"{sr['0.0025']['med']}/{sr['0.005']['med']}/{sr['0.01']['med']} p10_05={sr['0.005']['p10']} mdd05={sr['mdd_seedmed_05']}")

# plateau analysis (0.5% median grid)
grid = np.array([[results[f"cap{c}_h{h}"]["0.005"]["med"] for h in HOLDS] for c in CAPS])
print("\nGRID fin_med_05 rows=cap[0.5,1,1.5,2,3,5,inf] cols=hold[3,5,10,20]")
for c,row in zip(CAPS,grid): print(f" cap={c}: "+" ".join(f"{v:.4f}" for v in row))
print(f"GRID cells={grid.size} >1: {int((grid>1).sum())} >EW({ew_fin:.4f}): {int((grid>ew_fin).sum())} "
      f"median={np.median(grid):.4f} min={grid.min():.4f} max={grid.max():.4f} "
      f"max_at cap={CAPS[int(np.unravel_index(np.argmax(grid),grid.shape)[0])]} "
      f"hold={HOLDS[int(np.unravel_index(np.argmax(grid),grid.shape)[1])]}")
# neighbour smoothness: mean |log ratio| between adjacent cells
adj=[]
for i in range(grid.shape[0]):
    for j in range(grid.shape[1]):
        if i+1<grid.shape[0]: adj.append(abs(np.log(grid[i+1,j]/grid[i,j])))
        if j+1<grid.shape[1]: adj.append(abs(np.log(grid[i,j+1]/grid[i,j])))
print(f"ADJACENT mean|dlog|={np.mean(adj):.4f} median={np.median(adj):.4f} max={np.max(adj):.4f} n_pairs={len(adj)}")
for ci,c in enumerate(COSTS):
    g=np.array([[results[f"cap{cp}_h{h}"][str(c)]["med"] for h in HOLDS] for cp in CAPS])
    print(f"COST {c}: cells>1 {int((g>1).sum())}/28 median={np.median(g):.4f} min={g.min():.4f} max={g.max():.4f}")
# cap monotonicity per hold, hold pattern per cap (descriptive)
for j,h in enumerate(HOLDS):
    print(f"HOLD {h}: cap gradient "+" ".join(f"{v:.4f}" for v in grid[:,j]))
for i,c in enumerate(CAPS):
    print(f"CAP {c}: hold gradient "+" ".join(f"{v:.4f}" for v in grid[i,:]))
print("\nJSON "+json.dumps({"ew_fin":round(ew_fin,4),"ew_mdd":round(ew_mdd,4),
      "random_H10":sr,"cells":results},ensure_ascii=False))
print("TRIALS cells=28 (7 caps x 4 holds) x 3 costs x 30 seeds; base rule prior ~15000 sets (item62/1525); no peak adoption")
