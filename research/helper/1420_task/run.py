#!/usr/bin/env python3
"""1420 W4 monthly signal count vs net mean: descriptive only, no filter, no tuning.
Paper only, no orders. Reuses helper981 frozen engine (eng.w4_events) + helper942
extended panel to 2026-12-11 (2026-12-09..11 isST placeholder False, amount/
turnover NaN, unverified - 942 report). Window 2021-01-04..2026-12-11.
Event net = gross - cost, gross = Cf[exit]/O[entry]-1, costs 0.25%/0.5%/1%,
main caliber 0.5%. Monthly aggregation by entry month: n signals and mean net.
Correlation: Pearson + Spearman of monthly n vs monthly net mean, months with
n>=1 only (n=0 months have undefined net mean, counted separately); full period,
2026 only, and per year. Sensitivity: signal density = n / trading days in month
*20 (Dec-2026 partial). One descriptive binning scheme only: n<=2 / 3-5 / 6-10 /
>10 (4 bins); no other binning tried, no filter rule derived.
Trials counted in output. Offline: reads local npz only."""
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
# week key: Friday-ending week (engine weekly_log convention)
ev["wk"] = (pd.to_datetime(ev.d) + pd.to_timedelta((4 - pd.to_datetime(ev.d).dt.weekday) % 7, unit="D")).dt.strftime("%Y-%m-%d")

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return float('nan')
    return float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))

print(f"TOTAL1420 events={len(ev)} indep_weeks={ev.wk.nunique()} entry_days={ev.d.nunique()} "
      f"gross_mean={ev.gross.mean():.4f} net025_mean={ev.net25.mean():.4f} net05_mean={ev.net50.mean():.4f} "
      f"net10_mean={ev.net100.mean():.4f} net05_median={ev.net50.median():.4f} "
      f"net05_p10={ev.net50.quantile(0.10):.4f} net05_p90={ev.net50.quantile(0.90):.4f} "
      f"win05={(ev.net50>0).mean():.4f} event_t05={tstat(ev.net50):.2f}")
wk = ev.groupby("wk").net50.mean()
print(f"WEEK1420 weekly_equal_weight_t05={tstat(wk):.2f} weeks={len(wk)} weekly_mean_of_means={wk.mean():.4f}")

# monthly frame over all calendar months in window (trading days from panel dates)
td = pd.Series([d[:7] for d in dates]).value_counts().sort_index()
mo = ev.groupby("ym").agg(n=("net50", "size"), net05=("net50", "mean"),
                          win05=("net50", lambda x: (x > 0).mean())).reset_index()
mo["tdays"] = mo.ym.map(td); mo["dens20"] = mo.n / mo.tdays * 20
mo["yr"] = mo.ym.str[:4].astype(int)
zero_months = [m for m in td.index if m not in set(mo.ym)]
print(f"MONTHS1420 calendar_months={len(td)} months_with_signal={len(mo)} zero_signal_months={len(zero_months)} "
      f"zero_list={','.join(zero_months) if zero_months else 'none'} "
      f"monthly_n_mean={mo.n.mean():.2f} monthly_n_median={mo.n.median():.1f} monthly_n_max={int(mo.n.max())}")
for _, r in mo.iterrows():
    print(f"MONTH1420 {r.ym} n={int(r.n)} tdays={int(r.tdays)} dens20={r.dens20:.2f} net05_mean={r.net05:.4f} win05={r.win05:.4f}")

def corr(label, sub, xcol="n"):
    if len(sub) < 3:
        print(f"CORR1420 {label} months={len(sub)} pearson=nan spearman=nan (too few months)")
        return
    pr, pp = st.pearsonr(sub[xcol], sub.net05)
    sr, sp = st.spearmanr(sub[xcol], sub.net05)
    print(f"CORR1420 {label} months={len(sub)} pearson_r={pr:.4f} pearson_p={pp:.4f} spearman_rho={sr:.4f} spearman_p={sp:.4f}")

corr("full_n_vs_net05", mo)
corr("full_dens20_vs_net05", mo, "dens20")
corr("y2026_n_vs_net05", mo[mo.yr == 2026])
corr("y2026_dens20_vs_net05", mo[mo.yr == 2026], "dens20")
for y in range(2021, 2027):
    corr(f"year{y}_n_vs_net05", mo[mo.yr == y])
# segment correlations
corr("seg2021-23_n_vs_net05", mo[mo.yr <= 2023])
corr("seg2024-26_n_vs_net05", mo[mo.yr >= 2024])

# one descriptive binning scheme: <=2 / 3-5 / 6-10 / >10
bins = [("n<=2", mo.n <= 2), ("n3-5", (mo.n >= 3) & (mo.n <= 5)),
        ("n6-10", (mo.n >= 6) & (mo.n <= 10)), ("n>10", mo.n > 10)]
ev_bin = pd.cut(ev.ym.map(mo.set_index("ym").n), [-1, 2, 5, 10, 10**9],
                labels=["n<=2", "n3-5", "n6-10", "n>10"])
for name, m in bins:
    sub_m, sub_e = mo[m], ev[ev_bin == name]
    if len(sub_m) == 0:
        print(f"BIN1420 {name} months=0 events=0"); continue
    print(f"BIN1420 {name} months={len(sub_m)} events={len(sub_e)} "
          f"event_weighted_net05={sub_e.net50.mean():.4f} month_weighted_net05={sub_m.net05.mean():.4f} "
          f"event_median_net05={sub_e.net50.median():.4f} win05={(sub_e.net50>0).mean():.4f} "
          f"net025={sub_e.net25.mean():.4f} net10={sub_e.net100.mean():.4f} "
          f"month_list={','.join(sub_m.ym)}")

top = mo.nlargest(5, "n")
print("DENSEST1420 " + " ".join(f"{r.ym}:n={int(r.n)},net05={r.net05:.4f}" for _, r in top.iterrows()))

for nm, m in (("2021-23", ev.yr <= 2023), ("2024-26", ev.yr >= 2024)):
    g = ev[m]
    print(f"SEG1420 {nm} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")
for y, g in ev.groupby("yr"):
    print(f"YEAR1420 {y} n={len(g)} months_with_signal={int((mo.yr==y).sum())} "
          f"net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} net10={g.net100.mean():.4f} "
          f"win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")

print("TRIALS1420 binning_schemes_tried=1 (4 bins: <=2/3-5/6-10/>10, descriptive only, no filter derived); "
      "density_definitions=2 (raw n, dens20 sensitivity); correlation_cuts=full+2026+6years+2segments; "
      "new_strategy_parameters=0; no threshold search")
print("NOTE1420 descriptive only: monthly net mean of small-n months is noisy; zero-signal months excluded "
      "from correlation (net undefined); Dec-2026 partial to 12-11; event layer has no portfolio terminal/MDD.")
