#!/usr/bin/env python3
"""1056 combo rolling pseudo-OOS: 24-month windows, 12-month step, five windows,
factor / weekly t / vs equal-weight; frozen, zero retuning. Paper only, no orders.

Engine imported from ~/workspace/helper981/run.py (Panel, run_cold/run_w4/
run_panic, combine monthly rebalance; legs 945/949/955 frozen, combo convention
identical to 981/1049: sleeve 1/3, monthly rebalance at prior close, intra-month
drift, rebalance cost tau*c deducted, 30 paired seeds, panic deterministic).
Panel ~/workspace/helper942 two npz; window 2021-01-04..2026-12-11
(2026-12-09..11 isST placeholder False, amount/turnover NaN, unverified - 942).

Five windows (24 calendar months, step 12 months), declared once, not searched:
  W1 2021-01..2022-12   W2 2022-01..2023-12   W3 2023-01..2024-12
  W4 2024-01..2025-12   W5 2025-01..2026-12 (to 2026-12-11; Dec-2026 partial,
  9 trading days, so W5 is 23 full months + partial Dec)
Adjacent windows share 12 months: the five windows are NOT independent.

Method = slicing the frozen full-sample curves (981 segment/year/roll
convention), NOT restarting legs at each window start: positions/slots carry
across window boundaries at MTM, no capital reset, no re-selection.
Window factor per seed = eq[end]/eq[anchor], anchor = last trading day before
the start month (W1 anchor = 2021-01-04 curve origin, eq=1; first return day
2021-01-05), end = last trading day of the end month (W5: 2026-12-11).
Reported: per-seed factor median/p10/p90, median-curve factor (reconciles with
981 roll2021-2022..roll2024-2025 at 0.5%), within-window MDD median (sliced
curve renormalised at anchor), seeds with factor>1 and factor>EW factor.
Weekly t: W-FRI log returns of the sliced curve (anchor..end), t =
mean/(sd/sqrt(nweeks)) per seed, median/p10/p90 across seeds; vs-EW t = same
on weekly log-diff vs main-board equal-weight sliced at the same anchor/end
(959 convention). EW factor per window reported (cost-independent).
Costs 0.25%/0.5%/1% all reported; 0.5% is the main tier. Leg window factors/
weekly t at 0.5% only, for context.

PSEUDO out-of-sample, explicitly: leg definitions and combo weights were
selected knowing full 2021-2026 outcomes (historical ~15000 parameter sets);
every window is inside the selection sample. Freezing parameters across windows
tests temporal stability only; it does NOT create true OOS evidence and does
not upgrade any conclusion. trials=1, zero new parameters, zero search.
Offline: reads local npz only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

WINDOWS = [("W1", "2021-01", "2022-12"), ("W2", "2022-01", "2023-12"),
           ("W3", "2023-01", "2024-12"), ("W4", "2024-01", "2025-12"),
           ("W5", "2025-01", "2026-12")]

def weekly_t(eqs, dates_slice, ew_w):
    """Per-seed weekly self t and vs-EW diff t on sliced curves (959 W-FRI)."""
    ts, te, nw = [], [], None
    for k in range(len(eqs)):
        lw = eng.weekly_log(eqs[k], dates_slice)
        nw = len(lw)
        v = lw.values
        ts.append(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        assert len(diff) == len(v)
        te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    return np.array(ts), np.array(te), nw

def window_stats(name, eqs, dates, anchor, end, ew):
    """eqs (S,T) full curves; slice anchor..end. Returns dict of arrays."""
    sl = eqs[:, anchor:end + 1]
    dsl = dates[anchor:end + 1]
    ew_sl = ew[anchor:end + 1]
    ew_w = eng.weekly_log(ew_sl, dsl)
    fac = sl[:, -1] / sl[:, 0]
    med_curve = np.median(sl, axis=0)
    fac_medcurve = float(med_curve[-1] / med_curve[0])
    mdds = np.array([eng.mdd(s / s[0]) for s in sl])
    ts, te, nw = weekly_t(sl, dsl, ew_w)
    # diagnostics: weekly-log sum vs window log factor (empty W-FRI bins dropped
    # by weekly_log, 959 convention, so sums need not match), median-curve MDD dates
    wk_sums = np.array([eng.weekly_log(sl[k], dsl).values.sum() for k in range(len(sl))])
    pk = np.maximum.accumulate(med_curve); dd = med_curve / pk - 1
    tr_i = int(np.argmin(dd)); pk_i = int(np.argmax(med_curve[:tr_i + 1])) if tr_i > 0 else 0
    ew_fac = float(ew_sl[-1] / ew_sl[0])
    ew_t = float(ew_w.values.mean() / (ew_w.values.std(ddof=1) / np.sqrt(len(ew_w))))
    return dict(fac=fac, fac_medcurve=fac_medcurve, mdds=mdds, ts=ts, te=te,
                nw=nw, ew_fac=ew_fac, ew_t=ew_t, ratio=fac / ew_fac,
                wk_sum_med=float(np.median(wk_sums)), mdd_peak=dsl[pk_i], mdd_trough=dsl[tr_i],
                mdd_medcurve=float(dd[tr_i]))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1056 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW1056 {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1056 five 24mo windows step12mo W1=2021-01..2022-12 W2=2022-01..2023-12 W3=2023-01..2024-12 W4=2024-01..2025-12 "
          "W5=2025-01..2026-12(to 2026-12-11, Dec partial 9 trading days); slicing frozen full-sample combo/leg curves (981 seg/yr/roll convention), "
          "NOT restart rerun, positions carry across boundary at MTM; factor=eq[end]/eq[anchor], anchor=last trading day before start month (W1 anchor 2021-01-04 eq=1); "
          "weekly t=W-FRI log rets of sliced curve mean/(sd/sqrt(nweeks)) per seed median/p10/p90, vsEW=weekly log-diff t vs main-board EW same slice (959); "
          "adjacent windows share 12mo, not independent; PSEUDO-OOS: legs/weights selected knowing full 2021-2026 (~15000 hist param sets), "
          "every window inside selection sample, freezing tests stability only, no conclusion upgrade; trials=1 zero new params")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1056 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    # window anchors/ends
    win_idx = []
    for nm, sm, em in WINDOWS:
        before = [i for i, d in enumerate(dates) if d < sm + "-01"]
        anchor = before[-1] if before else 0
        end = max(i for i, d in enumerate(dates) if d[:7] <= em)
        win_idx.append((nm, sm, em, anchor, end))
        print(f"WINDEF1056 {nm} months={sm}..{em} anchor={dates[anchor]} first_ret_day={dates[anchor+1]} end={dates[end]} "
              f"ret_days={end-anchor} overlap_with_prev={'12mo' if nm != 'W1' else 'none'}")
    exp_combo = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    exp_leg = {0.0025: dict(cold=2.4714, w4=4.8644, panic=2.4369),
               0.005: dict(cold=1.9978, w4=3.4146, panic=2.2082),
               0.01: dict(cold=1.3029, w4=1.6782, panic=1.8118)}
    exp_roll05 = {"W1": 1.4988, "W2": 1.3593, "W3": 1.3603, "W4": 1.6521}  # 981 CURVE959 roll, median curve
    store = {}
    for cost in eng.COSTS:
        legs = {}; legs_tr = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]
            eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = eng.run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = eng.run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
                eqs.append(eq); legs_tr.setdefault(leg, []).append(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = q(legs[leg][:, -1])
            assert abs(tm - exp_leg[cost][leg]) < 5e-5, (leg, cost, tm)
            print(f"LEG1056 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={q([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:] / legs["cold"][sd][:-1] - 1,
                           legs["w4"][sd][1:] / legs["w4"][sd][:-1] - 1,
                           legs["panic"][0][1:] / legs["panic"][0][:-1] - 1])
            eq, turns, _ = eng.combine(lr, dates, "eq", cost)
            eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net)
        bm = float(np.median(eqs_net[:, -1]))
        assert abs(bm - exp_combo[cost]) < 5e-5, (cost, bm)
        tm, t10, t90 = q(eqs_net[:, -1]); dm, d10, d90 = q([eng.mdd(e) for e in eqs_net])
        print(f"COMBO1056 eq3net cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={exp_combo[cost]:.4f}")
        if cost == 0.005:
            eng.summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"):
                eng.summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    # ---- five windows, combo, three tiers ----
    for cost in eng.COSTS:
        legs, eqs_net = store[cost]
        for nm, sm, em, anchor, end in win_idx:
            st = window_stats(nm, eqs_net, dates, anchor, end, ew)
            fm, f10, f90 = q(st["fac"]); mm, m10, m90 = q(st["mdds"])
            tsm, ts10, ts90 = q(st["ts"]); tem, te10, te90 = q(st["te"])
            rm, r10, r90 = q(st["ratio"])
            if cost == 0.005 and nm in exp_roll05:
                assert abs(st["fac_medcurve"] - exp_roll05[nm]) < 5e-5, (nm, st["fac_medcurve"])
            print(f"WIN1056 combo {nm} {sm}..{em} cost={cost:.3%} ret_days={end-anchor} nweeks={st['nw']} "
                  f"factor_med={fm:.4f} factor_p10={f10:.4f} factor_p90={f90:.4f} factor_medcurve={st['fac_medcurve']:.4f} "
                  f"mdd_med={mm:.4f} mdd_p10={m10:.4f} mdd_p90={m90:.4f} "
                  f"weekly_t_med={tsm:.4f} weekly_t_p10={ts10:.4f} weekly_t_p90={ts90:.4f} "
                  f"vsEW_t_med={tem:.4f} vsEW_t_p10={te10:.4f} vsEW_t_p90={te90:.4f} "
                  f"ew_factor={st['ew_fac']:.4f} ew_weekly_t={st['ew_t']:.4f} "
                  f"ratio_vsEW_med={rm:.4f} ratio_p10={r10:.4f} ratio_p90={r90:.4f} "
                  f"seeds_factor_gt1={int((st['fac']>1).sum())}/30 seeds_factor_gtEW={int((st['fac']>st['ew_fac']).sum())}/30 "
                  f"seeds_vsEW_t_gt0={int((st['te']>0).sum())}/30")
            if cost == 0.005:
                print(f"DIAG1056 combo {nm} weekly_logsum_med={st['wk_sum_med']:.4f} log_factor_med={np.log(fm):.4f} "
                      f"gap={st['wk_sum_med']-np.log(fm):.4f} medcurve_mdd={st['mdd_medcurve']:.4f} "
                      f"mdd_peak={st['mdd_peak']} mdd_trough={st['mdd_trough']}")
    # ---- leg windows at 0.5% (context) ----
    legs05, _ = store[0.005]
    for leg in ("cold", "w4", "panic"):
        eqs = np.repeat(legs05[leg], 30, axis=0) if leg == "panic" else legs05[leg]
        for nm, sm, em, anchor, end in win_idx:
            st = window_stats(nm, eqs, dates, anchor, end, ew)
            fm, f10, f90 = q(st["fac"]); tsm, ts10, ts90 = q(st["ts"]); tem, te10, te90 = q(st["te"])
            print(f"WINLEG1056 {leg} {nm} {sm}..{em} cost=0.500% nweeks={st['nw']} "
                  f"factor_med={fm:.4f} factor_p10={f10:.4f} factor_p90={f90:.4f} factor_medcurve={st['fac_medcurve']:.4f} "
                  f"mdd_med={q(st['mdds'])[0]:.4f} weekly_t_med={tsm:.4f} weekly_t_p10={ts10:.4f} weekly_t_p90={ts90:.4f} "
                  f"vsEW_t_med={tem:.4f} vsEW_t_p10={te10:.4f} vsEW_t_p90={te90:.4f} ew_factor={st['ew_fac']:.4f} "
                  f"seeds_factor_gt1={int((st['fac']>1).sum())}/30 seeds_factor_gtEW={int((st['fac']>st['ew_fac']).sum())}/30")
    # ---- summary counts across windows (0.5% main + tiers) ----
    for cost in eng.COSTS:
        _, eqs_net = store[cost]
        facs, tes, tss, ratios = [], [], [], []
        for nm, sm, em, anchor, end in win_idx:
            st = window_stats(nm, eqs_net, dates, anchor, end, ew)
            facs.append(float(np.median(st["fac"]))); tes.append(float(np.median(st["te"])))
            tss.append(float(np.median(st["ts"]))); ratios.append(float(np.median(st["ratio"])))
        print(f"SUM1056 combo cost={cost:.3%} window_factor_meds={'/'.join(f'{x:.4f}' for x in facs)} "
              f"windows_factor_gt1={sum(x>1 for x in facs)}/5 min_factor_med={min(facs):.4f} max_factor_med={max(facs):.4f} "
              f"window_weekly_t_meds={'/'.join(f'{x:.4f}' for x in tss)} windows_t_gt2={sum(x>2 for x in tss)}/5 "
              f"window_vsEW_t_meds={'/'.join(f'{x:.4f}' for x in tes)} windows_vsEW_t_gt0={sum(x>0 for x in tes)}/5 "
              f"windows_vsEW_t_gt2={sum(x>2 for x in tes)}/5 window_ratio_meds={'/'.join(f'{x:.4f}' for x in ratios)} "
              f"windows_ratio_gt1={sum(x>1 for x in ratios)}/5")
    print("ASSERT1056 combo term medians 3.3397/2.6656/1.6991 and leg term medians vs P2 (4dp, in-script); "
          "0.5% median-curve W1-W4 factors vs 981 roll2021-2022..roll2024-2025 1.4988/1.3593/1.3603/1.6521 (4dp, in-script); W5 has no 981 counterpart (2025-2026, Dec partial)")
    print("TRIALS1056 trials=1; descriptive rolling-window stability only (5 windows x 3 cost tiers combo + legs 0.5% context, same slicing), "
          "0 new parameters, 0 search, 0 retuning, no filter; engine 981 combine, legs 945/949/955 frozen, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed, pseudo-OOS only")
    print("NOTE1056 adjacent windows share 12 months (5 windows span 2021-01..2026-12, ~3 non-overlapping 24mo blocks at most), window t values not independent across windows; "
          "per-seed t/factor spread understates uncertainty (30 seeds share signal pools, panic deterministic); "
          "slicing carries positions across boundaries (no restart), window factor includes MTM of trades entered before window start; "
          "W5 Dec-2026 partial to 2026-12-11 and 2026-12-09..11 isST placeholder False/amount NaN unverified (942); "
          "dividend adjustment unverified; slippage/auction-band fill beyond fixed cost unverified; delisted final-crash completeness unverified; "
          "rebalance tau*c combined convention unverified; three sleeves vs single-stock decision conflict, research only. Paper only, no orders.")
    print("DONE1056")

if __name__ == "__main__":
    main()
