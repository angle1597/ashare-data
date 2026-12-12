#!/usr/bin/env python3
"""1408 Leg performance by market-cap quintile (PROXY, unverified).
No mktcap/shares field exists in helper942 panel npz (cache O/C/H/L/V,
bs isST/amt, turn turn) or helper981; searched those dirs, no cap field.
Proxy float-cap = amt/(turn/100) (amt yuan, turn pct; median implied cap
plausible but turn definition undocumented locally -> PROXY UNVERIFIED),
20d median ending signal day t-1, PIT quintile among main-board traded
non-ST Cf>=3 names with finite proxy that day. Sensitivity: agreement with
amt20 (20d mean amount) quintile. Frozen legs helper981 restricted to each
quintile (cold 8slot hold10, W4 band next-close, panic 3slot hold10),
2021-01-04..2026-12-11, 30 seeds (panic deterministic), costs 3 tiers.
Paper only, no orders, 0 new parameters selected (quintile is the question)."""
import math, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
import numpy as np, pandas as pd
from run import Panel, mdd, stats, weekly_log, w4_events, panic_picks

ext = os.path.expanduser("~/workspace/helper942")
p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
turn = np.load(f"{ext}/turn_aligned_v3_ext.npz")["turn"].astype(float)
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
ewr = ew[1:] / ew[:-1] - 1
print(f"ITEM1408 WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} PANEL {p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ewr[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ewr[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ewr[ret_yrs==y]):.4f}" for y in range(2021, 2027)))
print("PROXY1408 no_mktcap_field_in_panel_npz(cache:OCHLV bs:isST,amt turn:turn); proxy_floatcap=amt/(turn/100) 20d_median_to_signal_day UNVERIFIED; amt/turn NaN 2026-12-09..11")

# ---- proxy + PIT quintiles ----
with np.errstate(invalid='ignore', divide='ignore'):
    cap_proxy = np.where(np.isfinite(p.AMT) & np.isfinite(turn) & (turn > 0), p.AMT / (turn / 100.0), np.nan)
cap20 = pd.DataFrame(cap_proxy).rolling(20, min_periods=10).median().values
amt20 = pd.DataFrame(np.where(np.isfinite(p.AMT), p.AMT, np.nan)).rolling(20, min_periods=10).mean().values

def quintiles(X):
    Q = np.full((p.T, p.N), -1, dtype=np.int8)
    for t in range(p.T):
        el = p.main & p.traded[t] & ~p.ISST[t] & (p.Cf[t] >= 3) & np.isfinite(X[t]) & (X[t] > 0)
        idx = np.where(el)[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(X[t, idx]))
        Q[t, idx] = np.minimum((o * 5) // len(idx), 4)
    return Q

Q = quintiles(cap20); QA = quintiles(amt20)
both = (Q[a:b] >= 0) & (QA[a:b] >= 0)
print(f"PROXY1408 quintile_coverage_signal_days={int((Q[a:b]>=0).any(1).sum())}/{b-a} names_per_day_med={np.median((Q[a:b]>=0).sum(1)):.0f} "
      f"cap_proxy_med_yuan={np.nanmedian(cap_proxy[a:b]):.0f} agree_amt20_quintile_share={(Q[a:b][both]==QA[a:b][both]).mean():.4f} "
      f"within1_quintile_share={(np.abs(Q[a:b][both].astype(int)-QA[a:b][both].astype(int))<=1).mean():.4f}")
for q in range(5):
    m = (Q[a:b] == q)
    print(f"PROXY1408 Q{q+1} name_days={int(m.sum())} cap20_med_yuan={np.nanmedian(cap20[a:b][m]):.0f} amt20_med_yuan={np.nanmedian(amt20[a:b][m]):.0f}")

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
    print(f"CURVE1408 {tag} cost={cost:.3%} nseeds={len(eqs)} ntr_med={ntr_med:.0f} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={yrs[y-2021]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{y}-{y+1}={roll[y-2021]:.4f}" for y in range(2021, 2025)) + " roll_note=pseudoOOS_slices_no_refit")
    return tm

# ---- quintile-restricted legs (q=-1 = unrestricted baseline) ----
def run_cold_q(cost, seed, q):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r))); hold[j] = -1
        if t < b and p.above[t-1]:
            base = p.maskA[t-1] if q < 0 else (p.maskA[t-1] & (Q[t-1] == q))
            cand = np.where(base & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

by_all = w4_events(p, a, b)
def run_w4_q(cost, seed, q):
    by = by_all if q < 0 else {en: [(i, op, x) for (i, op, x) in lst if Q[en-1, i] == q]
                               for en, lst in by_all.items()}
    by = {en: lst for en, lst in by.items() if lst}
    rng = np.random.default_rng(seed); cap = 1.0; eq = np.ones(b-a+1); trades = []
    cur = None; free_after = -1
    for t in range(a, b+1):
        if cur and t >= cur[2]:
            i, en, x, px, f = cur; r = p.Cf[x, i]/px-1; cap *= (1+f*(r-cost))
            trades.append((en, x, i, float(r))); free_after = x; cur = None
        if cur is None and t > free_after and t in by and t < b:
            lst = by[t]; i, op, x = lst[int(rng.choice(len(lst)))]
            px = p.O[t, i]; sh = int(10000//(px*100))*100; f = sh*px/10000 if sh > 0 else 0.0
            cur = (i, t, min(x, b), px, f)
        eq[t-a] = cap*(1+cur[4]*(p.Cf[t, cur[0]]/cur[3]-1)) if cur else cap
    if cur:
        i, en, x, px, f = cur; r = p.Cf[b, i]/px-1
        trades.append((en, b, i, float(r))); eq[-1] = cap*(1+f*(r-cost))
    return eq, trades

def run_panic_q(cost, q):
    K = 3; cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i]/p.Cf[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r))); hold[j] = -1
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                pool = [i for i in panic_picks(p, t-1)
                        if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                        and i not in {h for h in hold if h >= 0} and (q < 0 or Q[t-1, i] == q)]
                for j, i in zip(free, pool[:len(free)]):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

# funnel: candidate/signal counts by quintile
for q in range(5):
    cold_cand = int((p.maskA[a:b] & (Q[a:b] == q)).sum())
    w4_sig = sum(1 for en, lst in by_all.items() for (i, op, x) in lst if Q[en-1, i] == q)
    print(f"FUNNEL1408 Q{q+1} cold_cand_name_days={cold_cand} w4_signals={w4_sig}")
print(f"FUNNEL1408 cold_cand_total={int(p.maskA[a:b].sum())} cold_cand_no_quintile={int((p.maskA[a:b] & (Q[a:b]<0)).sum())} "
      f"w4_signals_total={sum(len(v) for v in by_all.values())} w4_no_quintile={sum(1 for en,lst in by_all.items() for (i,op,x) in lst if Q[en-1,i]<0)}")

for leg, runner, seeds in (("cold", run_cold_q, range(30)), ("w4", run_w4_q, range(30)), ("panic", None, [0])):
    for q in (-1, 0, 1, 2, 3, 4):
        tag = f"{leg}_ALL" if q < 0 else f"{leg}_Q{q+1}"
        for cost in (0.0025, 0.005, 0.01):
            eqs, ntrs, pooled = [], [], []
            for sd in seeds:
                if leg == "panic": eq, tr = run_panic_q(cost, q)
                else: eq, tr = runner(cost, sd, q)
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
                print(f"EVENT1408 {tag} cost=0.500% n_seedpooled={len(pooled)} distinct_entry_stockdays={len({(t[0],t[2]) for t in pooled})} "
                      f"net_mean={r.mean():.4f} net_median={np.median(r):.4f} winrate={(r>0).mean():.4f} weekly_n={nw} weekly_t={tw:.2f} "
                      f"seg21-23_mean={seg1:.4f} seg24-26_mean={seg2:.4f} "
                      + " ".join(f"yr{y}_mean={yrs[y]:.4f}" for y in range(2021, 2027)))

print("TRIALS1408 trials=15_quintile_cells_descriptive(3legs x 5Q)+3_baselines 0_parameters_selected_for_trading; quintile split is the assigned question, best cell not selected")
print("NOTE1408 proxy cap UNVERIFIED (turn definition undocumented locally; amt/turn NaN 2026-12-09..11 so late signals may lack quintile); "
      "2026-12-09..11 isST placeholder unverified; restricted baskets idle when quintile pool empty (slot effect included); "
      "fill/slippage beyond fixed cost, W4 auction band, delisted final-crash, dividend adjustment unverified. Paper only, no orders.")
print("DONE1408")
