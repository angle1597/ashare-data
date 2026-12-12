#!/usr/bin/env python3
"""1061 W4 signal-count vs win-rate by year: yearly signals/trades/win-rate/
per-trade mean side by side, descriptive only, cause UNVERIFIED, trials=1.
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen
legs, zero new parameters); cold/panic/combo only for P2 fixed table (1050 format).
W4 frozen: prior-day limit-up, none t-2, rp60<=0.5, main-board PIT non-ST price>=3,
next-day open ratio [0.96,0.97] buy at open, exit next close (limit-down defer),
single ticket, 1wan 100-share lot fraction f (f=0 unbuyable, still occupies).
Year attribution by ENTRY date. Event layer = ALL signals that year:
win_net05 = f*(gross-0.005)>0 (f=0 never a win, counted separately),
gross = Cf[exit]/O[entry]-1. Ticket layer = actual picked trades, 30 seeds pooled
(same signal picked by many seeds -> non-independent) + per-seed win median;
net05 = f*(gross-0.005). Signal density = signals per 100 window trading days
(2026 partial to 2026-12-11, raw count NOT comparable to full years).
Relationship = Pearson/Spearman corr across years, full years 2021-2025 (n=5)
and incl. partial 2026 (n=6) separately; n tiny, descriptive only, no p-value,
no causal claim, cause unverified. Panel 942 ext (2026-12-09..11 isST placeholder
False, amount/turnover NaN, unverified). Window 2021-01-04..2026-12-11.
Offline, local npz only. Paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
def spearman(x, y):
    rx = pd.Series(x).rank().values; ry = pd.Series(y).rank().values
    return float(np.corrcoef(rx, ry)[0,1])

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1061 W4 frozen (981/945, zero tuning); year by entry date; event=all signals win_net05=f*(gross-0.005)>0 f=0 separate never win, gross=Cf[exit]/O[entry]-1; "
          "ticket=picked trades 30 seeds pooled (non-independent)+per-seed win median, net05=f*(gross-0.005); density=signals/100 window trading days (2026 partial to 12-11 raw count not comparable); "
          "corr Pearson/Spearman across years 2021-25 n=5 and incl2026partial n=6, descriptive only no p-value no causal claim cause unverified; panel 942 ext 2026-12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1061 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    # ---- P2 fixed table (1050 format) ----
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
            print(f"LEG1061 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1061 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    combo05 = float(np.median(store[0.005][1][:, -1])); w4_05 = float(np.median(store[0.005][0]["w4"][:, -1]))
    assert abs(combo05 - 2.6656) < 5e-5 and abs(w4_05 - 3.4146) < 5e-5, (combo05, w4_05)
    print(f"ASSERT1061 backbone combo05={combo05:.4f} w4_05={w4_05:.4f} expected1034/1005 2.6656/3.4146 match4dp=1")
    # ---- yearly W4 signal / trade / win / mean ----
    w4_tr = store[0.005][2]["w4"]  # 30 seeds, cost 0.5% (picks cost-independent)
    events = []  # (entry_idx, gross, f)
    for en in sorted(by):
        for (i, op, x) in by[en]:
            px = float(p.O[en, i]); sh = int(10000//(px*100))*100
            f = sh*px/10000 if sh > 0 else 0.0
            events.append((en, float(p.Cf[x, i]/px - 1), float(f)))
    rows = {}
    for y in range(2021, 2027):
        nd = sum(1 for d in dates if int(d[:4]) == y)
        ev = [(g, f) for en, g, f in events if int(p.days[en][:4]) == y]
        sd_days = sum(1 for en in by if int(p.days[en][:4]) == y)
        ev_net = np.array([f*(g-0.005) for g, f in ev]); ev_g = np.array([g for g, f in ev])
        per_seed_n = [sum(1 for tr in w4_tr[sd] if int(p.days[tr[0]][:4]) == y) for sd in range(30)]
        pooled_net, pooled_g, seed_win = [], [], []
        for sd in range(30):
            trs = [tr for tr in w4_tr[sd] if int(p.days[tr[0]][:4]) == y]
            nets = [tr[5]*(tr[3]-0.005) for tr in trs]
            pooled_net += nets; pooled_g += [tr[3] for tr in trs]
            if nets: seed_win.append(float(np.mean(np.array(nets) > 0)))
        pooled_net = np.array(pooled_net); pooled_g = np.array(pooled_g)
        r = dict(year=y, ndays=nd, signals=len(ev), signal_days=sd_days,
                 density=len(ev)/nd*100, trades_med=float(np.median(per_seed_n)),
                 trades_min=min(per_seed_n), trades_max=max(per_seed_n),
                 take_ratio=float(np.median(per_seed_n))/len(ev) if ev else float('nan'),
                 ev_win=float(np.mean(ev_net > 0)), ev_gross_mean=float(ev_g.mean()),
                 ev_gross_med=float(np.median(ev_g)), ev_net_mean=float(ev_net.mean()),
                 ev_f0=int(sum(1 for g, f in ev if f == 0)),
                 tk_win=float(np.mean(pooled_net > 0)), tk_win_seed_med=float(np.median(seed_win)),
                 tk_net_mean=float(pooled_net.mean()), tk_net_med=float(np.median(pooled_net)),
                 tk_gross_mean=float(pooled_g.mean()), tk_n_pooled=len(pooled_net))
        rows[y] = r
        print(f"YEAR1061 {y} ndays={nd} signals={r['signals']} signal_days={sd_days} signals_per100d={r['density']:.2f} "
              f"trades_per_seed_med={r['trades_med']:.1f} trades_min={r['trades_min']} trades_max={r['trades_max']} trades_over_signals={r['take_ratio']:.4f} "
              f"event_win_net05={r['ev_win']:.4f} event_gross_mean={r['ev_gross_mean']:.4f} event_gross_med={r['ev_gross_med']:.4f} event_net_mean={r['ev_net_mean']:.4f} event_f0={r['ev_f0']} "
              f"ticket_win_pooled={r['tk_win']:.4f} ticket_win_seed_med={r['tk_win_seed_med']:.4f} ticket_net_mean_pooled={r['tk_net_mean']:.4f} ticket_net_med_pooled={r['tk_net_med']:.4f} "
              f"ticket_gross_mean_pooled={r['tk_gross_mean']:.4f} ticket_n_pooled={r['tk_n_pooled']}")
    # assert vs 1034 YEAR1034 lines
    exp = {2021:(27,22,0.5556,0.0231,0.5258,0.0178), 2022:(64,34,0.5625,0.0202,0.4922,0.0095),
           2023:(12,11,0.7500,0.0369,0.7697,0.0317), 2024:(33,25,0.4545,0.0099,0.4800,0.0062),
           2025:(26,17,0.5000,0.0133,0.5882,0.0198), 2026:(93,49,0.4194,0.0001,0.4218,-0.0019)}
    for y, (sg, tr, ew_, eg, tw, tm) in exp.items():
        r = rows[y]
        assert r['signals'] == sg and r['trades_med'] == tr, (y, r)
        for got, want in ((r['ev_win'],ew_),(r['ev_gross_mean'],eg),(r['tk_win'],tw),(r['tk_net_mean'],tm)):
            assert abs(got-want) < 5e-5, (y, got, want)
    print("ASSERT1061 yearly_vs1034 signals/trades/event_win/event_gross_mean/ticket_win/ticket_net_mean all6yr match4dp=1")
    tot_sig = sum(rows[y]['signals'] for y in rows); tot_tr = sum(rows[y]['trades_med'] for y in rows)
    print(f"FULL1061 signals={tot_sig} signal_days={len(by)} trades_per_seed_sum_yearly_med={tot_tr:.0f} "
          f"event_win_net05={np.mean(np.array([f*(g-0.005) for _,g,f in events])>0):.4f} event_f0={sum(1 for _,g,f in events if f==0)}")
    # ---- relationship across years (descriptive) ----
    for label, ys in (("2021-2025_full_n5", list(range(2021,2026))), ("2021-2026_incl_partial_n6", list(range(2021,2027)))):
        for xk in ("signals", "density", "signal_days", "trades_med"):
            x = np.array([rows[y][xk] for y in ys], float)
            parts = []
            for yk in ("ev_win", "tk_win", "ev_gross_mean", "tk_net_mean"):
                yv = np.array([rows[y][yk] for y in ys], float)
                parts.append(f"{yk}:pearson={np.corrcoef(x,yv)[0,1]:.4f},spearman={spearman(x,yv):.4f}")
            print(f"CORR1061 {label} x={xk} " + " ".join(parts))
    # extremes / ordering facts
    for k in ("signals","density","ev_win","tk_win","ev_gross_mean","tk_net_mean"):
        order = sorted(rows, key=lambda y: rows[y][k])
        print(f"RANK1061 {k} ascending=" + "<".join(f"{y}({rows[y][k]:.4f})" if isinstance(rows[y][k],float) else f"{y}({rows[y][k]})" for y in order))
    print("TRIALS1061 trials=1; descriptive yearly signal/trade/win/mean + cross-year corr only, 0 new parameters, 0 search, 0 filter added; "
          "legs inherited 981/945/949/955, panel 942 ext; hist ~15000 param sets selection bias unchanged, no pass-line claim")
    print("NOTE1061 cause UNVERIFIED: corr across 5-6 yearly points (2026 partial, density-normalized but still incomplete year) cannot separate mechanism decay / market structure / limit-up ecology / sampling noise, "
          "2023 win rates rest on 12 signals/11 trades per seed, pooled ticket n is seeds x trades non-independent (no binomial significance), event vs ticket win differ by occupancy/single-pick selection; "
          "2026-12-09..11 isST placeholder unverified (942) may affect tail signals; dividend adjustment unverified; slippage beyond fixed 0.5% unverified; W4 auction-band fill unverified; "
          "delisted final-crash completeness unverified; pseudo-OOS. Paper only, no orders.")
    print("DONE1061")

if __name__ == "__main__":
    main()
