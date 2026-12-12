#!/usr/bin/env python3
"""1059 combo ex-2026: combo terminal after removing 2026 return-days vs
full-period / 2021-25 factor; descriptive only, trials=1.
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen
three legs cold_A/W4/panic, combine equal-weight monthly-rebalance net tau*c,
zero new parameters); format follows 1050 (P2 fixed table inputs via summarize).
Definition (declared once, no search): for each paired seed's combo equity curve
(eq[0]=1 at 2021-01-04, daily simple returns dated ret_dates=dates[1:]),
  full   = eq[-1]                       (2021-01-04..2026-12-11)
  ex2026 = prod(1+r_t) over ret-days with year<=2025   == 2021-25 factor
  f2026  = prod(1+r_t) over ret-days with year==2026 (to 2026-12-11, partial)
Identities asserted per seed: ex2026*f2026==full; ex2026==eq at last 2025
trading day (eq[0]=1). This is return-day removal from the full-period curve,
NOT a truncated re-run to 2025-12-31: no forced exit at 2025 year-end, trades
crossing into 2026 keep their pre-2026 MTM part, and 2026 monthly-rebalance
costs (embedded in the first return-day of each 2026 month by combine) are
removed together with 2026 returns. Same arithmetic for the three legs (0.5%
main tier) and main-board EW as context only. Annualised = factor^(252/ndays)-1
per seed, descriptive; 2026 annualised is partial-year arithmetic, not a
forecast. Panel 942 ext to 2026-12-11 (2026-12-09..11 isST placeholder False,
amount/turnover NaN, unverified). Window 2021-01-04..2026-12-11.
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

def ex2026_stats(name, eqs, ret_yrs, last25_idx):
    """eqs (S,T) -> per-seed full/ex2026/f2026 decomposition, printed medians."""
    eqs = np.atleast_2d(np.asarray(eqs, float))
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    m_pre, m_26 = ret_yrs <= 2025, ret_yrs == 2026
    full = eqs[:, -1]
    ex = np.prod(1 + rets[:, m_pre], axis=1)
    f26 = np.prod(1 + rets[:, m_26], axis=1)
    err1 = float(np.max(np.abs(ex * f26 - full)))
    err2 = float(np.max(np.abs(ex - eqs[:, last25_idx])))
    assert err1 < 1e-9 and err2 < 1e-9, (name, err1, err2)
    n_pre, n_26, n_all = int(m_pre.sum()), int(m_26.sum()), int(len(ret_yrs))
    def med(v): return float(np.median(v))
    def p(v, q): return float(np.percentile(v, q))
    ann = lambda f, n: f ** (252.0 / n) - 1
    logshare26 = np.log(f26) / np.log(full)   # full>1 for all curves here (checked in print range)
    print(f"EX2026_1059 {name} nseeds={len(eqs)} nret_pre={n_pre} nret_2026={n_26} nret_all={n_all} "
          f"full_med={med(full):.4f} full_p10={p(full,10):.4f} full_p90={p(full,90):.4f} full_min={full.min():.4f} full_max={full.max():.4f} "
          f"ex2026_med={med(ex):.4f} ex2026_p10={p(ex,10):.4f} ex2026_p90={p(ex,90):.4f} ex2026_min={ex.min():.4f} ex2026_max={ex.max():.4f} "
          f"f2026_med={med(f26):.4f} f2026_p10={p(f26,10):.4f} f2026_p90={p(f26,90):.4f} "
          f"full_over_ex_med={med(full/ex):.4f} ex_over_full_med={med(ex/full):.4f} drag_full_minus_ex_med={med(full-ex):.4f} "
          f"log_full_med={med(np.log(full)):.4f} log_ex_med={med(np.log(ex)):.4f} log_2026_med={med(np.log(f26)):.4f} "
          f"logshare2026_med={med(logshare26):.4f} logshare2026_p10={p(logshare26,10):.4f} logshare2026_p90={p(logshare26,90):.4f} "
          f"ann_full_med={med(ann(full,n_all)):.4f} ann_ex2026_med={med(ann(ex,n_pre)):.4f} ann_2026partial_med={med(ann(f26,n_26)):.4f} "
          f"seeds_ex_gt_full={int(np.sum(ex>full))}/{len(eqs)} seeds_f2026_lt1={int(np.sum(f26<1))}/{len(eqs)} "
          f"seeds_full_ge2={int(np.sum(full>=2))}/{len(eqs)} seeds_ex_ge2={int(np.sum(ex>=2))}/{len(eqs)} "
          f"identity_err_ex_times_f26_minus_full={err1:.2e} identity_err_ex_minus_eq_last2025={err2:.2e}")
    return full, ex, f26

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    last25 = max(i for i, d in enumerate(dates) if d <= "2025-12-31")
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} "
          f"panic_days_in_window={int((p.nDN[a:b]>=50).sum())} last2025_day={dates[last25]} first2026_ret_day={ret_dates[int(np.argmax(ret_yrs==2026))]} "
          f"ret_days_by_year=" + ",".join(f"{y}:{int(np.sum(ret_yrs==y))}" for y in range(2021, 2027)))
    print("CONV1059 legs/combine inherited 981 (945/949/955 frozen: cold_A 8slot hold10 lag1 close gate t-1; W4 open[.96,.97] next-close single-ticket 1wan lot; "
          "panic LD>=50 3slot hold10 t+1 close; sleeve1/3 monthly rebalance prior close, drift, net tau*c); "
          "ex2026=prod(1+r_t) ret-days year<=2025 from full curve (==2021-25 factor, ==eq at last2025 day), f2026=prod ret-days year==2026 to 2026-12-11 partial, "
          "full=eq[-1]; asserted ex*f2026=full per seed; return-day removal NOT truncated rerun (no 2025 year-end forced exit, 2026 rebalance costs removed with 2026 returns); "
          "annualised=factor^(252/ndays)-1 descriptive, 2026 partial not forecast; panel 942 ext, 2026-12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1059 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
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
            print(f"LEG1059 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1059 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        if cost == 0.005:
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    # anchor vs 981/959 published medians (4dp)
    exp = {0.0025: (3.3397, 1.0017), 0.005: (2.6656, 0.9457), 0.01: (1.6991, 0.8431)}
    for cost, (t_exp, f_exp) in exp.items():
        eqs = store[cost][1]; rets = eqs[:, 1:] / eqs[:, :-1] - 1
        f26 = np.prod(1 + rets[:, ret_yrs == 2026], axis=1)
        assert abs(float(np.median(eqs[:, -1])) - t_exp) < 5e-5, (cost, np.median(eqs[:, -1]))
        assert abs(float(np.median(f26)) - f_exp) < 5e-5, (cost, np.median(f26))
    assert abs(float(ew[-1]) - 1.3572) < 5e-5
    print("ASSERT1059 combo term_med 0.25/0.5/1%=3.3397/2.6656/1.6991 and f2026_med=1.0017/0.9457/0.8431 and EW term=1.3572 match 981/959 output 4dp")
    # ---- 1059 core: ex-2026 decomposition ----
    for cost in COSTS:
        ex2026_stats(f"combo cost={cost:.3%}", store[cost][1], ret_yrs, last25)
    legs05 = store[0.005][0]
    for leg in ("cold", "w4", "panic"):
        ex2026_stats(f"{leg} cost=0.500%", legs05[leg], ret_yrs, last25)
    ex2026_stats("ew_mainboard", ew[None, :], ret_yrs, last25)
    # yearly factors (combo, all tiers) for the 2021-25 vs 2026 context
    for cost in COSTS:
        eqs = store[cost][1]; rets = eqs[:, 1:] / eqs[:, :-1] - 1
        yrs = {y: float(np.median(np.prod(1 + rets[:, ret_yrs == y], axis=1))) for y in range(2021, 2027)}
        pre = [yrs[y] for y in range(2021, 2026)]
        print(f"YEAR1059 combo cost={cost:.3%} " + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
              + f" yr2021-25_med_of_yearly={np.median(pre):.4f} yr2021-25_min={min(pre):.4f} yr2021-25_max={max(pre):.4f} "
              f"prod_yearly_medians_2021-25={np.prod(pre):.4f} prod_yearly_medians_all={np.prod([yrs[y] for y in range(2021,2027)]):.4f} "
              f"note=prod_of_medians_ne_ex2026_median_medians_not_multiplicative")
    print("TRIALS1059 trials=1; one declared return-day-removal decomposition (ex2026 vs full vs 2021-25), 0 new parameters, 0 search; "
          "legs/combine inherited 981/945/949/955, panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE1059 ex2026 is arithmetic on the full-period curve, not a tradable/truncated strategy and not evidence 2026 could have been avoided ex ante; "
          "2026 is partial to 2026-12-11 (Dec incomplete) and 2026-12-09..11 isST placeholder False/amount NaN unverified (942), so f2026/full carry that unverified tail, ex2026 does not; "
          "medians across seeds are not multiplicative (median ex * median f2026 != median full in general; per-seed identity asserted); "
          "pseudo-OOS (legs selected knowing 2021-2026 outcomes); dividend adjustment unverified; slippage beyond fixed cost unverified; "
          "W4 auction-band fill unverified; delisted final-crash completeness unverified; rebalance tau*c convention unverified; "
          "combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1059")

if __name__ == "__main__":
    main()
