#!/usr/bin/env python3
"""HELPER_TODO #89 stress test: extreme windows for 62 cold-final + W4.

Pre-declared (before running):
 Mechanism: cold = neglected deep-drawdown main-board names (amt20 bottom20%,
  off60 bottom20%, r20 top40%) + EW>MA20 gate, K=8, hold10, lag1 T+1 close buy;
  money from impatient/forced sellers, repair when liquidity returns. Failure:
  liquidity crunch / small-cap crash where neglect = fundamental rot and gate
  lags. W4 = prior-day limit-up (none in prior 2d), rp60<=0.5, next open in
  [96%,97%] of prev close buy, exit next close (hold1); money from panic
  open sellers over-discounting a low-position first board. Failure: bear
  regime where limit-up is distribution, low open = continuation, thin edge
  eaten by cost/slippage.
 Windows (entry windows, fixed before running; exits may spill <=hold days,
  cold forced-marked at window end):
  2018 (2018-01-02..2018-12-31), 2019, 2020, 2018-2020 combined,
  2024early (2024-01-02..2024-02-29, microcap crash+rebound),
  2024Q1ext (2024-01-02..2024-03-31 sensitivity), replication 2021-2026,
  segments 2021-23 / 2024-26. 2015/2016: no local data; baostock probe
  2026-12-11 login connection-reset (10002007) -> 未核实, no retry/bypass.
 Data: cache_full5_9y.npz + bs_aligned_9y.npz (2018-01-02..2026-12-08,
  2167x3446, same syms as v2). Caveats: universe is the 3446-name panel
  (names delisted before panel construction may be absent in 2018-20 ->
  survivorship bias direction optimistic, magnitude 未核实); cold nhist>=120
  counted from 2018-01-02 so 2018 effective start is truncated (printed);
  W4 rp60 needs 60d. Earnings-loss filter not in backtest (same as 62).
 Costs 0.25/0.5/1% roundtrip per trade. 30 seeds both. Benchmark main-board
  EW daily (no cost) + same-shape random control. Weekly t vs EW.
 Variants (counted): cold gate-off / hold5 / hold20; W4 rp60 0.4/0.6 /
  hold2 / hold3 -- on 2018-2020 and 2024early only.
"""
import json, os, datetime as dt, math
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_9y.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA 9y: T={T} N={N} days {days[0]}..{days[-1]}")
print("BAOSTOCK_PROBE 2026-12-11: pip install ok (0.9.4, /tmp), login error_code=10002007 "
      "connection reset by peer, 0 rows for sh.600000 2015-2016; stopped, no retry/bypass; 2015/2016=未核实")
for y in range(2018, 2027):
    idx = [i for i, x in enumerate(days) if x[:4] == str(y)]
    tr = np.isfinite(C[idx]) & (np.nan_to_num(V[idx]) > 0)
    print(f"COVERAGE {y}: {days[idx[0]]}..{days[idx[-1]]} ndays={len(idx)} traded_per_day_med={int(np.median(tr.sum(1)))} ever_traded={int(tr.any(0).sum())}")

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
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
code6 = [x[-6:] for x in syms]

def widx(start, end):
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    return s0, e0

# ---------------- cold engine (74/62-deep verbatim shape) ----------------
def cold_run(mask_=None, K=8, Hd=10, gate=True, costs=(0.0025,0.005,0.01),
             start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=False):
    mask_ = mask if mask_ is None else mask_
    s0, e0 = widx(start, end)
    cands = {}
    for t in range(s0, e0):
        if gate and not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + (r - np.array(costs)))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r)))
                    hold[j] = -1
            if t < e0 and t in cands:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(1 + (P[t, hold[j]]/P[ent[j], hold[j]]-1))
            eq[t-s0] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq)
        if collect: trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, s=s0, e=e0, trades=trades,
               cand_days=len(cands), cand_per_day=float(np.mean([len(v) for v in cands.values()])) if cands else 0.0,
               first_cand=days[min(cands)] if cands else None,
               gate_share=float(np.mean(above[s0:e0+1])))
    if curve: out["curves"] = np.array(curves)
    return out

# ---------------- W4 engine (117 engine.py logic, embedded) ----------------
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
def w4_signals(rp_thr, s0, e0, lo=0.96, hi=0.97):
    sig = {}; pool = {}
    for t in range(max(s0, 2), e0):
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                        & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= rp_thr))[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= lo) & (op <= hi)]
            if len(keep): sig[t] = [int(i) for i in keep]
        U = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]
        pool[t] = [int(i) for i in U]
    return sig, pool
def w4_exit(en, i, hold):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_frac(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_run(sig, hold, cost, s0, e0, seed0=0):
    runs = []
    for sd in range(seed0, seed0+30):
        rng = np.random.default_rng(sd); tl = []; free = s0
        for en in sorted(sig):
            if en < s0 or en >= e0 or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = w4_exit(en, i, hold)
            if x is None or x <= en: continue
            tl.append(dict(en=en, ex=x, i=int(i))); free = x+1
        taken = []; free2 = s0
        for tr in tl:
            en, x, i = tr["en"], tr["ex"], tr["i"]
            if en < free2: continue
            f = lot_frac(O[en, i])
            if f <= 0: continue
            taken.append(dict(seed=sd, en=en, ex=x, i=int(i), r=float(C[x, i]/O[en, i]-1), f=float(f)))
            free2 = x+1
        eq = 1.0; peak = 1.0; mdd = 0.0
        for tr in taken:
            eq *= 1+tr["f"]*(tr["r"]-cost); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
        runs.append(dict(seed=sd, terminal=float(eq), mdd=float(mdd), trades=taken))
    return runs

def bench(start, end):
    s0, e0 = widx(start, end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    return dict(fin=round(float(lv[-1]),4), mdd=round(float((lv/pk-1).min()),4), ndays=e0-s0+1)
def weekly_from_curve(vals, s0, e0):
    dd = days[s0:e0+1]; lr = np.diff(np.log(np.maximum(vals, 1e-12))); wk = {}
    for i, dstr in enumerate(dd[1:]):
        k = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+lr[i]
    return wk
def weekly_t_curve(o, ci=1):
    cur = np.median(o["curves"][:, :, ci], axis=0)
    A = weekly_from_curve(cur, o["s"], o["e"])
    wk = {}; dd = days[o["s"]:o["e"]+1]
    for i, dstr in enumerate(dd[1:]):
        k = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+mret[o["s"]+1+i]
    ks = sorted(set(A) & set(wk)); diff = np.array([A[k]-wk[k] for k in ks])
    if len(diff) < 3 or diff.std(ddof=1) == 0: return dict(n_weeks=len(ks), t=None)
    t, p = stats.ttest_1samp(diff, 0)
    return dict(n_weeks=len(ks), mean_wk_excess=round(float(diff.mean()),5), t=round(float(t),3), p=round(float(p),4))
def weekly_t_w4(runs, cost, s0, e0):
    terms = np.array([r["terminal"] for r in runs])
    med = runs[int(np.argsort(terms)[len(terms)//2])]
    A = {}
    for tr in med["trades"]:
        k = dt.date.fromisoformat(days[tr["en"]]).isocalendar()[:2]
        A[k] = A.get(k, 0.0)+math.log(max(1e-12, 1+tr["f"]*(tr["r"]-cost)))
    wk = {}
    for t in range(s0+1, e0+1):
        k = dt.date.fromisoformat(days[t]).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+math.log1p(mret[t])
    ks = sorted(set(A) & set(wk)); diff = np.array([A[k]-wk[k] for k in ks])
    if len(diff) < 3 or diff.std(ddof=1) == 0: return dict(n_weeks=len(ks), t=None, median_seed=med["seed"])
    t, p = stats.ttest_1samp(diff, 0)
    return dict(n_weeks=len(ks), mean_wk_excess=round(float(diff.mean()),5), t=round(float(t),3),
                p=round(float(p),4), median_seed=med["seed"])

WINDOWS = [("2015", None, None), ("2016", None, None),
           ("2018", "2018-01-02", "2018-12-31"), ("2019", "2019-01-01", "2019-12-31"),
           ("2020", "2020-01-01", "2020-12-31"), ("2018-2020", "2018-01-02", "2020-12-31"),
           ("2024early_JanFeb", "2024-01-02", "2024-02-29"),
           ("2024Q1ext", "2024-01-02", "2024-03-31"),
           ("2021-2026_repl", "2021-01-04", "2026-11-30"),
           ("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")]
RES = {}; rows = []
cold_trades_all = []; w4_trades_all = []
for name, st, en in WINDOWS:
    if st is None:
        print(f"WINDOW {name}: NO_DATA 未核实 (local panel starts 2018-01-02; baostock login reset, see probe)")
        RES[name] = dict(status="no_data_未核实"); continue
    b = bench(st, en)
    o = cold_run(start=st, end=en, curve=True, collect=True)
    rc = cold_run(mask_=elig, start=st, end=en)
    cs = {}
    for ci, c in enumerate((0.0025, 0.005, 0.01)):
        f = o["fin"][:, ci]
        cs[str(c)] = dict(med=round(float(np.median(f)),4), p10=round(float(np.percentile(f,10)),4),
                          p90=round(float(np.percentile(f,90)),4), mdd_med=round(float(np.median(o["mdd"][:,ci])),4))
    tr = pd.DataFrame(o["trades"])
    cold_rec = dict(costs=cs, ntr_med=int(np.median(o["ntr"])), cand_days=o["cand_days"],
                    cand_per_day=round(o["cand_per_day"],2), first_cand=o["first_cand"],
                    gate_share=round(o["gate_share"],4), weekly_t_vs_ew=weekly_t_curve(o),
                    random_med_005=round(float(np.median(rc["fin"][:,1])),4),
                    trade_mean_net005=round(float((tr.r-0.005).mean()),5) if len(tr) else None,
                    trade_win_net005=round(float(((tr.r-0.005)>0).mean()),4) if len(tr) else None)
    if name in ("2018-2020", "2024early_JanFeb", "2018"):
        tt = tr.copy(); tt["window"] = name
        tt["entry_day"] = [days[t] for t in tt.ent]; tt["exit_day"] = [days[t] for t in tt.ex]
        tt["code"] = [code6[i] for i in tt.i]
        cold_trades_all.append(tt[["window","seed","entry_day","exit_day","code","r"]])
    s0, e0 = widx(st, en)
    sig, pool = w4_signals(0.5, s0, e0)
    nsig = sum(len(v) for v in sig.values())
    ws = {}
    for c in (0.0025, 0.005, 0.01):
        runs = w4_run(sig, 1, c, s0, e0)
        terms = np.array([r["terminal"] for r in runs])
        ws[str(c)] = dict(med=round(float(np.median(terms)),4), p10=round(float(np.percentile(terms,10)),4),
                          p90=round(float(np.percentile(terms,90)),4),
                          mdd_med=round(float(np.median([r["mdd"] for r in runs])),4),
                          ntr_med=int(np.median([len(r["trades"]) for r in runs])))
        if c == 0.005:
            w4_wt = weekly_t_w4(runs, c, s0, e0)
            med_run = runs[int(np.argsort(terms)[len(terms)//2])]
            alltr = [t for r in runs for t in r["trades"]]
            w4_mean = round(float(np.mean([t["r"]-0.005 for t in alltr])),5) if alltr else None
            w4_win = round(float(np.mean([(t["r"]-0.005)>0 for t in alltr])),4) if alltr else None
            if name in ("2018-2020", "2024early_JanFeb", "2018"):
                for t in med_run["trades"]:
                    w4_trades_all.append(dict(window=name, seed=t["seed"], entry_day=days[t["en"]],
                                              exit_day=days[t["ex"]], code=code6[t["i"]], r=t["r"], f=t["f"]))
    rruns = w4_run({t: pool[t] for t in sig}, 1, 0.005, s0, e0, seed0=1000)
    w4_rec = dict(costs=ws, signal_days=len(sig), signals=nsig, weekly_t_vs_ew=w4_wt,
                  random_med_005=round(float(np.median([r["terminal"] for r in rruns])),4),
                  trade_mean_net005=w4_mean, trade_win_net005=w4_win)
    RES[name] = dict(window=[st, en], bench_ew=b, cold62=cold_rec, w4=w4_rec)
    print(f"WINDOW {name} {st}..{en} benchEW={b}")
    print(f"  COLD62 costs={cs} ntr_med={cold_rec['ntr_med']} cand_days={o['cand_days']} cand/day={cold_rec['cand_per_day']} "
          f"first_cand={o['first_cand']} gate_share={cold_rec['gate_share']} weekly_t={cold_rec['weekly_t_vs_ew']} "
          f"random005={cold_rec['random_med_005']} trade_mean_net005={cold_rec['trade_mean_net005']} win={cold_rec['trade_win_net005']}")
    print(f"  W4 costs={ws} sig_days={len(sig)} signals={nsig} weekly_t={w4_wt} random005={w4_rec['random_med_005']} "
          f"trade_mean_net005={w4_mean} win={w4_win}", flush=True)
    rows.append(dict(window=name, start=st, end=en, bench_fin=b["fin"], bench_mdd=b["mdd"],
                     cold_med_0025=cs["0.0025"]["med"], cold_med_005=cs["0.005"]["med"], cold_med_01=cs["0.01"]["med"],
                     cold_p10_005=cs["0.005"]["p10"], cold_mdd_005=cs["0.005"]["mdd_med"], cold_ntr=cold_rec["ntr_med"],
                     cold_wt=cold_rec["weekly_t_vs_ew"].get("t"), cold_random005=cold_rec["random_med_005"],
                     w4_med_0025=ws["0.0025"]["med"], w4_med_005=ws["0.005"]["med"], w4_med_01=ws["0.01"]["med"],
                     w4_p10_005=ws["0.005"]["p10"], w4_mdd_005=ws["0.005"]["mdd_med"], w4_ntr=ws["0.005"]["ntr_med"],
                     w4_signals=nsig, w4_wt=w4_wt.get("t"), w4_random005=w4_rec["random_med_005"]))

# variants + breakeven + concentration on key stress windows
for name, st, en in [("2018-2020","2018-01-02","2020-12-31"), ("2024early_JanFeb","2024-01-02","2024-02-29")]:
    for tag, kw in [("cold_gate_off", dict(gate=False)), ("cold_hold5", dict(Hd=5)), ("cold_hold20", dict(Hd=20))]:
        o = cold_run(start=st, end=en, **kw)
        print(f"VARIANT {name} {tag}: med005={np.median(o['fin'][:,1]):.4f} p10={np.percentile(o['fin'][:,1],10):.4f} "
              f"mdd_med={np.median(o['mdd'][:,1]):.4f} ntr_med={int(np.median(o['ntr']))}")
    s0, e0 = widx(st, en)
    for tag, rp, hold in [("w4_rp04",0.4,1), ("w4_rp06",0.6,1), ("w4_hold2",0.5,2), ("w4_hold3",0.5,3)]:
        sig, _ = w4_signals(rp, s0, e0)
        runs = w4_run(sig, hold, 0.005, s0, e0)
        terms = np.array([r["terminal"] for r in runs])
        print(f"VARIANT {name} {tag}: med005={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
              f"mdd_med={np.median([r['mdd'] for r in runs]):.4f} signals={sum(len(v) for v in sig.values())} "
              f"ntr_med={int(np.median([len(r['trades']) for r in runs]))}")
    grid = tuple(round(0.001*i,4) for i in range(0,31))
    o = cold_run(start=st, end=en, costs=grid)
    vals = np.array([np.median(o["fin"][:,ci]) for ci in range(len(grid))])
    be = None
    for i in range(len(grid)-1):
        if (vals[i]-1)*(vals[i+1]-1) <= 0 and vals[i] != vals[i+1]:
            be = round(float(grid[i]+(1-vals[i])*(grid[i+1]-grid[i])/(vals[i+1]-vals[i])),4); break
    print(f"BREAKEVEN {name} cold62 med=1 at cost {be} (grid med@0={vals[0]:.4f} @0.5%={vals[5]:.4f} @1%={vals[10]:.4f})")
    sig, _ = w4_signals(0.5, s0, e0)
    wvals = []
    for c in grid[::2]:
        runs = w4_run(sig, 1, c, s0, e0)
        wvals.append(float(np.median([r["terminal"] for r in runs])))
    be2 = None; g2 = grid[::2]
    for i in range(len(g2)-1):
        if (wvals[i]-1)*(wvals[i+1]-1) <= 0 and wvals[i] != wvals[i+1]:
            be2 = round(float(g2[i]+(1-wvals[i])*(g2[i+1]-g2[i])/(wvals[i+1]-wvals[i])),4); break
    print(f"BREAKEVEN {name} W4 med=1 at cost {be2} (grid med@0={wvals[0]:.4f} @0.6%={wvals[3]:.4f} @1%={wvals[5]:.4f})")

# concentration 2018-2020 cold median curve
o = cold_run(start="2018-01-02", end="2020-12-31", curve=True)
cur = np.median(o["curves"][:, :, 1], axis=0); dd = days[o["s"]:o["e"]+1]
months = sorted(set(x[:7] for x in dd)); lm = {}; prev = 1.0
for mo in months:
    idx = [i for i, x in enumerate(dd) if x[:7] == mo]
    lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
print(f"CONCENTRATION cold62 2018-2020: total_log={tot:.4f} top3={[(a,round(b,4)) for a,b in top3]} "
      f"share={sum(b for _,b in top3)/tot if tot else float('nan'):.4f} worst_month={min(lm.items(), key=lambda kv: kv[1])} "
      f"pos_months={sum(1 for v in lm.values() if v>0)}/{len(months)}")

if cold_trades_all:
    ct = pd.concat(cold_trades_all)
    ct.to_csv(f"{OUT}/trades_cold62.csv", index=False)
    sub = ct[ct.window == "2018-2020"].drop_duplicates(["entry_day","code"])
    print(f"TRADES cold62 rows={len(ct)} 2018-2020 best10={sub.nlargest(10,'r')[['entry_day','code','r']].values.tolist()}")
    print(f"TRADES cold62 2018-2020 worst10={sub.nsmallest(10,'r')[['entry_day','code','r']].values.tolist()}")
if w4_trades_all:
    wt = pd.DataFrame(w4_trades_all); wt.to_csv(f"{OUT}/trades_w4_medianseed.csv", index=False)
    sub = wt[wt.window == "2018-2020"]
    print(f"TRADES w4 median-seed rows={len(wt)} 2018-2020 best10={sub.nlargest(10,'r')[['entry_day','code','r']].values.tolist()}")
    print(f"TRADES w4 2018-2020 worst10={sub.nsmallest(10,'r')[['entry_day','code','r']].values.tolist()}")
pd.DataFrame(rows).to_csv(f"{OUT}/summary.csv", index=False)
json.dump(RES, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("TRIALS: 2 strategies x 9 dated windows x 3 costs (same sims) + 7 variants x 2 windows + breakeven grids; "
      "no parameter search (62/W4 params inherited, prior ~15000-set search not re-run); windows pre-declared in docstring")
print("DONE")
