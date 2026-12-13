#!/usr/bin/env python3
"""HELPER_TODO 1532: capital capacity - single-ticket order as % of entry-day
amount (participation caps 1%/3%/5%) and return decay, cold-pool v2 vs W4.

Data: local 3y main-board daily bars ONLY
  ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
  (2023-12-12..2026-12-11, 727 days; amount/isST blank 2026-12-09..11 sina rows)
Candidate definitions frozen from prior items, no new parameter search:
  cold v2 (item62/1525): elig main-board, traded, hist>=120d IN THIS FILE
    (truncated history - deviation noted), close>=3, point-in-time isST=0,
    no |daily ret|>25% in prior 60d; candidate = r20 pct>0.6 & amt20 pct<=0.2
    & off60 pct<=0.2; entry T+1 close (lag1), recheck elig/traded/not sealed
    limit-up on entry day; hold 10 trading days, exit close. Market gate NOT
    applied to the capacity pool (gate changes count, amount dist checked as
    sensitivity); gate-open subset reported separately.
  W4 (1527 def): t limit-up (ret>=9.5% & close>=high*0.999), no limit-up in
    prior 2 days, rp60=(close-min60)/(max60-min60)<=0.5; buy t+1 open if
    open/close_t-1 in [-4%,-3%]; sell t+2 close. No ST/price filter (as 1527).
Decay model - NO invented impact coefficient:
  (A) Participation-cap fill dilution (arithmetic): if order Q is capped at
      cap*entry_amount, filled fraction f=min(1, cap*amt/Q); unfilled stays
      cash at 0 return (assumption). Net per-trade = f*(gross - 0.5% cost).
      This measures under-deployment decay only, NOT price impact.
  (B) Extra-cost scenarios (labelled unverified): if roundtrip cost rose from
      0.5% baseline to 1.0/1.5/2.0%, terminal factor = ((1-c)/0.995)^(n_trades
      per slot) applied to item1525 cold terminal 2.535 (cross-window,
      illustrative only). Grounded cost evidence: helper-06 1-min study -
      5/20wan orders, amt20 tiers 1000wan/3000wan/1yi, roundtrip mean
      0.127%-0.188%, p90-day 0.256%-1.013%; own-order price pressure NOT
      measurable in that data (unverified), 1000wan-tier 20wan could not fill
      in open 5min on 9.509% of days.
Trials: 2 frozen rules x 7 order sizes x 3 caps; no parameter search.
"""
import os
import numpy as np, pandas as pd

SRC = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(SRC, usecols=["date","symbol","open","high","low","close","volume","amount","isST"])
days = sorted(df["date"].unique()); syms = sorted(df["symbol"].unique())
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
T, N = len(days), len(syms)
def mat(col):
    m = np.full((T,N), np.nan)
    m[df["date"].map(di).values, df["symbol"].map(si).values] = df[col].values
    return m
O,H,L,C,V,AMT,ISST = (mat(c) for c in ["open","high","low","close","volume","amount","isST"])
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)} amount_nan={int(np.isnan(AMT).sum())}")
main = np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)          # sealed limit-up approx
def rsum(x,w):
    cs = np.cumsum(x,0,dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
amt_f = np.where(traded & np.isfinite(AMT), AMT, 0.0)
amt20 = rsum(amt_f,20)/20
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
lo60c = np.full_like(C,np.nan); lo60c[59:] = np.nanmin(sw(Cf,60,axis=0),axis=2)
hi60c = np.full_like(C,np.nan); hi60c[59:] = np.nanmax(sw(Cf,60,axis=0),axis=2)
off60 = Cf/hi60-1; rp60 = (Cf-lo60c)/(hi60c-lo60c)
nhist = np.cumsum(traded,0)
elig = main & traded & (nhist>=120) & (Cf>=3) & (ISST==0) & (bad60==0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20>0)
def pct(x):
    P = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P[t,idx] = (o+0.5)/len(idx)
    return P
cold_mask = elig & (pct(r20)>0.6) & (pct(amt20)<=0.2) & (pct(off60)<=0.2)
# market gate (1525): main-board equal-weight level > MA20
Rc = np.where(bad,0.0,R)
m = main & traded & ~bad & (np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values
gate = lvl > ma20

# ---- collect candidate events ----
def events_cold():
    ev = []
    for t in range(120, T-12):                     # signal t, entry t+1, exit t+11
        idx = np.where(cold_mask[t])[0]
        for i in idx:
            e, x = t+1, t+11
            if not (traded[e,i] and elig[e,i] and not luS[e,i]): continue
            if not (np.isfinite(AMT[e,i]) and AMT[e,i]>0): continue
            gross = Cf[x,i]/Cf[e,i]-1 if traded[x,i] else np.nan
            ev.append((days[e], AMT[e,i], amt20[t,i],
                       AMT[x,i] if np.isfinite(AMT[x,i]) else np.nan,
                       gross, bool(gate[e])))
    return pd.DataFrame(ev, columns=["entry","amt_entry","amt20_sig","amt_exit","gross","gate"])
def events_w4():
    ev = []; n_sig = 0
    for t in range(60, T-3):
        idx = np.where(main & luS[t] & ~luS[t-1] & ~luS[t-2] & (rp60[t]<=0.5))[0]
        n_sig += len(idx)
        for i in idx:
            e, x = t+1, t+2
            if not (traded[e,i] and np.isfinite(O[e,i])): continue
            gap = O[e,i]/Cf[t,i]-1
            if not (-0.04 <= gap <= -0.03): continue
            if not (np.isfinite(AMT[e,i]) and AMT[e,i]>0): continue
            gross = Cf[x,i]/O[e,i]-1 if traded[x,i] else np.nan
            ev.append((days[e], AMT[e,i], amt20[t,i],
                       AMT[x,i] if np.isfinite(AMT[x,i]) else np.nan, gross, True))
    print(f"W4 funnel: limit-up+noLU2+rp60 signals={n_sig}")
    return pd.DataFrame(ev, columns=["entry","amt_entry","amt20_sig","amt_exit","gross","gate"])

cold, w4 = events_cold(), events_w4()
ORDERS = [1e4,5e4,2e5,5e5,1e6,3e6,1e7]     # single-ticket order CNY
CAPS = [0.01,0.03,0.05]
def q(a,p): return float(np.nanpercentile(a,p))
for name, ev in [("COLD",cold),("COLD_GATE",cold[cold.gate]),("W4",w4)]:
    a = ev["amt_entry"].values/1e6; a20 = ev["amt20_sig"].values/1e6
    ax = ev["amt_exit"].values/1e6
    print(f"\n== {name} n={len(ev)} entry {ev.entry.min()}..{ev.entry.max()} "
          f"per_year={len(ev)/((pd.Timestamp(ev.entry.max())-pd.Timestamp(ev.entry.min())).days/365.25):.1f}")
    print(f"AMT_ENTRY_m p10={q(a,10):.2f} p25={q(a,25):.2f} med={q(a,50):.2f} p75={q(a,75):.2f} p90={q(a,90):.2f}")
    print(f"AMT20_SIG_m p10={q(a20,10):.2f} p25={q(a20,25):.2f} med={q(a20,50):.2f} p75={q(a20,75):.2f} p90={q(a20,90):.2f}")
    print(f"AMT_EXIT_m  p10={q(ax,10):.2f} med={q(ax,50):.2f} p90={q(ax,90):.2f} nan_exit={int(np.isnan(ax).sum())}")
    amin = np.fmin(ev["amt_entry"].values, ev["amt_exit"].values)/1e6
    print(f"AMT_MIN_ENTRY_EXIT_m p10={q(amin,10):.2f} med={q(amin,50):.2f}")
    g = ev["gross"].values
    print(f"GROSS n={int(np.isfinite(g).sum())} mean={np.nanmean(g):.4f} med={np.nanmedian(g):.4f} "
          f"net0.5_mean={np.nanmean(g)-0.005:.4f} win_net0.5={np.nanmean(g-0.005>0):.4f}")
    for yr in sorted(ev.entry.str[:4].unique()):
        s = ev[ev.entry.str[:4]==yr]
        print(f"YEAR {yr} n={len(s)} amt_entry_med_m={s.amt_entry.median()/1e6:.2f} "
              f"amt_entry_p10_m={q(s.amt_entry.values/1e6,10):.2f} gross_mean={s.gross.mean():.4f}")
    # participation exceedance by order size
    print("PARTICIPATION order_wan part_med% part_p90% share>1% share>3% share>5% share>10%")
    for Q in ORDERS:
        p = Q/ev["amt_entry"].values
        print(f"  {Q/1e4:.0f} {np.median(p)*100:.3f} {q(p,90)*100:.3f} "
              f"{np.mean(p>0.01):.4f} {np.mean(p>0.03):.4f} {np.mean(p>0.05):.4f} {np.mean(p>0.10):.4f}")
    # capacity: max order keeping 90%/75%/50% of events within cap
    print("CAPACITY cap maxQ_wan@90%within maxQ_wan@75%within maxQ_wan@50%within (entry amt; min(entry,exit) @90%)")
    for cap in CAPS:
        print(f"  {cap:.0%} {cap*q(ev.amt_entry.values,10)/1e4:.1f} {cap*q(ev.amt_entry.values,25)/1e4:.1f} "
              f"{cap*q(ev.amt_entry.values,50)/1e4:.1f} {cap*q(amin*1e6,10)/1e4:.1f}")
    # fill-dilution decay
    print("FILL_DILUTION order_wan cap mean_fill share_full net_mean_per_trade(vs uncapped net0.5)")
    base_net = np.nanmean(g)-0.005
    for Q in ORDERS:
        for cap in CAPS:
            f = np.minimum(1.0, cap*ev["amt_entry"].values/Q)
            ok = np.isfinite(g)
            net = np.mean(f[ok]*(g[ok]-0.005))
            print(f"  {Q/1e4:.0f} {cap:.0%} {f.mean():.4f} {np.mean(f>=1):.4f} {net:.4f} (base {base_net:.4f})")

# ---- extra-cost scenario decay (unverified scenarios, arithmetic only) ----
print("\nEXTRA_COST_SCENARIO (unverified): cold item1525 terminal0.5%=2.535, trades/slot~675/8=84.4 over 5.9y")
for c in [0.0075,0.01,0.015,0.02]:
    fac = ((1-c)/0.995)**(675/8)
    print(f"  roundtrip={c:.2%} factor={fac:.4f} terminal={2.535*fac:.3f}")
print("W4 scenario: per-trade net mean at cost c (this window gross mean), trades/yr from above")
for c in [0.0025,0.005,0.01,0.015,0.02]:
    print(f"  cost={c:.2%} net_mean={w4.gross.mean()-c:.4f} win={np.mean(w4.gross.values-c>0):.4f}")
print("\nHELPER06_EVIDENCE roundtrip mean 0.127-0.188% (5/20wan, amt20 1000wan-1yi tiers), "
      "p90-day 0.256-1.013%; own pressure unverified; 1000wan-tier 20wan open5min unfilled 9.509% of days")
print("DONE")
