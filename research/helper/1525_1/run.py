#!/usr/bin/env python3
"""HELPER_TODO 1525: cold-pool v2 (item62 selected D+gate lag1) monthly NAV at
costs 0.25/0.5/1% and worst month. Engine/features copied verbatim in logic from
~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/10-62/62_cold_final/run.py
(no panel extension; window 2021-01-04..2026-11-30 as in item62). No new params scanned.
Trials this run: 1 rule x 3 costs x 30 seeds + 1 random control x 3 costs + segments/yearly resets.
Monthly NAV = month-end median across 30 seeds; monthly return derived from that median NAV.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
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
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

COSTS = (0.0025, 0.005, 0.01)
def run(K=8, Hd=10, lag=1, start="2021-01-04", end="2026-11-30", nsim=30, curve=False, mask_=None):
    mask_ = mask if mask_ is None else mask_
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-lag] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e-s)/243, s=s, e=e)
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o, ci):
    f, md = o["fin"][:, ci], o["mdd"][:, ci]; med = np.median(f)
    return (f"med={med:.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"cagr={med**(1/o['yrs'])-1:.3f} mdd_med={np.median(md):.3f} ntr_med={int(np.median(o['ntr']))}")

o = run(curve=True); s, e = o["s"], o["e"]; dts = days[s:e+1]
print(f"WINDOW {dts[0]}..{dts[-1]} trading_days={len(dts)} seeds=30 K=8 hold=10 lag=1 gate=EQW>MA20")
print(f"FUNNEL window: elig/day med={int(np.median(elig[s:e+1].sum(1)))} cand/day med={int(np.median(mask[s:e+1].sum(1)))} "
      f"mean={mask[s:e+1].sum(1).mean():.2f} zero_cand_days={int((mask[s:e+1].sum(1)==0).sum())} gate_open_days={int(above[s:e+1].sum())}")
for ci, c in enumerate(COSTS): print(f"TERMINAL cost={c}: {summ(o, ci)}")

# monthly NAV (median across seeds, month-end) + returns
cur = o["curves"]  # seeds x days x costs
mednav = np.median(cur, axis=0)
months = []
for i, dd in enumerate(dts):
    if not months or months[-1][0] != dd[:7]: months.append([dd[:7], i, i])
    else: months[-1][2] = i
print("\nMONTHLY month nav_0.25 nav_0.5 nav_1 ret_0.25% ret_0.5% ret_1%")
prev = np.ones(3); mrows = []
for ym, i0, i1 in months:
    nav = mednav[i1]; ret = nav/prev-1; prev = nav.copy(); mrows.append((ym, nav.copy(), ret.copy()))
    print(f"{ym} {nav[0]:.4f} {nav[1]:.4f} {nav[2]:.4f} {ret[0]*100:+.2f} {ret[1]*100:+.2f} {ret[2]*100:+.2f}")
for ci, c in enumerate(COSTS):
    w = min(mrows, key=lambda x: x[2][ci]); b = max(mrows, key=lambda x: x[2][ci])
    neg = sum(1 for x in mrows if x[2][ci] < 0)
    print(f"WORST_MONTH cost={c}: {w[0]} ret={w[2][ci]*100:+.2f}% nav={w[1][ci]:.4f} | BEST {b[0]} {b[2][ci]*100:+.2f}% | neg_months={neg}/{len(mrows)}")
    # per-seed worst month (median across seeds of each seed's worst monthly ret)
    seed_rets = []
    for k in range(30):
        p0, rr = 1.0, []
        for ym, i0, i1 in months:
            rr.append(cur[k, i1, ci]/p0-1); p0 = cur[k, i1, ci]
        seed_rets.append(min(rr))
    print(f"  per-seed worst-month ret: med={np.median(seed_rets)*100:+.2f}% p10={np.percentile(seed_rets,10)*100:+.2f}%")

for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    oo = run(**kw); print(f"SEGMENT {seg}: " + " | ".join(f"cost={c} {summ(oo,ci)}" for ci, c in enumerate(COSTS)))
print("YEARLY (from median curve, 0.5% / 0.25% / 1%):")
for y in range(2021, 2027):
    idx = [i for i, dd in enumerate(dts) if dd[:4] == str(y)]
    i0, i1 = max(idx[0]-1, 0), idx[-1]
    rr = [np.median(cur[:, i1, ci]/cur[:, i0, ci]-1) if y > 2021 else np.median(cur[:, i1, ci]-1) for ci in range(3)]
    p10 = np.percentile(cur[:, i1, 1]/cur[:, i0, 1]-1, 10) if y > 2021 else np.percentile(cur[:, i1, 1]-1, 10)
    print(f"  {y}: 0.25%={rr[0]*100:+.1f}% 0.5%={rr[1]*100:+.1f}% (p10 {p10*100:+.1f}%) 1%={rr[2]*100:+.1f}%")

# weekly paired t vs main-board EQW (0.5%, median curve log ret)
lr = np.diff(np.log(np.median(cur[:, :, 1], axis=0))); br = mret[s+1:e+1]; wk = {}
for i, dd in enumerate(dts[1:]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0])
    wk[key][0] += lr[i]; wk[key][1] += br[i]
a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
tt, pp = stats.ttest_rel(a, b)
print(f"WEEKLY_T 0.5%: weeks={len(a)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
bench = np.prod(1+mret[s:e+1]); blvl = np.cumprod(1+mret[s:e+1])
print(f"BENCH mainboard_EQW terminal={bench:.3f} mdd={(blvl/np.maximum.accumulate(blvl)-1).min():.3f}")
orc = run(mask_=elig)
for ci, c in enumerate(COSTS): print(f"RANDOM_CONTROL cost={c}: {summ(orc, ci)}")
print(f"SELECTION_CONTRIB 0.5%: {np.median(o['fin'][:,1])-np.median(orc['fin'][:,1]):+.3f}")

# rolling OOS: fixed rule (no re-selection), each year reset 2023-2026, product of yearly medians
print("ROLLING_OOS fixed-rule yearly-reset (rule pre-fixed in item62, no re-selection):")
cum = np.ones(3)
for y in range(2023, 2027):
    oo = run(start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else "2026-11-30")
    meds = np.array([np.median(oo["fin"][:, ci]) for ci in range(3)]); cum *= meds
    print(f"  {y}: med 0.25%={meds[0]:.3f} 0.5%={meds[1]:.3f} 1%={meds[2]:.3f} ntr_med={int(np.median(oo['ntr']))}")
print(f"  cum_product_of_medians 2023-26: 0.25%={cum[0]:.3f} 0.5%={cum[1]:.3f} 1%={cum[2]:.3f}")
print("TRIALS: 1 rule x 3 costs x 30 seeds (+random control same shape; segments/yearly/OOS are partitions, no new params)")
