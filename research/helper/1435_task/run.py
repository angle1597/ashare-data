#!/usr/bin/env python3
"""1435 W4 low-position first-board pool composition registry: S2 pool rp60
distribution and next-day open-ratio distribution, 2026 vs 2021-25.
Descriptive only, no filter, no new parameters, no threshold/return-by-bin
search, paper only.
Reuses helper981 frozen engine (eng.w4_events) + helper942 extended panel to
2026-12-11 (2026-12-09..11 isST placeholder False, amount/turnover NaN,
unverified). Window 2021-01-04..2026-12-11. Definitions identical to 1430:
 S0 = main & LU[en-1] & valid[en-1] & non-ST[en-1] & Cf[en-1]>=3
      (LU = valid & close-to-close R>=0.095)
 S1 = S0 & no LU[en-2]
 S2 = S1 & finite rp60[en-1]<=0.5 (= engine candidate pool)
 rp60 = p.rp60[en-1] (60-day relative position, engine definition)
 open ratio = O[en]/Cf[en-1], finite & O>0 else NaN (counted, excluded
 from ratio stats)
Bins below are fixed descriptive partitions declared here, not searched;
no returns are computed by bin (that would be filter hunting)."""
import importlib.util, os, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats as st

spec = importlib.util.spec_from_file_location("eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
p = eng.Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
              os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a = p.di["2021-01-04"]; b = p.di["2026-12-11"]

by = eng.w4_events(p, a, b); rows = []
for en, lst in sorted(by.items()):
    for i, op, x in lst:
        rows.append((p.days[en], p.syms[i], op, p.Cf[x, i] / p.O[en, i] - 1))
ev = pd.DataFrame(rows, columns=["d", "s", "op", "gross"])
for c in eng.COSTS:
    ev[f"net{int(c*10000)}"] = ev.gross - c
ev["yr"] = ev.d.str[:4].astype(int)
ev["wk"] = (pd.to_datetime(ev.d) + pd.to_timedelta((4 - pd.to_datetime(ev.d).dt.weekday) % 7, unit="D")).dt.strftime("%Y-%m-%d")

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return float('nan')
    return float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))

print(f"TOTAL1435 events={len(ev)} indep_weeks={ev.wk.nunique()} entry_days={ev.d.nunique()} "
      f"gross_mean={ev.gross.mean():.4f} net025_mean={ev.net25.mean():.4f} net05_mean={ev.net50.mean():.4f} "
      f"net10_mean={ev.net100.mean():.4f} net05_median={ev.net50.median():.4f} "
      f"net05_p10={ev.net50.quantile(0.10):.4f} net05_p90={ev.net50.quantile(0.90):.4f} "
      f"win05={(ev.net50>0).mean():.4f} event_t05={tstat(ev.net50):.2f}")
wk = ev.groupby("wk").net50.mean()
print(f"WEEK1435 weekly_equal_weight_t05={tstat(wk):.2f} weeks={len(wk)} weekly_mean_of_means={wk.mean():.4f}")

# ---- S2 pool collection (per entry day en, LU day en-1) ----
rec = []
for en in range(max(a, 2), b):
    s0m = p.main & p.LU[en-1] & p.valid[en-1] & ~p.ISST[en-1] & (p.Cf[en-1] >= 3)
    s1m = s0m & ~p.LU[en-2]
    s2m = s1m & np.isfinite(p.rp60[en-1]) & (p.rp60[en-1] <= 0.5)
    idx = np.where(s2m)[0]
    if len(idx) == 0: continue
    op = np.where(np.isfinite(p.O[en, idx]) & (p.O[en, idx] > 0),
                  p.O[en, idx] / p.Cf[en-1, idx], np.nan)
    rec.append(pd.DataFrame({"d": p.days[en], "yr": int(p.days[en][:4]),
                             "rp60": p.rp60[en-1, idx], "op": op}))
s2 = pd.concat(rec, ignore_index=True)
# funnel sanity vs 1430: S3band/S2 etc.
s2["band"] = (s2.op >= 0.96) & (s2.op <= 0.97)
print(f"POOL1435 S2_total={len(s2)} S2_2026={int((s2.yr==2026).sum())} "
      f"S2_2021-25={int((s2.yr<=2025).sum())} op_nan={int(s2.op.isna().sum())} "
      f"S3band_total={int(s2.band.sum())} events={len(ev)}")

QS = [0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95]
def dist_line(lab, sub, col):
    v = sub[col].dropna()
    qs = " ".join(f"p{int(q*100)}={v.quantile(q):.4f}" for q in QS)
    print(f"DIST1435 {lab} {col} n={len(v)} mean={v.mean():.4f} sd={v.std(ddof=1):.4f} "
          f"min={v.min():.4f} {qs} max={v.max():.4f}")

for lab, sub in (("2026", s2[s2.yr == 2026]), ("2021-25", s2[s2.yr <= 2025]), ("full", s2)):
    dist_line(lab, sub, "rp60"); dist_line(lab, sub, "op")
for y in range(2021, 2027):
    dist_line(f"year{y}", s2[s2.yr == y], "rp60"); dist_line(f"year{y}", s2[s2.yr == y], "op")

# fixed descriptive bins (declared, not searched)
RP_EDGES = [(-np.inf, 0.10), (0.10, 0.20), (0.20, 0.30), (0.30, 0.40), (0.40, 0.50)]
OP_EDGES = [(-np.inf, 0.94), (0.94, 0.96), (0.96, 0.97), (0.97, 0.99),
            (0.99, 1.00), (1.00, 1.03), (1.03, np.inf)]
def bin_line(lab, sub, col, edges):
    v = sub[col].dropna(); parts = []
    for lo, hi in edges:
        if col == "rp60" and hi == 0.50:
            m = (v >= lo) & (v <= hi) if np.isfinite(lo) else (v <= hi)
        elif col == "op" and lo == 0.96:
            m = (v >= lo) & (v <= hi)
        else:
            m = (v >= lo) & (v < hi) if np.isfinite(lo) else (v < hi)
            if col == "op" and lo == 0.97: m = (v > lo) & (v < hi)
        nm = f"[{lo:.2f},{hi:.2f})" if np.isfinite(lo) and np.isfinite(hi) else \
             (f"<{hi:.2f}" if not np.isfinite(lo) else f">={lo:.2f}")
        if col == "rp60" and hi == 0.50: nm = "[0.40,0.50]"
        if col == "op" and lo == 0.96: nm = "[0.96,0.97]"
        if col == "op" and lo == 0.97: nm = "(0.97,0.99)"
        parts.append(f"{nm}={int(m.sum())}({m.mean():.4f})")
    print(f"BIN1435 {lab} {col} n={len(v)} " + " ".join(parts))

for lab, sub in (("2026", s2[s2.yr == 2026]), ("2021-25", s2[s2.yr <= 2025]), ("full", s2)):
    bin_line(lab, sub, "rp60", RP_EDGES); bin_line(lab, sub, "op", OP_EDGES)

# two-sample descriptive comparisons 2026 vs 2021-25
for col in ["rp60", "op"]:
    x = s2[s2.yr == 2026][col].dropna(); y = s2[s2.yr <= 2025][col].dropna()
    ks = st.ks_2samp(x, y)
    print(f"CMP1435 {col} mean2026={x.mean():.4f} mean2021-25={y.mean():.4f} "
          f"mean_diff={x.mean()-y.mean():.4f} median2026={x.median():.4f} "
          f"median2021-25={y.median():.4f} median_diff={x.median()-y.median():.4f} "
          f"ks_D={ks.statistic:.4f} ks_p={ks.pvalue:.4g} n2026={len(x)} n2021-25={len(y)}")

# within-pool rp60 vs open-ratio association (descriptive, no returns)
for lab, sub in (("2026", s2[s2.yr == 2026]), ("2021-25", s2[s2.yr <= 2025]), ("full", s2)):
    v = sub.dropna(subset=["op"])
    pr, pp = st.pearsonr(v.rp60, v.op); sr, sp = st.spearmanr(v.rp60, v.op)
    print(f"CORR1435 {lab} rp60_vs_op n={len(v)} pearson_r={pr:.4f} pearson_p={pp:.4g} "
          f"spearman_rho={sr:.4f} spearman_p={sp:.4g}")

# band share by year (context only, same as 1430 S3band/S2)
for lab, sub in (("2026", s2[s2.yr == 2026]), ("2021-25", s2[s2.yr <= 2025])) + \
                tuple((f"year{y}", s2[s2.yr == y]) for y in range(2021, 2027)):
    print(f"BAND1435 {lab} S2={len(sub)} S3band={int(sub.band.sum())} "
          f"S3band/S2={sub.band.mean():.4f} op_lt096_share={(sub.op<0.96).mean():.4f} "
          f"op_097_100_share={((sub.op>0.97)&(sub.op<1.0)).mean():.4f} "
          f"op_ge100_share={(sub.op>=1.0).mean():.4f}")

for nm, m in (("2021-23", ev.yr <= 2023), ("2024-26", ev.yr >= 2024)):
    g = ev[m]
    print(f"SEG1435 {nm} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")
for y, g in ev.groupby("yr"):
    print(f"YEAR1435 {y} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")

print("TRIALS1435 distributions=2 vars (rp60, open ratio) x cuts(2026/2021-25/full/6 years); "
      "fixed descriptive bins rp60=5, op=7 declared in code, not searched; "
      "ks_tests=2; correlations=3; returns_by_bin=0; new_strategy_parameters=0; no filter")
print("NOTE1435 descriptive only; S2 by entry day (LU day = prior trading day); "
      "Dec-2026 partial to 12-11; 2026-12-09..11 isST placeholder unverified; "
      "event layer has no portfolio terminal/MDD; open-ratio NaN counted in POOL1435.")
