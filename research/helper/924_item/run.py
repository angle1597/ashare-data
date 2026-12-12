#!/usr/bin/env python3
"""924: W4 slippage stress. Extra one-sided slippage 0.5%/1%/1.5% on top of
baseline 0.5% round-trip cost. Paper only, no new rule, no param search.

W4 definition verbatim 911/906 signal build (= round 28 / script 44):
entry day t: t-1 limit-up (R>=0.095), t-2 not limit-up, main-board,
valid[t-1], point-in-time non-ST[t-1], Cf[t-1]>=3, rp60[t-1]<=0.5,
open band O[t]/Cf[t-1] in [0.96,0.97]. Entry window 2021-01-04..2026-11-27
(t in [s+1,e), e=index of 2026-11-30), 2026 incomplete.
Portfolio bookkeeping verbatim script 44 run_single (two-pass, amendment A):
single stock, full position, 30 seeds (0..29) random pick among same-day
signals, capital busy until exit+1, buy at open t, sell at close t+1
(deferred while suspended / sealed limit-down), 100-share lot fraction f
on 10000 capital, equity factor per trade = 1 + f*(r - cost), cost=0.005.

Slippage convention (stated explicitly): ONE-SIDED slippage s is charged on
EACH side, i.e. twice per round trip: buy price = O*(1+s), sell price =
C_exit*(1-s), so gross trade return becomes r_s = (1+r)*(1-s)/(1+s) - 1,
then baseline round-trip cost 0.5% is still subtracted:
factor = 1 + f*(r_s - 0.005). Lot fraction f kept at the un-slipped open
price to isolate slippage (lot-boundary effect not modelled, noted).
Levels: s = 0 (baseline anchor), 0.005, 0.01, 0.015.
Breakeven: median terminal over s grid 0..0.03 step 0.0025 (13 points,
stress grid only, not a strategy search); breakeven s* where median=1 by
linear interpolation of log(median terminal) vs s between bracketing grid
points (estimate, labelled as such). Also segment breakevens same method.

Metrics per level: terminal median/p10/p90 over 30 seeds; max drawdown =
median over seeds of per-seed trade-to-trade equity maxDD (cash between
trades, intra-trade path not counted); yearly and two-segment factors =
median over seeds of within-period compounded factor (by entry year;
product of medians need not equal median terminal); weekly t = event-level
all signals, net return r_s-0.005 grouped by ISO week of entry, weekly mean
returns, t = mean/(sd/sqrt(n_weeks)); equal-weight control = daily EW return
of main-board valid non-ST price>=3 (eligibility at t-1) compounded over
entry window, no cost; diff t = paired by signal ISO week: weekly mean W4
net event return minus EW return that same ISO week, t over weeks.
Trials: 3 stress levels + 13-point breakeven grid, 0 strategy parameters
searched, 0 new rules."""
import os, hashlib
from collections import defaultdict
from datetime import date
import numpy as np, pandas as pd

W = os.environ.get("W4_DATA_DIR", os.path.expanduser("~/workspace/18w-work"))
EXP = {"cache_full5_v2.npz": "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605",
       "bs_aligned_v2.npz": "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"}
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    print(f"MANIFEST {os.path.basename(f)} sha256={h} match_original={h == EXP[os.path.basename(f)]}")
    assert h == EXP[os.path.basename(f)]
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
didx = {x: i for i, x in enumerate(days)}
s = didx["2021-01-04"]; e = didx["2026-11-30"]
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)

# --- W4 signals verbatim 911 (funnel asserted) ---
stages = dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"], 0)
sig = {}
for t in range(max(2, s), e):
    a = LU[t-1]; stages["lu_prev"] += int(a.sum())
    a = a & ~LU[t-2]; stages["no_lu_prev2"] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    stages["main_valid_nonST_price3"] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
    stages["rp60_le05"] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
        stages["open_band_9697"] += int(len(keep))
        if len(keep): sig[t] = [int(i) for i in keep]
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in stages.items()))
assert [stages[k] for k in stages] == [80600, 61470, 58272, 13001, 247]
total = sum(len(v) for v in sig.values())
print(f"ANCHOR signals={total} signal_days={len(sig)} orig=247/186 match={total==247 and len(sig)==186}")
assert total == 247 and len(sig) == 186
print(f"WINDOW entry {days[min(sig)]}..{days[max(sig)]} window_days={e-s} (2026 incomplete)")

# --- trade selection verbatim script 44 run_single two-pass (cost-free part) ---
CAPITAL = 10000.0
def exit_next_close(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(CAPITAL // (p * 100)) * 100
    return sh * p / CAPITAL if sh > 0 else 0.0

seed_trades = []
for sd in range(30):
    rng = np.random.default_rng(sd); tl = []; free = s
    for en in sorted(sig):
        if en < free or en >= e: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_next_close(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x + 1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, r=float(C[x, i]/O[en, i]-1), f=float(f),
                          yr=int(days[en][:4])))
        free2 = x + 1
    seed_trades.append(taken)
print(f"TRADES per_seed median={np.median([len(t) for t in seed_trades]):.0f} "
      f"min={min(len(t) for t in seed_trades)} max={max(len(t) for t in seed_trades)} orig_median=150")
assert np.median([len(t) for t in seed_trades]) == 150

# event-level all signals (seed-free)
ev = []  # (en, r_gross)
for en, idxs in sig.items():
    for i in idxs:
        x = exit_next_close(en, i)
        if x is not None and x > en and np.isfinite(C[x, i]) and np.isfinite(O[en, i]):
            ev.append((en, float(C[x, i]/O[en, i]-1)))
print(f"EVENT n={len(ev)} mean_gross={np.mean([r for _, r in ev]):.4f} orig=0.0126")

# --- equal-weight control: daily EW, eligibility t-1, over [s+1, e] returns ---
ew_daily = {}
for t in range(s+1, e+1):
    m = main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & valid[t]
    ew_daily[t] = float(np.mean(R[t, m])) if m.sum() else 0.0
ew_term = float(np.prod([1+ew_daily[t] for t in range(s+1, e+1)]))
def wk(t):
    ic = date.fromisoformat(days[t]).isocalendar(); return (ic[0], ic[1])
ew_week = defaultdict(float)
for t, r in ew_daily.items(): ew_week[wk(t)] = (1+ew_week[wk(t)])*(1+r)-1 if wk(t) in ew_week else r
ew_seg = {}
for nm, yrs in (("2021-23", (2021,2022,2023)), ("2024-26", (2024,2025,2026))):
    ew_seg[nm] = float(np.prod([1+ew_daily[t] for t in ew_daily if int(days[t][:4]) in yrs]))
print(f"EW terminal={ew_term:.4f} seg2021-23={ew_seg['2021-23']:.4f} seg2024-26={ew_seg['2024-26']:.4f} "
      f"(daily EW main valid nonST price>=3, no cost, {days[s+1]}..{days[e]})")

def metrics(slip):
    """All metrics at one-sided slippage slip (each side), baseline cost 0.005."""
    def fac(tr): return 1 + tr['f']*((1+tr['r'])*(1-slip)/(1+slip)-1-0.005)
    terms, dds = [], []
    yearly = defaultdict(list); seg = defaultdict(list)
    for taken in seed_trades:
        eq = 1.0; peak = 1.0; dd = 0.0
        yfac = defaultdict(float); sfac = defaultdict(float)
        for tr in taken:
            g = fac(tr); eq *= g
            peak = max(peak, eq); dd = min(dd, eq/peak-1)
            yfac[tr['yr']] = yfac.get(tr['yr'], 1.0)*g
            k = "2021-23" if tr['yr'] <= 2023 else "2024-26"
            sfac[k] = sfac.get(k, 1.0)*g
        terms.append(eq); dds.append(dd)
        for y in range(2021, 2027): yearly[y].append(yfac.get(y, 1.0))
        for k in ("2021-23", "2024-26"): seg[k].append(sfac.get(k, 1.0))
    terms = np.array(terms)
    # weekly t, event level
    wk_ret = defaultdict(list)
    for en, r in ev:
        wk_ret[wk(en)].append((1+r)*(1-slip)/(1+slip)-1-0.005)
    wmeans = np.array([np.mean(v) for v in wk_ret.values()])
    t_wk = float(np.mean(wmeans)/(np.std(wmeans, ddof=1)/np.sqrt(len(wmeans))))
    diffs = np.array([np.mean(v)-ew_week[k] for k, v in wk_ret.items() if k in ew_week])
    t_diff = float(np.mean(diffs)/(np.std(diffs, ddof=1)/np.sqrt(len(diffs))))
    net_ev = np.array([(1+r)*(1-slip)/(1+slip)-1-0.005 for _, r in ev])
    return dict(slip=slip, med=float(np.median(terms)), p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)), dd_med=float(np.median(dds)),
                dd_worst=float(np.min(dds)),
                yearly={y: float(np.median(yearly[y])) for y in range(2021,2027)},
                seg={k: float(np.median(seg[k])) for k in ("2021-23","2024-26")},
                t_wk=t_wk, n_weeks=len(wmeans), t_diff=t_diff, n_diff_weeks=len(diffs),
                ev_mean_net=float(np.mean(net_ev)), ev_win_net=float(np.mean(net_ev>0)))

levels = [0.0, 0.005, 0.01, 0.015]
res = {}
for slip in levels:
    m = metrics(slip); res[slip] = m
    print(f"SLIP one_sided={slip:.3f} (each side, roundtrip_extra~{2*slip:.3f}) "
          f"terminal_med={m['med']:.4f} p10={m['p10']:.4f} p90={m['p90']:.4f} "
          f"maxDD_med={m['dd_med']:.4f} maxDD_worst_seed={m['dd_worst']:.4f} "
          f"seg2021-23={m['seg']['2021-23']:.4f} seg2024-26={m['seg']['2024-26']:.4f} "
          f"weekly_t={m['t_wk']:.3f} n_weeks={m['n_weeks']} diff_vs_EW_t={m['t_diff']:.3f} "
          f"ev_mean_net={m['ev_mean_net']:.4f} ev_win_net={m['ev_win_net']:.3f}")
    print(f"  YEARLY slip={slip:.3f} " + " ".join(f"{y}={m['yearly'][y]:.4f}" for y in range(2021,2027))
          + " (median over seeds of within-year factor, 2026 incomplete)")
# baseline anchor vs script 44 / round 28
b = res[0.0]
print(f"ANCHOR baseline med={b['med']:.4f} orig=3.7996 p10={b['p10']:.4f} orig=2.8857 "
      f"seg={b['seg']['2021-23']:.4f}/{b['seg']['2024-26']:.4f} orig=2.6825/1.3892")
assert abs(b['med']-3.7996) <= 0.002 and abs(b['p10']-2.8857) <= 0.002
assert abs(b['seg']['2021-23']-2.6825) <= 0.002 and abs(b['seg']['2024-26']-1.3892) <= 0.002
print("ANCHOR GATE PASSED baseline identical to script 44")

# --- breakeven grid + log-linear interpolation (estimate) ---
grid = [round(0.0025*k, 4) for k in range(13)]  # 0 .. 0.03 one-sided
gmed, gseg1, gseg2 = [], [], []
for slip in grid:
    m = metrics(slip); gmed.append(m['med']); gseg1.append(m['seg']['2021-23']); gseg2.append(m['seg']['2024-26'])
    print(f"GRID slip={slip:.4f} med={m['med']:.4f} seg2021-23={m['seg']['2021-23']:.4f} seg2024-26={m['seg']['2024-26']:.4f}")
def breakeven(vals):
    for k in range(len(grid)-1):
        if vals[k] >= 1.0 >= vals[k+1]:
            lo, hi = np.log(vals[k]), np.log(vals[k+1])
            return grid[k] + (grid[k+1]-grid[k])*(lo-0.0)/(lo-hi), (grid[k], grid[k+1], vals[k], vals[k+1])
    return None, None
for nm, vals in (("terminal_median", gmed), ("seg2021-23", gseg1), ("seg2024-26", gseg2)):
    be, br = breakeven(vals)
    if be is None:
        print(f"BREAKEVEN {nm}: not bracketed in grid 0..0.03 (vals {vals[0]:.4f}..{vals[-1]:.4f})")
    else:
        print(f"BREAKEVEN {nm}: one_sided_slip~{be:.4f} ({be*100:.2f}% per side, ~{2*be*100:.2f}% round-trip extra) "
              f"log-linear interp between slip {br[0]:.4f} (val {br[2]:.4f}) and {br[1]:.4f} (val {br[3]:.4f}) [estimate]")
print("DONE trials=3 stress levels + 13-point breakeven grid, 0 strategy params searched, paper only")
