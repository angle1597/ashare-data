"""1547 K1/K2 exam recompute on latest local 3y daily bars.
Original definitions (HELPER_TODO exam lines + 930_item/run.py frozen logic):
 K1: Friday close t, buyable = C[t],C[t+10] finite, C[t]>=3, PIT non-ST at t,
     R[t]<0.095; hit = Cf[t+10]/Cf[t]-1 >= +50%. Guard t+20<T; original
     t>=250 was panel-index guard (panel from 2020-09-28 => entries>=2021-10-15),
     calendar-equivalent here: all 3y entries satisfy it. Strict index t>=250
     on truncated panel reported as sensitivity only.
 K2: daily EW rebalance, eligible same-day valid(C finite,|R|<=0.25)&~isST&Cf>=3,
     daily mean R compounded; cost = rate * monthly one-way turnover deducted
     at month end (930 formula verbatim).
R[t]=Cf[t]/Cf[t-1]-1, Cf=forward-filled close, R[0]=0 (930 literal; prev_close
field variant as sensitivity). Data window differs: 2023-12-12..2026-12-11 vs
original 2021-01-04..2026-11-30. isST blank 2026-12-09..11 treated non-ST
(placeholder, unverified) + sensitivity ending 2026-12-08. No search, trials=1.
"""
import hashlib, os
from datetime import datetime
import numpy as np, pandas as pd

P = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
print(f"MANIFEST {P} sha256={hashlib.sha256(open(P,'rb').read()).hexdigest()}")
df = pd.read_csv(P, usecols=["date","code","close","prev_close","isST"], dtype={"code":str})
print(f"FUNNEL rows={len(df)} dates={df.date.nunique()} codes_with_rows={df.code.nunique()} "
      f"range={df.date.min()}..{df.date.max()} isST_blank={int(df.isST.isna().sum())} "
      f"close_blank={int(df.close.isna().sum())} dup_date_code={int(df.duplicated(['date','code']).sum())}")
Cdf = df.pivot(index="date", columns="code", values="close").sort_index()
Sdf = df.pivot(index="date", columns="code", values="isST").reindex(Cdf.index)
Pdf = df.pivot(index="date", columns="code", values="prev_close").reindex(Cdf.index)
days = list(Cdf.index); C = Cdf.to_numpy(float); T, N = C.shape
isST = (Sdf.to_numpy(float) == 1.0)  # blank -> False placeholder, flagged
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} isST_true_cells={int(isST.sum())}")
Cf = pd.DataFrame(C).ffill().to_numpy()
R = np.zeros((T, N))
with np.errstate(invalid="ignore", divide="ignore"):
    R[1:] = Cf[1:] / Cf[:-1] - 1.0
R[~np.isfinite(R)] = 0.0

# ---------- K1 ----------
fri = [t for t, x in enumerate(days) if datetime.strptime(x, "%Y-%m-%d").weekday() == 4]
def k1(t_min, horizon, label):
    ent = np.array([t for t in fri if t >= t_min and t + horizon < T]); ex = ent + 10
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = Cf[ex] / Cf[ent] - 1.0
    buy = np.isfinite(C[ent]) & np.isfinite(C[ex]) & (C[ent] >= 3) & ~isST[ent] & (R[ent] < 0.095)
    hit = buy & np.isfinite(ret) & (ret >= 0.5)
    n, nh = int(buy.sum()), int(hit.sum())
    share = hit.sum(1) / np.maximum(buy.sum(1), 1)
    yrs = np.array([int(days[t][:4]) for t in ent])
    print(f"K1 {label}: W={len(ent)} entries={days[ent[0]]}..{days[ent[-1]]} exits={days[ex[0]]}..{days[ex[-1]]} "
          f"n={n} hit={nh} pooled={nh/n*100:.4f}% weekly_mean={share.mean()*100:.4f}% "
          f"weekly_median={np.median(share)*100:.4f}% weekly_t_vs_0={share.mean()/(share.std(ddof=1)/np.sqrt(len(share))):.2f} "
          f"weeks_ge1={int((hit.sum(1)>0).sum())}/{len(ent)} unique_stocks={int((hit.sum(0)>0).sum())}")
    for lab, m in (("2023part", yrs==2023), ("2024-26", yrs>=2024)):
        if m.any(): print(f"K1 {label} seg {lab}: n={int(buy[m].sum())} hit={int(hit[m].sum())} {hit[m].sum()/buy[m].sum()*100:.4f}%")
    print(f"K1 {label} by_year: " + " ".join(
        f"{y}:n={int(buy[yrs==y].sum())},hit={int(hit[yrs==y].sum())},{hit[yrs==y].sum()/buy[yrs==y].sum()*100:.4f}%"
        for y in sorted(set(yrs.tolist()))))
    print(f"K1 {label} after_cost_hit: " + " ".join(
        f"{c}:hit={int((buy & np.isfinite(ret) & (ret>=0.5+c)).sum())}({(buy & np.isfinite(ret) & (ret>=0.5+c)).sum()/n*100:.4f}%)"
        for c in (0.0025, 0.005, 0.01)))
    return n, nh, nh/n*100
n1, h1, p1 = k1(0, 20, "MAIN_3y(t+20<T,calendar t>=250 equiv)")
k1(250, 20, "SENS_strict_index_t>=250_on_truncated")
k1(0, 10, "SENS_t+10<T")
print(f"K1 DRIFT vs original full 1519/687993=0.2208%: pooled diff={p1-0.2208:+.4f}pp (window 2023-12.. vs 2021-10.. entries)")
print(f"K1 DRIFT vs original 2024-26 seg 1026/381853=0.2687% and yearly 2024 0.2886/2025 0.2724/2026ext 0.2416 (1122/1328): see by_year above")

# ---------- K2 ----------
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R); valid = np.isfinite(C) & ~bad
yrs_all = np.array([int(x[:4]) for x in days])
lag = lambda a: np.vstack([np.zeros_like(a[:1]), a[:-1]])
def ew(name, sel_full, e0):
    sel = sel_full[:e0+1]; cnt = sel.sum(1)
    daily = np.where(cnt > 0, (Rc[:e0+1]*sel).sum(1)/np.maximum(cnt, 1), 0.0)
    eq = np.cumprod(1+daily); yw = yrs_all[:e0+1]
    by = {y: float(np.prod(1+daily[yw==y])) for y in sorted(set(yw.tolist()))}
    wk = {}
    for i, v in enumerate(np.log1p(daily)):
        k = datetime.strptime(days[i], "%Y-%m-%d").isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+float(v)
    wl = np.array([wk[k] for k in sorted(wk)])
    print(f"K2 {name}: window={days[0]}..{days[e0]} days={e0+1} stock_days={int(sel.sum())} "
          f"n_elig_mean={cnt.mean():.1f} min={int(cnt.min())} max={int(cnt.max())} terminal_gross={eq[-1]:.4f} "
          f"maxDD={float((eq/np.maximum.accumulate(eq)-1).min()):.4f} weekly_log_t={wl.mean()/(wl.std(ddof=1)/np.sqrt(len(wl))):.2f} n_weeks={len(wl)}")
    print(f"K2 {name} by_year: " + " ".join(f"{y}:{v:.4f}" for y, v in by.items()))
    return dict(sel=sel, daily=daily, eq=eq, term=float(eq[-1]), by=by)
FILT = valid & ~isST & (Cf >= 3)
F = ew("FILT_MAIN_3y", FILT, T-1)
ew("FILT_to_2026-12-08_isST_known", FILT, days.index("2026-12-08"))
PIT = ew("PIT_t-1_filter", valid & lag(valid) & lag(~isST) & lag(Cf >= 3), T-1)
ew("ALL_valid_only", valid, T-1)
# monthly one-way turnover cost, 930 formula verbatim
sel, daily, cnt = F["sel"], F["daily"], F["sel"].sum(1)
w_after = np.where(sel, (1.0/np.maximum(cnt,1))[:,None]*(1+Rc)/(1+daily)[:,None], 0.0)
tgt = np.zeros_like(w_after); tgt[:-1] = np.where(sel[1:], (1.0/np.maximum(cnt[1:],1))[:,None], 0.0)
turn = 0.5*np.abs(w_after-tgt).sum(1); turn[-1] = 0.0
months = {}
for i in range(len(daily)-1):
    months[days[i][:7]] = months.get(days[i][:7], 0.0)+float(turn[i])
print(f"K2 FILT turnover: total_oneway={turn.sum():.4f} months={len(months)} "
      f"mean_monthly={np.mean(list(months.values())):.4f} max_monthly={max(months.values()):.4f}")
for rate in (0.0025, 0.005, 0.01):
    eqc = F["eq"].copy()
    for i in range(len(daily)-1):
        if days[i+1][:7] != days[i][:7]:
            eqc[i:] *= (1-rate*months[days[i][:7]])
    print(f"K2 FILT cost rate={rate:.2%}: terminal={eqc[-1]:.4f} "
          f"maxDD={float((eqc/np.maximum.accumulate(eqc)-1).min()):.4f} drag={eqc[-1]/F['term']:.4f}")
dd = F["daily"] - PIT["daily"]
print(f"K2 PAIRED FILT-PIT: mean={dd.mean()*100:+.4f}%/day t={dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))):.2f} n_days={len(dd)}")
# prev_close first-day sensitivity: replace R[0]=0 with C/prev_close-1 for eligible
R0 = np.where(np.isfinite(C[0]) & np.isfinite(Pdf.to_numpy(float)[0]) & (Pdf.to_numpy(float)[0] > 0),
              C[0]/Pdf.to_numpy(float)[0]-1.0, 0.0)
sel0 = FILT[0] & (np.abs(R0) <= 0.25)
print(f"K2 SENS first_day_prev_close: elig={int(sel0.sum())} mean_R0={R0[sel0].mean()*100:+.4f}% "
      f"terminal_if_included={F['term']*(1+R0[sel0].mean()):.4f} (main R[0]=0 per 930 literal)")
print(f"K2 DRIFT vs original full gross 1.5202 / 0.5%cost 1.4140 (2021-01-04..2026-11-30): 3y gross {F['term']:.4f} "
      f"diff={F['term']-1.5202:+.4f} = window truncation (missing 2021-2023-12-11 factor) + Dec2026 extension; "
      f"original yearly 2024 1.0509/2025 1.3271/2026ext-to-12-11 0.8674 vs by_year above")
print("1547 DONE trials=1 (frozen definitions, window change only, no search)")
