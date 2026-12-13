#!/usr/bin/env python3
"""1647: 62 full three-fix (1636 anchor) slippage sensitivity.

Base = ~/workspace/1636_task/run.py full-universe leg only (8 slots,
hold10, next-day substitute for sealed limit-up picks, limit-down/
suspension exit delay), seeds 0-29. Anchor first: 0.5% round-trip
cost terminal median must reproduce 2.1868.

Sensitivity tiers (fixed a priori, P2 fixed table): on top of the
0.5% round-trip fee, add single-side slippage s = 0.1%/0.2%/0.3%.
Engine deduction at exit is cap *= (1 + r - total_cost), so
total_cost = 0.005 + 2*s = 0.7%/0.9%/1.1% round-trip equivalent.
This is an additive cost-equivalent approximation: entry/exit
prices, signals, fills and limit-up/down handling are unchanged;
it is NOT a price-level execution simulation (no order-book /
partial-fill / price-impact modelling, no (1-s)^2 compounding
term; difference vs multiplicative slippage is second order).

No stock-picking parameter scan, no conclusion picked by tier,
no passing-candidate claim. Report per tier: terminal median/p10/
p90, max drawdown (median/worst), two segments, yearly slice
medians, weekly t (vs 0 and vs full-universe EQW).
Trials: 1 fixed rule x 4 cost tiers (incl. anchor) x 30 seeds,
all tiers simulated in one pass per seed (same trades).
Panel: cache_full5_v2 + bs_aligned_v2, same as 1636.
"""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
# tier: (single_side_slippage, total_roundtrip_cost)
TIERS = [(0.0, 0.005), (0.001, 0.007), (0.002, 0.009), (0.003, 0.011)]
COSTS = tuple(c for _, c in TIERS)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"full={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print("TIERS " + " ".join(f"s={s:.3f}->total={c:.3f}" for s, c in TIERS))

# ---------- shared features (1636 verbatim) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)

def full_setup():
    m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
    above = lvl > ma
    elig = elig_b
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    return mret, above, elig, mask

def cold_cands(mask_, elig_, above_, a=s0):
    cands = [None]*T
    for t in range(a, e0):
        if not above_[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t])[0]
        if len(idx): cands[t] = idx
    return cands

def cold_run(cands_, a=s0, K=8, Hd=10, nsim=30):
    """1636 cold_run verbatim except COSTS = 4 sensitivity tiers."""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []
        for t in range(a, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    hold[j] = -1; ntr += 1
            if t < e0:
                for j in range(K):
                    i = pend[j]
                    if i >= 0 and traded[t, i] and not luS[t, i]:
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; pend[j] = -1; entries.append(t)
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0 and pend[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0) | set(p for p in pend if p >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    picks = list(zip(free, cl))
                    rest = [i for i in cl[len(picks):] if not luS[t, i]]
                    for j, i in picks:
                        att += 1
                        if luS[t, i]:
                            blk += 1
                            if rest: pend[j] = rest.pop(0); sub += 1
                            else: nosub += 1
                        else:
                            hold[j] = i; ent[j] = t; exd[j] = t+Hd; entries.append(t)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-a] = v.sum(0)
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries)))
    return np.array(curves), stats_l

# ---------- stats (per tier) ----------
def wk_groups(dts):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
def weekly_from(curves, dts):
    groups = wk_groups(dts); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)

def seg_medians(cur):
    dts = days[s0:e0+1]; segs = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    yrs = []
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs

mret_f, above_f, elig_f, mask_f = full_setup()
print(f"FUNNEL_POOL FULL elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} gate_days={int(above_f[s0:e0].sum())}/{e0-s0}")
curves, st = cold_run(cold_cands(mask_f, elig_f, above_f))
trades_med = int(np.median([x["ntr"] for x in st]))
print(f"FUNNEL att_med={np.median([x['att'] for x in st]):.0f} "
      f"blk_med={np.median([x['blk'] for x in st]):.0f} sub_med={np.median([x['sub'] for x in st]):.0f} "
      f"nosub_med={np.median([x['nosub'] for x in st]):.0f} "
      f"entries_med={np.median([x['entries'] for x in st]):.0f} trades_med={trades_med}")

dts = days[s0:e0+1]
eqw = np.cumprod(1+mret_f[s0:e0+1])
we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
eqw_ext = np.concatenate([[1.0], eqw])
print(f"EQW_FULL terminal={eqw[-1]:.4f} "
      f"mdd={(eqw_ext/np.maximum.accumulate(eqw_ext)-1).min():.4f} nweeks={nwk}")

anchor_med = None
for ci, (slip, cost) in enumerate(TIERS):
    cur = curves[:, :, ci]; fin = cur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w, _ = weekly_from(cur, dts)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
    segs, yrs = seg_medians(cur)
    if ci == 0:
        anchor_med = float(np.median(fin))
    print(f"TIER slip_single={slip:.3f} total_cost={cost:.3f} "
          f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
          f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} "
          f"mdd_worst={mdd.min():.4f} trades_med={trades_med} "
          f"wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
          f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} wk_t_vsEQW_p90={np.percentile(te,90):.3f} "
          f"nweeks={nwk} wk_mean_med={np.median(w.mean(1)):.5f}")
    print(f"SEG slip_single={slip:.3f} total_cost={cost:.3f} "
          f"2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} "
          + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs)))

print(f"ANCHOR 62full FULL cost0.005 med={anchor_med:.4f} must=2.1868 "
      f"match={abs(anchor_med-2.1868) < 0.00005}")
print("NOTE additive total-cost equivalent: total=0.005+2*slip_single; "
      "prices/signals/fills unchanged, not price-level execution sim")
print("NOTE sensitivity only, no parameter scan, no passing claim; "
      "trials=1 rule x 4 tiers x 30 seeds (same trades per seed)")
print("DONE")
