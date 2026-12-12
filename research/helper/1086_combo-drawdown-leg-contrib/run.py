#!/usr/bin/env python3
"""1086 combo max-drawdown interval: three-leg daily-return cumulation inside
the drawdown, descriptive only. Paper only, no orders.

Engine imported from ~/workspace/helper981/run.py (Panel, run_cold/run_w4/
run_panic, combine_attr/combine/summarize; legs 945/949/955 frozen, combo =
sleeve 1/3, monthly rebalance at prior close, intra-month drift, rebalance
cost tau*c deducted, 30 paired seeds cold s + W4 s + panic deterministic).
Panel ~/workspace/helper942 two npz; window 2021-01-04..2026-12-11
(2026-12-09..11 isST placeholder False, amount/turnover NaN, unverified - 942).

Definitions declared once, not searched:
- Primary interval: max drawdown of the pointwise-median combo curve
  (median across 30 seeds each day, 0.5% main tier): peak = argmax eq up to
  trough, trough = argmin(eq/running_max-1), depth = eq[trough]/eq[peak]-1.
  This fixed peak..trough interval is then applied to every seed.
- Per seed inside the fixed interval: leg cumulative factor =
  leg_eq[trough]/leg_eq[peak] (= product of leg daily simple returns over
  return days peak+1..trough); exact contribution = sum of drift-weighted
  daily attribution (981 combine_attr) over the interval / combo_eq[peak],
  rebalance-cost term separate; asserted exact+cost == combo factor-1.
  Share of loss = exact contribution / (combo factor-1).
- Secondary: each seed's OWN max-drawdown interval (same peak/trough rule on
  its own curve): depth/peak/trough/duration distribution and leg factors /
  exact contributions inside own interval.
- Same fixed-interval computation repeated at 0.25%/1% (interval re-derived
  from that tier's median curve) for tier context. Main tier 0.5%.
- Monthly checkpoints: cumulative exact contribution (median across seeds)
  at each month-end inside the primary interval.
trials=1, zero new parameters, zero search. Offline: reads local npz only."""
import os, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def dd_interval(eq):
    """eq 1-D curve -> (peak_idx, trough_idx, depth). Peak = first argmax up to trough."""
    pk = np.maximum.accumulate(eq)
    dd = eq / pk - 1
    tr = int(np.argmin(dd))
    pe = int(np.argmax(eq[:tr + 1]))
    return pe, tr, float(eq[tr] / eq[pe] - 1)

def interval_stats(eqs_net, contribs, cost_terms, leg_eq, pe, tr):
    """Per-seed combo factor, leg factors, exact contributions over pe..tr."""
    combo_fac = eqs_net[:, tr] / eqs_net[:, pe]
    exact = contribs[:, :, pe:tr].sum(axis=2) / eqs_net[:, pe][:, None]  # (30,3)
    cst = cost_terms[:, pe:tr].sum(axis=1) / eqs_net[:, pe]
    assert np.max(np.abs(exact.sum(1) + cst - (combo_fac - 1))) < 1e-9
    leg_fac = {leg: leg_eq[leg][:, tr] / leg_eq[leg][:, pe] for leg in leg_eq}
    share = exact / (combo_fac - 1)[:, None]
    return combo_fac, leg_fac, exact, cst, share

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1086 legs=945/949/955 frozen via 981 (cold_A 8slot hold10/W4 open[.96,.97] next-close/panic LD>=50 3slot hold10); eq sleeve1/3 monthly rebalance prior close, drift, net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); primary interval=max-DD peak..trough of pointwise-median combo curve (0.5% main), fixed for all seeds; leg cum factor=leg_eq[trough]/leg_eq[peak]=prod daily rets in interval; exact contrib=drift-weighted daily attribution sum/combo_eq[peak] + cost separate, asserted; secondary=each seed own max-DD interval; descriptive only")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1086 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    store = {}
    expected = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    for cost in eng.COSTS:
        legs = {}; ntr0 = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]
            eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr_ = eng.run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr_ = eng.run_w4(p, a, b, cost, sd, by)
                else: eq, tr_, _ = eng.run_panic(p, a, b, cost, sd)
                eqs.append(eq)
                if sd == 0: ntr0[leg] = len(tr_)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = eng.stats(legs[leg][:, -1])
            print(f"LEG1086 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []; contribs = []; cost_terms = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:] / legs["cold"][sd][:-1] - 1,
                           legs["w4"][sd][1:] / legs["w4"][sd][:-1] - 1,
                           legs["panic"][0][1:] / legs["panic"][0][:-1] - 1])
            eq, turns, contrib, ct = eng.combine_attr(lr, dates, cost)
            eq_chk, _, _ = eng.combine(lr, dates, "eq", cost)
            assert np.max(np.abs(eq - eq_chk)) < 1e-12
            eqs_net.append(eq); turns_all += turns; contribs.append(contrib); cost_terms.append(ct)
        eqs_net = np.array(eqs_net); contribs = np.array(contribs); cost_terms = np.array(cost_terms)
        leg_eq = {"cold": legs["cold"], "w4": legs["w4"],
                  "panic": np.repeat(legs["panic"], 30, axis=0)}
        store[cost] = (legs, leg_eq, eqs_net, contribs, cost_terms)
        term_med = float(np.median(eqs_net[:, -1]))
        assert abs(term_med - expected[cost]) < 5e-5, (cost, term_med)
        dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs_net])
        print(f"COMBO1086 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in ("cold", "w4", "panic"):
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1086 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981 P2 (4dp); combine_attr==combine asserted per seed/tier")

    # ---- fixed median-curve max-DD interval, all tiers ----
    for cost in eng.COSTS:
        legs, leg_eq, eqs_net, contribs, cost_terms = store[cost]
        med = np.median(eqs_net, axis=0)
        pe, tr, depth = dd_interval(med)
        combo_fac, leg_fac, exact, cst, share = interval_stats(eqs_net, contribs, cost_terms, leg_eq, pe, tr)
        cm, c10, c90 = q(combo_fac)
        print(f"TIERDD1086 cost={cost:.3%} peak={dates[pe]} trough={dates[tr]} ret_days={tr-pe} medcurve_peak_eq={med[pe]:.4f} medcurve_trough_eq={med[tr]:.4f} medcurve_depth={depth:.4f} "
              f"combo_fac_med={cm:.4f} combo_fac_p10={c10:.4f} combo_fac_p90={c90:.4f} "
              + " ".join(f"{leg}_fac_med={np.median(leg_fac[leg]):.4f}" for leg in ("cold", "w4", "panic"))
              + " " + " ".join(f"exact_{leg}_med={np.median(exact[:,i]):.4f}" for i, leg in enumerate(("cold", "w4", "panic")))
              + f" cost_med={np.median(cst):.4f} ew_fac={ew[tr]/ew[pe]:.4f}")

    # ---- main tier 0.5% detail ----
    cost = 0.005
    legs, leg_eq, eqs_net, contribs, cost_terms = store[cost]
    med = np.median(eqs_net, axis=0)
    pe, tr, depth = dd_interval(med)
    combo_fac, leg_fac, exact, cst, share = interval_stats(eqs_net, contribs, cost_terms, leg_eq, pe, tr)
    print(f"MEDDD1086 cost=0.500% peak={dates[pe]} trough={dates[tr]} ret_days={tr-pe} medcurve_peak_eq={med[pe]:.4f} medcurve_trough_eq={med[tr]:.4f} medcurve_depth={depth:.4f} "
          f"end={dates[-1]} medcurve_end_eq={med[-1]:.4f} end_vs_peak={med[-1]/med[pe]-1:.4f} end_vs_trough={med[-1]/med[tr]-1:.4f} ret_days_trough_to_end={len(dates)-1-tr} "
          f"ew_peak={ew[pe]:.4f} ew_trough={ew[tr]:.4f} ew_fac_in_interval={ew[tr]/ew[pe]:.4f}")
    epe, etr, edepth = dd_interval(ew)
    print(f"EWDD1086 ew_own_maxdd peak={dates[epe]} trough={dates[etr]} ret_days={etr-epe} depth={edepth:.4f}")
    cm, c10, c90 = q(combo_fac)
    print(f"FIXED1086 combo cost=0.500% interval={dates[pe]}..{dates[tr]} fac_med={cm:.4f} fac_p10={c10:.4f} fac_p90={c90:.4f} fac_mean={np.mean(combo_fac):.4f} log_fac_med={np.log(cm):.4f} seeds_fac_lt1={int((combo_fac<1).sum())}/30 cost_contrib_med={np.median(cst):.4f} cost_contrib_p10={np.percentile(cst,10):.4f} cost_contrib_p90={np.percentile(cst,90):.4f}")
    for i, leg in enumerate(("cold", "w4", "panic")):
        fm, f10, f90 = q(leg_fac[leg]); em, e10, e90 = q(exact[:, i]); sm, s10, s90 = q(share[:, i])
        # leg daily returns inside interval, per seed
        le = leg_eq[leg]
        dr = le[:, pe + 1:tr + 1] / le[:, pe:tr] - 1  # (30, ret_days)
        print(f"FIXED1086 {leg} fac_med={fm:.4f} fac_p10={f10:.4f} fac_p90={f90:.4f} fac_mean={np.mean(leg_fac[leg]):.4f} log_fac_med={np.log(fm):.4f} approx_contrib_(fac-1)/3_med={np.median((leg_fac[leg]-1)/3):.4f} "
              f"exact_contrib_med={em:.4f} exact_contrib_p10={e10:.4f} exact_contrib_p90={e90:.4f} exact_contrib_mean={np.mean(exact[:,i]):.4f} "
              f"share_of_combo_loss_med={sm:.4f} share_p10={s10:.4f} share_p90={s90:.4f} seeds_fac_lt1={int((leg_fac[leg]<1).sum())}/30 "
              f"daily_mean_med={np.median(dr.mean(1)):.4f} daily_sd_med={np.median(dr.std(1,ddof=1)):.4f} daily_min_med={np.median(dr.min(1)):.4f} daily_max_med={np.median(dr.max(1)):.4f} neg_day_share_med={np.median((dr<0).mean(1)):.4f} zero_day_share_med={np.median((dr==0).mean(1)):.4f}")
    print(f"SUM1086 exact_contrib_med_sum={sum(np.median(exact[:,i]) for i in range(3)):.4f} plus_cost_med={np.median(cst):.4f} combo_gain_med={cm-1:.4f} share_med_sum={sum(np.median(share[:,i]) for i in range(3)):.4f} (medians not additive; per-seed identity asserted)")
    # monthly checkpoints inside interval
    ck = []
    for idx in range(pe + 1, tr + 1):
        if idx == tr or dates[idx][:7] != dates[idx + 1][:7]:
            ck.append(idx)
    for idx in ck:
        cum_exact = contribs[:, :, pe:idx].sum(axis=2) / eqs_net[:, pe][:, None]
        cum_cst = cost_terms[:, pe:idx].sum(axis=1) / eqs_net[:, pe]
        cf = eqs_net[:, idx] / eqs_net[:, pe]
        assert np.max(np.abs(cum_exact.sum(1) + cum_cst - (cf - 1))) < 1e-9
        print(f"CHECK1086 date={dates[idx]} ret_days_from_peak={idx-pe} combo_cum_fac_med={np.median(cf):.4f} "
              + " ".join(f"cum_exact_{leg}_med={np.median(cum_exact[:,i]):.4f}" for i, leg in enumerate(("cold", "w4", "panic")))
              + f" cum_cost_med={np.median(cum_cst):.4f} "
              + " ".join(f"{leg}_cum_fac_med={np.median(leg_eq[leg][:,idx]/leg_eq[leg][:,pe]):.4f}" for leg in ("cold", "w4", "panic")))
    # worst combo days (median curve) inside interval
    med_ret = med[pe + 1:tr + 1] / med[pe:tr] - 1
    worst = np.argsort(med_ret)[:5]
    for w in sorted(worst, key=lambda x: med_ret[x]):
        idx = pe + 1 + int(w)
        parts = []
        for leg in ("cold", "w4", "panic"):
            le = leg_eq[leg]
            parts.append(f"{leg}_day_ret_med={np.median(le[:,idx]/le[:,idx-1]-1):.4f}")
        print(f"WORSTDAY1086 date={dates[idx]} medcurve_combo_ret={med_ret[w]:.4f} " + " ".join(parts))
    best = np.argsort(med_ret)[-3:]
    for w in sorted(best, key=lambda x: -med_ret[x]):
        idx = pe + 1 + int(w)
        parts = []
        for leg in ("cold", "w4", "panic"):
            le = leg_eq[leg]
            parts.append(f"{leg}_day_ret_med={np.median(le[:,idx]/le[:,idx-1]-1):.4f}")
        print(f"BESTDAY1086 date={dates[idx]} medcurve_combo_ret={med_ret[w]:.4f} " + " ".join(parts))

    # ---- per-seed own max-DD interval ----
    rows = []
    for sd in range(30):
        spe, str_, sdepth = dd_interval(eqs_net[sd])
        cf = eqs_net[sd, str_] / eqs_net[sd, spe]
        ex = contribs[sd, :, spe:str_].sum(axis=1) / eqs_net[sd, spe]
        cs = cost_terms[sd, spe:str_].sum() / eqs_net[sd, spe]
        assert abs(ex.sum() + cs - (cf - 1)) < 1e-9
        rows.append(dict(sd=sd, pe=spe, tr=str_, depth=sdepth, dur=str_ - spe,
                         leg_fac=[leg_eq[leg][sd, str_] / leg_eq[leg][sd, spe] for leg in ("cold", "w4", "panic")],
                         exact=ex, cst=cs, share=ex / (cf - 1)))
    depths = np.array([r['depth'] for r in rows]); durs = np.array([r['dur'] for r in rows], float)
    dm, d10, d90 = q(depths)
    assert abs(dm - (-0.1997)) < 5e-5, dm
    print(f"OWNDD1086 depth_med={dm:.4f} depth_p10={d10:.4f} depth_p90={d90:.4f} depth_min={depths.min():.4f} depth_max={depths.max():.4f} "
          f"dur_ret_days_med={np.median(durs):.1f} dur_p10={np.percentile(durs,10):.1f} dur_p90={np.percentile(durs,90):.1f} dur_min={durs.min():.0f} dur_max={durs.max():.0f}")
    print("OWNDD1086 peak_date_counts " + " ".join(f"{d}:{n}" for d, n in Counter(dates[r['pe']] for r in rows).most_common()))
    print("OWNDD1086 trough_date_counts " + " ".join(f"{d}:{n}" for d, n in Counter(dates[r['tr']] for r in rows).most_common()))
    print(f"OWNDD1086 seeds_peak_eq_medcurve_peak={sum(r['pe']==pe for r in rows)}/30 seeds_trough_eq_medcurve_trough={sum(r['tr']==tr for r in rows)}/30 seeds_same_interval={sum(r['pe']==pe and r['tr']==tr for r in rows)}/30")
    for i, leg in enumerate(("cold", "w4", "panic")):
        lf = np.array([r['leg_fac'][i] for r in rows]); ex = np.array([r['exact'][i] for r in rows]); sh = np.array([r['share'][i] for r in rows])
        fm, f10, f90 = q(lf); em, e10, e90 = q(ex); sm, s10, s90 = q(sh)
        print(f"OWNDD1086 {leg} fac_med={fm:.4f} fac_p10={f10:.4f} fac_p90={f90:.4f} exact_contrib_med={em:.4f} exact_p10={e10:.4f} exact_p90={e90:.4f} share_of_own_loss_med={sm:.4f} share_p10={s10:.4f} share_p90={s90:.4f} seeds_fac_lt1={int((lf<1).sum())}/30")
    cs_all = np.array([r['cst'] for r in rows])
    print(f"OWNDD1086 cost_contrib_med={np.median(cs_all):.4f} cost_p10={np.percentile(cs_all,10):.4f} cost_p90={np.percentile(cs_all,90):.4f}")
    for r in rows:
        print(f"SEEDDD1086 seed={r['sd']} peak={dates[r['pe']]} trough={dates[r['tr']]} dur={r['dur']} depth={r['depth']:.4f} "
              + " ".join(f"{leg}_fac={r['leg_fac'][i]:.4f}" for i, leg in enumerate(("cold", "w4", "panic")))
              + " " + " ".join(f"exact_{leg}={r['exact'][i]:.4f}" for i, leg in enumerate(("cold", "w4", "panic"))))
    print("TRIALS1086 trials=1; descriptive max-drawdown-interval three-leg cumulation only, 0 new parameters, 0 search; legs/rebalance inherited 945/949/955 via 981, panel 942 ext")
    print("NOTE1086 median-curve interval is a construct of pointwise seed medians, not any single tradable curve; per-seed own intervals reported alongside; medians across seeds not additive (per-seed exact identity asserted); interval endpoints are ex-post (peak/trough known only after the fact), not a tradable signal; trough near sample end, recovery incomplete/unverified beyond 2026-12-11; 2026-12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026 outcomes, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1086")

if __name__ == "__main__":
    main()
