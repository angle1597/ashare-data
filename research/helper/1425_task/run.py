#!/usr/bin/env python3
"""1425 W4 density x era confounding decomposition: descriptive only, no filter,
no new parameters, no threshold search. Paper only, no orders.
Question (from 1420): the n>10 bin (5 months, 81 events, net05 mean -0.0013)
mixes 2022 dense months with the 2026 decay era; does a density-net relation
survive after removing 2026?
Method: identical event layer to 1420 - frozen helper981 eng.w4_events on
helper942 extended panel, window 2021-01-04..2026-12-11 (2026-12-09..11 isST
placeholder False, amount/turnover NaN, unverified - 942 report).
W4: prior-day limit-up, none 2 days prior, main-board, valid, non-ST (point in
time, en-1), Cf>=3, rp60<=0.5; entry at entry-day open if open/prev close in
[0.96,0.97]; exit next-day close (deferred past suspension/limit-down days).
Gross = Cf[exit]/O[entry]-1 (T+1 executable); net = gross - cost,
costs 0.25%/0.5%/1%, main caliber 0.5%. Monthly aggregation by entry month.
Predeclared cuts only: (1) n>10 five months one by one + pre-2026 vs 2026 split
+ leave-one-month-out bin mean; (2) month-level Pearson/Spearman of n (and
dens20 = n/trading-days*20 sensitivity) vs monthly net05 mean for full /
ex-2026 / 2026-only; (3) year-demeaned (within-year) correlation full and
ex-2026; (4) the same 4 bins as 1420 (n<=2/3-5/6-10/>10) recomputed ex-2026
and 2026-only; (5) OLS slope net05~n for the same three era cuts.
Zero-signal months excluded from correlations (net undefined), counted in funnel.
Offline: reads local npz only."""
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

td = pd.Series([d[:7] for d in dates]).value_counts().sort_index()
mo = ev.groupby("ym").agg(n=("net50", "size"), net05=("net50", "mean"),
                          win05=("net50", lambda x: (x > 0).mean())).reset_index()
mo["tdays"] = mo.ym.map(td); mo["dens20"] = mo.n / mo.tdays * 20
mo["yr"] = mo.ym.str[:4].astype(int)
dense_m = mo[mo.n > 10].copy()
ev["month_n"] = ev.ym.map(mo.set_index("ym").n)
ev_dense = ev[ev.month_n > 10]
ex26_m, y26_m = mo[mo.yr < 2026], mo[mo.yr == 2026]
ex26_e, y26_e = ev[ev.yr < 2026], ev[ev.yr == 2026]

print(f"FUNNEL1425 panel_days={len(dates)} calendar_months={len(td)} months_with_signal={len(mo)} "
      f"zero_signal_months={len(td)-len(mo)} events={len(ev)} indep_weeks={ev.wk.nunique()} entry_days={ev.d.nunique()} "
      f"dense_n_gt10_months={len(dense_m)} dense_events={len(ev_dense)} "
      f"ex2026_months={len(ex26_m)} ex2026_events={len(ex26_e)} y2026_months={len(y26_m)} y2026_events={len(y26_e)}")
# replication check against 1420 published numbers
print(f"CHECK1425 vs1420 events_255={len(ev)==255} dense_months_5={len(dense_m)==5} dense_events_81={len(ev_dense)==81} "
      f"dense_net05={ev_dense.net50.mean():.4f} (1420: -0.0013) full_net05={ev.net50.mean():.4f} (1420: 0.0069)")
assert len(ev) == 255 and len(dense_m) == 5 and len(ev_dense) == 81

print(f"TOTAL1425 events={len(ev)} indep_weeks={ev.wk.nunique()} gross_mean={ev.gross.mean():.4f} "
      f"net025_mean={ev.net25.mean():.4f} net05_mean={ev.net50.mean():.4f} net10_mean={ev.net100.mean():.4f} "
      f"net05_median={ev.net50.median():.4f} net05_p10={ev.net50.quantile(0.10):.4f} net05_p90={ev.net50.quantile(0.90):.4f} "
      f"win05={(ev.net50>0).mean():.4f} event_t05={tstat(ev.net50):.2f}")
wk = ev.groupby("wk").net50.mean()
print(f"WEEK1425 weekly_equal_weight_t05={tstat(wk):.2f} weeks={len(wk)} weekly_mean_of_means={wk.mean():.4f}")

# ---- 1) n>10 five months, one by one ----
for _, r in dense_m.iterrows():
    g = ev[ev.ym == r.ym]
    print(f"DENSE1425 {r.ym} n={int(r.n)} share_of_dense_events={len(g)/len(ev_dense):.4f} "
          f"share_of_all_events={len(g)/len(ev):.4f} tdays={int(r.tdays)} dens20={r.dens20:.2f} "
          f"entry_days={g.d.nunique()} weeks={g.wk.nunique()} gross_mean={g.gross.mean():.4f} "
          f"net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} net10={g.net100.mean():.4f} "
          f"median05={g.net50.median():.4f} p10_05={g.net50.quantile(0.10):.4f} p90_05={g.net50.quantile(0.90):.4f} "
          f"win05={(g.net50>0).mean():.4f} sum_net05={g.net50.sum():.4f} "
          f"contrib_to_dense_mean={g.net50.sum()/len(ev_dense):.4f}")

def split_line(label, months_df, ev_df):
    if len(ev_df) == 0:
        print(f"SPLIT1425 {label} months=0 events=0"); return
    print(f"SPLIT1425 {label} months={len(months_df)} month_list={','.join(months_df.ym)} events={len(ev_df)} "
          f"share_of_dense_events={len(ev_df)/len(ev_dense):.4f} net025={ev_df.net25.mean():.4f} "
          f"net05_event_weighted={ev_df.net50.mean():.4f} net05_month_weighted={months_df.net05.mean():.4f} "
          f"net10={ev_df.net100.mean():.4f} median05={ev_df.net50.median():.4f} win05={(ev_df.net50>0).mean():.4f} "
          f"weeks={ev_df.wk.nunique()} weekly_t05={tstat(ev_df.groupby('wk').net50.mean()):.2f} "
          f"term_in_dense_mean={ev_df.net50.sum()/len(ev_dense):.4f}")

pre_m, pre_e = dense_m[dense_m.yr < 2026], ev_dense[ev_dense.yr < 2026]
in_m, in_e = dense_m[dense_m.yr == 2026], ev_dense[ev_dense.yr == 2026]
split_line("dense_pre2026", pre_m, pre_e)
split_line("dense_2026", in_m, in_e)
split_line("dense_all5", dense_m, ev_dense)
print(f"DECOMP1425 dense_mean={ev_dense.net50.mean():.4f} = w_pre({len(pre_e)/len(ev_dense):.4f})*mean_pre({pre_e.net50.mean():.4f})"
      f"[{pre_e.net50.sum()/len(ev_dense):+.4f}] + w_2026({len(in_e)/len(ev_dense):.4f})*mean_2026({in_e.net50.mean():.4f})"
      f"[{in_e.net50.sum()/len(ev_dense):+.4f}]")
for ym in dense_m.ym:
    rest = ev_dense[ev_dense.ym != ym]
    print(f"LOMO1425 drop_{ym} rest_events={len(rest)} rest_net05={rest.net50.mean():.4f} "
          f"delta_vs_dense_mean={rest.net50.mean()-ev_dense.net50.mean():+.4f}")

# ---- era composition by year ----
for y in range(2021, 2027):
    g, gm = ev[ev.yr == y], mo[mo.yr == y]
    print(f"YEAR1425 {y} months_with_signal={len(gm)} events={len(g)} share_of_all_events={len(g)/len(ev):.4f} "
          f"mean_monthly_n={gm.n.mean():.2f} max_monthly_n={int(gm.n.max())} dense_months={int((gm.n>10).sum())} "
          f"net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} net10={g.net100.mean():.4f} "
          f"win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")
for nm, m in (("2021-23", ev.yr <= 2023), ("2024-26", ev.yr >= 2024),
              ("2021-25_ex2026", ev.yr < 2026), ("2026only", ev.yr == 2026)):
    g = ev[m]
    print(f"SEG1425 {nm} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")

# ---- 2) density-net correlation: full / ex-2026 / 2026-only ----
def corr(label, sub, xcol="n", ycol="net05"):
    if len(sub) < 3:
        print(f"CORR1425 {label} months={len(sub)} pearson=nan spearman=nan (too few months)"); return
    pr, pp = st.pearsonr(sub[xcol], sub[ycol])
    sr, sp = st.spearmanr(sub[xcol], sub[ycol])
    print(f"CORR1425 {label} months={len(sub)} events={int(sub.n.sum())} pearson_r={pr:.4f} pearson_p={pp:.4f} "
          f"spearman_rho={sr:.4f} spearman_p={sp:.4f}")

for lab, sub in (("full", mo), ("ex2026", ex26_m), ("y2026only", y26_m)):
    corr(f"{lab}_n_vs_net05", sub, "n")
    corr(f"{lab}_dens20_vs_net05", sub, "dens20")
# within-year demeaned (era level removed year by year)
for lab, sub in (("full", mo), ("ex2026", ex26_m)):
    d = sub.copy()
    d["n_dm"] = d.n - d.groupby("yr").n.transform("mean")
    d["net_dm"] = d.net05 - d.groupby("yr").net05.transform("mean")
    corr(f"{lab}_yeardemeaned_n_vs_net05", d, "n_dm", "net_dm")
for lab, sub in (("full", mo), ("ex2026", ex26_m), ("y2026only", y26_m)):
    sl, ic, r, pv, se = st.linregress(sub.n, sub.net05)
    print(f"OLS1425 {lab} months={len(sub)} slope_per_signal={sl:+.5f} intercept={ic:.4f} r2={r*r:.4f} slope_p={pv:.4f}")

# ---- 3) same 4 bins as 1420, ex-2026 and 2026-only (full replicated for reference) ----
bin_defs = [("n<=2", lambda n: n <= 2), ("n3-5", lambda n: (n >= 3) & (n <= 5)),
            ("n6-10", lambda n: (n >= 6) & (n <= 10)), ("n>10", lambda n: n > 10)]
for era, msub, esub in (("full", mo, ev), ("ex2026", ex26_m, ex26_e), ("y2026only", y26_m, y26_e)):
    for name, f in bin_defs:
        sm = msub[f(msub.n)]; se_ = esub[f(esub.month_n)]
        if len(sm) == 0:
            print(f"BIN1425 {era} {name} months=0 events=0"); continue
        print(f"BIN1425 {era} {name} months={len(sm)} events={len(se_)} "
              f"event_weighted_net05={se_.net50.mean():.4f} month_weighted_net05={sm.net05.mean():.4f} "
              f"median05={se_.net50.median():.4f} win05={(se_.net50>0).mean():.4f} "
              f"net025={se_.net25.mean():.4f} net10={se_.net100.mean():.4f} month_list={','.join(sm.ym)}")

print("TRIALS1425 new_strategy_parameters=0; binning_schemes=1 (1420's 4 bins reused, not re-chosen); "
      "era_cuts=3 (full/ex2026/2026only, predeclared by task); density_definitions=2 (n, dens20); "
      "correlation_cuts=6 era x density + 2 year-demeaned; ols_cuts=3; leave_one_month_out=5 (one scheme); "
      "no filter rule derived, no threshold search")
print("NOTE1425 descriptive only: ex-2026 n>10 bin is only 2 months (2022-04/05), so its mean is two "
      "observations of months, not a stable bin estimate; zero-signal months excluded from correlations "
      "(net undefined); Dec-2026 partial to 12-11 and not in n>10 bin (n=7); event layer has no "
      "portfolio terminal/MDD; 2026-12-09..11 isST placeholder unverified (942).")
