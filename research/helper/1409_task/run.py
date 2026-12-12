#!/usr/bin/env python3
"""1409 seasonality / 1410 overlap+combo drawdown. Paper only, no orders.
Legs frozen from helper981 (cold_A 8slot hold10 lag1 close gate t-1; W4 open
[0.96,0.97] next-close 1wan lot single ticket; panic LD>=50 3slot hold10 t+1
close). Combo: sleeve 1/3, monthly rebalance prior close, intra-month drift,
rebalance cost tau*c (helper981 combine). Panel helper942 ext 2021-01-04..
2026-12-11 (12-09..11 isST placeholder unverified). 30 paired seeds
(cold s + W4 s + panic deterministic), costs 0.25/0.5/1%. 0 new params.
1409: calendar-month factor = prod of daily rets dated in that month across
all years (per seed, median); trades counted by entry month; contribution
share = log(month factor)/log(term factor) and /sum|log month factors|.
1410: holding interval [entry,exit] inclusive trading days from trade tuples;
overlap = common stocks same day; same-day signal = same entry date (and
same stock+entry date). Offline local npz only."""
import os, sys, math, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
import numpy as np, pandas as pd
from run import Panel, mdd, stats, weekly_log, w4_events, run_cold, run_w4, run_panic, combine

ITEM = 1409
COSTS = [0.0025, 0.005, 0.01]
p = Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
          os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = p.days[a:b+1]; ret_dates = dates[1:]
ret_yrs = np.array([int(x[:4]) for x in ret_dates])
ret_mo = np.array([int(x[5:7]) for x in ret_dates])
by = w4_events(p, a, b)
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
ew_w = weekly_log(ew, dates); ew_rets = ew[1:]/ew[:-1]-1
print(f"ITEM{ITEM} WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} "
      f"w4_signals={sum(len(v) for v in by.values())} panic_trigger_days={int((p.nDN[a:b]>=50).sum())}")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ew_rets[ret_yrs<=2023]):.4f} "
      f"seg24-26={np.prod(1+ew_rets[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ew_rets[ret_yrs==y]):.4f}" for y in range(2021,2027)))

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return float('nan')
    return float(v.mean()/(v.std(ddof=1)/math.sqrt(len(v))))

def curve_line(tag, eqs, cost):
    eqs = np.array(eqs); rets = eqs[:,1:]/eqs[:,:-1]-1
    tm, t10, t90 = stats(eqs[:,-1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = [np.median([np.prod(1+rets[k,m]) for k in range(len(eqs))])
           for m in (ret_yrs<=2023, ret_yrs>=2024)]
    yrs = [np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))]) for y in range(2021,2027)]
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates); ts.append(tstat(lw.values))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        te.append(tstat((df.iloc[:,0]-df.iloc[:,1]).values))
    print(f"CURVE{ITEM} {tag} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
          + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021,2027), yrs))
          + f" weekly_t_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f}")
    return eqs

store = {}
for cost in COSTS:
    legs, trades = {}, {}
    for leg in ("cold", "w4", "panic"):
        seeds = range(30) if leg in ("cold", "w4") else [0]
        eqs, trs = [], []
        for sd in seeds:
            if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
            elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
            else: eq, tr, _ = run_panic(p, a, b, cost, sd)
            eqs.append(eq); trs.append(tr)
        legs[leg] = np.array(eqs); trades[leg] = trs
        print(f"FUNNEL{ITEM} {leg} cost={cost:.3%} nseeds={len(eqs)} "
              f"ntr_med={np.median([len(t) for t in trs]):.0f} ntr_min={min(len(t) for t in trs)} ntr_max={max(len(t) for t in trs)}")
    combo = []
    for sd in range(30):
        lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                       legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                       legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
        combo.append(combine(lr, dates, "eq", cost)[0])
    legs["combo"] = np.array(combo)
    # panic replicated for paired stats
    legs_rep = dict(legs); legs_rep["panic"] = np.repeat(legs["panic"], 30, axis=0)
    store[cost] = (legs_rep, trades)
    for leg in ("cold", "w4", "panic", "combo"):
        curve_line(leg, legs_rep[leg], cost)

if ITEM == 1409:
    # trade counts by entry calendar month (cost-independent structure; use 0.5% trades)
    _, trades = store[0.005]
    for leg in ("cold", "w4", "panic"):
        trs = trades[leg]
        cnt = np.zeros((len(trs), 12))
        for k, tr in enumerate(trs):
            for t in tr: cnt[k, int(p.days[t[0]][5:7])-1] += 1
        med = np.median(cnt, axis=0)
        print(f"TRADES1409 {leg} total_med={np.median(cnt.sum(1)):.0f} by_entry_month_med="
              + "/".join(f"{m:02d}:{med[m-1]:.0f}" for m in range(1,13))
              + f" max_month_share_med={np.median(cnt.max(1)/cnt.sum(1)):.4f}")
    for cost in COSTS:
        legs, _ = store[cost]
        for leg in ("cold", "w4", "panic", "combo"):
            eqs = legs[leg]; rets = eqs[:,1:]/eqs[:,:-1]-1
            fac = np.array([[np.prod(1+rets[k, ret_mo==m]) for m in range(1,13)]
                            for k in range(len(eqs))])  # seeds x 12
            med = np.median(fac, axis=0); logs = np.log(med)
            term_med = float(np.median(eqs[:,-1])); logterm = math.log(term_med)
            share = logs/logterm if logterm != 0 else logs*0
            absshare = np.abs(logs)/np.abs(logs).sum()
            order = np.argsort(-logs)
            print(f"SEASON1409 {leg} cost={cost:.3%} term_med={term_med:.4f} "
                  + " ".join(f"m{m:02d}={med[m-1]:.4f}" for m in range(1,13)))
            print(f"SHARE1409 {leg} cost={cost:.3%} logshare_of_term="
                  + "/".join(f"{m:02d}:{share[m-1]:.3f}" for m in range(1,13))
                  + " absshare=" + "/".join(f"{m:02d}:{absshare[m-1]:.3f}" for m in range(1,13))
                  + f" top1_month={order[0]+1:02d} top1_logshare={share[order[0]]:.4f} "
                    f"top3_months={','.join(f'{i+1:02d}' for i in order[:3])} top3_logshare={share[order[:3]].sum():.4f} "
                    f"bottom_month={order[-1]+1:02d} bottom_logshare={share[order[-1]]:.4f} "
                    f"months_gt1={int((med>1).sum())}/12 hhi_absshare={float((absshare**2).sum()):.4f} "
                    f"prod_month_medians={float(np.exp(logs.sum())):.4f}")
            # per-seed concentration (0.5% only to limit noise): top3 positive log share
            if cost == 0.005:
                sl = np.log(fac); pos = np.where(sl > 0, sl, 0)
                top3 = np.sort(pos, axis=1)[:, -3:].sum(1)/np.maximum(pos.sum(1), 1e-12)
                print(f"CONC1409 {leg} cost=0.500% per_seed_top3_pos_log_share med={np.median(top3):.4f} "
                      f"p10={np.percentile(top3,10):.4f} p90={np.percentile(top3,90):.4f} "
                      f"per_seed_months_gt1_med={np.median((fac>1).sum(1)):.0f}")
    # year x month check for main cost: is a calendar month driven by one year?
    legs, _ = store[0.005]
    for leg in ("cold", "w4", "panic"):
        eqs = legs[leg]; rets = eqs[:,1:]/eqs[:,:-1]-1
        for m in range(1, 13):
            yf = []
            for y in range(2021, 2027):
                mask = (ret_mo == m) & (ret_yrs == y)
                yf.append(float(np.median([np.prod(1+rets[k, mask]) for k in range(len(eqs))])) if mask.any() else float('nan'))
            print(f"YEARMONTH1409 {leg} m{m:02d} " + " ".join(f"{y}={v:.4f}" for y, v in zip(range(2021,2027), yf))
                  + f" years_gt1={sum(v>1 for v in yf)}/6")

if ITEM == 1410:
    _, trades = store[0.005]
    nd = b - a + 1
    def daily_sets(tr):
        sets = [set() for _ in range(nd)]
        for en, x, i, *_ in tr:
            for t in range(max(en, a), min(x, b)+1):
                sets[t-a].add(int(i))
        return sets
    cold_sets = [daily_sets(t) for t in trades["cold"]]
    w4_sets = [daily_sets(t) for t in trades["w4"]]
    panic_sets = daily_sets(trades["panic"][0])
    def overlap(s1, s2):
        both = sum(1 for x, y in zip(s1, s2) if x and y)
        ov_days = sum(1 for x, y in zip(s1, s2) if x & y)
        stock_days = sum(len(x & y) for x, y in zip(s1, s2))
        jac = [len(x & y)/len(x | y) for x, y in zip(s1, s2) if x and y]
        inv1 = sum(1 for x in s1 if x); inv2 = sum(1 for y in s2 if y)
        return both, ov_days, stock_days, float(np.mean(jac)) if jac else 0.0, inv1, inv2
    pairs = {}
    for name, get in (("cold-w4", lambda sd: (cold_sets[sd], w4_sets[sd])),
                      ("cold-panic", lambda sd: (cold_sets[sd], panic_sets)),
                      ("w4-panic", lambda sd: (w4_sets[sd], panic_sets))):
        rows = [overlap(*get(sd)) for sd in range(30)]
        arr = np.array(rows, float); pairs[name] = arr
        print(f"OVERLAP1410 {name} both_invested_days_med={np.median(arr[:,0]):.0f} "
              f"overlap_days_med={np.median(arr[:,1]):.0f} overlap_days_p10={np.percentile(arr[:,1],10):.0f} p90={np.percentile(arr[:,1],90):.0f} "
              f"common_stock_days_med={np.median(arr[:,2]):.0f} jaccard_mean_med={np.median(arr[:,3]):.4f} "
              f"overlap_share_of_both_med={np.median(arr[:,1]/np.maximum(arr[:,0],1)):.4f} "
              f"inv_days_leg1_med={np.median(arr[:,4]):.0f} inv_days_leg2_med={np.median(arr[:,5]):.0f} total_days={nd}")
    triple = []
    for sd in range(30):
        triple.append(sum(1 for x, y, z in zip(cold_sets[sd], w4_sets[sd], panic_sets) if x & y & z))
    print(f"OVERLAP1410 triple_common_stock_days med={np.median(triple):.0f} p90={np.percentile(triple,90):.0f} max={max(triple)}")
    # same-day entry signals
    def entries(tr): return {(t[0], int(t[2])) for t in tr}, {t[0] for t in tr}
    for name, t1, t2 in (("cold-w4", trades["cold"], trades["w4"]),
                         ("cold-panic", trades["cold"], [trades["panic"][0]]*30),
                         ("w4-panic", trades["w4"], [trades["panic"][0]]*30)):
        same_day, same_stock_day = [], []
        for sd in range(30):
            e1, d1 = entries(t1[sd]); e2, d2 = entries(t2[sd])
            same_day.append(len(d1 & d2)); same_stock_day.append(len(e1 & e2))
        print(f"SIGNAL1410 {name} same_entry_days med={np.median(same_day):.0f} p10={np.percentile(same_day,10):.0f} p90={np.percentile(same_day,90):.0f} "
              f"same_stock_same_entry_day med={np.median(same_stock_day):.0f} max={max(same_stock_day)}")
    for leg, trs in trades.items():
        print(f"SIGNAL1410 {leg} entry_days_med={np.median([len({t[0] for t in tr}) for tr in trs]):.0f} trades_med={np.median([len(tr) for tr in trs]):.0f}")
    # correlations + combo vs single-leg drawdown summary per cost
    for cost in COSTS:
        legs, _ = store[cost]
        rets = {leg: legs[leg][:,1:]/legs[leg][:,:-1]-1 for leg in ("cold","w4","panic","combo")}
        for x, y in (("cold","w4"),("cold","panic"),("w4","panic")):
            dc = [np.corrcoef(rets[x][sd], rets[y][sd])[0,1] for sd in range(30)]
            print(f"CORR1410 {x}-{y} cost={cost:.3%} daily_corr_med={np.median(dc):.4f} p10={np.percentile(dc,10):.4f} p90={np.percentile(dc,90):.4f}")
        mdds = {leg: np.array([mdd(e) for e in legs[leg]]) for leg in legs}
        terms = {leg: legs[leg][:,-1] for leg in legs}
        worst_single_mdd = np.min(np.column_stack([mdds["cold"], mdds["w4"], mdds["panic"]]), axis=1)
        print(f"COMBOVS1410 cost={cost:.3%} combo_term_med={np.median(terms['combo']):.4f} combo_mdd_med={np.median(mdds['combo']):.4f} "
              + " ".join(f"{leg}_term_med={np.median(terms[leg]):.4f} {leg}_mdd_med={np.median(mdds[leg]):.4f}" for leg in ("cold","w4","panic"))
              + f" combo_mdd_better_than_worst_single_share={np.mean(mdds['combo']>worst_single_mdd):.4f} "
                f"combo_mdd_better_than_all_single_share={np.mean(mdds['combo']>np.max(np.column_stack([mdds['cold'],mdds['w4'],mdds['panic']]),axis=1)):.4f} "
                f"combo_term_vs_best_single_med_ratio={np.median(terms['combo']/np.max(np.column_stack([terms['cold'],terms['w4'],terms['panic']]),axis=1)):.4f}")

print(f"TRIALS{ITEM} 0 new parameters selected; descriptive only, frozen legs/combo inherited helper981")
print(f"NOTE{ITEM} 2026-12-09..11 isST placeholder unverified; delisted final-crash, dividend adjustment, "
      "fill/slippage beyond fixed cost, W4 auction-band fill unverified; pseudo-OOS (legs selected on 2021-2026); "
      "medians across seeds not additive. Paper only, no orders.")
print(f"DONE{ITEM}")
