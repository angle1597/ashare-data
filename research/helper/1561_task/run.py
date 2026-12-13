#!/usr/bin/env python3
"""HELPER_TODO 1561: paper gate-state daily record design + pre-registered
discrimination rule for 1556's '2026 gate = net protection' claim.
RECORD ONLY, gate NOT changed, no new parameters searched, no strategy run.
Dry-run: rebuild gate series + entry candidates exactly as 1556 (item62
D+gate lag1: main board, price>=3, PIT isST excl, no |ret|>25% in 60d,
>=60 traded days, finite turn20; cand=r20 top40% & amt20 lowest20% &
off60 deepest20%; gate=entry-day main-board EW level > its 20d MA, both
using entry-day close). Reconcile counts vs 1556, audit which record
fields are knowable before that day's close, and size the pre-registered
paper test from 1556's closed-day shadow event distribution (borrowed
effect size -> selection bias flagged in report).
Data: local 3y daily 2023-12-12..2026-12-11 unadjusted; isST missing
2026-12-09..11 -> entry ineligible those days (as 1534/1551/1556).
"""
import os, datetime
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
H,L,C,V,TURN,ISST = mat("high"),mat("low"),mat("close"),mat("volume"),mat("turnover"),mat("isST")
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
yr = np.array([int(d[:4]) for d in days]); S, E, Hd = 61, T-1, 10

entry_cand = [np.where(base_mask[t-1] & traded[t] & ~luS[t] & elig[t])[0] if S<=t<E else np.array([],int)
              for t in range(T)]

# --- reconciliation vs 1556 ---
print(f"RECON entry_window {days[S]}..{days[E-1]} gate_open={int(above[S:E].sum())}/{E-S} (1556: 378/665)")
print(f"RECON funnel elig/day_med={np.median(elig[S-1:E].sum(1)):.0f} cand_stockdays_signal={int(base_mask[S-1:E-1].sum())} "
      f"cand/day_med={np.median(base_mask[S-1:E-1].sum(1)):.1f} zero_signal_days={int((base_mask[S-1:E-1].sum(1)==0).sum())}/{E-S} (1556: 2890/4928/4.0/62)")
for y in (2024,2025,2026):
    tt = [t for t in range(S,E) if yr[t]==y]
    for lab, sel in (("open",[t for t in tt if above[t]]),("closed",[t for t in tt if not above[t]])):
        cand = np.array([len(entry_cand[t]) for t in sel])
        print(f"GATE {y} {lab}: days={len(sel)} share={len(sel)/len(tt):.4f} cand_stockdays={int(cand.sum())} "
              f"cand/day_mean={cand.mean():.2f} zero_cand_days={int((cand==0).sum())} cand_days={int((cand>0).sum())}")
print("RECON 2026 expect open 102d/651/6.38/zero7, closed 125d/250/2.00/zero38 (1556)")

# gate streaks 2026 (record-field dry run: consecutive closed days)
streaks, cur = [], 0
for t in range(S,E):
    if yr[t]==2026 and not above[t]: cur += 1
    elif cur: streaks.append(cur); cur = 0
if cur: streaks.append(cur)
print(f"GATE2026 closed_streaks n={len(streaks)} max={max(streaks)} med={np.median(streaks):.0f} dist={ {k:streaks.count(k) for k in sorted(set(streaks))} }")

# --- timing audit: gate uses entry-day close; how often would a
#     prior-close-only provisional gate (lvl[t-1] vs MA20[t-1], knowable
#     before t open) disagree with final gate? ---
prov = np.zeros(T,bool); prov[1:] = lvl[:-1] > ma[:-1]
for y in (2024,2025,2026):
    tt = np.array([t for t in range(S,E) if yr[t]==y])
    dis = prov[tt] != above[tt]
    near = np.abs(lvl[tt]/ma[tt]-1) < 0.002
    print(f"TIMING {y}: provisional(prev-close)_vs_final_gate disagree={int(dis.sum())}/{len(tt)} ({dis.mean():.4f}) "
          f"final_within_0.2pct_of_MA={int(near.sum())} ({near.mean():.4f})")
tt = np.arange(S,E)
print(f"TIMING ALL: disagree={int((prov[tt]!=above[tt]).sum())}/{len(tt)} ({(prov[tt]!=above[tt]).mean():.4f})")

# --- shadow event distribution 2026 (sizing only, =1556 event layer) ---
def events(tt):
    ev, wk = [], {}
    for t in tt:
        iso = datetime.date.fromisoformat(days[t]).isocalendar(); k=(iso[0],iso[1])
        for i in entry_cand[t]:
            x = min(t+Hd,E)
            while x<E and not (traded[x,i] and not dnS[x,i]): x += 1
            r = P[x,i]/P[t,i]-1; ev.append(r); wk.setdefault(k,[]).append(r-0.005)
    return np.array(ev), np.array([np.mean(v) for v in wk.values()])
for lab, sel in (("open",[t for t in range(S,E) if yr[t]==2026 and above[t]]),
                 ("closed",[t for t in range(S,E) if yr[t]==2026 and not above[t]])):
    ev, wkm = events(sel)
    tstat = wkm.mean()/(wkm.std(ddof=1)/np.sqrt(len(wkm)))
    print(f"SHADOW2026 {lab}: n={len(ev)} gross_mean={ev.mean():+.4f} med={np.median(ev):+.4f} sd={ev.std(ddof=1):.4f} "
          f"win={(ev>0).mean():.4f} net05_mean={ev.mean()-0.005:+.4f} | week_cluster weeks={len(wkm)} "
          f"wkmean={wkm.mean():+.4f} wk_sd={wkm.std(ddof=1):.4f} t={tstat:.3f}")
    if lab=="closed": closed_ev, closed_wk = ev, wkm

# --- pre-registration sizing: weeks needed for one-sided 5% test,
#     power 80%, normal approx n=((z.95+z.80)*sd/|effect|)^2 ---
from math import ceil
z = 1.6449+0.8416
for eff_lab, eff in (("full_1556_net", abs(closed_wk.mean())), ("half_effect", abs(closed_wk.mean())/2),
                     ("econ_floor_0.5pct", 0.005)):
    n_wk = ceil((z*closed_wk.std(ddof=1)/eff)**2)
    print(f"SIZING effect={eff_lab} |mean|={eff:.4f} wk_sd={closed_wk.std(ddof=1):.4f} -> weeks_needed={n_wk}")
# translate: 2026 closed cand-days & candidates per closed week
cd = [t for t in range(S,E) if yr[t]==2026 and not above[t] and len(entry_cand[t])]
print(f"SIZING 2026 closed_cand_days={len(cd)} closed_candidates={sum(len(entry_cand[t]) for t in cd)} "
      f"per_closed_week: cand_days={len(cd)/len(closed_wk):.2f} candidates={sum(len(entry_cand[t]) for t in cd)/len(closed_wk):.2f} "
      f"closed_weeks_per_year~{len(closed_wk)} (2026 partial to 12-11, entry to {days[E-1]})")

from math import erf, sqrt
Phi = lambda x: 0.5*(1+erf(x/sqrt(2)))
for n_wk in (30, 60, 105):
    for eff_lab, eff in (("full", abs(closed_wk.mean())), ("half", abs(closed_wk.mean())/2)):
        ncp = eff/(closed_wk.std(ddof=1)/sqrt(n_wk))
        print(f"POWER weeks={n_wk} effect={eff_lab} one_sided_alpha5% power={Phi(ncp-1.6449):.4f}")
# field completeness dry-run on last 20 entry days (all record inputs finite?)
last = list(range(E-20,E))
ok = all(np.isfinite(lvl[t]) and np.isfinite(ma[t]) and np.isfinite(mret[t]) for t in last)
isat_missing = [days[t] for t in last if not np.isfinite(ISST[t]).any()]
print(f"FIELD_DRYRUN last20 entry days {days[last[0]]}..{days[last[-1]]} gate_inputs_finite={ok} "
      f"isST_all_missing_days={isat_missing} cand_counts={[len(entry_cand[t]) for t in last]}")
print("TRIALS configs=0 new (record design + dry-run reconciliation + sizing only); "
      "no gate/parameter change, no strategy backtest; base rule from ~15,000 prior sets (item62/1525)")
