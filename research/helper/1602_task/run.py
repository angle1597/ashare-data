#!/usr/bin/env python3
"""1602 capacity-2: W4 (single slot) / 62 cold (8 slots) buy amount as share
of entry-day turnover at principal 1w/10w/100w, lot (100sh) constraint.
Rules frozen (P1 + 1596 check): cold62 main, real isST excl, price>=3,
hist>=120, no |r|>25% in 61d; mask r20 pct>0.6 & amt20 pct<=0.2 & off60
pct<=0.2 in eligible; gate main-EQW>MA20 entry day; signal t-1, buy t close
(excl sealed LU), 8 slots random seeds0-29, hold10d close sell defer LD/halt.
W4 canonical frozen engine: prev day LU>=9.5%, only day before that no LU
(P1 text says prior 2 days; 1596 showed engine=1 day, strict reported as
sensitivity), rp60<=0.5, main nonST price>=3; buy next open in
[0.96,0.97]*prevclose, sell next close defer LD/halt, same-day multi random1.
Turnover: daily_bs.parquet has `amount` field (footer schema checked);
aligned cache bs_aligned_v2.npz `amt` used (same panel). V is in lots:
amt/(C*V) median ~100 verified in-script. Capacity is static initial
principal (no compounding): W4 target=principal, cold target=principal/8;
shares=floor(target/(100*price))*100, buy=shares*price,
share=buy/entry-day amt. Counts = median per seed; quantiles pooled
seed-trades. Baseline curves (fractional cold / 1w-lot W4) only for P2 table.
"""
import os
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_REAL = bs["amt"].astype(float); T, N = C.shape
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
chk = traded & np.isfinite(AMT_REAL) & (AMT_REAL > 0)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}")
print(f"AMOUNT_FIELD daily_bs.amount present(footer); aligned amt med={np.median(AMT_REAL[chk]):.0f} "
      f"amt/(C*V) med={np.median(AMT_REAL[chk]/(C[chk]*V[chk])):.2f} (V in lots)")

valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
def w4_signals(prior2=False):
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
def lot_fraction(p, principal=10000.0):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(principal//(p*100))*100
    return sh*p/principal if sh > 0 else 0.0
def w4_trades(s, e, seed, sig):
    """Return (pre-lot chosen trades, taken at 1w lot)."""
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(sig):
        if en < s or en >= e or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    pre, taken, free2 = [], [], s
    for en, x, i in tl:
        if en < free2: continue
        pre.append(dict(en=en, ex=x, i=i, price=float(O[en, i])))
        f = lot_fraction(O[en, i])
        if f > 0:
            taken.append(dict(en=en, ex=x, i=i, f=f, price=float(O[en, i]),
                              r=float(C[x, i]/O[en, i]-1))); free2 = x+1
    return pre, taken
def w4_curve(trades, s, e, cost):
    eq = np.ones(e-s+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s <= t["en"] < e]
    for t in range(s, e+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s] = cur; ti += 1
            else: eq[t-s] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else: eq[t-s] = cur
    return eq

def cold_run(K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30):
    s = days.index("2021-01-04"); e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); curves = []; entries_all = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); entries = []
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                        entries.append(dict(en=t, i=int(i), price=float(C[t, i])))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        curves.append(eq); entries_all.append(entries)
    return dict(curves=np.array(curves), entries=entries_all, s=s, e=e)

s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; COSTS = (0.0025, 0.005, 0.01)
cold = cold_run()
sig_c, sig_s = w4_signals(False), w4_signals(True)
w4pre, w4tr = zip(*[w4_trades(s0, e0, k, sig_c) for k in range(30)])
w4pre_s, w4tr_s = zip(*[w4_trades(s0, e0, k, sig_s) for k in range(30)])
print(f"window {days[s0]}..{days[e0]} ndays={e0-s0+1} "
      f"cold_entries_med={int(np.median([len(x) for x in cold['entries']]))} "
      f"W4canon_pre_med={int(np.median([len(x) for x in w4pre]))} taken_med={int(np.median([len(x) for x in w4tr]))} "
      f"W4strict_pre_med={int(np.median([len(x) for x in w4pre_s]))} taken_med={int(np.median([len(x) for x in w4tr_s]))}")

def capacity(label, entries_by_seed, slots):
    for principal in (10000, 100000, 1000000):
        target = principal/slots
        pooled_share, pooled_buy, pooled_amt, pooled_resid = [], [], [], []
        per = {k: [] for k in ("n","gt1","gt5","gt10","nolot","noamt")}
        for entries in entries_by_seed:
            sh_list = []
            for tr in entries:
                price, en, i = tr["price"], tr["en"], tr["i"]
                shares = int(target//(price*100))*100 if price > 0 else 0
                buy = shares*price
                amt = AMT_REAL[en, i]
                sh_list.append((shares, buy, amt))
                pooled_buy.append(buy); pooled_resid.append(1-buy/target if target else np.nan)
                if np.isfinite(amt) and amt > 0:
                    pooled_share.append(buy/amt); pooled_amt.append(amt)
            per["n"].append(len(entries))
            per["nolot"].append(sum(1 for s_, b, a in sh_list if s_ == 0))
            per["noamt"].append(sum(1 for s_, b, a in sh_list if not (np.isfinite(a) and a > 0)))
            ok = [b/a for s_, b, a in sh_list if np.isfinite(a) and a > 0]
            per["gt1"].append(sum(1 for x in ok if x > 0.01))
            per["gt5"].append(sum(1 for x in ok if x > 0.05))
            per["gt10"].append(sum(1 for x in ok if x > 0.10))
        ps = np.array(pooled_share)*100
        med = lambda k: float(np.median(per[k]))
        print(f"CAP {label} principal={principal} slots={slots} target={target:.0f} "
              f"n_med={med('n'):.0f} pooled={len(pooled_share)} "
              f"entry_amt_med={np.median(pooled_amt):.0f} buy_med={np.median(pooled_buy):.0f} "
              f"resid_med={np.median(pooled_resid)*100:.2f}% "
              f"share% med={np.median(ps):.4f} p90={np.percentile(ps,90):.4f} "
              f"p99={np.percentile(ps,99):.4f} max={ps.max():.4f} "
              f"gt1_med={med('gt1'):.0f} gt5_med={med('gt5'):.0f} gt10_med={med('gt10'):.0f} "
              f"gt1_pool%={np.mean(ps>1)*100:.2f} gt5_pool%={np.mean(ps>5)*100:.2f} gt10_pool%={np.mean(ps>10)*100:.2f} "
              f"nolot_med={med('nolot'):.0f} nolot_p90={np.percentile(per['nolot'],90):.0f} "
              f"nolot_pool%={np.sum(per['nolot'])/np.sum(per['n'])*100:.2f} noamt_med={med('noamt'):.0f}")

capacity("W4canon", list(w4pre), 1)
capacity("cold62", cold["entries"], 8)
capacity("W4strict_sens", list(w4pre_s), 1)

# P2 baseline (unchanged rules; capacity does not alter curves)
def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f}")
for ci, cost in enumerate(COSTS):
    cc = cold["curves"][:, :, ci]
    wc = np.array([w4_curve(list(w4tr[k]), s0, e0, cost) for k in range(30)])
    print(f"BASE cost{cost}: cold {st(cc)} | W4canon {st(wc)}")
cc = cold["curves"][:, :, 1]
wc = np.array([w4_curve(list(w4tr[k]), s0, e0, 0.005) for k in range(30)])
def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
print(f"SEG cold 2021-23 med={np.median(seg(cc,2021,2023)):.4f} 2024-26 med={np.median(seg(cc,2024,2026)):.4f} | "
      f"W4 2021-23 med={np.median(seg(wc,2021,2023)):.4f} 2024-26 med={np.median(seg(wc,2024,2026)):.4f}")
for y in range(2021, 2027):
    print(f"YEAR {y} cold={np.median(seg(cc,y,y)):.4f} W4={np.median(seg(wc,y,y)):.4f}")
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = wk.groupby(wk).indices
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups.values()] for k in range(len(curves))])
eqw = np.cumprod(1+mret[s0:e0+1])[None, :]
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f}")
we = weekly(eqw)[0]
for lab, cur in [("cold", cc), ("W4", wc)]:
    w = weekly(cur); ts = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
    print(f"WEEKT {lab} vsEQW t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} "
          f"p90={np.percentile(ts,90):.3f} nweeks={len(we)}")
for lab, cur in [("cold", cc), ("W4", wc)]:
    prod = np.ones(30)
    for y in range(2023, 2027): prod *= seg(cur, y, y)
    print(f"ROLL pseudoOOS {lab} 2023-26 yearly-fixed product med={np.median(prod):.4f} "
          f"p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f}")
print("DONE")
