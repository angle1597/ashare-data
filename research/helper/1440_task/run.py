#!/usr/bin/env python3
"""1440 W4 low-position x low-open joint distribution registry: S2 pool
rp60 bins (5, same as 1435) x open-ratio bins (7, same as 1435) two-way
composition, 2026 vs 2021-25. Descriptive only, no filter, no new
parameters, no threshold/return-by-cell search, paper only.
Reuses helper981 frozen engine (eng.w4_events) + helper942 extended panel to
2026-12-11 (2026-12-09..11 isST placeholder False, amount/turnover NaN,
unverified). Window 2021-01-04..2026-12-11. Definitions identical to
1430/1435:
 S0 = main & LU[en-1] & valid[en-1] & non-ST[en-1] & Cf[en-1]>=3
      (LU = valid & close-to-close R>=0.095)
 S1 = S0 & no LU[en-2]
 S2 = S1 & finite rp60[en-1]<=0.5 (= engine candidate pool)
 rp60 = p.rp60[en-1]; open ratio = O[en]/Cf[en-1], finite & O>0 else NaN
      (counted, excluded from joint table; joint denominator = finite op)
Bins are the fixed descriptive partitions declared in 1435, reused as-is,
not searched; no returns computed by cell (that would be filter hunting).
Aggregates below are sums of those fixed bins, declared here."""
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

print(f"TOTAL1440 events={len(ev)} indep_weeks={ev.wk.nunique()} entry_days={ev.d.nunique()} "
      f"gross_mean={ev.gross.mean():.4f} net025_mean={ev.net25.mean():.4f} net05_mean={ev.net50.mean():.4f} "
      f"net10_mean={ev.net100.mean():.4f} net05_median={ev.net50.median():.4f} "
      f"net05_p10={ev.net50.quantile(0.10):.4f} net05_p90={ev.net50.quantile(0.90):.4f} "
      f"win05={(ev.net50>0).mean():.4f} event_t05={tstat(ev.net50):.2f}")
wk = ev.groupby("wk").net50.mean()
print(f"WEEK1440 weekly_equal_weight_t05={tstat(wk):.2f} weeks={len(wk)} weekly_mean_of_means={wk.mean():.4f}")

# ---- S2 pool collection (identical to 1435) ----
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
s2["band"] = (s2.op >= 0.96) & (s2.op <= 0.97)
print(f"POOL1440 S2_total={len(s2)} S2_2026={int((s2.yr==2026).sum())} "
      f"S2_2021-25={int((s2.yr<=2025).sum())} op_nan={int(s2.op.isna().sum())} "
      f"S3band_total={int(s2.band.sum())} events={len(ev)}")

# fixed bins reused from 1435 (same edge conventions)
RP_LAB = ["<0.10", "[0.10,0.20)", "[0.20,0.30)", "[0.30,0.40)", "[0.40,0.50]"]
OP_LAB = ["<0.94", "[0.94,0.96)", "[0.96,0.97]", "(0.97,0.99)", "[0.99,1.00)", "[1.00,1.03)", ">=1.03"]
def rp_bin(v):
    return np.select([v < 0.10, v < 0.20, v < 0.30, v < 0.40], [0, 1, 2, 3], default=4)
def op_bin(v):
    return np.select([v < 0.94, v < 0.96, v <= 0.97, v < 0.99, v < 1.00, v < 1.03],
                     [0, 1, 2, 3, 4, 5], default=6)

fin = s2.dropna(subset=["op"]).copy()
fin["rb"] = rp_bin(fin.rp60.values); fin["ob"] = op_bin(fin.op.values)

def joint(sub):
    m = np.zeros((5, 7), dtype=int)
    for (r, o), n in sub.groupby(["rb", "ob"]).size().items():
        m[r, o] = n
    return m

segs = {"2026": fin[fin.yr == 2026], "2021-25": fin[fin.yr <= 2025], "full": fin}
J = {k: joint(v) for k, v in segs.items()}

for lab, sub in segs.items():
    m = J[lab]; n = m.sum()
    print(f"JOINT1440 {lab} n_finite={n} rows=rp60bins cols=opbins " + "|".join(OP_LAB))
    for r in range(5):
        cells = " ".join(f"{m[r,c]}({m[r,c]/n:.4f})" for c in range(7))
        print(f"JOINT1440 {lab} rp60{ RP_LAB[r]} row_n={m[r].sum()}({m[r].sum()/n:.4f}) {cells}")
    print(f"JOINT1440 {lab} col_n " + " ".join(f"{OP_LAB[c]}={m[:,c].sum()}({m[:,c].sum()/n:.4f})" for c in range(7)))

# row-conditional: open-ratio composition within each rp60 bin
for lab in ("2026", "2021-25"):
    m = J[lab]
    for r in range(5):
        rn = m[r].sum()
        cells = " ".join(f"{OP_LAB[c]}={m[r,c]/rn:.4f}" for c in range(7))
        print(f"ROWCOND1440 {lab} rp60{RP_LAB[r]} row_n={rn} {cells} "
              f"op_lt100={(m[r,:5].sum()/rn):.4f} band={m[r,2]/rn:.4f}")

# joint share difference 2026 minus 2021-25 (percentage points as fraction)
m26, m21 = J["2026"], J["2021-25"]
d = m26 / m26.sum() - m21 / m21.sum()
for r in range(5):
    print(f"DIFF1440 rp60{RP_LAB[r]} " + " ".join(f"{OP_LAB[c]}={d[r,c]:+.4f}" for c in range(7))
          + f" row_diff={d[r].sum():+.4f}")
print(f"DIFF1440 col_diff " + " ".join(f"{OP_LAB[c]}={d[:,c].sum():+.4f}" for c in range(7)))
print(f"DIFF1440 total_variation_distance={0.5*np.abs(d).sum():.4f} "
      f"max_abs_cell={np.abs(d).max():.4f} "
      f"at rp60{RP_LAB[np.unravel_index(np.abs(d).argmax(), d.shape)[0]]}x"
      f"op{OP_LAB[np.unravel_index(np.abs(d).argmax(), d.shape)[1]]}")

# narrow-band column composition by rp60 (share of band events, and band rate)
for lab in ("2026", "2021-25", "full"):
    m = J[lab]; bn = m[:, 2].sum()
    print(f"BANDCOL1440 {lab} band_n={bn} " + " ".join(
        f"rp60{RP_LAB[r]}={m[r,2]}({m[r,2]/bn:.4f}ofband,{m[r,2]/m[r].sum():.4f}ofrow)"
        for r in range(5)))

# declared aggregates = sums of fixed bins
def agg(sub):
    n = len(sub)
    def sh(mask): return f"{int(mask.sum())}({mask.mean():.4f})"
    return (f"rp_lt020&op_lt100={sh((sub.rp60<0.20)&(sub.op<1.00))} "
            f"rp_lt020&band={sh((sub.rp60<0.20)&sub.band)} "
            f"rp_lt020&op_ge100={sh((sub.rp60<0.20)&(sub.op>=1.00))} "
            f"rp_ge040&op_lt100={sh((sub.rp60>=0.40)&(sub.op<1.00))} "
            f"rp_ge040&band={sh((sub.rp60>=0.40)&sub.band)} "
            f"rp_ge040&op_ge100={sh((sub.rp60>=0.40)&(sub.op>=1.00))} "
            f"op_lt100={sh(sub.op<1.00)} band={sh(sub.band)}")
for lab, sub in segs.items():
    print(f"AGG1440 {lab} n_finite={len(sub)} {agg(sub)}")

# independence check within segment (descriptive): observed vs row*col/n for
# the low-low aggregate cell rp<0.20 & op<1.00 and rp<0.20 & band
for lab, sub in segs.items():
    n = len(sub)
    for nm, rm, cm in (("rp_lt020&op_lt100", sub.rp60 < 0.20, sub.op < 1.00),
                       ("rp_lt020&band", sub.rp60 < 0.20, sub.band),
                       ("rp_ge040&band", sub.rp60 >= 0.40, sub.band)):
        obs = (rm & cm).mean(); exp = rm.mean() * cm.mean()
        print(f"INDEP1440 {lab} {nm} obs_share={obs:.4f} indep_expected={exp:.4f} "
              f"ratio={obs/exp:.4f} row_share={rm.mean():.4f} col_share={cm.mean():.4f}")

# chi-square homogeneity of the 5x7 joint table 2026 vs 2021-25 (descriptive)
tab = np.stack([m26.ravel(), m21.ravel()])
tab = tab[:, tab.sum(axis=0) > 0]  # drop cells empty in both segments
chi2, pval, dof, _ = st.chi2_contingency(tab)
print(f"CHI1440 joint5x7_2026vs2021-25 chi2={chi2:.2f} dof={dof} p={pval:.4g} "
      f"n2026={m26.sum()} n2021-25={m21.sum()}")

for nm, m in (("2021-23", ev.yr <= 2023), ("2024-26", ev.yr >= 2024)):
    g = ev[m]
    print(f"SEG1440 {nm} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f}")
for y, g in ev.groupby("yr"):
    print(f"YEAR1440 {y} n={len(g)} net025={g.net25.mean():.4f} net05={g.net50.mean():.4f} "
          f"net10={g.net100.mean():.4f} win05={(g.net50>0).mean():.4f} weeks={g.wk.nunique()} "
          f"weekly_t05={tstat(g.groupby('wk').net50.mean()):.2f} "
          f"S2={int((s2.yr==y).sum())}")

print("TRIALS1440 joint table 5x7=35 cells x cuts(2026/2021-25/full); bins reused from 1435, "
      "not searched; row-conditional 2x5; declared aggregates 8x3; independence ratios 3x3; "
      "chi2 homogeneity 1; returns_by_cell=0; new_strategy_parameters=0; no filter")
print("NOTE1440 descriptive only; S2 by entry day (LU day = prior trading day); "
      "joint denominator = finite open ratio (op NaN excluded, counted in POOL1440); "
      "Dec-2026 partial to 12-11; 2026-12-09..11 isST placeholder unverified; "
      "event layer has no portfolio terminal/MDD.")
