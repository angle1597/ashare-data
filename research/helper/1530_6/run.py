#!/usr/bin/env python3
"""1530 R3(W4) rolling OOS: 24m train + 6m test, 6m step, frozen rule, no tuning.
W4 verbatim from ~/workspace/18w-work/28_borrowed_methods_prereg.md &
44_w4_executability_prereg.md / .py:
 signal day s=t-1: LU[s] (R>=0.095) & ~LU[s-1], rp60[s]=(Cf-L60)/(H60-L60)<=0.5
 (H60/L60 trailing 60d incl s, rp defined from t>=60), main-board, valid[s],
 point-in-time ~isST[s], Cf[s]>=3; entry en=t open, O[en]/Cf[s] in [0.96,0.97];
 exit en+1 close, defer while close missing or limit-down (R<=-0.095). T+1.
Basket: single stock, 10000, 100-share lot fraction f, seeds 0-29, two-pass
(round-28 verbatim: pass1 pick advances free even if lot later fails).
Costs 0.25/0.5/1% roundtrip flat: factor=1+f*(r-cost).
Data: local 3y daily only (task-specified). Rule has NO trainable parameter:
train window is reference performance only; test windows are time-OOS but
pseudo-OOS w.r.t. rule selection (W4 was selected on data thru 2026-11-30).
Windows (entry date, 6m step, non-overlapping tests; only 2 fit in 36m):
 W1 train [2023-12-12,2025-12-12) test [2025-12-12,2026-06-12)
 W2 train [2024-06-12,2026-06-12) test [2026-06-12,2026-12-12)
"""
import json
import numpy as np
import pandas as pd

DATA = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
CAPITAL = 10_000.0
COSTS = (0.0025, 0.005, 0.01)

df = pd.read_csv(DATA, usecols=["date", "code", "open", "high", "low", "close", "isST"],
                 dtype={"code": str})
df["code"] = df["code"].str.zfill(6)
days = sorted(df["date"].unique())
codes = sorted(df["code"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes_with_rows={len(codes)}")

def pivot(col):
    return df.pivot(index="date", columns="code", values=col).reindex(index=days, columns=codes).to_numpy(float)

O, H, L, C = pivot("open"), pivot("high"), pivot("low"), pivot("close")
ISST_raw = pivot("isST")
isst_missing_rows = int(np.isnan(ISST_raw).sum())
ISST = np.nan_to_num(ISST_raw, nan=0.0).astype(bool)  # 2026-12-09..11 missing -> non-ST, unverified
T, N = C.shape
main = np.array([c[:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for c in codes])
assert main.all()

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t - 59:t + 1], axis=0)
    L60[t] = np.nanmin(L[t - 59:t + 1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

def exit_defer(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_fraction(p):
    if not np.isfinite(p) or p <= 0:
        return 0.0
    sh = int(CAPITAL // (p * 100)) * 100
    return sh * p / CAPITAL if sh > 0 else 0.0

# signals by entry day t (signal s=t-1); allpool for random control on cand days
sig, allpool, funnel_all = {}, {}, dict(n_cand=0, n_band=0)
for t in range(2, T):
    cand = np.where(LU[t - 1] & ~LU[t - 2] & main & valid[t - 1] & ~ISST[t - 1]
                    & (Cf[t - 1] >= 3) & np.isfinite(rp60[t - 1]) & (rp60[t - 1] <= 0.5))[0]
    if len(cand) == 0:
        continue
    funnel_all["n_cand"] += len(cand)
    op = O[t, cand] / Cf[t - 1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    funnel_all["n_band"] += len(keep)
    if len(keep):
        sig[t] = [int(i) for i in keep]
    U = np.where(main & valid[t - 1] & ~ISST[t - 1] & (Cf[t - 1] >= 3))[0]
    allpool[t] = [int(i) for i in U]
print("FUNNEL_ALL", json.dumps(funnel_all), "signal_days", len(sig),
      "first_signal_entry", days[min(sig)] if sig else None,
      "isst_missing_cells", isst_missing_rows)

def run_basket(signals, lo, hi, cost, seeds=range(30), pool=None):
    """Two-pass single-stock basket, entry in [lo,hi) day-index. pool: if given,
    random pick from pool[t] on signal days (random control)."""
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd)
        tl, free = [], lo
        for en in sorted(signals):
            if en < lo or en >= hi or en < free:
                continue
            src = pool[en] if pool is not None else signals[en]
            idx = [i for i in src if np.isfinite(O[en, i])]
            if not idx:
                continue
            i = int(rng.choice(idx))
            x = exit_defer(en, i)
            if x is None or x <= en:
                continue
            tl.append((en, x, i)); free = x + 1
        taken, free2 = [], lo
        for en, x, i in tl:
            if en < free2:
                continue
            f = lot_fraction(O[en, i])
            if f <= 0:
                continue
            taken.append(dict(en=en, ex=x, i=i, code=codes[i],
                              r=float(C[x, i] / O[en, i] - 1), f=float(f)))
            free2 = x + 1
        eq, curve = 1.0, [1.0]
        for tr in taken:
            eq *= 1 + tr["f"] * (tr["r"] - cost); curve.append(eq)
        curve = np.array(curve)
        dd = float(np.min(curve / np.maximum.accumulate(curve) - 1)) if len(curve) > 1 else 0.0
        runs.append(dict(terminal=float(eq), trades=taken, maxdd=dd))
    return runs

def basket_stats(runs):
    terms = np.array([r["terminal"] for r in runs])
    med_i = int(np.argsort(terms)[len(terms) // 2])
    return dict(terminal_median=round(float(np.median(terms)), 4),
                p10=round(float(np.percentile(terms, 10)), 4),
                p90=round(float(np.percentile(terms, 90)), 4),
                trades_median=int(np.median([len(r["trades"]) for r in runs])),
                maxdd_median_run=round(float(runs[med_i]["maxdd"]), 4))

def event_stats(lo, hi, cost=0.005):
    ev, weeks, deferred, noexit, lot0 = [], {}, 0, 0, 0
    for en in sorted(sig):
        if not (lo <= en < hi):
            continue
        for i in sig[en]:
            x = exit_defer(en, i)
            if x is None:
                noexit += 1; continue
            if x > en + 1:
                deferred += 1
            if lot_fraction(O[en, i]) <= 0:
                lot0 += 1
            r = float(C[x, i] / O[en, i] - 1) - cost
            ev.append(r)
            wk = pd.Timestamp(days[en]).strftime("%G-W%V")
            weeks.setdefault(wk, []).append(r)
    ev = np.array(ev)
    wk_means = np.array([np.mean(v) for v in weeks.values()])
    wt = float(np.mean(wk_means) / (np.std(wk_means, ddof=1) / np.sqrt(len(wk_means)))) \
        if len(wk_means) > 1 and np.std(wk_means, ddof=1) > 0 else None
    return dict(n=int(len(ev)), signal_days=int(sum(1 for en in sig if lo <= en < hi)),
                weeks=len(weeks), net_mean=round(float(np.mean(ev)), 4) if len(ev) else None,
                net_median=round(float(np.median(ev)), 4) if len(ev) else None,
                win_net=round(float(np.mean(ev > 0)), 4) if len(ev) else None,
                weekly_t=round(wt, 3) if wt is not None else None,
                deferred=deferred, no_exit=noexit, lot0=lot0)

def equal_weight(lo, hi):
    """Daily-rebalanced main-board EW gross factor over entry window days:
    stocks valid & non-ST & Cf[t-1]>=3, return R[t]."""
    fac, nd = 1.0, 0
    for t in range(max(lo, 1), hi):
        m = main & valid[t] & ~ISST[t] & (Cf[t - 1] >= 3)
        if m.sum() > 0:
            fac *= 1 + float(np.mean(R[t, m])); nd += 1
    return dict(ew_gross_factor=round(fac, 4), days=nd)

def idx_of(date_str):
    return next(i for i, d in enumerate(days) if d >= date_str)

WINDOWS = [
    ("W1_train", "2023-12-12", "2025-12-12"), ("W1_test", "2025-12-12", "2026-06-12"),
    ("W2_train", "2024-06-12", "2026-06-12"), ("W2_test", "2026-06-12", "2026-12-12"),
    ("pooled_test", "2025-12-12", "2026-12-12"),
    ("full_usable", days[min(sig)], "2026-12-12"),
]
results = {}
for name, a, b in WINDOWS:
    lo = idx_of(a); hi = idx_of(b) if b <= days[-1] else T
    entry_days = [days[t] for t in sig if lo <= t < hi]
    out = dict(window=[a, b], entry_range=[entry_days[0], entry_days[-1]] if entry_days else None,
               event_05=event_stats(lo, hi, 0.005), equal_weight=equal_weight(lo, hi), basket={})
    for cost in COSTS:
        out["basket"][str(cost)] = basket_stats(run_basket(sig, lo, hi, cost))
    # random control at 0.5%: same signal days, random from allpool
    rc = basket_stats(run_basket(sig, lo, hi, 0.005, pool=allpool))
    out["random_control_05"] = rc
    out["random_increment_05"] = round(out["basket"]["0.005"]["terminal_median"] - rc["terminal_median"], 4)
    # event net mean at 3 costs
    out["event_net_mean_by_cost"] = {str(c): event_stats(lo, hi, c)["net_mean"] for c in COSTS}
    results[name] = out
    print(name, json.dumps(out, ensure_ascii=False))

# yearly basket factor (full usable, 0.5%, median over seeds of within-year factor)
for yr in (2024, 2025, 2026):
    lo = idx_of(f"{yr}-01-01"); hi = idx_of(f"{yr+1}-01-01") if yr < 2026 else T
    st = basket_stats(run_basket(sig, lo, hi, 0.005))
    ev = event_stats(lo, hi, 0.005)
    print(f"YEAR {yr}", json.dumps(dict(basket_05=st, event_05=ev), ensure_ascii=False))

print("TRIALS frozen_rule=1 windows=2 costs=3 evaluations=6 pooled_test=1(not independent) "
      "random_controls=6 param_search=0")
print("NOTE train has no parameter to fit (rule frozen); test is time-OOS but pseudo-OOS "
      "vs rule selection (W4 selected on 2021-01-04..2026-11-30 data, overlapping tests); "
      "only 2 non-overlapping 6m tests fit in 36m local data; 60d rp warmup eats first ~3m of W1 train.")
