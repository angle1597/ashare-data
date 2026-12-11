#!/usr/bin/env python3
"""Item 261: price bands 3-5/5-10/10-20/>20 within rule-62 candidates; is the >=3
price gate reasonable? Two layers:
 (A) candidate-event layer: every gated 62 candidate (T-1 signal, T close buy,
     hold 10d, exit delay on sealed-limit-down/suspension), banded by ENTRY-day
     close Cf (same price series the >=3 gate uses; nominal-vs-adjusted 未核实).
 (B) portfolio layer: 236 engine verbatim (8 slots, 30 seeds, costs
     0.25/0.5/1% roundtrip), picks restricted to a price band / threshold.
Reference for the <3 side: no_price3 pool (percentile ranks recomputed in the
expanded eligible pool, exactly as item 236), banded <3 vs >=3, plus portfolio
variants no_price_all / no_price_entry>=3 / no_price_entry<3 to separate
rank-pool contamination from actually holding <3 stocks.
Trials: 11 portfolio variants x 30 seeds x 3 costs x (full+2 segments);
bands/thresholds fixed a priori by the task, no parameter search.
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

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"main-board syms {int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_common = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)

def make_mask(elig):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
        return P
    return elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

elig62 = base_common & main & (Cf >= 3) & (~ISST)
mask62 = make_mask(elig62)
elig_np = base_common & main & (~ISST)          # no >=3 gate (item 236 no_price3)
mask_np = make_mask(elig_np)

BANDS = [("3-5", 3, 5), ("5-10", 5, 10), ("10-20", 10, 20), (">20", 20, np.inf)]
def band_of(p):
    out = np.full(p.shape, -1, dtype=int)
    for i, (_, lo, hi) in enumerate(BANDS):
        out[(p >= lo) & (p < hi)] = i
    return out

s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s0]}..{days[e0]} days={e0-s0+1}")

# ---------- (A) candidate-event layer ----------
def events(mask_, elig, label):
    """Gated entries: signal t-1, entry t close, exit t+10 delayed if sealed/suspended.
    Returns arrays entry_t, price, gross_ret. Entry recheck: traded, elig, not luS."""
    ets, prs, rets, delayed, dropped, dly, drop_prs = [], [], [], 0, 0, [], []
    for t in range(s0, e0):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        for i in idx:
            x = t + 10
            while x <= min(t + 30, e0) and not (traded[x, i] and not dnS[x, i]):
                x += 1
            if x > min(t + 30, e0):
                dropped += 1; drop_prs.append(Cf[t, i]); continue
            if x > t + 10: delayed += 1
            ets.append(t); prs.append(Cf[t, i]); rets.append(P[x, i]/P[t, i] - 1); dly.append(x-t-10)
    ets, prs, rets = np.array(ets), np.array(prs), np.array(rets)
    dp = np.array(drop_prs); dl = np.array(dly)
    print(f"EVENTS {label}: n={len(rets)} delayed_exit={delayed} dropped_no_exit={dropped} "
          f"dropped_price<3={int((dp<3).sum()) if len(dp) else 0} dropped_price>=3={int((dp>=3).sum()) if len(dp) else 0}")
    if len(rets):
        pp = np.array(prs)
        for nm, sel in [("<3", pp<3), ("3-5", (pp>=3)&(pp<5)), (">=5", pp>=5)]:
            if sel.sum(): print(f"EXITDELAY {label} {nm}: n={int(sel.sum())} share_delayed={np.mean(dl[sel]>0):.3f} mean_delay_days={np.mean(dl[sel]):.2f} max_delay={int(dl[sel].max())}")
    return ets, prs, rets

def ev_stats(ets, rets, sel, label):
    r = rets[sel] - 0.005
    if len(r) == 0:
        print(f"EV {label}: n=0"); return
    seg = {}
    for nm, lo, hi in [("21-23", "2021-01-01", "2023-12-31"), ("24-26", "2024-01-01", "2026-12-31")]:
        ss = sel & np.array([lo <= days[t] <= hi for t in ets])
        seg[nm] = f"{np.mean(rets[ss]-0.005)*100:+.2f}%(n={int(ss.sum())})" if ss.sum() else "n=0"
    yr = {}
    for y in range(2021, 2027):
        ss = sel & np.array([days[t][:4] == str(y) for t in ets])
        yr[y] = round(float(np.mean(rets[ss]-0.005)*100), 2) if ss.sum() else None
    print(f"EV {label}: n={len(r)} share={len(r)/len(rets):.3f} mean0.5={np.mean(r)*100:+.2f}% "
          f"med={np.median(r)*100:+.2f}% win={np.mean(r>0):.3f} ge50={np.mean(rets[sel]>=0.5):.4f} "
          f"p10={np.percentile(r,10)*100:+.1f}% p90={np.percentile(r,90)*100:+.1f}% "
          f"mean0.25={np.mean(rets[sel]-0.0025)*100:+.2f}% mean1.0={np.mean(rets[sel]-0.01)*100:+.2f}% "
          f"seg {seg} yearly_mean% {yr}")

ets, prs, rets = events(mask62, elig62, "62_baseline")
bnd = band_of(prs)
print(f"EV price(entry) median={np.median(prs):.2f} p10={np.percentile(prs,10):.2f} p90={np.percentile(prs,90):.2f}")
ev_stats(ets, rets, np.ones(len(rets), bool), "62_all>=3")
for i, (nm, lo, hi) in enumerate(BANDS):
    ev_stats(ets, rets, bnd == i, f"62_band_{nm}")
ev_stats(ets, rets, prs >= 5, "62_ge5")
ev_stats(ets, rets, prs >= 10, "62_ge10")
ev_stats(ets, rets, prs < 10, "62_lt10")
ev_stats(ets, rets, prs < 20, "62_lt20")

ets2, prs2, rets2 = events(mask_np, elig_np, "no_price3_pool")
ev_stats(ets2, rets2, np.ones(len(rets2), bool), "noprice_all")
ev_stats(ets2, rets2, prs2 < 3, "noprice_lt3")
ev_stats(ets2, rets2, prs2 < 2, "noprice_lt2")
ev_stats(ets2, rets2, (prs2 >= 2) & (prs2 < 3), "noprice_2-3")
ev_stats(ets2, rets2, prs2 >= 3, "noprice_ge3")
for i, (nm, lo, hi) in enumerate(BANDS):
    ev_stats(ets2, rets2, band_of(prs2) == i, f"noprice_band_{nm}")

# candidate supply per day by band (signal-day mask, ungated, baseline)
cand = mask62[s0:e0+1]; cp = Cf[s0:e0+1]
for i, (nm, lo, hi) in enumerate(BANDS):
    c = (cand & (cp >= lo) & (cp < hi)).sum(1)
    print(f"SUPPLY band_{nm}: mean/day={c.mean():.2f} median={np.median(c):.0f} zero_days={int((c==0).sum())}/{len(c)}")

# ---------- (B) portfolio layer (236 engine + entry-price band filter) ----------
def run(mask_, elig, band=None, K=8, Hd=10, lag=1, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t-lag] & traded[t] & elig[t] & ~luS[t]
        if band is not None:
            lo, hi = band; mm = mm & (Cf[t] >= lo) & (Cf[t] < hi)
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    out = dict(fin=fin_, mdd=mdd, ntr=ntr, s=s, e=e)
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o, ci):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), mdd_med=round(float(np.median(md)), 3),
                ntr=int(np.median(o["ntr"])))

VARIANTS = [
    ("baseline_62_all>=3", mask62, elig62, None),
    ("only_3-5",   mask62, elig62, (3, 5)),
    ("only_5-10",  mask62, elig62, (5, 10)),
    ("only_10-20", mask62, elig62, (10, 20)),
    ("only_>20",   mask62, elig62, (20, np.inf)),
    ("ge5",        mask62, elig62, (5, np.inf)),
    ("ge10",       mask62, elig62, (10, np.inf)),
    ("lt10_cap",   mask62, elig62, (3, 10)),
    ("lt20_cap",   mask62, elig62, (3, 20)),
    ("noprice_all",        mask_np, elig_np, None),
    ("noprice_entry>=3",   mask_np, elig_np, (3, np.inf)),
    ("noprice_entry<3",    mask_np, elig_np, (0, 3)),
]
results = {}
for name, mk, el, band in VARIANTS:
    o = run(mk, el, band=band, curve=(name == "baseline_62_all>=3"))
    seg1 = summ(run(mk, el, band=band, end="2023-12-29"), 1)
    seg2 = summ(run(mk, el, band=band, start="2024-01-02"), 1)
    r = dict(costs={f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))},
             seg2021_23=seg1, seg2024_26=seg2)
    results[name] = r
    print(f"VARIANT {name}: {r}", flush=True)
    if name == "baseline_62_all>=3": base_o = o

bm = results["baseline_62_all>=3"]["costs"]["cost0.005"]
for name, r in results.items():
    c = r["costs"]["cost0.005"]
    print(f"DELTA {name}: med {c['med']} ({c['med']-bm['med']:+.3f}) p10 {c['p10']} ({c['p10']-bm['p10']:+.3f}) "
          f"mdd {c['mdd_med']} ({c['mdd_med']-bm['mdd_med']:+.3f}) ntr {c['ntr']} "
          f"seg {r['seg2021_23']['med']}/{r['seg2024_26']['med']}")

# baseline P2 extras (same as 236)
cur = base_o["curves"][:, :, 1]; dts = np.array(days[base_o["s"]:base_o["e"]+1]); yr = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dts])[0]; i0 = max(idx[0]-1, 0); i1 = idx[-1]
    rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
    yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
print(f"BASELINE yearly_0.5% med/p10: {yr}")
lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[base_o["s"]+1:base_o["e"]+1]; wk = {}
for i, dd in enumerate(dts[1:]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
keys = sorted(wk); a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
tt, pp = stats.ttest_rel(a, b)
print(f"BASELINE weekly t vs mainEQW: n_weeks={len(keys)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
bench = float(lvl[e0]/lvl[s0-1])
bpk = np.maximum.accumulate(lvl[s0:e0+1]); bmdd = float((lvl[s0:e0+1]/bpk-1).min())
print(f"BENCH mainEQW terminal={bench:.3f} mdd={bmdd:.3f}")
o_rc = run(elig62, elig62)
print(f"RANDOM control gated: {{ {', '.join(f'cost{c}: {summ(o_rc,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }}")
cum = 1.0; parts = {}
for y in range(2023, 2027):
    oy = run(mask62, elig62, start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else "2026-11-30")
    sy = summ(oy, 1); parts[y] = sy; cum *= sy["med"]
print(f"ROLLING fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")
print("TRIALS: 12 portfolio variants (baseline+4 bands+2 raise-threshold+2 cap+3 no-price refs) x 30 seeds x 3 costs x 3 windows; event layer 4 bands+4 thresholds+7 no-price refs; bands fixed by task, no parameter search")
