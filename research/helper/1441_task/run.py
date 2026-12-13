#!/usr/bin/env python3
"""1441 PIT250 quintile yearly composition registration (vs 1436 full period).

Extends 1436 (itself 1408 three frozen legs x 1431 PIT250 cap quintiles)
by calendar year only; no new parameters, no selection, no upgrade:
  imp = V/(turn/100) on mask=main&traded&finite AMT&finite turn>0&V>0 (1421)
  cap2_pit[t] = Cf[t] * median(imp[t-250..t-1]), min 60 finite (1431, PIT)
Quintiles: signal day t-1, universe that day = main & traded & PIT non-ST &
Cf>=3 & finite cap2_pit>0 (1408/1436 universe), rank quintile Q1..Q5.
Legs frozen as 1408/helper981/1436: cold 8slot hold10 (t close), W4
open-band next-close, panic 3slot hold10 (next close); candidate/signal
restricted to quintile, pool-empty slots idle. Window 2021-01-04..2026-12-11
(2026 is partial, to 12-11), 30 seeds (panic deterministic), costs
0.25/0.5/1%. Yearly split: funnel counts by SIGNAL-date year (cold maskA
day, W4 entry-1, panic day); trade counts/net means (@0.5%) by ENTRY year,
pooled over seeds (pooled trades across seeds are NOT independent; distinct
entry-stock-days also printed). Yearly sums and full-period terminals are
checked against 1436 printed values. External float shares UNVERIFIED.
Registration only, paper only, no orders. Offline local npz only."""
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
YEARS = list(range(2021, 2027))
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
ewr = ew[1:] / ew[:-1] - 1
print(f"ITEM1441 WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} PANEL {p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} yr2026_partial_to=2026-12-11")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ewr[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ewr[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ewr[ret_yrs==y]):.4f}" for y in YEARS))

# ---- PIT250 measure + quintiles (1431/1436 verbatim) ----
mask = p.main[None, :] & p.traded & np.isfinite(p.AMT) & np.isfinite(turn) & (turn > 0) & (p.V > 0)
imp = np.where(mask, p.V / (turn / 100.0), np.nan)
cap2_pit = p.Cf * pd.DataFrame(imp).rolling(250, min_periods=60).median().shift(1).values
print(f"MEAS1441 cap2_pit_finite_signal_window={int(np.isfinite(cap2_pit[a:b]).sum())} of {(b-a)*p.N} external_float_shares=UNVERIFIED")
Q = np.full((p.T, p.N), -1, dtype=np.int8)
for t in range(p.T):
    el = p.main & p.traded[t] & ~p.ISST[t] & (p.Cf[t] >= 3) & np.isfinite(cap2_pit[t]) & (cap2_pit[t] > 0)
    idx = np.where(el)[0]
    if len(idx) < 300: continue
    o = np.argsort(np.argsort(cap2_pit[t, idx], kind="stable"), kind="stable")
    Q[t, idx] = np.minimum((o * 5) // len(idx), 4)
print(f"QUINT1441 pit250 coverage_signal_days={int((Q[a:b]>=0).any(1).sum())}/{b-a} "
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
    yrs = [float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in YEARS]
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates); ts.append(tstat(lw.values)[2])
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        te.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
    roll = [float(np.prod(1 + r[(ret_yrs >= y) & (ret_yrs <= y+1)])) for y in range(2021, 2025)]
    print(f"CURVE1441 {tag} cost={cost:.3%} nseeds={len(eqs)} ntr_med={ntr_med:.0f} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={yrs[y-2021]:.4f}" for y in YEARS)
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{y}-{y+1}={roll[y-2021]:.4f}" for y in range(2021, 2025)) + " roll_note=pseudoOOS_slices_no_refit")
    return tm

# ---- legs restricted by quintile (1436 runners verbatim) ----
def run_cold_q(cost, seed, q):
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
def run_w4_q(cost, seed, q):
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

def run_panic_q(cost, q):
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

# ---- funnel by signal-date year + check vs 1436 full-period ----
panic_days = [t for t in range(a, b) if p.nDN[t] >= 50]
panic_pool = [(t, i) for t in panic_days for i in panic_picks(p, t)[:30]]
sig_yrs = np.array([int(d[:4]) for d in p.days])
funnel = {}  # (leg, q) -> {year: n}; q=-1 = no quintile
for leg in ("cold", "w4", "panic"):
    for q in range(-1, 5):
        funnel[(leg, q)] = {y: 0 for y in YEARS}
for t in range(a, b):
    y = sig_yrs[t]
    if y not in YEARS: continue
    row = Q[t][p.maskA[t]]
    for q in range(5): funnel[("cold", q)][y] += int((row == q).sum())
    funnel[("cold", -1)][y] += int((row < 0).sum())
for en, lst in by_all.items():
    y = sig_yrs[en-1]
    for (i, op, x) in lst: funnel[("w4", int(Q[en-1, i]))][y] += 1
for (t, i) in panic_pool:
    funnel[("panic", int(Q[t, i]))][sig_yrs[t]] += 1
panic_days_yr = {y: sum(1 for t in panic_days if sig_yrs[t] == y) for y in YEARS}
for y in YEARS:
    for leg in ("cold", "w4", "panic"):
        tot = sum(funnel[(leg, q)][y] for q in range(-1, 5))
        cls = tot - funnel[(leg, -1)][y]
        print(f"FUNNEL_YR1441 yr{y} {leg} total={tot} no_quintile={funnel[(leg,-1)][y]} "
              + " ".join(f"Q{q+1}={funnel[(leg,q)][y]}({(funnel[(leg,q)][y]/cls if cls else float('nan')):.4f})" for q in range(5))
              + (f" panic_days={panic_days_yr[y]}" if leg == "panic" else ""))
EXP_FUNNEL = {"cold": [6204, 1706, 435, 100, 1], "w4": [60, 68, 49, 41, 30],
              "panic": [633, 651, 506, 357, 135]}
EXP_NOQ = {"cold": 0, "w4": 7, "panic": 88}
for leg in ("cold", "w4", "panic"):
    for q in range(5):
        s = sum(funnel[(leg, q)].values())
        print(f"FUNNEL1441 {leg} Q{q+1} yearly_sum={s} exp1436={EXP_FUNNEL[leg][q]} match={int(s==EXP_FUNNEL[leg][q])} "
              + " ".join(f"yr{y}={funnel[(leg,q)][y]}" for y in YEARS))
    s = sum(funnel[(leg, -1)].values())
    print(f"FUNNEL1441 {leg} no_quintile yearly_sum={s} exp1436={EXP_NOQ[leg]} match={int(s==EXP_NOQ[leg])} "
          + " ".join(f"yr{y}={funnel[(leg,-1)][y]}" for y in YEARS))

# ---- curves (PIT Q1..Q5 + ALL) + event yearly @0.5% ----
EXP_TERM05 = {("cold", 0): 2.0990, ("cold", 1): 1.5240, ("cold", 2): 1.0024, ("cold", 3): 0.9994, ("cold", 4): 1.0160,
              ("w4", 0): 0.8040, ("w4", 1): 0.9660, ("w4", 2): 1.9846, ("w4", 3): 2.5683, ("w4", 4): 0.8729,
              ("panic", 0): 1.9422, ("panic", 1): 1.8956, ("panic", 2): 2.4272, ("panic", 3): 1.4163, ("panic", 4): 1.2184,
              ("cold", -1): 1.9978, ("w4", -1): 3.4146, ("panic", -1): 2.2082}
for leg, seeds in (("cold", range(30)), ("w4", range(30)), ("panic", [0])):
    pooled_by_q = {}
    for q in list(range(5)) + [-1]:
        tag = f"{leg}_pit250_Q{q+1}" if q >= 0 else f"{leg}_ALL"
        for cost in (0.0025, 0.005, 0.01):
            eqs, ntrs, pooled = [], [], []
            for sd in seeds:
                if leg == "panic": eq, tr = run_panic_q(cost, q)
                elif leg == "cold": eq, tr = run_cold_q(cost, sd, q)
                else: eq, tr = run_w4_q(cost, sd, q)
                eqs.append(eq); ntrs.append(len(tr)); pooled += tr
            tm = summarize(tag, eqs, cost, float(np.median(ntrs)))
            if cost == 0.005:
                print(f"CHECK1436 {tag} term05={tm:.4f} exp1436={EXP_TERM05[(leg,q)]:.4f} diff={tm-EXP_TERM05[(leg,q)]:+.4f}")
                if q >= 0: pooled_by_q[q] = pooled
                if pooled:
                    r = np.array([t[3] for t in pooled]) - cost
                    wk = pd.DataFrame([(p.days[t[0]], t[3]-cost) for t in pooled], columns=['d', 'x'])
                    wk['week'] = pd.to_datetime(wk.d).dt.strftime("%G-W%V")
                    nw, muw, tw = tstat(wk.groupby('week').x.mean().values)
                    print(f"EVENT1441 {tag} cost=0.500% n_seedpooled={len(pooled)} distinct_entry_stockdays={len({(t[0],t[2]) for t in pooled})} "
                          f"net_mean={r.mean():.4f} net_median={np.median(r):.4f} winrate={(r>0).mean():.4f} weekly_n={nw} weekly_t={tw:.2f}")
    # yearly event composition for this leg (entry year, @0.5%, seed-pooled)
    leg_yr_tot = {y: sum(1 for q in range(5) for t in pooled_by_q[q] if sig_yrs[t[0]] == y) for y in YEARS}
    for q in range(5):
        pooled = pooled_by_q[q]
        for y in YEARS:
            sub = [t for t in pooled if sig_yrs[t[0]] == y]
            r = np.array([t[3] - 0.005 for t in sub])
            print(f"EVENT_YR1441 {leg}_pit250_Q{q+1} yr{y} n_pooled={len(sub)} distinct={len({(t[0],t[2]) for t in sub})} "
                  f"share_of_Q={(len(sub)/len(pooled) if pooled else float('nan')):.4f} "
                  f"share_of_legyr_Qsum={(len(sub)/leg_yr_tot[y] if leg_yr_tot[y] else float('nan')):.4f} "
                  f"net_mean={(r.mean() if len(r) else float('nan')):.4f} net_median={(np.median(r) if len(r) else float('nan')):.4f} "
                  f"winrate={((r>0).mean() if len(r) else float('nan')):.4f}")
        yr_n = {y: sum(1 for t in pooled if sig_yrs[t[0]] == y) for y in YEARS}
        yr_mu = {y: (np.mean([t[3]-0.005 for t in pooled if sig_yrs[t[0]] == y]) if yr_n[y] else float('nan')) for y in YEARS}
        fn = funnel[(leg, q)]; ftot = sum(fn.values())
        ymax_f = max(YEARS, key=lambda y: fn[y]); ymax_t = max(YEARS, key=lambda y: yr_n[y])
        r_all = np.array([t[3] - 0.005 for t in pooled])
        print(f"SUMMARY1441 {leg}_pit250_Q{q+1} funnel_total={ftot} funnel_max_yr={ymax_f} funnel_max_share={(fn[ymax_f]/ftot if ftot else float('nan')):.4f} "
              f"trades_pooled={len(pooled)} trades_max_yr={ymax_t} trades_max_share={(yr_n[ymax_t]/len(pooled) if pooled else float('nan')):.4f} "
              f"net_mean_full={(r_all.mean() if len(r_all) else float('nan')):.4f} "
              f"pos_netmean_years={sum(1 for y in YEARS if yr_n[y] and yr_mu[y] > 0)}/{sum(1 for y in YEARS if yr_n[y])} "
              f"zero_trade_years={','.join(str(y) for y in YEARS if not yr_n[y]) or 'none'} "
              + " ".join(f"yr{y}_n={yr_n[y]}" for y in YEARS) + " "
              + " ".join(f"yr{y}_mu={yr_mu[y]:.4f}" for y in YEARS))

print("TRIALS1441 trials=1_registration; yearly_split_of_15_cells(3legs x 5Q pit250)+3_baselines; 0 parameters searched/selected; N=250/min60 from 1431/1436 not swept")
print("NOTE1441 funnel_by_signal_year, trades_by_entry_year seed-pooled(not independent); yr2026 partial to 2026-12-11; "
      "amt/turn NaN 2026-12-09..11, isST placeholder unverified; external float shares UNVERIFIED; "
      "restricted baskets idle when quintile pool empty; registration only, 1436/1408 not upgraded; paper only, no orders")
print("DONE1441")
