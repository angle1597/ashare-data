#!/usr/bin/env python3
"""Item 319: cold-pool (item 62) holding-period neighbourhood 3/5/10/20d x costs 0.25/0.5/1% x two segments.

Relation (no duplicate new-discovery claim): item 237 already scanned
1/3/5/10/20d and item 267 scanned 5/10/15/20d (adding 15d). This item
adds NO new holding value; it completes the requested 3/5/10/20 grid in
one table (3d was absent from 267 grid but present in 237) as a same-
engine same-seed reproduction check. Cumulative distinct holds across
237+267+319 remain {1,3,5,10,15,20} = 6.

Baseline = item 62 selected version D+gate lag1 (research/helper/62_cold_final/):
  8 slots, daily rolling, T signal -> T+1 close entry, entry-day gate
  (main-board equal-weight level above its 20d MA), candidates =
  r20 pct > 0.6 (top 40%) & amt20 pct <= 0.2 (lowest 20%) & off60 pct <= 0.2
  (deepest 20% drawdown from 60d high), main-board prefixes only, real daily
  isST excluded, price >= 3, listed >= 120 traded days, incl. delisted,
  near-60d |daily ret| > 25% excluded. Earnings (epsTTM) filter is execution
  layer only in item 62 and was NOT in its terminal backtest; not added here.
Only change vs item 62: holding period Hd in {3,5,10,20} trading days
  (exit at entry+Hd close; defer if limit-down-sealed / not traded; forced
  exit at window end). Hd=10 must reproduce item 62 (0.5% med 2.535).
Costs: 0.5% roundtrip main, 0.25% / 1% also reported. 30 seeds (0-29).
Trials: 4 holding periods run in this item, none new (3/5/10/20 all in
  item 237; 5/10/20 also in item 267). Cumulative distinct holds = 6.
  Costs/seeds are not parameters.
Rolling OOS: train 2y -> pick hold with highest 0.5% median terminal ->
  test next 1y, for test years 2023/2024/2025/2026; compounded per seed.
  Fixed Hd=10 compounded the same way for comparison. Segment runs restart
  slots/capital at segment start (same convention as item 62 two-segment).
Panel NOT extended to 2026-12-09 (item 62 extension only served its first
  batch scan; backtest window ends 2026-11-30 either way).
"""
import os, datetime as dt, warnings, hashlib
import numpy as np, pandas as pd
from scipy import stats
warnings.filterwarnings("ignore", category=RuntimeWarning)

W = os.path.expanduser("~/workspace/18w-work")
HOLDS = (3, 5, 10, 20)
COSTS = (0.0025, 0.005, 0.01)

# ---------- manifest: input hashes (preflight) ----------
for _f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    _h = hashlib.sha256()
    with open(_f, "rb") as _fh:
        for _chunk in iter(lambda: _fh.read(1 << 20), b""): _h.update(_chunk)
    print(f"INPUT {_f} sha256={_h.hexdigest()} size={os.path.getsize(_f)}")
# ---------- load (same as 62, minus 12-09 extension) ----------
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")

# ---------- features (verbatim formulas from 62) ----------
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P
r20p = pct(r20); amtp = pct(amt20); offp = pct(off60)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# funnel (signal days in backtest window)
s0 = days.index(next(x for x in days if x >= "2021-01-04"))
e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
el_n = elig[s0:e0 + 1].sum(1); ca_n = mask[s0:e0 + 1].sum(1)
print(f"WINDOW {days[s0]}..{days[e0]} ndays={e0 - s0 + 1} years={(e0 - s0) / 243:.2f}")
print(f"FUNNEL eligible/day med={np.median(el_n):.0f} min={el_n.min()} max={el_n.max()} | "
      f"candidates/day med={np.median(ca_n):.0f} mean={ca_n.mean():.2f} max={ca_n.max()} "
      f"zero-cand days={int((ca_n == 0).sum())}/{len(ca_n)} | gate-above days={int(above[s0:e0 + 1].sum())}/{e0 - s0 + 1}")
# benchmark main-board equal weight
b_eq = lvl[s0:e0 + 1] / lvl[s0 - 1]
b_pk = np.maximum.accumulate(b_eq)
print(f"BENCH main-EQW terminal(lvl[e]/lvl[s-1])={b_eq[-1]:.3f} mdd={(b_eq / b_pk - 1).min():.3f} "
      f"| alt lvl[e]/lvl[s]={lvl[e0] / lvl[s0]:.3f}")

# ---------- slot engine (62 verbatim + defer/forced counters, logic unchanged) ----------
def run(K=8, Hd=10, lag=1, costs=COSTS, start="2021-01-04", end="2026-11-30",
        nsim=30, curve=False, mask_=None):
    mask_ = mask if mask_ is None else mask_
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    okday = above.copy()
    cands = [None] * T
    for t in range(s, e):
        if not okday[t]: continue
        mm = mask_[t - lag] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    ndef = np.zeros(nsim); nforced = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
        eq = np.zeros((e - s + 1, nc)); ntl = 0; ndf = 0; nfo = 0
        for t in range(s, e + 1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j]:
                    if (traded[t, i] and not dnS[t, i]) or t == e:
                        if t == e and not (traded[t, i] and not dnS[t, i]): nfo += 1
                        r = P[t, i] / P[ent[j], i] - 1
                        cap[j] *= (1 + r - np.array(costs)); hold[j] = -1; ntl += 1
                    else:
                        ndf += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j] * P[t, i] / P[ent[j], i]
            eq[t - s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0)
        ntr[k] = ntl; ndef[k] = ndf; nforced[k] = nfo
        if curve: curves.append(eq)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, ndef=ndef, nforced=nforced,
               yrs=(e - s) / 243, s=s, e=e)
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o, ci):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3),
                cagr=round(float(med ** (1 / o["yrs"]) - 1), 3) if med > 0 else None,
                mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))

def yearly(o):
    cur = o["curves"][:, :, 1]; d = np.array(days[o["s"]:o["e"] + 1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in d])[0]
        i0 = max(idx[0] - 1, 0); i1 = idx[-1]
        rr = cur[:, i1] / cur[:, i0] - 1 if y > 2021 else cur[:, i1] - 1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    return yr

def weekly_t(cur_med, o):
    """62 convention: strategy weekly log-ret vs benchmark weekly sum of daily simple ret."""
    lr = np.diff(np.log(cur_med)); br = mret[o["s"] + 1:o["e"] + 1]
    d = np.array(days[o["s"]:o["e"] + 1]); wk = {}
    for i, dd in enumerate(d[1:]):
        key = dt.date.fromisoformat(dd).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
    keys = sorted(wk)
    a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
    tt, pp = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a - b)), 4),
                t=round(float(tt), 2), p=round(float(pp), 4))

def weekly_t_vs(cur_a, cur_b, o):
    la = np.diff(np.log(cur_a)); lb = np.diff(np.log(cur_b))
    d = np.array(days[o["s"]:o["e"] + 1]); wk = {}
    for i, dd in enumerate(d[1:]):
        key = dt.date.fromisoformat(dd).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += la[i]; wk[key][1] += lb[i]
    keys = sorted(wk)
    a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
    tt, pp = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_diff=round(float(np.mean(a - b)), 4),
                t=round(float(tt), 2), p=round(float(pp), 4))

print(f"TRIALS this item: {len(HOLDS)} holding periods {HOLDS}; new vs item237 = () none, new vs item267 grid = (3,) but 3d already in item237; cumulative distinct holds 237+267+319 = 6 (1,3,5,10,15,20); costs/seeds are not parameters")
results = {}
for hd in HOLDS:
    o = run(Hd=hd, curve=True)
    res = {f"cost{c}": summ(o, ci) for ci, c in enumerate(COSTS)}
    res["yearly_0.5%"] = yearly(o)
    for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
        res[seg] = summ(run(Hd=hd, **kw), 1)
    cur_med = np.median(o["curves"][:, :, 1], axis=0)
    res["weekly_ttest_vs_bench_0.5%"] = weekly_t(cur_med, o)
    o_rc = run(Hd=hd, mask_=elig, curve=True)
    res["random_control"] = {f"cost{c}": summ(o_rc, ci) for ci, c in enumerate(COSTS)}
    rc_med = np.median(o_rc["curves"][:, :, 1], axis=0)
    res["weekly_ttest_vs_random_0.5%"] = weekly_t_vs(cur_med, rc_med, o)
    res["selection_contrib_0.5%"] = round(res["cost0.005"]["med"] - res["random_control"]["cost0.005"]["med"], 3)
    res["exit_defer_days_med"] = int(np.median(o["ndef"]))
    res["forced_exit_at_end_med"] = int(np.median(o["nforced"]))
    results[hd] = res
    print(f"HOLD {hd}d: {res}", flush=True)

# ---------- rolling OOS: 2y train pick best-median hold -> next 1y test ----------
print("ROLLING-OOS train2y-pick-best(0.5% med)->test1y; segment runs restart slots")
test_fin = {}   # (test_year, hd) -> fin[:,1] per seed
picks = {}
for ty in (2023, 2024, 2025, 2026):
    tr = dict(start=f"{ty-2}-01-01", end=f"{ty-1}-12-31")
    te = dict(start=f"{ty}-01-01", end=f"{ty}-12-31" if ty < 2026 else "2026-11-30")
    train_med = {}
    for hd in HOLDS:
        train_med[hd] = round(float(np.median(run(Hd=hd, **tr)["fin"][:, 1])), 3)
        test_fin[(ty, hd)] = run(Hd=hd, **te)["fin"][:, 1]
    pick = max(train_med, key=train_med.get)
    picks[ty] = pick
    test_med = {hd: round(float(np.median(test_fin[(ty, hd)])), 3) for hd in HOLDS}
    print(f"ROLL test{ty}: train{ty-2}-{ty-1}_med={train_med} pick={pick}d test_med={test_med}", flush=True)
for label, hd_of_year in (("rolling-picked", lambda ty: picks[ty]), ("fixed-10d", lambda ty: 10),
                          ("fixed-5d", lambda ty: 5), ("fixed-3d", lambda ty: 3), ("fixed-20d", lambda ty: 20)):
    comp = np.ones(30)
    for ty in (2023, 2024, 2025, 2026):
        comp = comp * test_fin[(ty, hd_of_year(ty))]
    print(f"ROLL-CUM 2023-26 {label}: med={np.median(comp):.3f} p10={np.percentile(comp,10):.3f} "
          f"p90={np.percentile(comp,90):.3f} (per-seed product of yearly segment finals)")
print("DONE")
