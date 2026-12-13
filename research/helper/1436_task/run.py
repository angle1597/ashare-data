#!/usr/bin/env python3
"""1436 PIT250 cap quintile three-leg registration vs full-window cap2.

Recompute 1408 (three frozen legs split by proxy-cap quintile) under the
1431 references instead of 1408's cap20 proxy:
  imp = V/(turn/100) on mask=main&traded&finite AMT&finite turn>0&V>0 (1421)
  cap2_pit[t]  = Cf[t] * median(imp[t-250..t-1]), min 60 finite (1431, PIT)
  cap2_full[t] = Cf[t] * median(imp, 2024-01-01..2026-12-08) (1431, LOOKAHEAD;
                 applied to 2021-23 too for the comparison, even more lookahead)
  cap20 (1408 original, for migration reference only) =
                 20d median of AMT/(turn/100) ending t (1408 convention)
Quintiles: signal day t-1, universe that day = main & traded & PIT non-ST &
Cf>=3 & finite measure>0 (1408 universe), rank quintile Q1..Q5.
Legs frozen as 1408/helper981: cold 8slot hold10, W4 open-band next-close,
panic 3slot hold10; candidate/signal restricted to quintile, pool-empty
slots idle. Window 2021-01-04..2026-12-11, 30 seeds (panic deterministic),
costs 0.25/0.5/1%. Composition (funnel) + migration vs cap20/full + curves.
Neither reference is ground truth: external float shares UNVERIFIED.
Registration only, no upgrade, no new parameters (N=250/min60 from 1431,
not swept). Paper only, no orders. Offline local npz only."""
import math, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
import numpy as np, pandas as pd
from run import Panel, mdd, stats, weekly_log, w4_events, panic_picks

ext = os.path.expanduser("~/workspace/helper942")
p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
turn = np.load(f"{ext}/turn_aligned_v3_ext.npz")["turn"].astype(float)
assert turn.shape == p.C.shape
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
ewr = ew[1:] / ew[:-1] - 1
print(f"ITEM1436 WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} PANEL {p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ewr[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ewr[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ewr[ret_yrs==y]):.4f}" for y in range(2021, 2027)))

# ---- measures (1431 definitions) ----
mask = p.main[None, :] & p.traded & np.isfinite(p.AMT) & np.isfinite(turn) & (turn > 0) & (p.V > 0)
imp = np.where(mask, p.V / (turn / 100.0), np.nan)
cap = np.where(mask, p.AMT / (turn / 100.0), np.nan)
sel = [i for i, d in enumerate(p.days) if "2024-01-01" <= d <= "2026-12-08"]
med_full = np.nanmedian(imp[sel], axis=0)
cap2_full = p.Cf * med_full[None, :]
imp_med_pit = pd.DataFrame(imp).rolling(250, min_periods=60).median().shift(1).values
cap2_pit = p.Cf * imp_med_pit
cap20 = pd.DataFrame(cap).rolling(20, min_periods=10).median().values
print(f"MEAS1436 med_full_finite_stocks={int(np.isfinite(med_full).sum())}/{p.N} "
      f"cap2_pit_finite_signal_window={int(np.isfinite(cap2_pit[a:b]).sum())} cap2_full_finite_signal_window={int(np.isfinite(cap2_full[a:b]).sum())} "
      f"of {(b-a)*p.N} external_float_shares=UNVERIFIED")

def quintiles(X):
    Q = np.full((p.T, p.N), -1, dtype=np.int8)
    for t in range(p.T):
        el = p.main & p.traded[t] & ~p.ISST[t] & (p.Cf[t] >= 3) & np.isfinite(X[t]) & (X[t] > 0)
        idx = np.where(el)[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(X[t, idx], kind="stable"), kind="stable")
        Q[t, idx] = np.minimum((o * 5) // len(idx), 4)
    return Q

QS = {"pit250": quintiles(cap2_pit), "full": quintiles(cap2_full), "cap20": quintiles(cap20)}
for name, Q in QS.items():
    print(f"QUINT1436 {name} coverage_signal_days={int((Q[a:b]>=0).any(1).sum())}/{b-a} "
          f"names_per_day_med={np.median((Q[a:b]>=0).sum(1)):.0f} "
          + " ".join(f"Q{q+1}_name_days={int((Q[a:b]==q).sum())}" for q in range(5)))

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return len(v), float('nan'), float('nan')
    return len(v), float(v.mean()), float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v))))

def summarize(tag, eqs, cost, ntr_med):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, _, _ = stats([mdd(e) for e in eqs])
    seg = [float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
           for m in (ret_yrs <= 2023, ret_yrs >= 2024)]
    yrs = [float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)]
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates); ts.append(tstat(lw.values)[2])
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        te.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
    roll = [float(np.prod(1 + r[(ret_yrs >= y) & (ret_yrs <= y+1)])) for y in range(2021, 2025)]
    print(f"CURVE1436 {tag} cost={cost:.3%} nseeds={len(eqs)} ntr_med={ntr_med:.0f} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={yrs[y-2021]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{y}-{y+1}={roll[y-2021]:.4f}" for y in range(2021, 2025)) + " roll_note=pseudoOOS_slices_no_refit")
    return tm

# ---- legs restricted by a quintile matrix (1408 runners verbatim, Q param) ----
def run_cold_q(cost, seed, q, Q):
    rng = np.random.default_rng(seed); K = 8
    capv = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; capv[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r))); hold[j] = -1
        if t < b and p.above[t-1]:
            base = p.maskA[t-1] if q < 0 else (p.maskA[t-1] & (Q[t-1] == q))
            cand = np.where(base & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
        v = capv.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = capv[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

by_all = w4_events(p, a, b)
def run_w4_q(cost, seed, q, Q):
    by = by_all if q < 0 else {en: [(i, op, x) for (i, op, x) in lst if Q[en-1, i] == q]
                               for en, lst in by_all.items()}
    by = {en: lst for en, lst in by.items() if lst}
    rng = np.random.default_rng(seed); capv = 1.0; eq = np.ones(b-a+1); trades = []
    cur = None; free_after = -1
    for t in range(a, b+1):
        if cur and t >= cur[2]:
            i, en, x, px, f = cur; r = p.Cf[x, i]/px-1; capv *= (1+f*(r-cost))
            trades.append((en, x, i, float(r))); free_after = x; cur = None
        if cur is None and t > free_after and t in by and t < b:
            lst = by[t]; i, op, x = lst[int(rng.choice(len(lst)))]
            px = p.O[t, i]; sh = int(10000//(px*100))*100; f = sh*px/10000 if sh > 0 else 0.0
            cur = (i, t, min(x, b), px, f)
        eq[t-a] = capv*(1+cur[4]*(p.Cf[t, cur[0]]/cur[3]-1)) if cur else capv
    if cur:
        i, en, x, px, f = cur; r = p.Cf[b, i]/px-1
        trades.append((en, b, i, float(r))); eq[-1] = capv*(1+f*(r-cost))
    return eq, trades

def run_panic_q(cost, q, Q):
    K = 3; capv = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i]/p.Cf[ent[j], i]-1; capv[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r))); hold[j] = -1
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                pool = [i for i in panic_picks(p, t-1)
                        if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                        and i not in {h for h in hold if h >= 0} and (q < 0 or Q[t-1, i] == q)]
                for j, i in zip(free, pool[:len(free)]):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10
        v = capv.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = capv[j]*p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

# ---- funnel / composition + migration ----
panic_days = [t for t in range(a, b) if p.nDN[t] >= 50]
panic_pool = [(t, i) for t in panic_days for i in panic_picks(p, t)[:30]]
for name, Q in QS.items():
    for q in range(5):
        print(f"FUNNEL1436 {name} Q{q+1} cold_cand_name_days={int((p.maskA[a:b] & (Q[a:b]==q)).sum())} "
              f"w4_signals={sum(1 for en,lst in by_all.items() for (i,op,x) in lst if Q[en-1,i]==q)} "
              f"panic_pool_top30={sum(1 for (t,i) in panic_pool if Q[t,i]==q)}")
    print(f"FUNNEL1436 {name} cold_cand_total={int(p.maskA[a:b].sum())} cold_cand_no_quintile={int((p.maskA[a:b] & (Q[a:b]<0)).sum())} "
          f"w4_signals_total={sum(len(v) for v in by_all.values())} w4_no_quintile={sum(1 for en,lst in by_all.items() for (i,op,x) in lst if Q[en-1,i]<0)} "
          f"panic_days={len(panic_days)} panic_pool_top30_total={len(panic_pool)} panic_pool_no_quintile={sum(1 for (t,i) in panic_pool if Q[t,i]<0)}")

def migration(tag, pairs):
    # pairs: list of (q_pit, q_full, q_cap20)
    arr = np.array(pairs, dtype=int)
    for (i1, i2, lab) in ((0, 1, "pit250_vs_full"), (0, 2, "pit250_vs_cap20"), (1, 2, "full_vs_cap20")):
        m = (arr[:, i1] >= 0) & (arr[:, i2] >= 0)
        d = np.abs(arr[m, i1] - arr[m, i2])
        print(f"MIG1436 {tag} {lab} n_both={int(m.sum())} n_total={len(arr)} same_rate={(d==0).mean():.6f} "
              f"diff1_rate={(d==1).mean():.6f} diff_ge2_rate={(d>=2).mean():.6f}")

cold_idx = np.argwhere(p.maskA[a:b])
migration("cold_cand", [(QS["pit250"][a+t, i], QS["full"][a+t, i], QS["cap20"][a+t, i]) for t, i in cold_idx])
migration("w4_signals", [(QS["pit250"][en-1, i], QS["full"][en-1, i], QS["cap20"][en-1, i])
                         for en, lst in by_all.items() for (i, op, x) in lst])
migration("panic_pool_top30", [(QS["pit250"][t, i], QS["full"][t, i], QS["cap20"][t, i]) for t, i in panic_pool])

# ---- curves: ALL baseline once + Q1..Q5 under pit250 and full ----
for leg, seeds in (("cold", range(30)), ("w4", range(30)), ("panic", [0])):
    for meas in ("pit250", "full"):
        Q = QS[meas]
        for q in range(5):
            tag = f"{leg}_{meas}_Q{q+1}"
            for cost in (0.0025, 0.005, 0.01):
                eqs, ntrs, pooled = [], [], []
                for sd in seeds:
                    if leg == "panic": eq, tr = run_panic_q(cost, q, Q)
                    elif leg == "cold": eq, tr = run_cold_q(cost, sd, q, Q)
                    else: eq, tr = run_w4_q(cost, sd, q, Q)
                    eqs.append(eq); ntrs.append(len(tr)); pooled += tr
                summarize(tag, eqs, cost, float(np.median(ntrs)))
                if cost == 0.005 and pooled:
                    r = np.array([t[3] for t in pooled]) - cost
                    wk = pd.DataFrame([(p.days[t[0]], t[3]-cost) for t in pooled], columns=['d', 'x'])
                    wk['week'] = pd.to_datetime(wk.d).dt.strftime("%G-W%V")
                    nw, muw, tw = tstat(wk.groupby('week').x.mean().values)
                    yrs = {y: float(np.mean([t[3]-cost for t in pooled if int(p.days[t[0]][:4]) == y]))
                           if any(int(p.days[t[0]][:4]) == y for t in pooled) else float('nan') for y in range(2021, 2027)}
                    seg1 = np.mean([t[3]-cost for t in pooled if int(p.days[t[0]][:4]) <= 2023])
                    seg2 = np.mean([t[3]-cost for t in pooled if int(p.days[t[0]][:4]) >= 2024])
                    print(f"EVENT1436 {tag} cost=0.500% n_seedpooled={len(pooled)} distinct_entry_stockdays={len({(t[0],t[2]) for t in pooled})} "
                          f"net_mean={r.mean():.4f} net_median={np.median(r):.4f} winrate={(r>0).mean():.4f} weekly_n={nw} weekly_t={tw:.2f} "
                          f"seg21-23_mean={seg1:.4f} seg24-26_mean={seg2:.4f} "
                          + " ".join(f"yr{y}_mean={yrs[y]:.4f}" for y in range(2021, 2027)))
    # ALL baseline (measure-independent, 1408 check)
    Q = QS["pit250"]
    for cost in (0.0025, 0.005, 0.01):
        eqs, ntrs = [], []
        for sd in seeds:
            if leg == "panic": eq, tr = run_panic_q(cost, -1, Q)
            elif leg == "cold": eq, tr = run_cold_q(cost, sd, -1, Q)
            else: eq, tr = run_w4_q(cost, sd, -1, Q)
            eqs.append(eq); ntrs.append(len(tr))
        summarize(f"{leg}_ALL", eqs, cost, float(np.median(ntrs)))

print("TRIALS1436 trials=1_registration; 30_quintile_cells_descriptive(3legs x 5Q x 2measures)+3_baselines; N=250/min60 from 1431 not swept; 0 parameters searched/selected")
print("NOTE1436 cap2_full is LOOKAHEAD (2024-26 median imp applied all years); cap2_pit250 PIT only; neither is ground truth, external float shares UNVERIFIED; "
      "amt/turn NaN 2026-12-09..11, isST placeholder unverified; restricted baskets idle when quintile pool empty; "
      "registration only, 1408 not upgraded; paper only, no orders")
print("DONE1436")
