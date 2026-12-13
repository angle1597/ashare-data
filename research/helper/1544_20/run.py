#!/usr/bin/env python3
"""HELPER_TODO 1544: T+0 vs T+1 vs T+2 entry-lag return gap, 4 cells, no scan.
Base = cold-pool candidate identical to item1534/1539 baseline (cap inf, hold10):
 main board, price>=3, point-in-time isST excluded, no |daily ret|>25% in 60d,
 >=60 traded days in panel, 20d turnover observed >=15d;
 candidate = r20 cross-section top40% & amt20(close*vol proxy) lowest20% &
 drawdown-from-60d-high deepest20%; 8 slots equal weight, no TP/SL;
 market gate = main-board EW level > 20d MA; hold 10 trading days from entry,
 sell at close, defer if limit-down/suspended, force-close last day.
 Costs {0.25,0.5,1}%, 30 seeds, same seeds all cells (paired).
Cells (same signal-day window, only entry timing/price changes):
 T0_close_DIAGNOSTIC: buy signal day T close. Signal uses T close, so this is
   lookahead / NOT executable; diagnostic only, quantifies same-day-close
   bookkeeping inflation. Gate/eligibility as of T.
 T1_open: buy T+1 open. Gate as of T close (known before open); entry checks
   traded, open finite, open not sealed limit-up (open/prevclose-1>=9.5%),
   isST(T+1)==0, open>=3. Entry price in cumprod units:
   P[T]*open[T+1]/close[T]. Slot reuse is day-level bookkeeping (same-day
   exit slot can refill at that day's open in the engine) - intraday cash
   sequencing not modelled, noted as approximation.
 T1_close_BASELINE: buy T+1 close, gate+eligibility rechecked on entry day.
   Must reproduce item1534/1539 baseline median 2.2559 @0.5%.
 T2_close: buy T+2 close, gate+eligibility rechecked on entry day.
Exit = entry+10 trading days close for every cell (equal holding length;
exit calendar shifts with entry). Controls: main-board EW + random-elig
same-shape at T+1 close. No new parameters scanned.
Data: local 3y daily 2023-12-12..2026-12-11, unadjusted.
Trials: 4 cells x 3 costs x 30 seeds + 1 random control; base rule prior
~15,000 sets (item62/1525).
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
    P_ = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P_[t,idx] = (o+0.5)/len(idx)
    return P_
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p>0.6) & (amtp<=0.2) & (offp<=0.2)
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0) & (ISST==0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl>ma

COSTS = np.array([0.0025,0.005,0.01]); HOLD = 10
S = 61; E = T-1   # baseline entry window S..E-1, signal window S-1..E-2
print(f"SIGNAL window {days[S-1]}..{days[E-2]} baseline entry {days[S]}..{days[E-1]} "
      f"gate_open_entrydays={int(above[S:E].sum())}/{E-S}")
elig_cnt = elig[S-1:E-1].sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} mean={elig_cnt.mean():.1f}")
b = base_mask[S-1:E-1]
print(f"FUNNEL base cand_stockdays={int(b.sum())} cand/day median={np.median(b.sum(1)):.1f} "
      f"zero_days={int((b.sum(1)==0).sum())}/{b.shape[0]}")

def build_cands(cell, mask_):
    """Return dict entry_day -> candidate idx array, per cell entry rules."""
    cands = {}
    for sig in range(S-1, E-1):          # same signal window all cells
        if cell == "T0_close_DIAGNOSTIC":
            t = sig
            if not above[sig]: continue
            idx = np.where(mask_[sig] & traded[t] & ~luS[t] & elig[t])[0]
        elif cell == "T1_open":
            t = sig + 1
            if not above[sig]: continue  # gate known at T close, before open
            open_ok = np.isfinite(O[t]) & (O[t] > 0) & (O[t] >= 3) & (ISST[t] == 0) \
                      & (O[t]/Cf[sig] - 1 < 0.095)   # not sealed limit-up at open
            idx = np.where(mask_[sig] & traded[t] & open_ok)[0]
        elif cell == "T1_close_BASELINE":
            t = sig + 1
            if not above[t]: continue
            idx = np.where(mask_[sig] & traded[t] & ~luS[t] & elig[t])[0]
        elif cell == "T2_close":
            t = sig + 2
            if t >= E: continue
            if not above[t]: continue
            idx = np.where(mask_[sig] & traded[t] & ~luS[t] & elig[t])[0]
        else:
            raise ValueError(cell)
        if len(idx): cands[t] = idx
    return cands

def entry_price(cell, t, i):
    if cell == "T1_open":
        return P[t-1, i] * O[t, i] / Cf[t-1, i]
    return P[t, i]

def run(cell, mask_, nsim=30, seed0=0):
    cands = build_cands(cell, mask_)
    tot = sum(len(v) for v in cands.values())
    print(f"FUNNEL {cell}: entry_days_with_cand={len(cands)} cand_stockdays={tot} "
          f"cand/day median={np.median([len(v) for v in cands.values()]):.1f}")
    nc = len(COSTS); curves = np.zeros((nsim, E-(S-1)+1, nc)); ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(seed0+k)
        cap = np.full((8,nc),1.0/8); hold=[-1]*8; entP=[0.0]*8; exd=[0]*8; ntl=0
        for t in range(S-1, E+1):
            for j in range(8):
                i = hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    r = P[t,i]/entP[j]-1; cap[j] *= (1+r-COSTS); hold[j]=-1; ntl+=1
            if t<E and t in cands:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}
                    cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); entP[j]=entry_price(cell,t,int(i)); exd[j]=t+HOLD
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j]>=0: eq += cap[j]*(P[t,hold[j]]/entP[j]-1)
            curves[k,t-(S-1)] = eq
        ntr[k]=ntl
    return curves, ntr

def summ(curves):
    fin = curves[:,-1,:]; out = {}
    for ci,c in enumerate(COSTS):
        v = fin[:,ci]
        out[str(c)] = dict(med=round(float(np.median(v)),4), p10=round(float(np.percentile(v,10)),4),
                           p90=round(float(np.percentile(v,90)),4))
    med_curve = np.median(curves[:,:,1],axis=0)
    peak = np.maximum.accumulate(med_curve)
    out["mdd_medcurve_05"] = round(float((med_curve/peak-1).min()),4)
    mdds=[(curves[k,:,1]/np.maximum.accumulate(curves[k,:,1])-1).min() for k in range(curves.shape[0])]
    out["mdd_seedmed_05"] = round(float(np.median(mdds)),4)
    off = S-1
    def ratio(d0,d1):
        i0 = max(i for i,d in enumerate(days) if d<=d0)-off
        i1 = max(i for i,d in enumerate(days) if d<=d1)-off
        base = np.ones(curves.shape[0]) if i0<0 else curves[:,i0,1]
        return round(float(np.median(curves[:,i1,1]/base)),4)
    out["seg_2024_2025_05"] = round(float(np.median(
        curves[:,max(i for i,d in enumerate(days) if d<="2025-12-31")-off,1])),4)
    out["seg_2026_05"] = ratio("2025-12-31",days[E])
    out["year_05"] = {y: ratio(f"{y-1}-12-31", f"{y}-12-31") for y in (2025,2026)}
    out["year_2024_partial_05"] = round(float(np.median(
        curves[:,max(i for i,d in enumerate(days) if d<="2024-12-31")-off,1])),4)
    wk = pd.Series(med_curve,index=pd.to_datetime(days[S-1:E+1])).resample("W-FRI").last().dropna()
    ew = pd.Series(lvl[S-1:E+1],index=pd.to_datetime(days[S-1:E+1])).resample("W-FRI").last().dropna()
    d = (wk.pct_change()-ew.pct_change()).dropna()
    out["weekly_t_vs_ew"] = round(float(d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))),3)
    out["weeks"] = int(len(d)); out["wk_excess_mean"] = round(float(d.mean()),5)
    return out

ew_fin = float(lvl[E]/lvl[S-1]); ew_curve = lvl[S-1:E+1]/lvl[S-1]
ew_mdd = float((ew_curve/np.maximum.accumulate(ew_curve)-1).min())
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={ew_mdd:.4f} window {days[S-1]}..{days[E]} (gross, no cost)")

CELLS = ["T0_close_DIAGNOSTIC","T1_open","T1_close_BASELINE","T2_close"]
results = {}; curves_by = {}
for name in CELLS:
    curves, ntr = run(name, base_mask)
    curves_by[name] = curves
    s = summ(curves); s["ntr_med"]=float(np.median(ntr)); s["ntr_min"]=int(ntr.min()); s["ntr_max"]=int(ntr.max())
    results[name] = s
    print(f"CELL {name}: ntr_med={s['ntr_med']:.0f} ({s['ntr_min']}-{s['ntr_max']}) fin_med 0.25/0.5/1% = "
          f"{s['0.0025']['med']}/{s['0.005']['med']}/{s['0.01']['med']} "
          f"p10_05={s['0.005']['p10']} p90_05={s['0.005']['p90']} mdd05={s['mdd_seedmed_05']} "
          f"mdd_medcurve={s['mdd_medcurve_05']} seg24-25={s['seg_2024_2025_05']} seg26={s['seg_2026_05']} "
          f"y24p={s['year_2024_partial_05']} y25={s['year_05'][2025]} y26={s['year_05'][2026]} "
          f"wk_t={s['weekly_t_vs_ew']} wk_excess={s['wk_excess_mean']}")

base = curves_by["T1_close_BASELINE"]
print(f"REPRO baseline 0.5% med={results['T1_close_BASELINE']['0.005']['med']} target=2.2559 (item1534/1539)")
idx = pd.to_datetime(days[S-1:E+1])
med_base = np.median(base[:,:,1],axis=0)
wk_base = pd.Series(med_base,index=idx).resample("W-FRI").last().dropna()
diffs = {}
for name in CELLS:
    if name == "T1_close_BASELINE": continue
    dd = {}
    for ci,c in enumerate(COSTS):
        d = curves_by[name][:,-1,ci] - base[:,-1,ci]
        ratio = curves_by[name][:,-1,ci] / base[:,-1,ci]
        dd[str(c)] = dict(diff_med=round(float(np.median(d)),4),
                          ratio_med=round(float(np.median(ratio)),4),
                          cell_gt_base_seeds=int((d>0).sum()))
        print(f"DIFF {name}-BASE cost={c}: diff_med={np.median(d):.4f} ratio_med={np.median(ratio):.4f} "
              f"cell>base seeds={int((d>0).sum())}/30")
    med_c = np.median(curves_by[name][:,:,1],axis=0)
    wk_c = pd.Series(med_c,index=idx).resample("W-FRI").last().dropna()
    dw = (wk_c.pct_change()-wk_base.pct_change()).dropna()
    dd["weekly_diff_mean_05"] = round(float(dw.mean()),5)
    dd["weekly_diff_t_05"] = round(float(dw.mean()/(dw.std(ddof=1)/np.sqrt(len(dw)))),3)
    dd["weeks"] = int(len(dw))
    dd["mdd_diff_05"] = round(results[name]["mdd_seedmed_05"]-results["T1_close_BASELINE"]["mdd_seedmed_05"],4)
    diffs[name] = dd
    print(f"DIFF {name}-BASE weekly(0.5%,median curves): weeks={len(dw)} mean={dw.mean():.5f} "
          f"t={dd['weekly_diff_t_05']} mdd_diff={dd['mdd_diff_05']}")

curves_r, ntr_r = run("T1_close_BASELINE", elig)
sr = summ(curves_r)
print(f"CONTROL random_elig_T1close ntr_med={np.median(ntr_r):.0f} fin_med "
      f"{sr['0.0025']['med']}/{sr['0.005']['med']}/{sr['0.01']['med']} p10_05={sr['0.005']['p10']} "
      f"mdd05={sr['mdd_seedmed_05']} wk_t={sr['weekly_t_vs_ew']}")
print("\nJSON "+json.dumps({"ew_fin":round(ew_fin,4),"ew_mdd":round(ew_mdd,4),
      "random_T1close":sr,"cells":results,"diffs_vs_baseline":diffs},ensure_ascii=False))
print("TRIALS cells=4 (T0-close diagnostic / T+1-open / T+1-close baseline / T+2-close) "
      "x 3 costs x 30 seeds + random control 1; base rule prior ~15000 sets (item62/1525); "
      "no parameter scan; T0 cell lookahead, diagnostic only, not executable")
