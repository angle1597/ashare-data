#!/usr/bin/env python3
"""1421 市值代理CV右尾成因抽查 (diagnostic only, paper, no orders).

Reuses helper981 Panel (helper942 cache_full5_v3_ext + bs_aligned_v3_ext)
and turn_aligned_v3_ext. Definitions follow helper1415_1419/compute.py 1416:
mask = main & traded & finite AMT & finite turn & turn>0 & V>0;
implied shares imp = V/(turn/100) (unit factor cancels in CV/log-changes);
window 2024-01-01..2026-12-08, cnt>=400, CV = std/median (nanstd, ddof=0).
Right tail: CV>0.18. Features are data-internal only; no external share-count
source, so share-change/split causes are unverified.
Quintile diagnostic: cap=AMT/(turn/100) vs smoothed cap2=Cf*median(imp over
2024-01-01..2026-12-08). cap2 uses full-sample information (lookahead),
only a misclassification diagnostic, NOT point-in-time, external shares
unverified. Also cap20 = trailing 20-trading-day median of cap ending t-1
(1408-style signal-day t-1 prior-20d median, per 1416 report).
Daily universe for quintiles (1416): main & traded[t] & ~ISST[t] & Cf[t]>=3
& finite cap & finite cap2 (cap20 variant also finite cap20); quintile
cutoffs from that day's full universe, rates pooled over stock-days of
classified (cnt>=400) stocks, split right-tail vs non-right-tail.
Trials: 1 descriptive diagnostic, 0 new parameters searched (0.18 threshold
given by task). Offline local npz only."""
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
med = np.nanmedian(sub, axis=0)
cv = np.nanstd(sub, axis=0) / med
ok = cnt >= 400
right = ok & (cv > 0.18)
non = ok & (cv <= 0.18)
print(f"PANEL1421 days={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} "
      f"main={int(p.main.sum())} window={p.days[sel[0]]}..{p.days[sel[-1]]} "
      f"ndays={len(sel)}")
print(f"CV1421 ok_n={int(ok.sum())} cv_med={np.median(cv[ok]):.6f} "
      f"cv_p25={np.percentile(cv[ok],25):.6f} cv_p75={np.percentile(cv[ok],75):.6f} "
      f"cv_p90={np.percentile(cv[ok],90):.6f} cv_p99={np.percentile(cv[ok],99):.6f} "
      f"cv_max={cv[ok].max():.6f}")
print(f"RIGHT1421 n={int(right.sum())} share_of_ok={right.sum()/ok.sum():.6f} "
      f"non_n={int(non.sum())} right_cv_med={np.median(cv[right]):.6f} "
      f"right_cv_p90={np.percentile(cv[right],90):.6f} "
      f"non_cv_med={np.median(cv[non]):.6f}")

# ---- per-stock features over the CV window ----
traded_w = p.traded[sel]
miss_rate = 1.0 - traded_w.mean(0)                 # traded missing (suspension etc, cause unverified)
imp_miss = 1.0 - cnt / len(sel)
isst_rate = p.ISST[sel].mean(0)
bad_cnt = p.bad[sel].sum(0)                        # |R|>0.25 engine flag (Cf-based)
big_cnt = (np.abs(p.R[sel]) >= 0.095).sum(0)       # |daily Cf move|>=9.5%
logimp = np.log(sub)
dl = np.diff(logimp, axis=0)                       # adjacent trading days, both finite only
adl = np.abs(dl)
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    max_dl = np.nanmax(np.where(np.isfinite(adl), adl, np.nan), axis=0)
    p99_dl = np.nanpercentile(adl, 99, axis=0)
step05 = (adl > 0.05).sum(0)
step18 = (adl > 0.18).sum(0)
step50 = (adl > 0.50).sum(0)
# level shift: median imp in 2024 vs 2026 (within window)
i24 = [k for k, i in enumerate(sel) if p.days[i][:4] == "2024"]
i26 = [k for k, i in enumerate(sel) if p.days[i][:4] == "2026"]
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    med24 = np.nanmedian(sub[i24], axis=0)
    med26 = np.nanmedian(sub[i26], axis=0)
    turn_med = np.nanmedian(np.where(mask[sel], turn[sel], np.nan), axis=0)
    cap_med = np.nanmedian(cap[sel], axis=0)
    price_med = np.nanmedian(np.where(traded_w, p.Cf[sel], np.nan), axis=0)
level_shift = np.abs(np.log(med26 / med24))

FEATS = [
    ("cnt", cnt.astype(float)), ("traded_missing_rate", miss_rate),
    ("imp_missing_rate", imp_miss), ("isst_day_rate", isst_rate),
    ("bad_jump_cnt_|R|>0.25", bad_cnt.astype(float)),
    ("big_move_cnt_|R|>=0.095", big_cnt.astype(float)),
    ("step_cnt_|dlog_imp|>0.05", step05.astype(float)),
    ("step_cnt_|dlog_imp|>0.18", step18.astype(float)),
    ("step_cnt_|dlog_imp|>0.50", step50.astype(float)),
    ("max_|dlog_imp|", max_dl), ("p99_|dlog_imp|", p99_dl),
    ("level_shift_|log_med2026/med2024|", level_shift),
    ("turn_med_pct", turn_med), ("cap_med_yi", cap_med / 1e8),
    ("price_med", price_med),
]
for name, x in FEATS:
    r, n = x[right], x[non]
    r, n = r[np.isfinite(r)], n[np.isfinite(n)]
    print(f"FEAT1421 {name} right_med={np.median(r):.6f} right_p25={np.percentile(r,25):.6f} "
          f"right_p75={np.percentile(r,75):.6f} right_mean={r.mean():.6f} "
          f"non_med={np.median(n):.6f} non_p25={np.percentile(n,25):.6f} "
          f"non_p75={np.percentile(n,75):.6f} non_mean={n.mean():.6f}")

# evidence-pattern shares within right tail (overlapping, data-internal only)
def share(cond, grp):
    return float(cond[grp].mean())
patterns = [
    ("miss>0.10", miss_rate > 0.10), ("miss>0.02", miss_rate > 0.02),
    ("bad_jump>=1", bad_cnt >= 1), ("step18>=1", step18 >= 1),
    ("step50>=1", step50 >= 1), ("step05>=3", step05 >= 3),
    ("level_shift>0.18", level_shift > 0.18),
    ("level_shift>0.50", level_shift > 0.50),
    ("isst_rate>0", isst_rate > 0),
    ("none_of_miss10_bad_step18_shift18",
     ~((miss_rate > 0.10) | (bad_cnt >= 1) | (step18 >= 1) | (level_shift > 0.18))),
]
for name, cond in patterns:
    print(f"PATTERN1421 {name} right_share={share(cond, right):.6f} "
          f"right_n={int(cond[right].sum())} non_share={share(cond, non):.6f} "
          f"non_n={int(cond[non].sum())}")

# signed level shift / largest-step direction
signed_shift = np.log(med26 / med24)
big_idx = np.nanargmax(np.where(np.isfinite(adl), adl, -np.inf), axis=0)
big_signed = dl[big_idx, np.arange(p.N)]
for gname, g in (("right", right), ("non", non)):
    ss = signed_shift[g]; ss = ss[np.isfinite(ss)]
    bs = big_signed[g]; bs = bs[np.isfinite(bs)]
    print(f"SIGN1421 group={gname} n_shift={len(ss)} shift_up_share={(ss>0.18).mean():.6f} "
          f"shift_down_share={(ss<-0.18).mean():.6f} signed_shift_med={np.median(ss):.6f} "
          f"bigstep_up_share={(bs>0.18).mean():.6f} bigstep_down_share={(bs<-0.18).mean():.6f} "
          f"bigstep_signed_med={np.median(bs):.6f}")

# top-20 CV examples (抽查 list)
order = np.argsort(-np.where(ok, cv, -np.inf))[:20]
for i in order:
    print(f"TOP1421 sym={p.syms[i]} cv={cv[i]:.6f} cnt={int(cnt[i])} "
          f"miss={miss_rate[i]:.6f} isst={isst_rate[i]:.6f} bad={int(bad_cnt[i])} "
          f"step05={int(step05[i])} step18={int(step18[i])} step50={int(step50[i])} "
          f"max_dl={max_dl[i]:.6f} level_shift={level_shift[i]:.6f} "
          f"turn_med={turn_med[i]:.6f} cap_med_yi={cap_med[i]/1e8:.6f}")

# ---- quintile misclassification ----
cap2 = p.Cf * med[None, :]          # smoothed shares; full-sample med, lookahead, diagnostic only
cap20 = pd.DataFrame(cap).rolling(20, min_periods=10).median().shift(1).values

def quintiles(vals):
    """rank-first quintile 0..4 for 1d finite array (1416 convention)."""
    o = np.argsort(np.argsort(vals, kind="stable"), kind="stable")
    return np.minimum(o * 5 // len(vals), 4)

def run_quintile(xmat, label, t0, t1):
    # pooled stock-day counts by group: [same, diff1, diff>=2, total]
    agg = {"right": np.zeros(4, int), "non": np.zeros(4, int), "all_ok": np.zeros(4, int)}
    ndays = 0
    for t in range(t0, t1 + 1):
        m = p.main & p.traded[t] & ~p.ISST[t] & (p.Cf[t] >= 3) \
            & np.isfinite(xmat[t]) & np.isfinite(cap2[t])
        idx = np.where(m)[0]
        if len(idx) < 500:
            continue
        ndays += 1
        q1 = quintiles(xmat[t][idx])
        q2 = quintiles(cap2[t][idx])
        d = np.abs(q1 - q2)
        for gname, g in (("right", right), ("non", non), ("all_ok", ok)):
            selg = g[idx]
            if not selg.any():
                continue
            dg = d[selg]
            agg[gname] += [int((dg == 0).sum()), int((dg == 1).sum()),
                            int((dg >= 2).sum()), int(len(dg))]
    for gname in ("right", "non", "all_ok"):
        s, d1, d2, tot = agg[gname]
        print(f"QUINT1421 {label} group={gname} ndays={ndays} stock_days={tot} "
              f"same_rate={s/tot:.6f} diff1_rate={d1/tot:.6f} diff_ge2_rate={d2/tot:.6f} "
              f"within1_rate={(s+d1)/tot:.6f}")

a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
# main: same window as CV definition; reference: 1416 full window range(a, b-2)
run_quintile(cap, "cap_daily_2024-2026", sel[0], sel[-1])
run_quintile(cap20, "cap20med_2024-2026", sel[0], sel[-1])
run_quintile(cap, "cap_daily_2021-2026ref", a, b - 3)
run_quintile(cap20, "cap20med_2021-2026ref", a, b - 3)

print("NOTE1421 smoothed cap2=Cf*median(imp 2024-01-01..2026-12-08) uses full-sample "
      "information (lookahead), diagnostic only, not PIT; external float shares unverified; "
      "right-tail label also full-window; traded-missing includes suspension/listing gaps, "
      "cause unverified; share changes/splits/rights issues have no source in panel, unverified; "
      "diagnostic only, no candidate, paper only, no orders")
print("TRIALS1421 trials=1 descriptive; 0 parameters searched; threshold CV>0.18 given by task")
print("DONE1421")
