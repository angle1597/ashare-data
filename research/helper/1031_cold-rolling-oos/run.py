#!/usr/bin/env python3
"""1031 cold-pool v2 (cold_A) rolling pseudo-OOS: 12m train / 6m test, step 6m.
Frozen rule, ZERO tuning: the training window is record-only (no parameter
selection, no refit) -- this is NOT rolling parameter optimisation, it is a
frozen rule sliced into windows (pseudo-OOS; the rule was selected knowing
2021-2026 outcomes, hist ~15000 param sets). True OOS runs from the freeze
date 2026-12-12 and is unverified (no data yet).
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen
legs via 959/964): cold_A 8 slots hold10 lag1 close (gate t-1: main-board EW
level > MA20), candidates maskA at t-1 (elig & r20 pct>0.6 & off60 pct<=0.2 &
amt20 pct<=0.2), entry t close, sealed limit-up excluded, exit t+10 close
(limit-down/suspension defer). W4/panic/combo run only to fill the P2 table
(1005 convention). Panel 942 ext to 2026-12-11 (2026-12-09..11 isST
placeholder False, amount/turnover NaN, unverified). Window 2021-01-04..
2026-12-11, 30 seeds, costs 0.25/0.5/1%.
Windows: train starts 2021-01,2021-07,...,2025-07 (10 windows = trials);
train = 12 calendar months, test = next 6 calendar months, step 6m; test
windows are contiguous and non-overlapping (2022-01..2026-12-11, last test
2026-07..2026-12-11 incomplete, Dec partial). Factor = product of daily
simple returns whose return-date lies in the window, on the CONTINUOUS cold
curve (slots/positions carry across window boundaries, no restart, no cash
reset) -- same slicing convention as 959/1005 yearly/rolling factors.
Weekly returns = sum of daily log returns in the test window grouped by ISO
year-week (first/last partial weeks included); t = mean/(sd/sqrt(n)) per
seed, reported as median/p10/p90 across 30 seeds; vs-EW t on weekly log
differences vs main-board equal weight over the same weeks. Trade count =
cold trades with entry date in test window (median across seeds + seed0);
carried-in positions contribute to the factor but are not counted as entered.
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

def add_months(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]) - 1 + k
    return f"{y + m//12:04d}-{m%12 + 1:02d}"

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates]); ret_months = [x[:7] for x in ret_dates]
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1031 cold_A frozen zero-tuning rolling pseudo-OOS 12m-train(record-only,no selection/refit)/6m-test step6m, 10 windows=trials; continuous-curve slicing (carry across boundaries, no restart); weekly=log-return sums by ISO week incl partial first/last, t per seed median/p10/p90 across 30 seeds; EW=main-board equal weight same weeks; trades=entries in test window; engine 981 (945/949/955 frozen), panel 942 ext, true OOS from 2026-12-12 freeze unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1031 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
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
            print(f"LEG1031 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1031 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    # baseline reconciliation vs 1005
    cold05 = store[0.005][0]["cold"]
    assert abs(float(np.median(cold05[:, -1])) - 1.9978) < 5e-5, np.median(cold05[:, -1])
    assert abs(float(np.median(store[0.0025][0]["cold"][:, -1])) - 2.4714) < 5e-5
    assert abs(float(np.median(store[0.01][0]["cold"][:, -1])) - 1.3029) < 5e-5
    assert abs(float(np.median(store[0.005][1][:, -1])) - 2.6656) < 5e-5
    assert abs(float(np.median(store[0.005][0]["w4"][:, -1])) - 3.4146) < 5e-5
    assert abs(float(store[0.005][0]["panic"][0, -1]) - 2.2082) < 5e-5
    print(f"ASSERT1031 cold_term_med_05={np.median(cold05[:,-1]):.4f} expected1005=1.9978 cold_025={np.median(store[0.0025][0]['cold'][:,-1]):.4f} cold_100={np.median(store[0.01][0]['cold'][:,-1]):.4f} combo05={np.median(store[0.005][1][:,-1]):.4f} w4_05={np.median(store[0.005][0]['w4'][:,-1]):.4f} panic05={store[0.005][0]['panic'][0,-1]:.4f} ew={ew[-1]:.4f}")

    # ---- rolling windows on cold leg ----
    ret_month_arr = np.array(ret_months)
    iso_week = np.array([f"{d.isocalendar()[0]}-W{d.isocalendar()[1]:02d}"
                         for d in pd.to_datetime(ret_dates)])
    cold_rets = {c: store[c][0]["cold"][:, 1:] / store[c][0]["cold"][:, :-1] - 1 for c in COSTS}
    ew_rets = ew[1:] / ew[:-1] - 1
    cold_tr05 = store[0.005][2]["cold"]
    def window_factor(rets2d, mask):
        return np.prod(1 + rets2d[:, mask], axis=1)
    def weekly_series(logrets_1d, mask):
        s = pd.Series(logrets_1d[mask]).groupby(iso_week[mask]).sum()
        return s.values
    def tstat(x):
        x = np.asarray(x, float)
        if len(x) < 3 or x.std(ddof=1) == 0: return float('nan')
        return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))
    starts = [add_months("2021-01", 6 * k) for k in range(10)]
    rows = []
    for wi, tr_start in enumerate(starts, 1):
        te_start, te_end = add_months(tr_start, 12), add_months(tr_start, 18)
        tr_mask = (ret_month_arr >= tr_start) & (ret_month_arr < te_start)
        te_mask = (ret_month_arr >= te_start) & (ret_month_arr < te_end)
        te_dates = [d for d, m in zip(ret_dates, te_mask) if m]
        tr_dates = [d for d, m in zip(ret_dates, tr_mask) if m]
        # factors
        tr_f = window_factor(cold_rets[0.005], tr_mask)
        te_f = window_factor(cold_rets[0.005], te_mask)
        ew_tr = float(np.prod(1 + ew_rets[tr_mask])); ew_te = float(np.prod(1 + ew_rets[te_mask]))
        # weekly t (0.5%)
        ew_wk = weekly_series(np.log1p(ew_rets), te_mask)
        t_self, t_vs = [], []
        for sd in range(30):
            wk = weekly_series(np.log1p(cold_rets[0.005][sd]), te_mask)
            assert len(wk) == len(ew_wk)
            t_self.append(tstat(wk)); t_vs.append(tstat(wk - ew_wk))
        # trades: entry/exit/overlap in test window (panel indices)
        te_lo = a + 1 + int(np.argmax(te_mask)); te_hi = a + 1 + int(len(te_mask) - 1 - np.argmax(te_mask[::-1]))
        entered = [sum(te_lo <= tr[0] <= te_hi for tr in cold_tr05[sd]) for sd in range(30)]
        exited = [sum(te_lo <= tr[1] <= te_hi for tr in cold_tr05[sd]) for sd in range(30)]
        carried = [sum(tr[0] < te_lo <= tr[1] for tr in cold_tr05[sd]) for sd in range(30)]
        # funnel: gate-open share + maskA candidate count on test days (t-1 candidates for entry day t)
        gate_days = p.above[te_lo-1:te_hi]  # above[t-1] for t in [te_lo, te_hi]
        cand_counts = p.maskA[te_lo-1:te_hi].sum(axis=1)
        elig_counts = p.elig[te_lo-1:te_hi].sum(axis=1)
        cost_f = {c: float(np.median(window_factor(cold_rets[c], te_mask))) for c in COSTS}
        row = dict(wi=wi, tr_start=tr_start, te_start=te_start, te_end=te_end,
                   tr_lo=tr_dates[0], tr_hi=tr_dates[-1], te_lo_d=te_dates[0], te_hi_d=te_dates[-1],
                   n_te_days=int(te_mask.sum()), n_weeks=len(ew_wk),
                   tr_med=float(np.median(tr_f)), tr_p10=float(np.percentile(tr_f, 10)), tr_p90=float(np.percentile(tr_f, 90)),
                   ew_tr=ew_tr, te_med=float(np.median(te_f)), te_p10=float(np.percentile(te_f, 10)),
                   te_p90=float(np.percentile(te_f, 90)), te_mean=float(np.mean(te_f)),
                   seeds_gt1=int((te_f > 1).sum()), seeds_gt_ew=int((te_f > ew_te).sum()),
                   ew_te=ew_te, ratio=float(np.median(te_f) / ew_te),
                   t_med=float(np.median(t_self)), t_p10=float(np.percentile(t_self, 10)), t_p90=float(np.percentile(t_self, 90)),
                   tvs_med=float(np.median(t_vs)), tvs_p10=float(np.percentile(t_vs, 10)), tvs_p90=float(np.percentile(t_vs, 90)),
                   entered_med=float(np.median(entered)), entered_seed0=int(entered[0]),
                   exited_med=float(np.median(exited)), carried_med=float(np.median(carried)),
                   gate_frac=float(gate_days.mean()), cand_med=float(np.median(cand_counts)),
                   elig_med=float(np.median(elig_counts)), cost_f=cost_f, te_f=te_f)
        rows.append(row)
        print(f"WIN1031 w{wi} train={row['tr_lo']}..{row['tr_hi']} train_factor_med={row['tr_med']:.4f} p10={row['tr_p10']:.4f} p90={row['tr_p90']:.4f} train_ew={ew_tr:.4f} "
              f"test={row['te_lo_d']}..{row['te_hi_d']} n_days={row['n_te_days']} n_weeks={row['n_weeks']} "
              f"test_factor_med={row['te_med']:.4f} p10={row['te_p10']:.4f} p90={row['te_p90']:.4f} mean={row['te_mean']:.4f} seeds_gt1={row['seeds_gt1']}/30 seeds_gt_ew={row['seeds_gt_ew']}/30 "
              f"ew_factor={ew_te:.4f} ratio_med_over_ew={row['ratio']:.4f} "
              f"weekly_t_med={row['t_med']:.2f} t_p10={row['t_p10']:.2f} t_p90={row['t_p90']:.2f} "
              f"vsEW_t_med={row['tvs_med']:.2f} tvs_p10={row['tvs_p10']:.2f} tvs_p90={row['tvs_p90']:.2f} "
              f"entered_med={row['entered_med']:.1f} entered_seed0={row['entered_seed0']} exited_med={row['exited_med']:.1f} carried_in_med={row['carried_med']:.1f} "
              f"gate_open_frac={row['gate_frac']:.4f} maskA_cand_med={row['cand_med']:.1f} elig_med={row['elig_med']:.1f}")
        print(f"WINCOST1031 w{wi} test={row['te_lo_d']}..{row['te_hi_d']} factor_med_025={cost_f[0.0025]:.4f} factor_med_05={cost_f[0.005]:.4f} factor_med_100={cost_f[0.01]:.4f} ew={ew_te:.4f}")
    # pooled across contiguous test windows 2022-01..2026-12-11
    pooled_mask = ret_month_arr >= "2022-01"
    pooled_f = window_factor(cold_rets[0.005], pooled_mask)
    prod_win_med = float(np.prod([r['te_med'] for r in rows]))
    ew_pooled = float(np.prod(1 + ew_rets[pooled_mask]))
    # identity: per-seed product of window factors == pooled factor
    prod_seed = np.prod(np.array([r['te_f'] for r in rows]), axis=0)
    assert np.max(np.abs(prod_seed - pooled_f)) < 1e-9
    print(f"POOL1031 test_span=2022-01..2026-12-11 n_windows={len(rows)} pooled_factor_med={np.median(pooled_f):.4f} p10={np.percentile(pooled_f,10):.4f} p90={np.percentile(pooled_f,90):.4f} "
          f"prod_of_window_medians={prod_win_med:.4f} ew_pooled={ew_pooled:.4f} "
          f"windows_med_gt1={sum(r['te_med']>1 for r in rows)}/{len(rows)} windows_med_gt_ew={sum(r['te_med']>r['ew_te'] for r in rows)}/{len(rows)} "
          f"windows_t_med_pos={sum(r['t_med']>0 for r in rows)}/{len(rows)} windows_tvs_med_pos={sum(r['tvs_med']>0 for r in rows)}/{len(rows)} "
          f"window_factor_med_min={min(r['te_med'] for r in rows):.4f} max={max(r['te_med'] for r in rows):.4f} median_of_window_meds={np.median([r['te_med'] for r in rows]):.4f} "
          f"weekly_t_med_min={min(r['t_med'] for r in rows):.2f} max={max(r['t_med'] for r in rows):.2f} vsEW_t_med_min={min(r['tvs_med'] for r in rows):.2f} max={max(r['tvs_med'] for r in rows):.2f} "
          f"entered_total_med_sum={sum(r['entered_med'] for r in rows):.1f}")
    # first-half vs second-half of test span (descriptive split at 2024-07 test start)
    for nm, sel in (("test2022-01..2024-06", rows[:5]), ("test2024-07..2026-12-11", rows[5:])):
        f = np.prod(np.array([r['te_f'] for r in sel]), axis=0)
        print(f"HALF1031 {nm} n_windows={len(sel)} factor_med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} ew={np.prod([r['ew_te'] for r in sel]):.4f} windows_med_gt1={sum(r['te_med']>1 for r in sel)}/{len(sel)} windows_med_gt_ew={sum(r['te_med']>r['ew_te'] for r in sel)}/{len(sel)}")
    print("TRIALS1031 trials=10 windows (12m train record-only / 6m test, step 6m); 0 new parameters, 0 search, 0 refit in training windows -- frozen-rule window slicing, pseudo-OOS only; hist ~15000 param sets selection bias unchanged; true OOS from 2026-12-12 freeze unverified")
    print("NOTE1031 test windows contiguous non-overlapping 2022-01..2026-12-11 (last incomplete, Dec-2026 to 12-11, 2026-12-09..11 isST placeholder False unverified, 942); continuous curve, positions carry across boundaries (carried_in_med per window), no restart/cash drag; weekly t on ~26 ISO weeks incl partial first/last, low power, weekly returns autocorrelated via 10d holds so t overstated vs independent; medians across seeds not additive (prod of window medians != pooled median, both printed); train factor record-only, never used to select anything; dividend adjustment unverified; slippage beyond fixed cost unverified; delisted final-crash completeness unverified; cold leg alone here, single-stock decision conflict n/a (8-slot leg, research only). Paper only, no orders.")
    print("DONE1031")

if __name__ == "__main__":
    main()
