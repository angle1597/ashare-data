#!/usr/bin/env python3
"""1090 combo drawdown two-down-legs decomposition: post-peak 2026-05-22
split into 2026-05-22->07-31 (down), 07-31->08-31 (rebound), 08-31->12-07
(down); per-segment combo cumulative factor median + three-leg exact
contribution median, descriptive only. Paper only, no orders.

Engine imported from ~/workspace/helper981/run.py (Panel, run_cold/run_w4/
run_panic, combine_attr/combine/summarize; legs 945/949/955 frozen, combo =
sleeve 1/3, monthly rebalance at prior close, intra-month drift, rebalance
cost tau*c deducted, 30 paired seeds cold s + W4 s + panic deterministic).
Panel ~/workspace/helper942 two npz; window 2021-01-04..2026-12-11
(2026-12-09..11 isST placeholder False, amount/turnover NaN, unverified - 942).

Definitions declared once, not searched (endpoints inherited from 1086
monthly checkpoints CHECK1086, ex-post):
- Segments (0.5% main tier): S1 2026-05-22->2026-07-31, S2 2026-07-31->
  2026-08-31, S3 2026-08-31->2026-12-07. Peak 2026-05-22 and trough
  2026-12-07 are the 1086 median-curve max-DD endpoints; 07-31/08-31 are
  its month-end checkpoints (8月反弹段 per 1086 path description).
- Per seed per segment: combo factor = combo_eq[end]/combo_eq[start];
  leg factor = leg_eq[end]/leg_eq[start]; segment-base exact contribution
  = sum of drift-weighted daily attribution (981 combine_attr) over the
  segment / combo_eq[start], rebalance-cost term separate; asserted
  exact+cost == combo factor-1 per seed per segment.
- Peak-base exact contribution = same attribution sum / combo_eq[2026-05-22];
  asserted per seed that S1 peak-base == 1086 cumulative to 07-31, S1+S2 ==
  cumulative to 08-31, S1+S2+S3 == cumulative to 12-07 (1086 FIXED1086),
  and medians match the printed 1086 CHECK1086/FIXED1086 values at 4dp
  (hard-coded below from ~/workspace/helper1086/output.txt).
- Share = segment-base exact / (combo factor-1) per seed (share of segment
  loss in down segments, share of segment gain in rebound segment).
- Tier context: same segment combo factor / segment-base exact medians at
  0.25%/1% with identical fixed segment dates.
trials=1, zero new parameters, zero search. Offline: reads local npz only."""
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

# 1086 printed checkpoint values (0.5%), from ~/workspace/helper1086/output.txt
# CHECK1086 rows 2026-07-31 / 2026-08-31 and FIXED1086/CHECK1086 2026-12-07:
CK1086 = {
    "2026-07-31": dict(combo=0.8649, cold=-0.0114, w4=-0.0654, panic=-0.0568,
                       cost=-0.0002, cold_fac=0.9652, w4_fac=0.8082, panic_fac=0.8262),
    "2026-08-31": dict(combo=0.9553, cold=0.0064, w4=-0.0415, panic=-0.0104,
                       cost=-0.0002, cold_fac=1.0267, w4_fac=0.8703, panic_fac=0.9593),
    "2026-12-07": dict(combo=0.8225, cold=-0.0075, w4=-0.1154, panic=-0.0660,
                       cost=-0.0006, cold_fac=0.9773, w4_fac=0.6710, panic_fac=0.7904),
}
SEG_DATES = [("S1_down", "2026-05-22", "2026-07-31"),
             ("S2_rebound", "2026-07-31", "2026-08-31"),
             ("S3_down", "2026-08-31", "2026-12-07")]

def seg_stats(eqs_net, contribs, cost_terms, leg_eq, i0, i1, ipeak):
    """Per-seed segment combo/leg factors, segment-base and peak-base exact."""
    combo_fac = eqs_net[:, i1] / eqs_net[:, i0]
    exact_seg = contribs[:, :, i0:i1].sum(axis=2) / eqs_net[:, i0][:, None]
    cst_seg = cost_terms[:, i0:i1].sum(axis=1) / eqs_net[:, i0]
    assert np.max(np.abs(exact_seg.sum(1) + cst_seg - (combo_fac - 1))) < 1e-9
    exact_peak = contribs[:, :, i0:i1].sum(axis=2) / eqs_net[:, ipeak][:, None]
    cst_peak = cost_terms[:, i0:i1].sum(axis=1) / eqs_net[:, ipeak]
    leg_fac = {leg: leg_eq[leg][:, i1] / leg_eq[leg][:, i0] for leg in leg_eq}
    share = exact_seg / (combo_fac - 1)[:, None]
    return combo_fac, leg_fac, exact_seg, cst_seg, exact_peak, cst_peak, share

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1090 legs=945/949/955 frozen via 981 (cold_A 8slot hold10/W4 open[.96,.97] next-close/panic LD>=50 3slot hold10); eq sleeve1/3 monthly rebalance prior close, drift, net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); segments S1 2026-05-22->07-31 / S2 07-31->08-31 rebound / S3 08-31->12-07 inherited from 1086 median-curve max-DD endpoints + month-end checkpoints, ex-post; segment combo/leg factor=eq[end]/eq[start]; segment-base exact=drift-weighted daily attribution sum/combo_eq[start] + cost separate, asserted ==factor-1 per seed; peak-base exact=same sum/combo_eq[2026-05-22] for 1086 checkpoint reconciliation, asserted; descriptive only")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1090 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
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
            print(f"LEG1090 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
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
        print(f"COMBO1090 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in ("cold", "w4", "panic"):
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1090 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981/1086 P2 (4dp); combine_attr==combine asserted per seed/tier")

    _dl = list(dates)
    didx = {d: _dl.index(d) for _, d0, d1 in SEG_DATES for d in (d0, d1)}
    ipeak = didx["2026-05-22"]

    # ---- tier context: identical fixed segment dates, all tiers ----
    for cost in eng.COSTS:
        legs, leg_eq, eqs_net, contribs, cost_terms = store[cost]
        for name, d0, d1 in SEG_DATES:
            i0, i1 = didx[d0], didx[d1]
            cf, lf, ex, cs, exp_, csp, sh = seg_stats(eqs_net, contribs, cost_terms, leg_eq, i0, i1, ipeak)
            print(f"TIERSEG1090 cost={cost:.3%} seg={name} {d0}->{d1} ret_days={i1-i0} combo_fac_med={np.median(cf):.4f} "
                  + " ".join(f"{leg}_fac_med={np.median(lf[leg]):.4f}" for leg in ("cold", "w4", "panic"))
                  + " " + " ".join(f"exact_seg_{leg}_med={np.median(ex[:,i]):.4f}" for i, leg in enumerate(("cold", "w4", "panic")))
                  + f" cost_seg_med={np.median(cs):.4f} ew_fac={ew[i1]/ew[i0]:.4f}")

    # ---- main tier 0.5% segment detail + 1086 reconciliation ----
    cost = 0.005
    legs, leg_eq, eqs_net, contribs, cost_terms = store[cost]
    cum_exact_peak = np.zeros((30, 3)); cum_cst_peak = np.zeros(30)
    seg_combo_meds = []
    for name, d0, d1 in SEG_DATES:
        i0, i1 = didx[d0], didx[d1]
        cf, lf, ex, cs, exp_, csp, sh = seg_stats(eqs_net, contribs, cost_terms, leg_eq, i0, i1, ipeak)
        seg_combo_meds.append(float(np.median(cf)))
        cm, c10, c90 = q(cf)
        print(f"SEG1090 {name} cost=0.500% {d0}->{d1} ret_days={i1-i0} combo_fac_med={cm:.4f} combo_fac_p10={c10:.4f} combo_fac_p90={c90:.4f} combo_fac_mean={np.mean(cf):.4f} log_fac_med={np.log(cm):.4f} seeds_fac_lt1={int((cf<1).sum())}/30 seeds_fac_gt1={int((cf>1).sum())}/30 cost_seg_med={np.median(cs):.4f} cost_seg_p10={np.percentile(cs,10):.4f} cost_seg_p90={np.percentile(cs,90):.4f} ew_fac={ew[i1]/ew[i0]:.4f}")
        for i, leg in enumerate(("cold", "w4", "panic")):
            fm, f10, f90 = q(lf[leg]); em, e10, e90 = q(ex[:, i]); sm, s10, s90 = q(sh[:, i])
            pm, p10_, p90_ = q(exp_[:, i])
            le = leg_eq[leg]
            dr = le[:, i0 + 1:i1 + 1] / le[:, i0:i1] - 1
            print(f"SEG1090 {name} {leg} fac_med={fm:.4f} fac_p10={f10:.4f} fac_p90={f90:.4f} fac_mean={np.mean(lf[leg]):.4f} log_fac_med={np.log(fm):.4f} approx_contrib_(fac-1)/3_med={np.median((lf[leg]-1)/3):.4f} "
                  f"exact_seg_med={em:.4f} exact_seg_p10={e10:.4f} exact_seg_p90={e90:.4f} exact_seg_mean={np.mean(ex[:,i]):.4f} "
                  f"exact_peakbase_med={pm:.4f} exact_peakbase_p10={p10_:.4f} exact_peakbase_p90={p90_:.4f} "
                  f"share_of_seg_move_med={sm:.4f} share_p10={s10:.4f} share_p90={s90:.4f} seeds_fac_lt1={int((lf[leg]<1).sum())}/30 "
                  f"daily_mean_med={np.median(dr.mean(1)):.4f} daily_sd_med={np.median(dr.std(1,ddof=1)):.4f} neg_day_share_med={np.median((dr<0).mean(1)):.4f} zero_day_share_med={np.median((dr==0).mean(1)):.4f}")
        print(f"SUM1090 {name} exact_seg_med_sum={sum(np.median(ex[:,i]) for i in range(3)):.4f} plus_cost_seg_med={np.median(cs):.4f} combo_gain_med={cm-1:.4f} share_med_sum={sum(np.median(sh[:,i]) for i in range(3)):.4f} (medians not additive; per-seed identity asserted)")
        # reconciliation vs 1086 checkpoints (peak-base cumulative)
        cum_exact_peak = cum_exact_peak + exp_; cum_cst_peak = cum_cst_peak + csp
        # per-seed identity: cumulative peak-base == direct peak..d1 attribution
        direct = contribs[:, :, ipeak:i1].sum(axis=2) / eqs_net[:, ipeak][:, None]
        direct_cst = cost_terms[:, ipeak:i1].sum(axis=1) / eqs_net[:, ipeak]
        assert np.max(np.abs(cum_exact_peak - direct)) < 1e-12
        assert np.max(np.abs(cum_cst_peak - direct_cst)) < 1e-12
        ck = CK1086[d1]
        cum_combo = eqs_net[:, i1] / eqs_net[:, ipeak]
        got = dict(combo=float(np.median(cum_combo)),
                   cold=float(np.median(cum_exact_peak[:, 0])),
                   w4=float(np.median(cum_exact_peak[:, 1])),
                   panic=float(np.median(cum_exact_peak[:, 2])),
                   cost=float(np.median(cum_cst_peak)),
                   cold_fac=float(np.median(leg_eq["cold"][:, i1] / leg_eq["cold"][:, ipeak])),
                   w4_fac=float(np.median(leg_eq["w4"][:, i1] / leg_eq["w4"][:, ipeak])),
                   panic_fac=float(np.median(leg_eq["panic"][:, i1] / leg_eq["panic"][:, ipeak])))
        for k, v in ck.items():
            assert abs(got[k] - v) < 5e-5, (d1, k, got[k], v)
        print(f"RECON1090 cum_to={d1} combo_cum_fac_med={got['combo']:.4f} cum_exact_peakbase_cold_med={got['cold']:.4f} cum_exact_peakbase_w4_med={got['w4']:.4f} cum_exact_peakbase_panic_med={got['panic']:.4f} cum_cost_peakbase_med={got['cost']:.4f} "
              f"cold_cum_fac_med={got['cold_fac']:.4f} w4_cum_fac_med={got['w4_fac']:.4f} panic_cum_fac_med={got['panic_fac']:.4f} "
              f"matches_1086_CHECK/FIXED_4dp=YES (1086 combo={ck['combo']:.4f} cold={ck['cold']:.4f} w4={ck['w4']:.4f} panic={ck['panic']:.4f} cost={ck['cost']:.4f})")
    # chained segment factors vs whole-interval factor (medians not multiplicative)
    whole = eqs_net[:, didx["2026-12-07"]] / eqs_net[:, ipeak]
    chained_seed = np.prod([eqs_net[:, didx[d1]] / eqs_net[:, didx[d0]] for _, d0, d1 in SEG_DATES], axis=0)
    assert np.max(np.abs(chained_seed - whole)) < 1e-12
    print(f"CHAIN1090 seg_combo_fac_meds={seg_combo_meds[0]:.4f}/{seg_combo_meds[1]:.4f}/{seg_combo_meds[2]:.4f} product_of_meds={np.prod(seg_combo_meds):.4f} whole_interval_fac_med={np.median(whole):.4f} (per-seed chaining asserted exact; product of medians need not equal median of product) ew_whole_fac={ew[didx['2026-12-07']]/ew[ipeak]:.4f}")
    print("ASSERT1090 per-seed segment exact_seg+cost == combo segment factor-1 (3 segments); peak-base cumulative exact == direct peak..checkpoint attribution and medians match 1086 CHECK1086 (07-31/08-31) and FIXED1086/CHECK1086 (12-07) at 4dp; per-seed segment factor chaining == whole 2026-05-22->12-07 factor")
    print("TRIALS1090 trials=1; descriptive three-segment (down/rebound/down) decomposition of the 1086 drawdown only, 0 new parameters, 0 search; segment dates inherited from 1086 checkpoints; legs/rebalance inherited 945/949/955 via 981, panel 942 ext")
    print("NOTE1090 segment endpoints are ex-post (1086 peak/trough + month-end checkpoints known only after the fact), not tradable signals; segment-base exact uses segment-start combo equity as denominator, peak-base exact uses 2026-05-22 equity and is the only basis that adds across segments / reconciles to 1086; medians across seeds not additive/multiplicative (per-seed identities asserted); trough 2026-12-07 near sample end 2026-12-11, recovery incomplete/unverified beyond; 2026-12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026 outcomes, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1090")

if __name__ == "__main__":
    main()
