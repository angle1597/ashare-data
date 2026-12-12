#!/usr/bin/env python3
"""1034 W4 mainline rolling pseudo-OOS (24m window, 12m step) + yearly returns.
Frozen W4 rule, zero tuning: prev-day limit-up, no limit-up t-2, rp60<=0.5,
open/prev-close in [0.96,0.97] buy at open, sell next close (limit-down defer),
single ticket, 1wan 100-share lot fraction f (f=0 unbuyable, still occupies).
Engine imported from ~/workspace/helper981/run.py (945/949/955 frozen legs via
959/964/981); cold/panic/combo computed only to fill the P2 fixed table as in
1005. Panel ~/workspace/helper942 two npz, window 2021-01-04..2026-12-11,
30 seeds, costs 0.25/0.5/1%. Rolling choice (declared, not searched): 24-month
calendar windows stepped 12 months: 2021-22, 2022-23, 2023-24, 2024-25,
2025-26 (2026 partial to 12-11, so last window ~23.4 months). This is frozen-
rule split-window PSEUDO out-of-sample: rule/parameters were selected using
the full sample (hist ~15000 param sets); true OOS starts 2026-12-12 and is
unverified (no data). Window/year factor = product of daily simple returns
dated in window per seed (curve slice, MTM), median/p10/p90 across 30 seeds;
weekly t = per-seed weekly log-return t within window (self / vs main-board
equal-weight weekly log diff), median across seeds. Signals/trades counted by
entry date in window. Event-layer win = all signals, net f*(gross-cost)>0
(f=0 counted separately, never a win); single-ticket layer = pooled picked
trades across 30 seeds (not independent), same net definition, plus per-seed
win-rate median. Exit may fall in next window/year (counted by entry).
Descriptive only, trials=1, no new parameters. Offline, local npz only.
Paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1034 frozen W4 zero tuning; rolling=24m calendar window step12m (2021-22..2025-26, last partial to 2026-12-11) declared not searched; pseudo-OOS only (selection used full sample, hist ~15000 param sets), true OOS from 2026-12-12 unverified/no data; factor=prod daily rets dated in window per seed median/p10/p90 30 seeds; weekly t per seed in-window median (self/vs EW log diff); signals/trades by entry date; event win=all signals net f*(gross-cost)>0, ticket win=pooled picked trades 30 seeds (non-independent) + per-seed median; f=0 separate; panel 942 ext (2026-12-09..11 isST placeholder False, amount/turnover NaN, unverified)")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1034 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    store = {}
    for cost in COSTS:
        legs = {}; legs_tr = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]; eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = run_panic(p, a, b, cost, sd)
                eqs.append(eq); legs_tr.setdefault(leg, []).append(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = stats(legs[leg][:, -1])
            print(f"LEG1034 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1034 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    cost = 0.005; legs, eqs_net, legs_tr = store[cost]
    w4 = legs["w4"]; w4_tr = legs_tr["w4"]
    # baseline assert vs 1005
    exp_yr = [1.5208, 1.2967, 1.3429, 1.1454, 1.3436, 0.8550]
    rets = w4[:, 1:]/w4[:, :-1]-1
    yr_med = [float(np.median(np.prod(1+rets[:, ret_yrs == y], axis=1))) for y in range(2021, 2027)]
    term_med = float(np.median(w4[:, -1]))
    assert abs(term_med - 3.4146) < 5e-5, term_med
    assert all(abs(g-e) < 5e-5 for g, e in zip(yr_med, exp_yr)), yr_med
    print(f"ASSERT1034 w4_term_med05={term_med:.4f} expected1005=3.4146 yearly=" + "/".join(f"{v:.4f}" for v in yr_med) + " expected1005=1.5208/1.2967/1.3429/1.1454/1.3436/0.8550 match4dp=1")

    # event layer: all signals with gross and f
    events = []  # (entry_idx_abs, gross, f)
    for en in sorted(by):
        for (i, op, x) in by[en]:
            px = float(p.O[en, i]); sh = int(10000//(px*100))*100
            f = sh*px/10000 if sh > 0 else 0.0
            events.append((en, float(p.Cf[x, i]/px-1), float(f)))
    assert len(events) == sum(len(v) for v in by.values())

    def window_stats(tag, y0, y1):
        m = (ret_yrs >= y0) & (ret_yrs <= y1)
        idx = np.where(m)[0]  # return-day indices into rets / ret_dates
        fac = np.prod(1+rets[:, m], axis=1)
        ew_fac = float(np.prod(1+(ew[1:]/ew[:-1]-1)[m]))
        # weekly t within window: eq slice from day before first ret day
        s0, s1 = idx[0], idx[-1]+1  # eq indices inclusive
        sub_dates = dates[s0:s1+1]
        ew_w_sub = weekly_log(ew[s0:s1+1], sub_dates)
        ts, te = [], []
        for k in range(30):
            lw = weekly_log(w4[k, s0:s1+1], sub_dates)
            v = lw.values; ts.append(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))) if len(v) > 2 and v.std(ddof=1) > 0 else np.nan)
            df = pd.concat([lw, ew_w_sub], axis=1, join='inner').dropna()
            d = (df.iloc[:, 0]-df.iloc[:, 1]).values
            te.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))) if len(d) > 2 and d.std(ddof=1) > 0 else np.nan)
        lo, hi = f"{y0}-01-01", f"{y1}-12-31"
        ev = [(g, f) for (en, g, f) in events if lo <= p.days[en] <= hi]
        sig_days = sum(1 for en in by if lo <= p.days[en] <= hi)
        ev_net = np.array([f*(g-cost) for g, f in ev]); ev_f0 = sum(1 for g, f in ev if f == 0)
        ntr = [sum(1 for tr in w4_tr[sd] if lo <= p.days[tr[0]] <= hi) for sd in range(30)]
        pooled = [tr[5]*(tr[3]-cost) for sd in range(30) for tr in w4_tr[sd] if lo <= p.days[tr[0]] <= hi]
        pooled_f0 = sum(1 for sd in range(30) for tr in w4_tr[sd] if lo <= p.days[tr[0]] <= hi and tr[5] == 0)
        seed_win = []
        for sd in range(30):
            v = [tr[5]*(tr[3]-cost) for tr in w4_tr[sd] if lo <= p.days[tr[0]] <= hi]
            if v: seed_win.append(np.mean(np.array(v) > 0))
        fm, f10, f90 = stats(fac)
        print(f"{tag} {y0}-{y1} ndays={int(m.sum())} {ret_dates[idx[0]]}..{ret_dates[idx[-1]]} "
              f"factor_med={fm:.4f} p10={f10:.4f} p90={f90:.4f} mean={np.mean(fac):.4f} seeds_gt1={int((fac>1).sum())}/30 "
              f"ew_factor={ew_fac:.4f} med_over_ew={fm/ew_fac:.4f} seeds_beat_ew={int((fac>ew_fac).sum())}/30 "
              f"weekly_t_self_med={np.nanmedian(ts):.2f} weekly_t_vsEW_med={np.nanmedian(te):.2f} nweeks={len(ew_w_sub)} "
              f"signals={len(ev)} signal_days={sig_days} trades_per_seed_med={np.median(ntr):.1f} trades_min={min(ntr)} trades_max={max(ntr)} trades_seed0={ntr[0]} "
              f"event_win_net={np.mean(ev_net>0) if len(ev) else float('nan'):.4f} event_gross_mean={np.mean([g for g,f in ev]) if ev else float('nan'):.4f} event_gross_med={np.median([g for g,f in ev]) if ev else float('nan'):.4f} event_f0={ev_f0} "
              f"ticket_win_pooled={np.mean(np.array(pooled)>0) if pooled else float('nan'):.4f} ticket_n_pooled={len(pooled)} ticket_f0_pooled={pooled_f0} ticket_win_seed_med={np.median(seed_win) if seed_win else float('nan'):.4f} "
              f"ticket_net_mean_pooled={np.mean(pooled) if pooled else float('nan'):.4f} ticket_net_med_pooled={np.median(pooled) if pooled else float('nan'):.4f}")
        return fm, ew_fac

    print("ROLL1034 24m window step12m, cost=0.500%, pseudo-OOS frozen rule")
    for y0 in range(2021, 2026):
        window_stats("ROLL1034", y0, y0+1)
    print("YEAR1034 cost=0.500% (2026 to 2026-12-11 partial)")
    for y in range(2021, 2027):
        window_stats("YEAR1034", y, y)
    # cost sensitivity of rolling/yearly medians (W4 only)
    for c2 in (0.0025, 0.01):
        w2 = store[c2][0]["w4"]; r2 = w2[:, 1:]/w2[:, :-1]-1
        rolls = [float(np.median(np.prod(1+r2[:, (ret_yrs >= y0) & (ret_yrs <= y0+1)], axis=1))) for y0 in range(2021, 2026)]
        yrs = [float(np.median(np.prod(1+r2[:, ret_yrs == y], axis=1))) for y in range(2021, 2027)]
        print(f"TIER1034 cost={c2:.3%} roll_med=" + "/".join(f"{v:.4f}" for v in rolls) + " yearly_med=" + "/".join(f"{v:.4f}" for v in yrs))
    # full-window event/ticket summary
    ev_net = np.array([f*(g-cost) for _, g, f in events])
    pooled = np.array([tr[5]*(tr[3]-cost) for sd in range(30) for tr in w4_tr[sd]])
    print(f"FULL1034 signals={len(events)} signal_days={len(by)} event_win_net05={np.mean(ev_net>0):.4f} event_f0={sum(1 for _,_,f in events if f==0)} "
          f"ticket_n_pooled={len(pooled)} ticket_win_pooled05={np.mean(pooled>0):.4f} trades_per_seed_med={np.median([len(t) for t in w4_tr]):.1f} trades_seed0={len(w4_tr[0])}")
    print("TRIALS1034 trials=1; frozen-rule rolling pseudo-OOS + yearly description only, 0 new parameters, 0 search, window scheme declared not searched; engine 981 (945/949/955 frozen), panel 942 ext; hist selection ~15000 param sets not erased by splitting")
    print("NOTE1034 pseudo-OOS: rule selected knowing 2021-2026 outcomes, split windows are not true OOS; true OOS from 2026-12-12 unverified (no data); overlapping 24m windows share 12m, not independent; weekly t in 24m window ~104 weeks, low power, many zero-return weeks (single ticket idle); pooled ticket trades across seeds non-independent (same signal picked by many seeds); medians across seeds/windows not additive/multiplicative; 2026 partial to 12-11, 2026-12-09..11 isST placeholder False/amount NaN unverified; delisted final-crash completeness unverified; dividend adjustment unverified; slippage/auction narrow-band fill beyond fixed cost unverified. Paper only, no orders. No pass claim.")
    print("DONE1034")

if __name__ == "__main__":
    main()
