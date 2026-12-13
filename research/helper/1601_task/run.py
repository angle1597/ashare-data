#!/usr/bin/env python3
"""1601 fee sensitivity: 62 cold (8 slots) & W4 (single), flat roundtrip
costs 0/0.25/0.5/1% + real-fee model, 10k CNY principal.
Rules = 1596 engine, which exactly reproduces finalists cold 2.535 /
W4-canon 3.800 at 0.5%. W4-canon: prev day LU>=9.5%, day before that
no LU, rp60<=0.5, main nonST price>=3, buy next open in [0.96,0.97]*
prevclose, sell next close (defer LD/halt), lot fraction on 10k,
same-day multi random 1. W4-strict (extra prior day no LU, 1596 task
def) as sensitivity. Cold: main, real isST excl, price>=3, hist>=120,
no |r|>25% in 61d; mask r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2
within eligible; gate main-EQW>MA20 on entry day; signal t-1, buy t
close (excl sealed LU), 8 slots random, hold 10d close sell, defer
LD/halt. Seeds 0-29. Window 2021-01-04..2026-11-30.
Data: daily_bs.parquet present but no pyarrow/fastparquet in env;
uses its aligned caches cache_full5_v2.npz + bs_aligned_v2.npz,
identical to 1596 (exact reproduction check printed).
Real fee: commission 0.025% (wan2.5) each side, min 5 CNY/side;
stamp sell-only; transfer both sides. Modes:
 hist = stamp 0.1% for sells <2023-08-28 else 0.05%;
        transfer 0.002% for trades <2022-04-29 else 0.001%.
 curr = task-given current rates uniformly: stamp 0.05%, transfer 0.001%.
Fee eff rate = (buy_comm+sell_comm+buy_transfer+sell_stamp+
sell_transfer)/buy_notional; net trade return = r - eff (fees deducted
at exit, same timing as flat-cost model; no slippage/impact, no lot
rounding for cold, W4 lot fraction as frozen).
Native sizes: cold slot = equity/8 (1250 start), W4 = equity*f.
Fee-only cross sizes (same trades/returns, only fee notional scaled,
NOT tradable as stated): cold x8 (10k/slot), W4 /8 (1250 slot)."""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
print("parquet_exists", os.path.exists(f"{W}/data/daily_bs.parquet"),
      os.path.getsize(f"{W}/data/daily_bs.parquet"))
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
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}")
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"window {days[s0]}..{days[e0]} ndays={e0-s0+1}")

# ---------- real fee ----------
def fee_eff(notional, r, buy_day, sell_day, mode):
    """return eff roundtrip rate on buy notional, buy_min_bind, sell_min_bind"""
    sn = notional*(1+r)
    bc = max(5.0, notional*0.00025); sc = max(5.0, sn*0.00025)
    if mode == "curr":
        stamp, trb, trs = 0.0005, 0.00001, 0.00001
    else:  # hist
        stamp = 0.001 if sell_day < "2023-08-28" else 0.0005
        trb = 0.00002 if buy_day < "2022-04-29" else 0.00001
        trs = 0.00002 if sell_day < "2022-04-29" else 0.00001
    eff = (bc+sc+notional*trb+sn*(stamp+trs))/notional
    return eff, notional*0.00025 < 5.0, sn*0.00025 < 5.0
for amt in (1250, 10000, 20000, 100000):
    e_, b_, s_ = fee_eff(amt, 0.0, "2026-01-01", "2026-01-02", "curr")
    eh, _, _ = fee_eff(amt, 0.0, "2021-01-01", "2021-01-02", "hist")
    print(f"THEORY notional={amt} r=0 curr_eff={e_:.6f} hist2021_eff={eh:.6f} min_bind={b_}/{s_}")

# variants: name -> (kind, param) kind flat|real ; real param=(mode, notional_scale)
VARIANTS = [("flat0", ("flat", 0.0)), ("flat025", ("flat", 0.0025)),
            ("flat05", ("flat", 0.005)), ("flat1", ("flat", 0.01)),
            ("real_hist_native", ("real", ("hist", 1.0))),
            ("real_curr_native", ("real", ("curr", 1.0))),
            ("real_hist_cross", ("real", ("hist", None)))]  # scale set per leg
def eff_for(var, leg, notional_native, r, bd, sd):
    kind, par = var[1]
    if kind == "flat": return par, None
    mode, scale = par
    if scale is None: scale = 8.0 if leg == "cold" else 1/8
    eff, bb, sb = fee_eff(notional_native*scale, r, bd, sd, mode)
    return eff, (bb, sb, notional_native*scale)

# ---------- cold ----------
def cold_run(mask_, K=8, Hd=10, nsim=30, variants=VARIANTS):
    s, e = s0, e0
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nv = len(variants)
    curves = {v[0]: np.zeros((nsim, e-s+1)) for v in variants}
    ntr = np.zeros(nsim); fee_stats = {v[0]: [] for v in variants if v[1][0] == "real"}
    notionals = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nv), 10000.0/K)  # yuan per slot per variant
        ent_cap = np.zeros((K, nv)); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nv)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1
                    for vi, var in enumerate(variants):
                        eff, bind = eff_for(var, "cold", ent_cap[j, vi], r, days[ent[j]], days[t])
                        cap[j, vi] = ent_cap[j, vi]*(1+r-eff)
                        if bind is not None and k == k:  # pool all seeds
                            fee_stats[var[0]].append((eff, bind[0], bind[1], bind[2]))
                    if k == 0 and nv > 4: notionals.append(ent_cap[j, 4])
                    hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; ent_cap[j] = cap[j]
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)/10000.0
        for vi, var in enumerate(variants): curves[var[0]][k] = eq[:, vi]
        ntr[k] = ntl
    return dict(curves=curves, ntr=ntr, fee_stats=fee_stats, notionals_seed0=notionals)

# ---------- W4 ----------
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
def w4_signals(prior2):
    sig = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
        if prior2: c &= ~LU[t-3]
        cand = np.where(c)[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig
def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(s, e, seed, sig):
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(sig):
        if en < s or en >= e or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1),
                          price=float(O[en, i]))); free2 = x+1
    return taken
def w4_curves(trades_list, variants=VARIANTS):
    """trades_list per seed; equity yuan 10000 start, notional=equity*f"""
    curves = {v[0]: [] for v in variants}
    fee_stats = {v[0]: [] for v in variants if v[1][0] == "real"}
    notionals0 = []
    for k, trades in enumerate(trades_list):
        eq_yuan = {v[0]: 10000.0 for v in variants}
        # event: at exit day apply multiplier; intra-hold mark for mdd approx:
        # build daily curve per variant with mark-to-market on held trade
        daily = {v[0]: np.ones(e0-s0+1) for v in variants}
        cur = {v[0]: 1.0 for v in variants}; ti = 0
        trs = [t for t in trades if s0 <= t["en"] < e0]
        for t in range(s0, e0+1):
            while ti < len(trs) and trs[ti]["ex"] < t: ti += 1
            if ti < len(trs) and trs[ti]["en"] <= t <= trs[ti]["ex"]:
                tr = trs[ti]
                if t == tr["ex"]:
                    for var in variants:
                        notional = cur[var[0]]*10000.0*tr["f"]
                        eff, bind = eff_for(var, "w4", notional, tr["r"],
                                            days[tr["en"]], days[tr["ex"]])
                        if bind is not None:
                            fee_stats[var[0]].append((eff, bind[0], bind[1], bind[2]))
                        cur[var[0]] *= (1+tr["f"]*(tr["r"]-eff))
                        daily[var[0]][t-s0] = cur[var[0]]
                    if k == 0: notionals0.append(10000*tr["f"])
                    ti += 1
                else:
                    for var in variants:
                        daily[var[0]][t-s0] = cur[var[0]]*((1-tr["f"]) +
                            tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
            else:
                for var in variants: daily[var[0]][t-s0] = cur[var[0]]
        for var in variants: curves[var[0]].append(daily[var[0]])
    return {k2: np.array(v) for k2, v in curves.items()}, fee_stats, notionals0

def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
            f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
def fee_report(leg, fee_stats):
    for name, rows in fee_stats.items():
        a = np.array([(r[0], r[3]) for r in rows], dtype=float)
        eff = a[:, 0]
        print(f"FEE {leg} {name} n_pooled30seeds={len(rows)} eff_med={np.median(eff):.6f} "
              f"p10={np.percentile(eff,10):.6f} p90={np.percentile(eff,90):.6f} "
              f"mean={eff.mean():.6f} share_eff_gt_0.5pct={np.mean(eff>0.005):.4f} "
              f"buy_min_bind={np.mean([r[1] for r in rows]):.4f} "
              f"sell_min_bind={np.mean([r[2] for r in rows]):.4f} "
              f"notional_med={np.median(a[:,1]):.1f} notional_p10={np.percentile(a[:,1],10):.1f} "
              f"notional_p90={np.percentile(a[:,1],90):.1f}")

cold = cold_run(mask)
print(f"COLD trades_med={int(np.median(cold['ntr']))} trades_range={int(cold['ntr'].min())}-{int(cold['ntr'].max())}")
for var in VARIANTS:
    print(f"COLD {var[0]} {st(cold['curves'][var[0]])}")
fee_report("cold", cold["fee_stats"])
print(f"COLD seed0 slot_notional_realhist med={np.median(cold['notionals_seed0']):.1f} "
      f"first5={[round(x,1) for x in cold['notionals_seed0'][:5]]} last5={[round(x,1) for x in cold['notionals_seed0'][-5:]]}")

for prior2, lab in [(False, "W4canon"), (True, "W4strict")]:
    sig = w4_signals(prior2)
    trs = [w4_trades(s0, e0, k, sig) for k in range(30)]
    curves, fs, not0 = w4_curves(trs)
    print(f"{lab} trades_med={int(np.median([len(t) for t in trs]))} "
          f"sig_days={sum(1 for t in sig if s0<=t<e0)} f_med={np.median([t['f'] for tt in trs for t in tt]):.4f}")
    for var in VARIANTS:
        print(f"{lab} {var[0]} {st(curves[var[0]])}")
    fee_report(lab, fs)
    if lab == "W4canon":
        w4c_curves, w4c_trs, w4c_sig = curves, trs, sig

# segments / yearly / weekly t / controls at flat05 (+real_hist_native seg/year)
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = wk.groupby(wk).indices
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups.values()] for k in range(len(curves))])
eqw_curve = np.cumprod(1+mret[s0:e0+1])[None, :]
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} {st(eqw_curve)}")
we = weekly(eqw_curve)[0]
legs = [("cold", cold["curves"]), ("W4canon", w4c_curves)]
for lab, curves in legs:
    for vn in ("flat05", "real_hist_native"):
        cur = curves[vn]
        print(f"SEG {lab} {vn} 2021-23 med={np.median(seg(cur,2021,2023)):.4f} "
              f"2024-26 med={np.median(seg(cur,2024,2026)):.4f}")
        print(f"YEAR {lab} {vn} " + " ".join(
            f"{y}={np.median(seg(cur,y,y)):.4f}" for y in range(2021, 2027)))
        prod = np.ones(30)
        for y in range(2023, 2027): prod *= seg(cur, y, y)
        print(f"ROLLpseudo {lab} {vn} 2023-26 med={np.median(prod):.4f} "
              f"p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f}")
    w = weekly(curves["flat05"])
    ts = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
    print(f"WEEKT {lab} flat05 vsEQW t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} "
          f"p90={np.percentile(ts,90):.3f} nweeks={len(we)}")

# random controls flat05
rand_cold = cold_run(elig, variants=[("flat05", ("flat", 0.005))])
print(f"RANDOM cold_elig {st(rand_cold['curves']['flat05'])} trades_med={int(np.median(rand_cold['ntr']))}")
pool = {}
for t in w4c_sig:
    if s0 <= t < e0:
        pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] &
                                            (Cf[t-1] >= 3) & np.isfinite(O[t]))[0]]
rw4 = [w4_trades(s0, e0, 1000+k, pool) for k in range(30)]
rw4_curves, _, _ = w4_curves(rw4, variants=[("flat05", ("flat", 0.005))])
print(f"RANDOM W4canon_days {st(rw4_curves['flat05'])} trades_med={int(np.median([len(t) for t in rw4]))}")
for lab, cur, rnd in [("cold", cold["curves"]["flat05"], rand_cold["curves"]["flat05"]),
                      ("W4canon", w4c_curves["flat05"], rw4_curves["flat05"])]:
    w1, w2 = weekly(cur), weekly(rnd)
    ts = [stats.ttest_rel(w1[k], w2[k]).statistic for k in range(30)]
    print(f"WEEKT {lab} flat05 vsRandom t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} "
          f"p90={np.percentile(ts,90):.3f}")
# fee drag ratios (median terminal vs flat0 and vs flat05)
for lab, curves in legs:
    base0 = np.median(curves["flat0"][:, -1]); base5 = np.median(curves["flat05"][:, -1])
    for vn in ("flat025", "flat05", "flat1", "real_hist_native", "real_curr_native", "real_hist_cross"):
        med = np.median(curves[vn][:, -1])
        print(f"DRAG {lab} {vn} med={med:.4f} vs_flat0={med/base0:.4f} vs_flat05={med/base5:.4f}")
print("REPRO cold_flat05_expect2.535 W4canon_flat05_expect3.800")
print("DONE")
