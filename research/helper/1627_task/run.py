#!/usr/bin/env python3
"""1627 W4 limit-order execution backtest.

Question: 1622 showed a pre-09:25 limit order at 0.97*prev_close fills
whenever auction (=open) <=0.97, leaking in <0.96 deep low opens
(43% of fills). What is the single-slot terminal value of that
executable limit version vs the in-band [0.96,0.97] backtest
(frozen 3.7996 / strict 3.2193 at 0.5% cost, 1596)?

Variants (signal unchanged: prev-day LU>=9.5%, rp60<=0.5, main-board
non-ST price>=3; frozen=only day before LU checked no-LU (1600),
strict=prior 2 days no LU (1596); sell next close, defer LD/halt;
single slot 10k lot fraction; seeds 0-29; costs 0.25/0.5/1%):
  band_*            open/prevclose in [0.96,0.97], buy at open (repro check)
  limit_*           open/prevclose <=0.97 (incl <0.96), fill price =
                    min(open, 0.97*prevclose) = open (auction price);
                    >0.97 no fill. Same-day multi-fill: seed picks 1
                    among fills (same engine as band). NOTE: this
                    assumes limit orders placed on ALL candidates;
                    multi-fill days counted below.
  limitpre_*        truly single-order executable: each free day,
                    seed pre-picks ONE candidate (known at prev
                    close), places 0.97 limit; fills iff open<=0.97
                    at open; no-fill -> retry next day w/ new cands.
  waitprint proxy   wait for 09:25 print, buy continuous: no full
                    proxy (1622: 17-stock minute, W4 subset n=7).
                    Haircut proxy only: band_* with extra entry
                    slippage 0.31% (1622 first-minute median |dev|,
                    in-band proxy) added to roundtrip cost. Labelled
                    UNVERIFIED proxy, direction median ~0 in 1622 so
                    treating |dev| as cost is conservative.
No parameter search; 0.97 frozen from W4 band top. Trials this item:
6 rule variants x 3 costs, no selection among them.
Panel/engine copied from 1596 run.py (cache_full5_v2 3446 main,
bs_aligned_v2 isST). Window entry 2021-01-04..2026-11-30.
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
ISST = bs["isST"].astype(bool); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")

def candidates(prior2):
    """dict entry_day -> list of candidate idx (signal known prev close)."""
    cand = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5) & np.isfinite(O[t]) & (O[t] > 0)
        if prior2: c &= ~LU[t-3]
        idx = np.where(c)[0]
        if len(idx): cand[t] = [int(i) for i in idx]
    return cand

def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0

def make_trade(en, i):
    x = exit_day(en, i)
    if x is None or x <= en: return None
    fill = O[en, i]  # filled => open<=0.97*prevclose, min(open,limit)=open
    f = lot_fraction(fill)
    return dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/fill-1),
                op=float(O[en, i]/Cf[en-1, i]), fill=float(fill))

def trades_from_fills(sig, seed):
    """sig: entry_day -> fill idx list; seed picks 1/day, single slot.
    Two-pass exactly as 1596 w4_trades (lot filter in pass 2) so band
    variant reproduces 3.7996/3.2193 seed-for-seed."""
    rng = np.random.default_rng(seed); tl = []; free = s0
    for en in sorted(sig):
        if en < s0 or en >= e0 or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s0
    for en, x, i in tl:
        if en < free2: continue
        tr = make_trade(en, i)
        if tr is None or tr["f"] <= 0: continue
        taken.append(tr); free2 = x+1
    return taken

def trades_preselect(cand, seed):
    """One candidate pre-picked per free day; limit fills iff open<=0.97."""
    rng = np.random.default_rng(seed); tl = []; free = s0; attempts = 0; fills = 0
    for en in sorted(cand):
        if en < s0 or en >= e0 or en < free: continue
        attempts += 1
        i = int(rng.choice(cand[en]))
        if O[en, i]/Cf[en-1, i] > 0.97: continue
        fills += 1
        tr = make_trade(en, i)
        if tr is None: continue
        free = tr["ex"]+1
        if tr["f"] > 0: tl.append(tr)
    return tl, attempts, fills

def curve(trades, cost):
    eq = np.ones(e0-s0+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s0 <= t["en"] < e0]
    for t in range(s0, e0+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s0] = cur; ti += 1
            else: eq[t-s0] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/tr["fill"])
        else: eq[t-s0] = cur
    return eq

def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")

def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base

wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = wk.groupby(wk).indices
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups.values()] for k in range(len(curves))])
we = weekly(np.array([np.cumprod(1+mret[s0:e0+1])]))[0]
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} nweeks={len(we)}")

results = {}
for label, prior2 in [("frozen", False), ("strict", True)]:
    cand = candidates(prior2)
    cand_in = {t: v for t, v in cand.items() if s0 <= t < e0}
    n_cand = sum(len(v) for v in cand_in.values())
    band, limit = {}, {}
    for t, idxs in cand_in.items():
        op = {i: O[t, i]/Cf[t-1, i] for i in idxs}
        b = [i for i in idxs if 0.96 <= op[i] <= 0.97]
        lm = [i for i in idxs if op[i] <= 0.97]
        if b: band[t] = b
        if lm: limit[t] = lm
    nb = sum(len(v) for v in band.values()); nl = sum(len(v) for v in limit.values())
    multi = sum(1 for v in limit.values() if len(v) > 1)
    print(f"FUNNEL {label} candidates={n_cand} cand_days={len(cand_in)} band_fills={nb} band_days={len(band)} "
          f"limit_fills={nl} limit_days={len(limit)} leak_lt0.96={nl-nb} leak_share={((nl-nb)/nl if nl else float('nan')):.4f} "
          f"multi_fill_days={multi} max_fills_day={max((len(v) for v in limit.values()), default=0)}")
    # event layer (all fills, gross)
    for tag, sig in [("band", band), ("limit", limit)]:
        rets, ops = [], []
        for t, idxs in sig.items():
            for i in idxs:
                tr = make_trade(t, i)
                if tr and tr["f"]>0: rets.append(tr["r"]); ops.append(tr["op"])
        rets = np.array(rets); ops = np.array(ops)
        print(f"EVENT {label}_{tag} n={len(rets)} gross_mean={rets.mean():.4f} med={np.median(rets):.4f} "
              f"win={np.mean(rets>0):.4f} op_med={np.median(ops):.4f} leak_taken_share_event={np.mean(ops<0.96):.4f}")
    variants = {}
    variants[f"band_{label}"] = [trades_from_fills(band, k) for k in range(30)]
    variants[f"limit_{label}"] = [trades_from_fills(limit, k) for k in range(30)]
    pre = [trades_preselect(cand, k) for k in range(30)]
    variants[f"limitpre_{label}"] = [p[0] for p in pre]
    print(f"PRESELECT {label} attempts_med={int(np.median([p[1] for p in pre]))} fills_med={int(np.median([p[2] for p in pre]))} "
          f"fill_rate_med={np.median([p[2]/p[1] if p[1] else 0 for p in pre]):.4f}")
    for name, trs in variants.items():
        ntr = [len(t) for t in trs]
        leak = [np.mean([x["op"] < 0.96 for x in t]) if t else np.nan for t in trs]
        print(f"TRADES {name} n_med={int(np.median(ntr))} n_min={min(ntr)} n_max={max(ntr)} "
              f"leak_share_taken_med={np.nanmedian(leak):.4f} "
              f"gross_mean_med={np.median([np.mean([x['r'] for x in t]) if t else np.nan for t in trs]):.4f}")
        for cost in COSTS:
            cur = np.array([curve(trs[k], cost) for k in range(30)])
            print(f"RESULT {name} cost={cost} {st(cur)}")
            if cost == 0.005: results[name] = cur
        cur = results[name]
        print(f"SEG {name} 2021-23 med={np.median(seg(cur,2021,2023)):.4f} p10={np.percentile(seg(cur,2021,2023),10):.4f} p90={np.percentile(seg(cur,2021,2023),90):.4f} "
              f"2024-26 med={np.median(seg(cur,2024,2026)):.4f} p10={np.percentile(seg(cur,2024,2026),10):.4f} p90={np.percentile(seg(cur,2024,2026),90):.4f}")
        print(f"YEAR {name} " + " ".join(f"{y}={np.median(seg(cur,y,y)):.4f}" for y in range(2021, 2027)))
        w = weekly(cur); ts = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
        print(f"WEEKT {name} vsEQW t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f} nweeks={len(we)}")
        prod = np.ones(30)
        for y in range(2023, 2027): prod *= seg(cur, y, y)
        print(f"ROLL {name} pseudoOOS_2023-26_yearly_product med={np.median(prod):.4f} p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f}")
    # wait-for-print haircut proxy on band
    trs = variants[f"band_{label}"]
    for slip in (0.0031,):
        for cost in COSTS:
            cur = np.array([curve(trs[k], cost+slip) for k in range(30)])
            print(f"RESULT waitprint_proxy_band_{label} cost={cost}+slip{slip} {st(cur)} UNVERIFIED_PROXY")
    # random control on limit fill days (frozen+strict): random main nonST px>=3
    pool = {}
    for t in limit:
        pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
                                            & np.isfinite(O[t]) & (O[t] > 0))[0]]
    rtrs = [trades_from_fills(pool, 1000+k) for k in range(30)]
    rcur = np.array([curve(rtrs[k], 0.005) for k in range(30)])
    print(f"RANDOM limit_{label}_days cost=0.005 {st(rcur)} n_med={int(np.median([len(t) for t in rtrs]))}")
    w1, w2 = weekly(results[f"limit_{label}"]), weekly(rcur)
    ts = [stats.ttest_rel(w1[k], w2[k]).statistic for k in range(30)]
    print(f"WEEKT limit_{label} vs_random t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")

print("NOTE fill_price=min(open,0.97*prevclose)=open_when_filled auction_price_is_open")
print("NOTE limit_variant_assumes_orders_on_all_candidates_same_day_pick_among_fills; limitpre_is_single_order_executable")
print("NOTE waitprint_full_proxy_UNVERIFIED minute_W4_subset_n7_in_1622 haircut_only")
print("DONE")
