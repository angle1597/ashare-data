#!/usr/bin/env python3
"""393: W4 opening (buy-side only) slippage 0/0.3/0.6/1% sensitivity +
low-open-band fill feasibility (citing 378, auction queue unverified).

Increment vs priors:
- 329: extra slippage as additive total cost c=0.5%+s (30 seeds, anchor
  3.7996) + symmetric price impact buy+s/2 sell-s/2. NOT buy-side only.
- 377: realised VWAP5 slippage mean +0.74% (heterogeneous, delayed buy),
  terminal 1.2932 mixed / 1.1681 filled. 378: VWAP1 slippage ~+0.005%,
  fill volume ample at 10k size, auction queue unverified.
- 393 (this): uniform slippage applied to BUY side only:
  entry price = open*(1+s), 100-share lot fraction recomputed at slipped
  price, exit = en+1 close unchanged, base roundtrip cost 0.5% still
  deducted additively (0.25/1% also printed). s in {0,0.3,0.6,1%}.
  Contrast arm: SELL-side only, exit price = close*(1-s), entry=open,
  same s grid -- to separate buy vs sell slippage (they differ: buy is
  divisor 1/(1+s), sell is multiplier (1-s); lot fraction moves only
  on buy side). Break-even buy slippage by log-linear interpolation on
  a fine s grid (curve reading, not parameter search), full sample and
  segments 2021-23 / 2024-26 / 2026 (independent starts; negative s
  grid points included only to bracket segments already <1 at s=0).
W4: t-1 limit-up >=9.5%, t-2 not, rp60<=0.5, main board, PIT non-ST
at t-1, prev close>=3, open/prevclose in [0.96,0.97]; buy t open,
sell en+1 close (defer missing/limit-down), 10000 yuan, sequential
free=exit+1, uniform pick, 5000 draws, seed 377002 (common random
numbers across s: same picks every arm). Anchor 359/377/378: s=0,
cost 0.5% terminal median 3.6645. Paper only.
"""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0 = time.time(); W = os.path.expanduser("~/workspace/18w-work")
NSIM = 5000; NRAND = 2000
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} days={e0-s0}")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
elig = np.zeros_like(valid); elig[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig.sum(1); ew_r = np.where(cnt > 0, np.where(elig, R, 0).sum(1)/np.maximum(cnt, 1), 0.); ew_r[0] = 0
ew_term = float(np.prod(1+ew_r[s0:e0])); ew_eq = np.cumprod(1+ew_r[s0:e0])
print(f"BENCH main_EW terminal={ew_term:.4f} mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f}")
wk_key = {t: date(*map(int, days[t].split('-'))).isocalendar()[:2] for t in range(s0, e0)}
weeks = sorted(set(wk_key.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(s0, e0): ew_wk[wk_idx[wk_key[t]]] += math.log1p(ew_r[t])

funnel = dict(days_scanned=0, lu_prev=0, not_lu_prev2=0, main_valid_nonst_price=0, rp60=0, band_96_97=0)
sig = {}
for t in range(2, T):
    if t < s0 or t >= e0: continue
    funnel["days_scanned"] += 1
    a = np.where(LU[t-1])[0]; funnel["lu_prev"] += len(a)
    a = a[~LU[t-2, a]]; funnel["not_lu_prev2"] += len(a)
    a = a[main[a] & valid[t-1, a] & ~ISST[t-1, a] & (Cf[t-1, a] >= 3)]; funnel["main_valid_nonst_price"] += len(a)
    a = a[np.isfinite(rp60[t-1, a]) & (rp60[t-1, a] <= 0.5)]; funnel["rp60"] += len(a)
    if len(a):
        op = O[t, a]/Cf[t-1, a]
        k = a[(op >= 0.96) & (op <= 0.97) & np.isfinite(O[t, a])]
        funnel["band_96_97"] += len(k)
        if len(k): sig[t] = k.astype(int)
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in funnel.items()))
nsig = sum(len(v) for v in sig.values())
print(f"SIGNALS n={nsig} entry_days={len(sig)} indep_weeks={len({wk_key[t] for t in sig})}")

def prep(cand, buy_mult=1.0, sell_mult=1.0):
    """buy_mult: entry price multiplier (1+s buy-side); sell_mult: exit
    price multiplier (1-s sell-side). Lot fraction from slipped entry."""
    out = {}
    for en, idx in cand.items():
        idx = np.asarray(idx, int); x = np.full(len(idx), en+1, int)
        for _ in range(T):
            xc = np.minimum(x, T-1)
            bad = (x < T) & (~np.isfinite(C[xc, idx]) | (valid[xc, idx] & (R[xc, idx] <= -0.095)))
            if not bad.any(): break
            x = np.where(bad, x+1, x)
        ok = (x < T) & np.isfinite(C[np.minimum(x, T-1), idx]) & (x > en); xc = np.minimum(x, T-1)
        p = O[en, idx] * buy_mult
        r = np.where(ok, C[xc, idx]*sell_mult/p - 1, 0.)
        sh = np.where(np.isfinite(p) & (p > 0), (10000.//(np.where(p > 0, p, np.nan)*100))*100, 0)
        f = np.where(sh > 0, sh*p/10000., 0.)
        out[en] = (x, r, f, ok, p)
    return out

def simulate(cand, PRE, seed, entry_days, nsim, want_wk=False, want_yr=False):
    rng = np.random.default_rng(seed); n = nsim; free = np.full(n, s0, int)
    logt = np.zeros((n, 3)); eq = np.ones((n, 3)); peak = np.ones((n, 3)); mdd = np.zeros((n, 3)); ntr = np.zeros(n, int)
    wk = np.zeros((n, len(weeks))) if want_wk else None
    yr = np.zeros((n, 6)) if want_yr else None
    for en in entry_days:
        idx = cand.get(en, [])
        if len(idx) == 0: continue
        x, r, f, ok, p = PRE[en]; j = rng.integers(len(idx), size=n)
        act = (en >= free) & ok[j]
        if not act.any(): continue
        free = np.where(act, x[j]+1, free); rec = act & (f[j] > 0)
        if rec.any():
            fac = np.where(rec[:, None], 1+f[j][:, None]*(r[j][:, None]-COSTS[None, :]), 1.)
            logt += np.log(fac); eq *= fac; peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1); ntr += rec
            if want_wk: wk[:, wk_idx[wk_key[en]]] += np.log(fac[:, 1])
            if want_yr: yr[:, yrs[en]-2021] += np.log(fac[:, 1])
    return dict(term=np.exp(logt), mdd=mdd, ntr=ntr, wk=wk, yr=np.exp(yr) if want_yr else None)

def summ(tag, o):
    for ci in range(3):
        v = o["term"][:, ci]
        print(f"{tag} cost={CLAB[ci]} term_med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} mean={v.mean():.4f} share>1={np.mean(v>1):.3f} share>EW={np.mean(v>ew_term):.3f} MDDmed={np.median(o['mdd'][:,ci]):.4f}")
    print(f"{tag} ntr_med={np.median(o['ntr']):.0f} ntr_mean={o['ntr'].mean():.1f}")

ED = sorted(sig)
SLIPS = [0.0, 0.003, 0.006, 0.01]
print(f"TRIALS buy_ladder={len(SLIPS)} sell_contrast={len(SLIPS)} fine_grid_curve=see below; "
      f"s pre-set by task, no search/selection over s; segments/yearly/costs are re-reads of same arms; +1 shape-random")
results = {}
for side in ("BUY", "SELL"):
    for s in SLIPS:
        bm, sm = (1+s, 1.0) if side == "BUY" else (1.0, 1-s)
        o = simulate(sig, prep(sig, bm, sm), 377002, ED, NSIM, True, True)
        tag = f"{side}_s{s*100:.1f}pct"
        results[tag] = o
        summ(tag, o)
        print(f"YEARLY {tag} " + " ".join(f"{y}={np.median(o['yr'][:,y-2021]):.4f}" for y in range(2021, 2027)))
        for lab2, yset in [("2021-23", {2021,2022,2023}), ("2024-26", {2024,2025,2026}), ("2026", {2026}),
                           ("roll2022-24", {2022,2023,2024}), ("roll2023-25", {2023,2024,2025})]:
            ed2 = [t for t in ED if yrs[t] in yset]
            os_ = simulate(sig, prep(sig, bm, sm), 377002, ed2, NSIM)
            print(f"SEGMENT {tag} {lab2} entry_days={len(ed2)} ntr_med={np.median(os_['ntr']):.0f} "
                  f"term05_med={np.median(os_['term'][:,1]):.4f} p10={np.percentile(os_['term'][:,1],10):.4f} p90={np.percentile(os_['term'][:,1],90):.4f}")

# buy-vs-sell asymmetry at each s (paired draws, same picks)
for s in SLIPS[1:]:
    b = results[f"BUY_s{s*100:.1f}pct"]["term"][:, 1]; v = results[f"SELL_s{s*100:.1f}pct"]["term"][:, 1]
    print(f"ASYM s={s*100:.1f}pct buy_med={np.median(b):.4f} sell_med={np.median(v):.4f} "
          f"med_ratio_sell_over_buy={np.median(v/b):.4f} share_sell_lt_buy={np.mean(v<b):.3f}")

# ---- fine grid for break-even interpolation (buy side, base cost 0.5%) ----
GRID = np.round(np.arange(-0.006, 0.0201, 0.001), 4)  # -0.6%..2.0% step 0.1%
SEGS = [("FULL", ED), ("2021-23", [t for t in ED if yrs[t] in (2021,2022,2023)]),
        ("2024-26", [t for t in ED if yrs[t] in (2024,2025,2026)]),
        ("2026", [t for t in ED if yrs[t] == 2026]),
        ("2024", [t for t in ED if yrs[t] == 2024]), ("2025", [t for t in ED if yrs[t] == 2025])]
print(f"FINE_GRID buy-side s_pct={[round(float(x)*100,1) for x in GRID]} n={len(GRID)} (curve reading for interpolation, not selection)")
curve = {}
for lab2, ed2 in SEGS:
    med, p10 = [], []
    for s in GRID:
        o = simulate(sig, prep(sig, 1+float(s), 1.0), 377002, ed2, NSIM)
        med.append(float(np.median(o["term"][:, 1]))); p10.append(float(np.percentile(o["term"][:, 1], 10)))
    curve[lab2] = (np.array(med), np.array(p10))
    print(f"CURVE {lab2} " + " ".join(f"s{float(s)*100:+.1f}%={m:.4f}" for s, m in zip(GRID, med)))
    print(f"CURVE_P10 {lab2} " + " ".join(f"s{float(s)*100:+.1f}%={m:.4f}" for s, m in zip(GRID, p10)))

def breakeven(vals, target):
    """log-linear interpolation of s where vals crosses target (vals
    decreasing in s). Returns (s_star, bracket) or (nan, reason)."""
    lv = np.log(vals); lt = math.log(target)
    for k in range(len(GRID)-1):
        if (lv[k]-lt) * (lv[k+1]-lt) <= 0 and lv[k] != lv[k+1]:
            frac = (lv[k]-lt)/(lv[k]-lv[k+1])
            return float(GRID[k] + frac*(GRID[k+1]-GRID[k])), (float(GRID[k]), float(GRID[k+1]))
    return float("nan"), ("above_grid" if lv[-1] > lt else "below_grid")

for lab2, _ in SEGS:
    med, p10 = curve[lab2]
    for name, vals, tgt in [("med=1", med, 1.0), ("p10=1", p10, 1.0), ("med=EW", med, ew_term)]:
        s_star, br = breakeven(vals, tgt)
        print(f"BREAKEVEN_BUY {lab2} {name} s_star_pct={s_star*100:.3f} bracket_pct=({br[0]*100:.1f},{br[1]*100:.1f})" if np.isfinite(s_star)
              else f"BREAKEVEN_BUY {lab2} {name} s_star=NA reason={br}")
# sell-side break-even (full + segments) on same grid, for contrast
for lab2, ed2 in SEGS[:4]:
    med = []
    for s in GRID:
        o = simulate(sig, prep(sig, 1.0, 1-float(s)), 377002, ed2, NSIM)
        med.append(float(np.median(o["term"][:, 1])))
    s_star, br = breakeven(np.array(med), 1.0)
    print(f"BREAKEVEN_SELL {lab2} med=1 s_star_pct={s_star*100:.3f} bracket_pct=({br[0]*100:.1f},{br[1]*100:.1f})")
    print(f"CURVE_SELL {lab2} " + " ".join(f"s{float(s)*100:+.1f}%={m:.4f}" for s, m in zip(GRID, med)))

# realised-slippage placement: uniform-s terminal at 377 VWAP5 mean +0.74%
# and 378 VWAP1 mean +0.005% (interpolated on FULL curve) vs actual 377/378
med_full = curve["FULL"][0]
for name, s_real, actual in [("VWAP1_mean_+0.005pct(378)", 0.00005, None),
                             ("VWAP5_mean_+0.74pct(377)", 0.0074, "377 mixed=1.2932 filled=1.1681 (heterogeneous, cov214/247)")]:
    lv = np.interp(s_real, GRID, np.log(med_full))
    print(f"REALISED_PLACEMENT {name} uniform_s_terminal_med_interp={math.exp(lv):.4f} actual={actual}")

# ---- event layer ----
PRE0 = prep(sig); rows = []
for en, idx in sig.items():
    x, r, f, ok, p = PRE0[en]
    for jj, i in enumerate(idx):
        rows.append(dict(en=en, i=int(i), sym=syms[i], date=days[en], yr=yrs[en],
                         gap=float(O[en, i]/Cf[en-1, i]-1), r=float(r[jj]), ok=bool(ok[jj]),
                         lot_f=float(f[jj]), exit_defer=int(x[jj]-en-1)))
df = pd.DataFrame(rows)
print(f"ROWS n={len(df)} ok_exit={int(df.ok.sum())} lot_f0={int((df.lot_f<=0).sum())} exit_deferred={int((df.exit_defer>0).sum())}")
for lab2, sub in [("all247", df), ("2021-23", df[df.yr <= 2023]), ("2024-26", df[df.yr >= 2024]), ("2026", df[df.yr == 2026])]:
    r = sub.r.to_numpy()
    # buy-side net event mean at s: mean((1+r)/(1+s)-1-0.005); sell: mean((1+r)(1-s)-1-0.005)
    line = f"EVENT {lab2} n={len(r)} gross_mean={r.mean():.4f} gross_med={np.median(r):.4f} win={np.mean(r>0):.3f} t={r.mean()/(r.std(ddof=1)/math.sqrt(len(r))):.2f}"
    for s in SLIPS:
        line += f" buy_net_mean_s{s*100:.1f}%={np.mean((1+r)/(1+s)-1-0.005):.4f} sell_net_mean_s{s*100:.1f}%={np.mean((1+r)*(1-s)-1-0.005):.4f}"
    # event break-even buy s: mean((1+r)/(1+s))=1.005 -> s=mean(1+r)/1.005-1 (exact)
    line += f" event_breakeven_buy_s_pct={(np.mean(1+r)/1.005-1)*100:.3f} event_breakeven_sell_s_pct={(1-1.005/np.mean(1+r))*100:.3f}"
    print(line)

# shape-matched random (same entry days, same band, excl candidates) as 377/378, s=0
pool = {}
for t in ED:
    bp = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(O[t]))[0]
    g = O[t, bp]/Cf[t-1, bp]; bp = bp[(g >= 0.96) & (g <= 0.97)]
    pool[t] = np.array([i for i in bp if i not in set(sig[t].tolist())], int)
orr = simulate(pool, prep(pool), 377102, ED, NRAND, True)
summ(f"RANDOM_SHAPE pool_mean={np.mean([len(v) for v in pool.values()]):.1f}", orr)
for tag in ("BUY_s0.0pct", "BUY_s0.3pct", "BUY_s0.6pct", "BUY_s1.0pct"):
    o = results[tag]; med = float(np.median(o["term"][:, 1]))
    print(f"RANDOM_CMP {tag} cost=0.5% med={med:.4f} rand_med={np.median(orr['term'][:,1]):.4f} pctile={100*np.mean(orr['term'][:,1]<med):.2f} n_ge={int((orr['term'][:,1]>=med).sum())}/{NRAND}")
    mi = int(np.argsort(o["term"][:, 1])[NSIM//2]); diff = o["wk"][mi]-ew_wk
    tt, pp = stats.ttest_1samp(diff, 0)
    ri = int(np.argsort(orr["term"][:, 1])[NRAND//2]); dd = o["wk"][mi]-orr["wk"][ri]
    t2, p2 = stats.ttest_1samp(dd, 0)
    print(f"WEEKLY {tag} weeks={len(weeks)} vsEW mean_diff={diff.mean():.5f} t={tt:.2f} p={pp:.4f} vsRANDmed mean_diff={dd.mean():.5f} t={t2:.2f} p={p2:.4f}")

srt = df.sort_values("r")
print("WORST10 " + " | ".join(f"{r.sym} {r.date} gap={r.gap:.3f} r={r.r:.3f}" for r in srt.head(10).itertuples()))
print("BEST10 " + " | ".join(f"{r.sym} {r.date} gap={r.gap:.3f} r={r.r:.3f}" for r in srt.tail(10).iloc[::-1].itertuples()))
print("ANCHOR359_377_378 s=0 cost0.5% med=3.6645 (5000 draws, seed 377002); BUY_s0.0pct must reproduce")
print("FILL_CITE378 (not recomputed here): cov214/247=86.64%, vol1>0 all214, turn1 min307409 med9462838, "
      "part10000/turn1 med0.00106 max0.03253, sealed_LD_at_open 0/247, VWAP1_slip mean+0.00005 med0, "
      "entry_day_low_at_LD 16/247 daily-diag; auction queue/own fill 未核实, uncovered33 minute 未核实")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE uniform buy-side slippage is a stress assumption, not measured fill; realised auction fill price/queue 未核实. "
      "No true rolling OOS: W4 full-sample chosen; segments/rolling within-sample. Paper only.")
