#!/usr/bin/env python3
"""1431 cap2 full-window median lookahead correction registration (diagnostic, paper).

Question (from 1426): quintile misclassification of right-tail stocks piles up
at 2024/2026 ends, suspected artifact of cap2 = Cf * median(imp over the whole
2024-2026 window) (lookahead). Recompute same/mismatch rates against a PIT
rolling-median reference and compare on identical stock-days. Register only;
1408 conclusion is NOT upgraded either way.

Definitions (1421 conventions):
  mask = main & traded & finite AMT & finite turn & turn>0 & V>0
  imp  = V/(turn/100)              implied float shares (unit factor cancels)
  cap  = AMT/(turn/100)            single-day proxy cap
  cap20 = trailing 20-trading-day median of cap ending t-1 (1408 signal style)
  cap2_full = Cf * median(imp, 2024-01-01..2026-12-08)   full-window, lookahead
  cap2_pit  = Cf[t] * median(imp[t-250 .. t-1])           PIT rolling median
PIT window N=250 trading days (~1 trading year), fixed a priori, NOT swept:
long enough to be a stable share-count level (vs 20d cap20), short enough that
a genuine level step enters the median within about half a year. Excludes day
t itself (strictly prior information). Requires >=60 finite imp obs in the
250d window, else NaN (thin-history guard, fixed, not tuned).
Right-tail label CV>0.18 over 2024-01-01..2026-12-08, cnt>=400 (1421) is
itself full-window; used only as diagnostic stratification, not PIT selection.
Daily universe (common support for all four comparisons): main & traded[t] &
~ISST[t] & Cf[t]>=3 & finite cap & cap20 & cap2_full & cap2_pit. Quintile
cutoffs from that day's full universe per measure; rates pooled over
stock-days of classified stocks, split right / non / all, plus by year.
Neither reference is ground truth: external float shares unverified. If a
step is a real float change, cap is right and both smoothed references lag /
misplace; this only measures how much of the 1421/1426 mismatch pattern is a
full-window-median construction artifact.
Trials: 1 descriptive diagnostic; 1 fixed N=250 (not searched); 0 parameters
searched. Offline local npz only."""
import importlib.util, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    "eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
p = eng.Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
              os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
turn = np.load(os.path.expanduser(
    "~/workspace/helper942/turn_aligned_v3_ext.npz"))["turn"].astype(float)
assert turn.shape == p.C.shape

mask = p.main[None, :] & p.traded & np.isfinite(p.AMT) & np.isfinite(turn) \
    & (turn > 0) & (p.V > 0)
imp = np.where(mask, p.V / (turn / 100.0), np.nan)
cap = np.where(mask, p.AMT / (turn / 100.0), np.nan)

sel = [i for i, d in enumerate(p.days) if "2024-01-01" <= d <= "2026-12-08"]
sub = imp[sel]
cnt = np.isfinite(sub).sum(0)
med_full = np.nanmedian(sub, axis=0)
cv = np.nanstd(sub, axis=0) / med_full
ok = cnt >= 400
right = ok & (cv > 0.18)
non = ok & (cv <= 0.18)
print(f"PANEL1431 days={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} "
      f"main={int(p.main.sum())} window={p.days[sel[0]]}..{p.days[sel[-1]]} "
      f"ndays={len(sel)}")
print(f"CV1431 ok_n={int(ok.sum())} right_n={int(right.sum())} "
      f"share_of_ok={right.sum()/ok.sum():.6f} non_n={int(non.sum())} "
      f"cv_med={np.median(cv[ok]):.6f}")

cap2_full = p.Cf * med_full[None, :]
N_PIT = 250
imp_med_pit = pd.DataFrame(imp).rolling(N_PIT, min_periods=60).median().shift(1).values
cap2_pit = p.Cf * imp_med_pit
cap20 = pd.DataFrame(cap).rolling(20, min_periods=10).median().shift(1).values
print(f"PIT1431 N={N_PIT} window=t-{N_PIT}..t-1 min_periods=60 "
      f"cap2_pit_finite_in_window={int(np.isfinite(cap2_pit[sel]).sum())} "
      f"of {len(sel)*p.N}")

def quintiles(vals):
    o = np.argsort(np.argsort(vals, kind="stable"), kind="stable")
    return np.minimum(o * 5 // len(vals), 4)

MEASURES = [("cap_daily", cap), ("cap20med", cap20)]
REFS = [("vs_full", cap2_full), ("vs_pit250", cap2_pit)]
GROUPS = [("right", right), ("non", non), ("all_ok", ok)]
YEARS = ["2024", "2025", "2026"]

# agg[(measure, ref, group, year_or_ALL)] = [same, diff1, diff>=2, total]
agg = {}
# log-ratio magnitude |log(imp/ref_imp_median)| (unit factor cancels;
# cap vs Cf*imp differ by a constant 100x, irrelevant for ranks, so use imp)
REF_IMP_MED = {"vs_full": np.broadcast_to(med_full, imp.shape),
               "vs_pit250": imp_med_pit}
logratio = {(r, g): [] for r, _ in REFS for g, _ in GROUPS}
ndays_used = 0
for t in sel:
    m = p.main & p.traded[t] & ~p.ISST[t] & (p.Cf[t] >= 3) \
        & np.isfinite(cap[t]) & np.isfinite(cap20[t]) \
        & np.isfinite(cap2_full[t]) & np.isfinite(cap2_pit[t])
    idx = np.where(m)[0]
    if len(idx) < 500:
        continue
    ndays_used += 1
    yr = p.days[t][:4]
    q_meas = {name: quintiles(mat[t][idx]) for name, mat in MEASURES}
    q_ref = {name: quintiles(mat[t][idx]) for name, mat in REFS}
    for gname, g in GROUPS:
        selg = g[idx]
        if not selg.any():
            continue
        for rname, _ in REFS:
            lr = np.abs(np.log(imp[t][idx][selg] / REF_IMP_MED[rname][t][idx][selg]))
            logratio[(rname, gname)].append(lr[np.isfinite(lr)])
        for mname, _ in MEASURES:
            for rname, _ in REFS:
                d = np.abs(q_meas[mname][selg] - q_ref[rname][selg])
                add = np.array([int((d == 0).sum()), int((d == 1).sum()),
                                int((d >= 2).sum()), int(len(d))])
                for key_yr in (yr, "ALL"):
                    k = (mname, rname, gname, key_yr)
                    agg[k] = agg.get(k, np.zeros(4, int)) + add

print(f"UNIVERSE1431 ndays_used={ndays_used} common_support=cap&cap20&cap2_full&cap2_pit")
for mname, _ in MEASURES:
    for rname, _ in REFS:
        for gname, _ in GROUPS:
            s, d1, d2, tot = agg[(mname, rname, gname, "ALL")]
            print(f"QUINT1431 {mname}_{rname} group={gname} stock_days={tot} "
                  f"same_rate={s/tot:.6f} diff1_rate={d1/tot:.6f} "
                  f"diff_ge2_rate={d2/tot:.6f} within1_rate={(s+d1)/tot:.6f}")

# by-year (1426 ends check) + share of all mismatch stock-days falling in each year
for mname, _ in MEASURES:
    for rname, _ in REFS:
        for gname in ("right", "non", "all_ok"):
            tot_all = agg[(mname, rname, gname, "ALL")]
            mism_all = tot_all[1] + tot_all[2]
            ge2_all = tot_all[2]
            for yr in YEARS:
                s, d1, d2, tot = agg[(mname, rname, gname, yr)]
                print(f"YEAR1431 {mname}_{rname} group={gname} year={yr} "
                      f"stock_days={tot} same_rate={s/tot:.6f} "
                      f"diff1_rate={d1/tot:.6f} diff_ge2_rate={d2/tot:.6f} "
                      f"share_of_all_mismatch={(d1+d2)/mism_all:.6f} "
                      f"share_of_all_diff_ge2={(d2/ge2_all if ge2_all else float('nan')):.6f}")

for (rname, gname), parts in logratio.items():
    x = np.concatenate(parts) if parts else np.array([])
    print(f"LOGRATIO1431 cap_{rname} group={gname} n={len(x)} "
          f"abs_log_med={np.median(x):.6f} abs_log_p90={np.percentile(x,90):.6f} "
          f"share_abs_log_gt_0.18={(x>0.18).mean():.6f}")

print("NOTE1431 cap2_full uses full-window median (lookahead); cap2_pit250 uses "
      "imp median over t-250..t-1 only (PIT); right-tail CV label is full-window, "
      "stratification only; neither reference is ground truth, external float "
      "shares unverified; if steps are real float changes cap is right and "
      "smoothed references lag; registration only, 1408 not upgraded; "
      "diagnostic only, no candidate, paper only, no orders")
print("TRIALS1431 trials=1 descriptive; N=250 fixed a priori not swept; "
      "0 parameters searched")
print("DONE1431")
