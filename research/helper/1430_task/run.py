#!/usr/bin/env python3
"""1430 W4 2026 signal-volume mechanism registry: 2026 monthly mean n=7.75 vs
ex-2026 3.68, vs contemporaneous limit-up counts / market state. Descriptive
only, no filter, no new parameters, paper only.
Reuses helper981 frozen engine (eng.w4_events) + helper942 extended panel to
2026-12-11 (2026-12-09..11 isST placeholder False, amount/turnover NaN,
unverified). Window 2021-01-04..2026-12-11.
Limit-up definition identical to W4 prior-day leg: engine LU = valid &
close-to-close R>=0.095 (valid = finite close & |R|<=0.25). Primary daily
limit-up count = main-board & LU & point-in-time non-ST & Cf>=3 (W4 candidate
universe minus rp60 / no-prior-LU conditions); sensitivity = main & LU raw.
Funnel per entry day en (LU day en-1), aggregated by entry month:
 S0 = primary LU pool on en-1; S1 = S0 & no LU on en-2;
 S2 = S1 & finite rp60[en-1]<=0.5 (= engine candidate pool);
 S3band = S2 & open ratio O[en]/Cf[en-1] in [0.960,0.970];
 S3ev = S3band with executable exit (= W4 events).
Market state from same panel, daily then monthly by calendar month:
 primary LU count, raw LU count, limit-down count p.nDN (LD & non-ST & valid),
 main-board equal-weight daily return p.mret (monthly cum), share of days
 above 20d MA of cum mret level p.above, breadth = share of main traded
 valid names with R>0.
Monthly W4 n uses calendar months (zero-signal months included, n=0) unless
labelled per-signal-month. Correlations descriptive only. Offline local npz."""
import importlib.util, os, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats as st

spec = importlib.util.spec_from_file_location("eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
p = eng.Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
              os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]

by = eng.w4_events(p, a, b); rows = []
for en, lst in sorted(by.items()):
    for i, op, x in lst:
        rows.append((p.days[en], p.syms[i], op, p.Cf[x, i] / p.O[en, i] - 1))
ev = pd.DataFrame(rows, columns=["d", "s", "op", "gross"])
for c in eng.COSTS:
    ev[f"net{int(c*10000)}"] = ev.gross - c
ev["ym"] = ev.d.str[:7]; ev["yr"] = ev.d.str[:4].astype(int)
ev["wk"] = (pd.to_datetime(ev.d) + pd.to_timedelta((4 - pd.to_datetime(ev.d).dt.weekday) % 7, unit="D")).dt.strftime("%Y-%m-%d")

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return float('nan')
    return float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))

print(f"TOTAL1430 events={len(ev)} indep_weeks={ev.wk.nunique()} entry_days={ev.d.nunique()} "
      f"gross_mean={ev.gross.mean():.4f} net025_mean={ev.net25.mean():.4f} net05_mean={ev.net50.mean():.4f} "
      f"net10_mean={ev.net100.mean():.4f} net05_median={ev.net50.median():.4f} "
      f"net05_p10={ev.net50.quantile(0.10):.4f} net05_p90={ev.net50.quantile(0.90):.4f} "
      f"win05={(ev.net50>0).mean():.4f} event_t05={tstat(ev.net50):.2f}")
wk = ev.groupby("wk").net50.mean()
print(f"WEEK1430 weekly_equal_weight_t05={tstat(wk):.2f} weeks={len(wk)} weekly_mean_of_means={wk.mean():.4f}")

# ---- monthly W4 n over all calendar months (zero months included) ----
td = pd.Series([d[:7] for d in dates]).value_counts().sort_index()
mo = pd.DataFrame({"ym": td.index, "tdays": td.values})
mo["n"] = mo.ym.map(ev.groupby("ym").size()).fillna(0).astype(int)
mo["yr"] = mo.ym.str[:4].astype(int)
for lab, sub in (("2026", mo[mo.yr == 2026]), ("2021-25", mo[mo.yr <= 2025]), ("full", mo)):
    sig = sub[sub.n > 0]
    print(f"VERIFY1430 {lab} signals={int(sub.n.sum())} calendar_months={len(sub)} "
          f"n_per_calendar_month={sub.n.mean():.4f} signal_months={len(sig)} "
          f"n_per_signal_month={sig.n.mean():.4f} zero_months={int((sub.n==0).sum())} "
          f"n_per_20tdays={sub.n.sum()/sub.tdays.sum()*20:.4f} tdays={int(sub.tdays.sum())}")

# ---- daily market state from same panel ----
lu_prim = (p.main & p.LU & ~p.ISST & (p.Cf >= 3)).sum(1)
lu_raw = (p.main & p.LU).sum(1)
breadth_mask = p.main & p.traded & p.valid
breadth = np.where(breadth_mask.sum(1) > 0,
                   (breadth_mask & (p.R > 0)).sum(1) / np.maximum(breadth_mask.sum(1), 1), np.nan)
day = pd.DataFrame({"d": dates, "lu": lu_prim[a:b+1], "lu_raw": lu_raw[a:b+1],
                    "ld": p.nDN[a:b+1], "mret": p.mret[a:b+1],
                    "above": p.above[a:b+1].astype(float), "breadth": breadth[a:b+1]})
day["ym"] = day.d.str[:7]; day["yr"] = day.d.str[:4].astype(int)
mkt = day.groupby("ym").agg(lu_mean=("lu", "mean"), lu_med=("lu", "median"),
                            lu_raw_mean=("lu_raw", "mean"), ld_mean=("ld", "mean"),
                            mret_cum=("mret", lambda x: float(np.prod(1 + x) - 1)),
                            above_share=("above", "mean"), breadth_mean=("breadth", "mean")).reset_index()
mo = mo.merge(mkt, on="ym", how="left")

# ---- funnel per entry day, aggregated by entry month ----
fun = []
for en in range(max(a, 2), b):
    s0m = p.main & p.LU[en-1] & p.valid[en-1] & ~p.ISST[en-1] & (p.Cf[en-1] >= 3)
    s1m = s0m & ~p.LU[en-2]
    s2m = s1m & np.isfinite(p.rp60[en-1]) & (p.rp60[en-1] <= 0.5)
    idx = np.where(s2m)[0]
    op = np.where(np.isfinite(p.O[en, idx]) & (p.O[en, idx] > 0),
                  p.O[en, idx] / p.Cf[en-1, idx], np.nan)
    fun.append((p.days[en], int(s0m.sum()), int(s1m.sum()), int(s2m.sum()),
                int(np.nansum((op >= 0.96) & (op <= 0.97))),
                int(np.nansum(op < 0.96)), int(np.nansum((op > 0.97) & (op < 1.0))),
                int(np.nansum(op >= 1.0)), int(np.isnan(op).sum()),
                len(by.get(en, []))))
fn = pd.DataFrame(fun, columns=["d", "s0", "s1", "s2", "s3band", "op_lt096",
                                "op_097_100", "op_ge100", "op_nan", "s3ev"])
fn["ym"] = fn.d.str[:7]; fn["yr"] = fn.d.str[:4].astype(int)
assert int(fn.s3ev.sum()) == len(ev), (fn.s3ev.sum(), len(ev))
fmo = fn.groupby("ym")[["s0", "s1", "s2", "s3band", "s3ev"]].sum().reset_index()
mo = mo.merge(fmo, on="ym", how="left").fillna({"s0": 0, "s1": 0, "s2": 0, "s3band": 0, "s3ev": 0})
assert (mo.n.values == mo.s3ev.values.astype(int)).all()

def funnel_line(lab, sub_fn, sub_mo):
    s0, s1, s2, s3, s3e = (int(sub_fn[c].sum()) for c in ["s0", "s1", "s2", "s3band", "s3ev"])
    nd = len(sub_fn)
    print(f"FUNNEL1430 {lab} entry_days={nd} S0={s0} S1={s1} S2={s2} S3band={s3} S3ev={s3e} "
          f"S0_per_day={s0/nd:.2f} S2_per_day={s2/nd:.2f} S3ev_per_day={s3e/nd:.4f} "
          f"S1/S0={s1/max(s0,1):.4f} S2/S1={s2/max(s1,1):.4f} S2/S0={s2/max(s0,1):.4f} "
          f"S3band/S2={s3/max(s2,1):.4f} S3ev/S0={s3e/max(s0,1):.4f} "
          f"op_lt096_share_S2={sub_fn.op_lt096.sum()/max(s2,1):.4f} "
          f"op_097_100_share_S2={sub_fn.op_097_100.sum()/max(s2,1):.4f} "
          f"op_ge100_share_S2={sub_fn.op_ge100.sum()/max(s2,1):.4f} "
          f"op_nan_S2={int(sub_fn.op_nan.sum())}")

funnel_line("2026", fn[fn.yr == 2026], mo[mo.yr == 2026])
funnel_line("2021-25", fn[fn.yr <= 2025], mo[mo.yr <= 2025])
funnel_line("full", fn, mo)
for y in range(2021, 2027):
    funnel_line(f"year{y}", fn[fn.yr == y], mo[mo.yr == y])

def mkt_line(lab, sub_day, sub_mo):
    print(f"MARKET1430 {lab} days={len(sub_day)} lu_mean_daily={sub_day.lu.mean():.2f} "
          f"lu_median_daily={sub_day.lu.median():.1f} lu_raw_mean_daily={sub_day.lu_raw.mean():.2f} "
          f"ld_mean_daily={sub_day.ld.mean():.2f} mret_cum={float(np.prod(1+sub_day.mret)-1):.4f} "
          f"above_share={sub_day.above.mean():.4f} breadth_mean={sub_day.breadth.mean():.4f} "
          f"w4_n_per_cal_month={sub_mo.n.mean():.4f} w4_n_per_signal_month={sub_mo[sub_mo.n>0].n.mean():.4f}")

mkt_line("2026", day[day.yr == 2026], mo[mo.yr == 2026])
mkt_line("2021-25", day[day.yr <= 2025], mo[mo.yr <= 2025])
mkt_line("full", day, mo)
for y in range(2021, 2027):
    mkt_line(f"year{y}", day[day.yr == y], mo[mo.yr == y])

# ratios 2026 vs 2021-25 (daily means, calendar-month n)
r = {}
r["n_cal"] = mo[mo.yr == 2026].n.mean() / mo[mo.yr <= 2025].n.mean()
r["n_sig"] = mo[(mo.yr == 2026) & (mo.n > 0)].n.mean() / mo[(mo.yr <= 2025) & (mo.n > 0)].n.mean()
r["lu"] = day[day.yr == 2026].lu.mean() / day[day.yr <= 2025].lu.mean()
r["s0d"] = (fn[fn.yr == 2026].s0.sum() / (fn.yr == 2026).sum()) / (fn[fn.yr <= 2025].s0.sum() / (fn.yr <= 2025).sum())
r["s2s0"] = (fn[fn.yr == 2026].s2.sum() / fn[fn.yr == 2026].s0.sum()) / (fn[fn.yr <= 2025].s2.sum() / fn[fn.yr <= 2025].s0.sum())
r["s3s2"] = (fn[fn.yr == 2026].s3band.sum() / fn[fn.yr == 2026].s2.sum()) / (fn[fn.yr <= 2025].s3band.sum() / fn[fn.yr <= 2025].s2.sum())
print("RATIO1430 2026_vs_2021-25 " + " ".join(f"{k}={v:.4f}" for k, v in r.items()))

for _, x in mo.iterrows():
    print(f"MONTH1430 {x.ym} tdays={int(x.tdays)} n={int(x.n)} lu_mean={x.lu_mean:.2f} lu_med={x.lu_med:.1f} "
          f"ld_mean={x.ld_mean:.2f} mret_cum={x.mret_cum:.4f} above_share={x.above_share:.4f} "
          f"breadth={x.breadth_mean:.4f} S0={int(x.s0)} S2={int(x.s2)} S3band={int(x.s3band)} "
          f"S2/S0={x.s2/max(x.s0,1):.4f} S3band/S2={x.s3band/max(x.s2,1):.4f}")

def corr(lab, sub, ycol):
    pr, pp = st.pearsonr(sub.n, sub[ycol]); sr, sp = st.spearmanr(sub.n, sub[ycol])
    print(f"CORR1430 {lab} n_vs_{ycol} months={len(sub)} pearson_r={pr:.4f} pearson_p={pp:.4f} "
          f"spearman_rho={sr:.4f} spearman_p={sp:.4f}")

for lab, sub in (("full72", mo), ("2021-25", mo[mo.yr <= 2025]), ("2026", mo[mo.yr == 2026])):
    for ycol in ["lu_mean", "mret_cum", "above_share", "ld_mean", "breadth_mean"]:
        corr(lab, sub, ycol)

for nm, m in (("2021-23", ev.yr <= 2023), ("2024-26", ev.yr >= 2024)):
    g = ev[m]
    print(f"SEG1430 {nm} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")
for y, g in ev.groupby("yr"):
    print(f"YEAR1430 {y} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")

print("TRIALS1430 lu_definitions=2 (primary main&LU&nonST&price>=3, raw main&LU sensitivity); "
      "market_state_vars=5 (lu/ld/mret_cum/above_share/breadth); correlation_cuts=3 periods x 5 vars; "
      "funnel_stages=4 fixed by W4 definition; new_strategy_parameters=0; no filter, no threshold search")
print("NOTE1430 descriptive only; funnel by entry month (LU day = prior trading day, month-boundary shift "
      "possible), market monthly by calendar day month; Dec-2026 partial to 12-11 (9 trading days); "
      "2026-12-09..11 isST placeholder unverified; event layer has no portfolio terminal/MDD.")
