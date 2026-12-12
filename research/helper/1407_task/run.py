#!/usr/bin/env python3
"""1407 T+1 and limit-up/down restriction decomposition for cold/W4/panic.
Paper only, no orders. Frozen legs from helper981 (cold_A 8slot hold10 lag1
close gate; W4 prior LU open[0.96,0.97] next-close; panic LD>=50 3slot hold10),
panel helper942 ext 2021-01-04..2026-12-11, 30 seeds (panic deterministic),
costs 0.25/0.5/1%. Instrumented replicas count: limit-up buy exclusions,
limit-down/no-close exit deferrals (days + return vs scheduled exit), and
hypothetical same-day sell (NON-EXECUTABLE diagnostic only, T+1 forbids it;
cold/panic enter at close so same-day gross=0 by construction and hold10
means T+1 never binds; W4 enters at open so same-day close is the binding
counterfactual, run as sequential basket + event layer). 0 new parameters."""
import math, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
import numpy as np, pandas as pd
from run import Panel, mdd, stats, weekly_log, w4_events, panic_picks

p = Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
          os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
ewr = ew[1:] / ew[:-1] - 1
print(f"ITEM1407 WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} PANEL {p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ewr[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ewr[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ewr[ret_yrs==y]):.4f}" for y in range(2021, 2027)))

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return len(v), float('nan'), float('nan')
    return len(v), float(v.mean()), float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v))))

def summarize(tag, eqs, cost):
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
    print(f"CURVE1407 {tag} cost={cost:.3%} nseeds={len(eqs)} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} " + " ".join(f"yr{y}={yrs[y-2021]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{y}-{y+1}={roll[y-2021]:.4f}" for y in range(2021, 2025)) + " roll_note=pseudoOOS_slices_no_refit")
    return tm

# ---------- instrumented cold (replica of run_cold + counters) ----------
def cold_instr(cost, seed):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    cnt = dict(cand_days=0, lu_excl=0, nottraded_excl=0, cand_days_freeslot=0, lu_excl_freeslot=0,
               entry_days=0, filled=0, lu_nextret=[])
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                rsched = p.P[min(exd[j], b), i]/p.P[ent[j], i]-1
                trades.append(dict(en=ent[j], ex=t, sched=exd[j], i=i, r=float(r), rsched=float(rsched),
                                   defer=t-exd[j], forced=int(t == b and not (p.traded[t, i] and not p.dnS[t, i]))))
                hold[j] = -1
        if t < b and p.above[t-1]:
            base = p.maskA[t-1]
            cand_all = np.where(base)[0]
            lu = [int(i) for i in cand_all if p.traded[t, i] and p.luS[t, i]]
            nt = [int(i) for i in cand_all if not p.traded[t, i]]
            free = [j for j in range(K) if hold[j] < 0]
            cnt['cand_days'] += len(cand_all); cnt['lu_excl'] += len(lu); cnt['nottraded_excl'] += len(nt)
            if free:
                cnt['cand_days_freeslot'] += len(cand_all); cnt['lu_excl_freeslot'] += len(lu)
                cnt['lu_nextret'] += [float(p.P[min(t+1, b), i]/p.P[t, i]-1) for i in lu]
            cand = np.where(base & p.traded[t] & ~p.luS[t])[0]
            held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                cnt['entry_days'] += 1
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]; cnt['filled'] += 1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades, cnt

# ---------- instrumented panic (replica of run_panic + counters) ----------
def panic_instr(cost):
    K = 3; cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    eq = np.zeros(b-a+1); trades = []; panic_days = []
    cnt = dict(lu_skipped_before_fill=0, noclosed_skipped_before_fill=0, filled=0, entry_days=0, lu_nextret=[])
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i]/p.Cf[ent[j], i]-1; cap[j] *= (1+r-cost)
                rsched = p.Cf[min(exd[j], b), i]/p.Cf[ent[j], i]-1
                trades.append(dict(en=ent[j], ex=t, sched=exd[j], i=i, r=float(r), rsched=float(rsched),
                                   defer=t-exd[j], forced=int(t == b and not (p.valid[t, i] and p.R[t, i] > -0.095))))
                hold[j] = -1
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            panic_days.append(p.days[t-1])
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                cnt['entry_days'] += 1
                pick = []
                for i in panic_picks(p, t-1):
                    if len(pick) >= len(free): break
                    if i in {h for h in hold if h >= 0}: continue
                    if not np.isfinite(p.C[t, i]):
                        cnt['noclosed_skipped_before_fill'] += 1; continue
                    if p.R[t, i] >= 0.095:
                        cnt['lu_skipped_before_fill'] += 1
                        cnt['lu_nextret'].append(float(p.Cf[min(t+1, b), i]/p.Cf[t, i]-1)); continue
                    pick.append(i)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; cnt['filled'] += 1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades, cnt, panic_days

# ---------- W4 funnel + instrumented basket + same-day diagnostic ----------
by = w4_events(p, a, b)
pre = dict(cand=0, open_lu=0, band=0, open_other=0, no_open=0)
for en in range(max(a, 2), b):
    cnd = np.where(p.LU[en-1] & ~p.LU[en-2] & p.main & p.valid[en-1] & ~p.ISST[en-1]
                   & (p.Cf[en-1] >= 3) & np.isfinite(p.rp60[en-1]) & (p.rp60[en-1] <= 0.5))[0]
    for i in cnd:
        pre['cand'] += 1
        if not np.isfinite(p.O[en, i]) or p.O[en, i] <= 0:
            pre['no_open'] += 1; continue
        op = p.O[en, i]/p.Cf[en-1, i]
        if op >= 1.095: pre['open_lu'] += 1
        elif 0.96 <= op <= 0.97: pre['band'] += 1
        else: pre['open_other'] += 1
print(f"W4FUNNEL1407 preband_cand={pre['cand']} open_ge1.095_lu={pre['open_lu']} band_0.96-0.97={pre['band']} open_other={pre['open_other']} no_open={pre['no_open']} signal_days={len(by)} signals={sum(len(v) for v in by.values())}")

def w4_instr(cost, seed, sameday=False):
    rng = np.random.default_rng(seed); cap = 1.0; eq = np.ones(b-a+1); trades = []
    cur = None; free_after = -1
    for t in range(a, b+1):
        if cur and t >= cur[2]:
            i, en, x, px, f = cur
            r = (p.Cf[en, i]/px-1) if sameday else (p.Cf[x, i]/px-1)
            cap *= (1+f*(r-cost))
            rsched = p.Cf[min(en+1, b), i]/px-1
            trades.append(dict(en=en, ex=(en if sameday else x), sched=en+1, i=i, r=float(r),
                               rsched=float(rsched), defer=(0 if sameday else x-(en+1)), f=float(f)))
            free_after = en if sameday else x; cur = None
        if cur is None and t > free_after and t in by and t < b:
            lst = by[t]; i, op, x = lst[int(rng.choice(len(lst)))]
            px = p.O[t, i]; sh = int(10000//(px*100))*100; f = sh*px/10000 if sh > 0 else 0.0
            cur = (i, t, t if sameday else min(x, b), px, f)
        eq[t-a] = cap*(1+cur[4]*(p.Cf[t, cur[0]]/cur[3]-1)) if cur and not sameday else cap
    if cur and not sameday:
        i, en, x, px, f = cur; r = p.Cf[b, i]/px-1
        trades.append(dict(en=en, ex=b, sched=en+1, i=i, r=float(r), rsched=float(p.Cf[min(en+1,b),i]/px-1),
                           defer=b-(en+1), f=float(f)))
        eq[-1] = cap*(1+f*(r-cost))
    return eq, trades

def defer_line(leg, trades, cost):
    n = len(trades); d = np.array([t['defer'] for t in trades])
    r = np.array([t['r'] for t in trades]); rs = np.array([t['rsched'] for t in trades])
    wk = pd.DataFrame([(p.days[t['en']], t['r']-cost) for t in trades], columns=['d', 'x'])
    wk['week'] = pd.to_datetime(wk.d).dt.strftime("%G-W%V")
    nw, muw, tw = tstat(wk.groupby('week').x.mean().values)
    dist = {int(k): int((d == k).sum()) for k in sorted(set(d.tolist()))}
    logdiff = float(np.sum(np.log1p(r-cost) - np.log1p(rs-cost))) if n else float('nan')
    print(f"DEFER1407 {leg} cost={cost:.3%} ntr={n} entry_span={p.days[min(t['en'] for t in trades)]}..{p.days[max(t['en'] for t in trades)]} "
          f"deferred_n={int((d>0).sum())} deferred_share={(d>0).mean():.4f} defer_days_total={int(d.sum())} defer_days_mean_all={d.mean():.4f} "
          f"defer_days_mean_deferred={(d[d>0].mean() if (d>0).any() else 0):.4f} defer_max={int(d.max())} dist={dist} "
          f"forced_at_end={sum(t.get('forced',0) for t in trades)} net_mean={(r-cost).mean():.4f} net_median={np.median(r-cost):.4f} "
          f"winrate={((r-cost)>0).mean():.4f} sched_net_mean={(rs-cost).mean():.4f} defer_ret_diff_mean={(r-rs).mean():.4f} "
          f"defer_logdiff_sum={logdiff:.4f} weekly_n={nw} weekly_t={tw:.2f}")
    return r, rs

for cost in (0.0025, 0.005, 0.01):
    # cold
    eqs, alltr, cnts = [], [], []
    for sd in range(30):
        eq, tr, cnt = cold_instr(cost, sd); eqs.append(eq); alltr.append(tr); cnts.append(cnt)
    summarize("cold", eqs, cost)
    if cost == 0.005:
        for k in ('cand_days', 'lu_excl', 'nottraded_excl', 'cand_days_freeslot', 'lu_excl_freeslot', 'entry_days', 'filled'):
            v = np.array([c[k] for c in cnts], float)
            print(f"LU1407 cold {k} med={np.median(v):.0f} p10={np.percentile(v,10):.0f} p90={np.percentile(v,90):.0f}")
        lu_share = np.median([c['lu_excl_freeslot']/max(c['cand_days_freeslot'],1) for c in cnts])
        nr = np.concatenate([c['lu_nextret'] for c in cnts]) if any(c['lu_nextret'] for c in cnts) else np.array([])
        print(f"LU1407 cold lu_share_of_cand_on_freeslot_days_med={lu_share:.4f} lu_excl_nextday_gross_mean_diag={(nr.mean() if len(nr) else float('nan')):.4f} n_seedpooled={len(nr)} note=pool_exclusion_before_random_pick_not_a_chosen_trade;nextday_diag_unbuyable_not_return")
        pooled = [t for tr in alltr for t in tr]
        defer_line("cold_seedpooled", pooled, cost)
        print(f"T1_1407 cold binding_trades=0/{len(pooled)} hold10_entry_close sameday_gross_diag=0.0000 sameday_net_diag={-cost:.4f} actual_net_mean_diag_diff={np.mean([t['r'] for t in pooled])-0:.4f} note=NONEXECUTABLE_diag_T+1_forbids_sameday;hold10_so_T1_never_binds")
    # W4 actual + sameday diag
    eqs, alltr = [], []
    for sd in range(30):
        eq, tr = w4_instr(cost, sd); eqs.append(eq); alltr.append(tr)
    tm = summarize("w4", eqs, cost)
    eqs_sd, alltr_sd = [], []
    for sd in range(30):
        eq, tr = w4_instr(cost, sd, sameday=True); eqs_sd.append(eq); alltr_sd.append(tr)
    tm_sd = summarize("w4_sameday_NONEXECUTABLE_diag", eqs_sd, cost)
    print(f"T1_1407 w4 cost={cost:.3%} actual_term_med={tm:.4f} sameday_diag_term_med={tm_sd:.4f} ratio_actual_over_sameday={tm/tm_sd:.4f} "
          f"ntr_actual_med={np.median([len(t) for t in alltr]):.0f} ntr_sameday_med={np.median([len(t) for t in alltr_sd]):.0f}")
    if cost == 0.005:
        pooled = [t for tr in alltr for t in tr]
        defer_line("w4_seedpooled", pooled, cost)
        ev = [(en, i, x) for en, lst in by.items() for (i, op, x) in lst]
        r_next = np.array([p.Cf[x, i]/p.O[en, i]-1 for en, i, x in ev])
        r_same = np.array([p.Cf[en, i]/p.O[en, i]-1 for en, i, x in ev])
        print(f"T1_1407 w4_event n={len(ev)} net_nextclose_mean={(r_next-cost).mean():.4f} net_sameday_diag_mean={(r_same-cost).mean():.4f} "
              f"diff_mean={(r_next-r_same).mean():.4f} diff_median={np.median(r_next-r_same):.4f} share_next_better={(r_next>r_same).mean():.4f} note=NONEXECUTABLE_diag")
        print(f"LU1407 w4 lu_buy_skips=0_by_band_construction preband_open_lu={pre['open_lu']}/{pre['cand']} band_signals={pre['band']}")
    # panic deterministic
    eq, tr, cnt, pdays = panic_instr(cost)
    summarize("panic", [eq], cost)
    if cost == 0.005:
        print(f"LU1407 panic panic_signal_days={len(pdays)} entry_days_with_freeslot={cnt['entry_days']} filled={cnt['filled']} "
              f"lu_skipped_before_fill={cnt['lu_skipped_before_fill']} noclosed_skipped_before_fill={cnt['noclosed_skipped_before_fill']} "
              f"lu_nextday_gross_mean_diag={(np.mean(cnt['lu_nextret']) if cnt['lu_nextret'] else float('nan')):.4f} note=nextday_diag_unbuyable_not_return")
        defer_line("panic", tr, cost)
        print(f"T1_1407 panic binding_trades=0/{len(tr)} hold10_entry_close sameday_gross_diag=0.0000 sameday_net_diag={-cost:.4f} actual_gross_mean={np.mean([t['r'] for t in tr]):.4f} note=NONEXECUTABLE_diag;hold10_so_T1_never_binds")

print("TRIALS1407 trials=1_descriptive_decomposition 0_new_parameters_selected frozen_legs_only")
print("NOTE1407 2026-12-09..11 isST placeholder unverified; sealed-LU/LD via luS/dnS (cold) vs R>=0.095/R<=-0.095 (panic/W4 exit) engine conventions differ, labelled; "
      "fill/slippage beyond fixed cost, W4 auction band fill, delisted final-crash, dividend adjustment unverified; sameday = NON-EXECUTABLE diagnostic only, never a strategy. Paper only, no orders.")
print("DONE1407")
