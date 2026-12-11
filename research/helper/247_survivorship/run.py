#!/usr/bin/env python3
"""Item 247: survivorship / point-in-time listing-age test for cold-pool rule 62.
Baseline 62 uses nhist>=120 where nhist=cumsum(traded) INSIDE panel (starts
2020-09-28): that is a panel-history proxy, not listing age -- old stocks are
also blocked until ~120 panel days elapse. PIT variants replace it with true
listing age from meta.csv ipoDate/outDate: eligible only if ipoDate<=day<outDate
(or no outDate) and listing age >= K trading days, K=120/250/500/750.
Age: in-panel IPOs exact trading-day count (t-ipo_idx+1); pre-panel IPOs offset
estimated from calendar days x243/365.25 (only borderline for large K).
Also nhist250 naive stricter-proxy diagnostic (delays every stock).
Engine identical to helper-236 / 62: 8 slots, hold 10d, T signal T+1 close buy,
gate main EQW>20dMA, r20 top40% & amt20 lowest20% & off60 deepest20%,
main-board, price>=3, real isST excluded, entry not limit-up sealed.
Percentile ranks recomputed within each variant eligible pool.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
for f in ["data/cache_full5_v2.npz", "bs_aligned_v2.npz", "data/meta.csv"]:
    print(f"dep {f}: exists={os.path.exists(os.path.join(W, f))}")

main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
print(f"main-board syms {int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
common = traded & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)

# ---- PIT listing age from meta.csv ----
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
meta["sym"] = meta["code"].str.replace(".", "", regex=False)
m = meta.set_index("sym").reindex(syms)
ipo = m["ipoDate"].values; outd = m["outDate"].values
days_arr = np.array(days); d0 = dt.date.fromisoformat(days[0])
ipo_idx = np.full(N, 10**9)  # unknown ipo -> never PIT-eligible
listed = np.zeros((T, N), dtype=bool)
for j in range(N):
    if isinstance(ipo[j], str):
        if ipo[j] >= days[0]:
            ipo_idx[j] = int(np.searchsorted(days_arr, ipo[j]))
        else:
            ipo_idx[j] = -int(round((d0 - dt.date.fromisoformat(ipo[j])).days * 243 / 365.25))
        lo = max(int(np.searchsorted(days_arr, ipo[j])), 0)
        hi = int(np.searchsorted(days_arr, outd[j])) if isinstance(outd[j], str) else T
        listed[lo:hi, j] = True
age = np.arange(T)[:, None] - ipo_idx[None, :] + 1  # trading days since IPO, incl. IPO day
unk = ~np.array([isinstance(x, str) for x in ipo])
print(f"META rows={len(meta)} panel_syms={N} unknown_ipo={int(unk.sum())} unknown_ever_traded={int(traded[:, unk].any(0).sum())} "
      f"outDate_nonnull={int(pd.notna(m['outDate']).sum())} ipo_range={pd.Series(ipo).dropna().min()}..{pd.Series(ipo).dropna().max()}")
print(f"DIAG traded_before_ipo_syms={int(sum(1 for j in range(N) if isinstance(ipo[j], str) and np.searchsorted(days_arr, ipo[j]) > 0 and traded[:np.searchsorted(days_arr, ipo[j]), j].any()))} "
      f"traded_on_or_after_outDate_syms={int(sum(1 for j in range(N) if isinstance(outd[j], str) and traded[np.searchsorted(days_arr, outd[j]):, j].any()))}")
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
for dtstr in ["2021-01-04", "2021-03-01", "2021-09-01", "2022-01-04"]:
    i = days.index(next(x for x in days if x >= dtstr))
    print(f"DIAG {days[i]} traded={int(traded[i].sum())} nhist>=120:{int((nhist[i] >= 120).sum())} nhist>=250:{int((nhist[i] >= 250).sum())} "
          f"pit_age>=120:{int((listed[i] & (age[i] >= 120)).sum())} pit_age>=250:{int((listed[i] & (age[i] >= 250)).sum())} pit_age>=500:{int((listed[i] & (age[i] >= 500)).sum())}")
first_nhist120 = next(days[i] for i in range(T) if (nhist[i] >= 120).any())
first_nhist250 = next(days[i] for i in range(T) if (nhist[i] >= 250).any())
print(f"DIAG first_day_any_nhist>=120={first_nhist120} first_day_any_nhist>=250={first_nhist250}")

def make_mask(elig):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
        return P
    return elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

P = np.cumprod(1 + Rc, axis=0)
mm_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, mm_[t]].mean() if mm_[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def run(mask_, elig, K=8, Hd=10, lag=1, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None] * T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t - lag] & traded[t] & elig[t] & ~luS[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
        eq = np.zeros((e - s + 1, nc)); ntl = 0
        for t in range(s, e + 1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i] / P[ent[j], i] - 1; cap[j] *= (1 + r - np.array(costs)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j] * P[t, i] / P[ent[j], i]
            eq[t - s] = v.sum(0)
        fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    out = dict(fin=fin_, mdd=mdd, ntr=ntr, yrs=(e - s) / 243, s=s, e=e)
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o, ci):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), mdd_med=round(float(np.median(md)), 3),
                ntr=int(np.median(o["ntr"])))

base_elig = common & main & (Cf >= 3) & (~ISST)
VARIANTS = [
    ("baseline_nhist120", base_elig & (nhist >= 120)),
    ("pit120", base_elig & listed & (age >= 120)),
    ("pit250", base_elig & listed & (age >= 250)),
    ("pit500", base_elig & listed & (age >= 500)),
    ("pit750", base_elig & listed & (age >= 750)),
    ("nhist250_naive", base_elig & (nhist >= 250)),
]
results = {}; masks = {}; eligs = {}
for name, elig in VARIANTS:
    mask_ = make_mask(elig); masks[name] = mask_; eligs[name] = elig
    cand_per_day = mask_[s0:e0 + 1].sum(1); elig_per_day = elig[s0:e0 + 1].sum(1)
    o = run(mask_, elig, curve=(name in ("baseline_nhist120", "pit250")))
    seg1 = summ(run(mask_, elig, end="2023-12-29"), 1)
    seg2 = summ(run(mask_, elig, start="2024-01-02"), 1)
    cand_age = age[s0:e0 + 1][mask_[s0:e0 + 1]]
    r = dict(costs={f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))},
             seg2021_23=seg1, seg2024_26=seg2,
             elig_mean=round(float(elig_per_day.mean()), 1),
             cand_mean=round(float(cand_per_day.mean()), 2),
             cand_median=float(np.median(cand_per_day)),
             zero_cand_days=int((cand_per_day == 0).sum()), window_days=int(e0 - s0 + 1),
             cand_age_lt120=round(float((cand_age < 120).mean()), 4) if len(cand_age) else None,
             cand_age_lt250=round(float((cand_age < 250).mean()), 4) if len(cand_age) else None,
             cand_age_median=float(np.median(cand_age)) if len(cand_age) else None,
             cand_total=int(mask_[s0:e0 + 1].sum()))
    results[name] = r
    print(f"VARIANT {name}: {r}", flush=True)
    if name == "baseline_nhist120": base_o = o
    if name == "pit250": pit_o = o

# P2 extras for pit250 (main variant) + baseline yearly check
for label, o in [("BASELINE", base_o), ("PIT250", pit_o)]:
    cur = o["curves"][:, :, 1]; dts = np.array(days[o["s"]:o["e"] + 1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dts])[0]; i0 = max(idx[0] - 1, 0); i1 = idx[-1]
        rr = cur[:, i1] / cur[:, i0] - 1 if y > 2021 else cur[:, i1] - 1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    print(f"{label} yearly_0.5% med/p10: {yr}")
    lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[o["s"] + 1:o["e"] + 1]; wk = {}
    for i, dd in enumerate(dts[1:]):
        key = dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
    keys = sorted(wk); a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
    tt, pp = stats.ttest_rel(a, b)
    print(f"{label} weekly t vs mainEQW: n_weeks={len(keys)} mean_wk_excess={np.mean(a - b):.4f} t={tt:.2f} p={pp:.4f}")
bench = float(lvl[e0] / lvl[s0 - 1])
bpk = np.maximum.accumulate(lvl[s0:e0 + 1]); bmdd = float((lvl[s0:e0 + 1] / bpk - 1).min())
print(f"BENCH mainEQW terminal(2021-01-04..2026-11-30, from prev close)={bench:.3f} mdd={bmdd:.3f} alt lvl[e]/lvl[s]={lvl[e0] / lvl[s0]:.3f}")
for label, elig in [("BASELINE", eligs["baseline_nhist120"]), ("PIT250", eligs["pit250"])]:
    o_rc = run(elig, elig)
    print(f"RANDOM control gated {label}: {{ {', '.join(f'cost{c}: {summ(o_rc, ci)}' for ci, c in enumerate((0.0025, 0.005, 0.01)))} }}")
    key = "baseline_nhist120" if label == "BASELINE" else "pit250"
    print(f"SELECTION contribution {label} 0.5% med diff: {results[key]['costs']['cost0.005']['med'] - summ(o_rc, 1)['med']:.3f}")
for label, key in [("BASELINE", "baseline_nhist120"), ("PIT250", "pit250")]:
    cum = 1.0; parts = {}
    for y in range(2023, 2027):
        oy = run(masks[key], eligs[key], start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else "2026-11-30")
        sy = summ(oy, 1); parts[y] = sy; cum *= sy["med"]
    print(f"ROLLING {label} fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")
bm = results["baseline_nhist120"]["costs"]["cost0.005"]
for name, r in results.items():
    c = r["costs"]["cost0.005"]
    print(f"DELTA_vs_baseline {name}: med {c['med']} ({c['med'] - bm['med']:+.3f}) p10 {c['p10']} ({c['p10'] - bm['p10']:+.3f}) "
          f"mdd {c['mdd_med']} ({c['mdd_med'] - bm['mdd_med']:+.3f}) cand_mean {r['cand_mean']} elig_mean {r['elig_mean']} ntr {c['ntr']}")
# how much of baseline candidate flow is young / delisted-later (diagnostic only, not used in rules)
sel = masks["baseline_nhist120"][s0:e0 + 1]
age_sel = age[s0:e0 + 1][sel]
print(f"DIAG baseline candidates total={int(sel.sum())} age<120 share={float((age_sel < 120).mean()):.4f} age<250 share={float((age_sel < 250).mean()):.4f} age_median={float(np.median(age_sel)):.0f}")
print("TRIALS: 6 variants (baseline nhist120 + PIT 120/250/500/750 + naive nhist250), each 30 seeds x 3 costs; no parameter search")
