#!/usr/bin/env python3
"""1612: month/weekday effect for 62 cold + W4 frozen legs.
Frozen rules copied from 1596_task/run.py (62: D+gate lag1, 8 slots, hold10;
W4 frozen/canon: prev day LU>=9.5%, prior 1 day no LU, rp60<=0.5, main
nonST price>=3, buy next open in [0.96,0.97]*prevclose, sell next close
defer LD/halt, single stock 1w lot fraction). Seeds 0-29 both legs.
Group trades by ENTRY month (1-12) and ENTRY weekday (Mon-Fri):
n, mean/median net per trade (0.5% cost), win rate, in-group compound
terminal (62: prod(1+(r-cost)/8); W4: prod(1+f*(r-cost))), weekly t
(exit-week aggregation on full ISO-week grid, empty weeks=0, vs 0).
Per-seed stats, median across seeds. Trials: 17 cells x 2 legs = 34,
Bonferroni alpha=0.05/34. No ex-post month picking."""
import os, datetime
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

valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
def w4_signals():
    sig = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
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
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1))); free2 = x+1
    return taken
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
    nc = len(costs); curves = []; alltr = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); trades = []
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs))
                    trades.append(dict(en=ent[j], ex=t, i=int(i), f=1.0/K, r=float(r))); hold[j] = -1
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
        curves.append(eq); alltr.append(trades)
    return dict(curves=np.array(curves), trades=alltr, s=s, e=e)

s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
cold = cold_run()
sig = w4_signals()
w4tr = [w4_trades(s0, e0, k, sig) for k in range(30)]
cc = cold["curves"][:, :, 1]
wc = np.array([w4_curve(w4tr[k], s0, e0, 0.005) for k in range(30)])
print(f"window {days[s0]}..{days[e0]} ndays={e0-s0+1}")
print(f"ANCHOR cost0.005 curve_terminal_med cold62={np.median(cc[:,-1]):.4f} (定稿2.535) W4={np.median(wc[:,-1]):.4f} (定稿3.800) EQW={np.prod(1+mret[s0:e0+1]):.4f}")
for ci, cost in enumerate((0.0025, 0.005, 0.01)):
    w_ = np.array([w4_curve(w4tr[k], s0, e0, cost) for k in range(30)])
    print(f"ANCHOR3 cost{cost} cold62_med={np.median(cold['curves'][:,-1,ci]):.4f} W4_med={np.median(w_[:,-1]):.4f}")
print(f"TRADES med cold62={int(np.median([len(t) for t in cold['trades']]))} W4={int(np.median([len(t) for t in w4tr]))}")

# week grid (exit week)
wk_keys = []
for x in dts:
    iso = datetime.date.fromisoformat(x).isocalendar()
    wk_keys.append((iso[0], iso[1]))
uniq = sorted(set(wk_keys)); wk_id = {k: i for i, k in enumerate(uniq)}
day_wk = np.full(T, -1)
for off, x in enumerate(dts): day_wk[s0+off] = wk_id[wk_keys[off]]
NW = len(uniq)
print(f"WEEKS n={NW}")
COST = 0.005
def group_stats(leg, trades_by_seed, keyfn, groups):
    """returns dict group->dict of seed-median stats"""
    out = {}
    for g in groups:
        ns, means, meds, wins, terms, terms25, terms100, wts, actw, mdds = [], [], [], [], [], [], [], [], [], []
        for trades in trades_by_seed:
            gt = [t for t in trades if keyfn(t) == g]
            ns.append(len(gt))
            if not gt: continue
            net = np.array([t["r"]-COST for t in gt])
            means.append(net.mean()); meds.append(np.median(net)); wins.append((net > 0).mean())
            for cost, acc in [(0.0025, terms25), (COST, terms), (0.01, terms100)]:
                acc.append(float(np.prod([1+t["f"]*(t["r"]-cost) for t in gt])))
            fac = np.array([1+t["f"]*(t["r"]-COST) for t in gt])
            curve = np.cumprod(fac); mdds.append(float((curve/np.maximum.accumulate(curve)-1).min()))
            wret = np.zeros(NW); seen = np.zeros(NW, bool)
            for t, f_ in zip(gt, fac):
                w = day_wk[min(t["ex"], e0)]
                if w >= 0:
                    wret[w] = (1+wret[w])*f_-1 if seen[w] else f_-1; seen[w] = True
            actw.append(int(seen.sum()))
            if wret.std(ddof=1) > 0:
                wts.append(float(stats.ttest_1samp(wret, 0).statistic))
        def med(x): return float(np.median(x)) if x else float("nan")
        out[g] = dict(n=med(ns), mean=med(means), med=med(meds), win=med(wins),
                      term=med(terms), p10=float(np.percentile(terms,10)) if terms else float("nan"),
                      p90=float(np.percentile(terms,90)) if terms else float("nan"),
                      term25=med(terms25), term100=med(terms100), wt=med(wts),
                      actw=med(actw), mdd=med(mdds))
        o = out[g]
        print(f"GROUP leg={leg} g={g} n_med={o['n']:.0f} mean_net={o['mean']:+.4f} med_net={o['med']:+.4f} "
              f"win={o['win']:.4f} term25={o['term25']:.4f} term={o['term']:.4f} p10={o['p10']:.4f} p90={o['p90']:.4f} "
              f"term100={o['term100']:.4f} mdd={o['mdd']:.4f} weekt={o['wt']:+.3f} active_weeks_med={o['actw']:.0f}")
    return out

def kruskal(trades_by_seed, keyfn, groups):
    Hs, ps = [], []
    for trades in trades_by_seed:
        arrs = [np.array([t["r"]-COST for t in trades if keyfn(t) == g]) for g in groups]
        arrs = [a for a in arrs if len(a) >= 3]
        if len(arrs) >= 2:
            h, p = stats.kruskal(*arrs); Hs.append(h); ps.append(p)
    return float(np.median(Hs)), float(np.median(ps))

month = lambda t: int(days[t["en"]][5:7])
wday = lambda t: datetime.date.fromisoformat(days[t["en"]]).weekday()  # Mon=0
legs = [("cold62", cold["trades"]), ("W4", w4tr)]
allres = {}
for leg, tb in legs:
    print(f"--- {leg} by ENTRY MONTH ---")
    allres[(leg, "month")] = group_stats(leg+"-month", tb, month, list(range(1, 13)))
    print(f"--- {leg} by ENTRY WEEKDAY (0=Mon..4=Fri) ---")
    allres[(leg, "wday")] = group_stats(leg+"-wday", tb, wday, list(range(5)))
    for name, fn, gs in [("month", month, list(range(1,13))), ("wday", wday, list(range(5)))]:
        h, p = kruskal(tb, fn, gs)
        print(f"KRUSKAL leg={leg} dim={name} H_med={h:.3f} p_med={p:.4f} (per-seed, seeds overlap not independent)")

# overall per leg (for P2 header)
for leg, tb in legs:
    o = group_stats(leg+"-ALL", tb, lambda t: 0, [0])[0]
    print(f"OVERALL leg={leg} n_med={o['n']:.0f} mean_net={o['mean']:+.4f} med_net={o['med']:+.4f} win={o['win']:.4f} "
          f"term25={o['term25']:.4f} term={o['term']:.4f} p10={o['p10']:.4f} p90={o['p90']:.4f} term100={o['term100']:.4f} "
          f"mdd={o['mdd']:.4f} weekt={o['wt']:+.3f} active_weeks_med={o['actw']:.0f}")

# Bonferroni: 17 cells x 2 legs = 34
alpha_b = 0.05/34
tcrit = float(stats.t.ppf(1-alpha_b/2, NW-1))
print(f"BONFERRONI cells=34 alpha_per_cell={alpha_b:.5f} |week_t|_crit(df={NW-1})={tcrit:.3f} uncorrected_crit={float(stats.t.ppf(0.975, NW-1)):.3f}")
hits = []
for (leg, dim), res in allres.items():
    for g, o in res.items():
        p = float(2*stats.t.sf(abs(o["wt"]), NW-1)) if np.isfinite(o["wt"]) else float("nan")
        flag = "BONF_HIT" if abs(o["wt"]) >= tcrit else ("uncorr_sig" if abs(o["wt"]) >= float(stats.t.ppf(0.975, NW-1)) else "")
        if flag: hits.append((leg, dim, g, o["wt"], p, flag))
        print(f"BONF leg={leg} dim={dim} g={g} weekt={o['wt']:+.3f} p_approx={p:.5f} {flag}")
print(f"BONF_HITS {hits}")
# spreads
for (leg, dim), res in allres.items():
    means = {g: o["mean"] for g, o in res.items()}
    best = max(means, key=means.get); worst = min(means, key=means.get)
    print(f"SPREAD leg={leg} dim={dim} best_g={best} mean={means[best]:+.4f} worst_g={worst} mean={means[worst]:+.4f} spread={means[best]-means[worst]:.4f}")
print("DONE")

# P2 extras: segment/yearly terminals by ENTRY year, weekly t vs EQW, pseudo-OOS
eqw_wret = np.zeros(NW); seen = np.zeros(NW, bool)
for off in range(e0-s0+1):
    w = day_wk[s0+off]
    eqw_wret[w] = (1+eqw_wret[w])*(1+mret[s0+off])-1 if seen[w] else mret[s0+off]; seen[w] = True
for leg, tb in legs:
    def term_of(trades):
        return float(np.prod([1+t["f"]*(t["r"]-COST) for t in trades])) if trades else 1.0
    for lab, yrs in [("2021-23", (2021,2022,2023)), ("2024-26", (2024,2025,2026))]:
        vals = [term_of([t for t in tr if int(days[t["en"]][:4]) in yrs]) for tr in tb]
        print(f"SEG leg={leg} seg={lab} term_med={np.median(vals):.4f}")
    yv = {}
    for y in range(2021, 2027):
        vals = [term_of([t for t in tr if int(days[t["en"]][:4]) == y]) for tr in tb]
        yv[y] = vals; print(f"YEAR leg={leg} y={y} term_med={np.median(vals):.4f}")
    prod = np.ones(30)
    for y in range(2023, 2027): prod = prod*np.array(yv[y])
    print(f"ROLL leg={leg} pseudoOOS2023-26 med={np.median(prod):.4f} p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f}")
    ts, ts0 = [], []
    for trades in tb:
        wret = np.zeros(NW); sn = np.zeros(NW, bool)
        for t in trades:
            f_ = 1+t["f"]*(t["r"]-COST); w = day_wk[min(t["ex"], e0)]
            wret[w] = (1+wret[w])*f_-1 if sn[w] else f_-1; sn[w] = True
        ts.append(float(stats.ttest_rel(wret, eqw_wret).statistic))
        ts0.append(float(stats.ttest_1samp(wret, 0).statistic))
    print(f"WEEKT leg={leg} vsEQW_t_med={np.median(ts):+.3f} vs0_t_med={np.median(ts0):+.3f}")
print("DONE2")

