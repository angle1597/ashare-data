#!/usr/bin/env python3
"""1095 combo drawdown S3 monthly decomposition: 1090 S3 2026-08-31->12-07
split by calendar month-end checkpoints 09-30/10-30/11-30/12-07; per-month
combo factor median + three-leg exact contribution median; judge whether the
S3 decline was uniform across months or accelerated in early December.
Descriptive only. Paper only, no orders.

Engine imported from ~/workspace/helper981/run.py (Panel, run_cold/run_w4/
run_panic, combine_attr/combine/summarize; legs 945/949/955 frozen, combo =
sleeve 1/3, monthly rebalance at prior close, intra-month drift, rebalance
cost tau*c deducted, 30 paired seeds cold s + W4 s + panic deterministic).
Panel ~/workspace/helper942 two npz; window 2021-01-04..2026-12-11
(2026-12-09..11 isST placeholder False, amount/turnover NaN, unverified - 942).

Definitions declared once, not searched (S3 endpoints inherited from 1090,
month boundaries are the last trading day of each calendar month in panel):
- Months (0.5% main tier): Sep 2026-08-31->09-30 (21 ret days), Oct
  09-30->10-30 (17), Nov 10-30->11-30 (21), Dec-partial 11-30->12-07 (5);
  total 64 = 1090 S3 ret_days. December is a 5-day partial segment to the
  1090/1086 trough, NOT a full month; rate comparisons use per-day log.
- Per seed per month: combo factor = combo_eq[end]/combo_eq[start];
  leg factor likewise; month-base exact contribution = drift-weighted daily
  attribution sum (981 combine_attr) / combo_eq[month start], cost separate;
  asserted exact+cost == combo factor-1 per seed per month.
- S3-base exact = same attribution sum / combo_eq[2026-08-31]; only S3-base
  adds across months. Asserted per seed: sum of monthly S3-base exact+cost
  == direct S3 attribution, and medians match 1090 S3 printed values at 4dp
  (combo 0.8533, exact_seg cold/w4/panic -0.0170/-0.0730/-0.0576, cost
  -0.0004, leg fac 0.9475/0.7853/0.8239, ew 0.8396; hard-coded from
  ~/workspace/helper1090/output.txt SEG1090 S3_down / TIERSEG1090 lines).
  Note 1090 S3 exact_seg denominator is combo_eq[2026-08-31], i.e. S3-base.
- Share = month-base exact / (combo factor-1) per seed (share of that
  month's move; sign flips meaning if a month rises).
- Uniform-vs-acceleration read (declared, descriptive): compare per-day
  log combo factor median (log(month combo fac med)/ret_days) and per-day
  S3-base exact median across the four months; December partial has only
  5 days, so its rate is noisy by construction.
- Tier context: same monthly combo factor / month-base exact medians at
  0.25%/1% with identical fixed month dates.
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

S3_1090 = dict(combo=0.8533, cold=-0.0170, w4=-0.0730, panic=-0.0576,
               cost=-0.0004, cold_fac=0.9475, w4_fac=0.7853, panic_fac=0.8239,
               ew=0.8396, ret_days=64,
               peak_cold=-0.0163, peak_w4=-0.0708, peak_panic=-0.0551)
MONTHS = [("2026-09", "2026-08-31", "2026-09-30"),
          ("2026-10", "2026-09-30", "2026-10-30"),
          ("2026-11", "2026-10-30", "2026-11-30"),
          ("2026-12p", "2026-11-30", "2026-12-07")]

def seg_stats(eqs_net, contribs, cost_terms, leg_eq, i0, i1, ibase):
    combo_fac = eqs_net[:, i1] / eqs_net[:, i0]
    exact_m = contribs[:, :, i0:i1].sum(axis=2) / eqs_net[:, i0][:, None]
    cst_m = cost_terms[:, i0:i1].sum(axis=1) / eqs_net[:, i0]
    assert np.max(np.abs(exact_m.sum(1) + cst_m - (combo_fac - 1))) < 1e-9
    exact_b = contribs[:, :, i0:i1].sum(axis=2) / eqs_net[:, ibase][:, None]
    cst_b = cost_terms[:, i0:i1].sum(axis=1) / eqs_net[:, ibase]
    leg_fac = {leg: leg_eq[leg][:, i1] / leg_eq[leg][:, i0] for leg in leg_eq}
    share = exact_m / (combo_fac - 1)[:, None]
    return combo_fac, leg_fac, exact_m, cst_m, exact_b, cst_b, share

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1095 legs=945/949/955 frozen via 981 (cold_A 8slot hold10/W4 open[.96,.97] next-close/panic LD>=50 3slot hold10); eq sleeve1/3 monthly rebalance prior close, drift, net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); S3 2026-08-31->12-07 inherited from 1090, split at month-end last trading days 09-30/10-30/11-30, Dec partial 11-30->12-07 (5d, not full month); month combo/leg factor=eq[end]/eq[start]; month-base exact=drift-weighted daily attribution sum/combo_eq[month start] + cost separate, asserted ==factor-1 per seed; S3-base exact=same sum/combo_eq[2026-08-31], only basis adding across months, asserted vs 1090 S3; uniform-vs-Dec-acceleration read = per-day log combo fac med + per-day S3-base exact med by month; descriptive only")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1095 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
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
            print(f"LEG1095 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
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
        print(f"COMBO1095 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in ("cold", "w4", "panic"):
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1095 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981/1090 P2 (4dp); combine_attr==combine asserted per seed/tier")

    _dl = list(dates)
    didx = {d: _dl.index(d) for _, d0, d1 in MONTHS for d in (d0, d1)}
    ibase = didx["2026-08-31"]; iend = didx["2026-12-07"]
    assert iend - ibase == S3_1090["ret_days"] == sum(didx[d1] - didx[d0] for _, d0, d1 in MONTHS)

    for cost in eng.COSTS:
        legs, leg_eq, eqs_net, contribs, cost_terms = store[cost]
        for name, d0, d1 in MONTHS:
            i0, i1 = didx[d0], didx[d1]
            cf, lf, ex, cs, exb, csb, sh = seg_stats(eqs_net, contribs, cost_terms, leg_eq, i0, i1, ibase)
            print(f"TIERMON1095 cost={cost:.3%} mon={name} {d0}->{d1} ret_days={i1-i0} combo_fac_med={np.median(cf):.4f} log_per_day_med={np.log(np.median(cf))/(i1-i0):.5f} "
                  + " ".join(f"{leg}_fac_med={np.median(lf[leg]):.4f}" for leg in ("cold", "w4", "panic"))
                  + " " + " ".join(f"exact_mon_{leg}_med={np.median(ex[:,i]):.4f}" for i, leg in enumerate(("cold", "w4", "panic")))
                  + f" cost_mon_med={np.median(cs):.4f} ew_fac={ew[i1]/ew[i0]:.4f}")

    cost = 0.005
    legs, leg_eq, eqs_net, contribs, cost_terms = store[cost]
    sum_exact_b = np.zeros((30, 3)); sum_cst_b = np.zeros(30)
    mon_combo_meds = []; mon_rows = []
    for name, d0, d1 in MONTHS:
        i0, i1 = didx[d0], didx[d1]; nd = i1 - i0
        cf, lf, ex, cs, exb, csb, sh = seg_stats(eqs_net, contribs, cost_terms, leg_eq, i0, i1, ibase)
        sum_exact_b += exb; sum_cst_b += csb
        cm, c10, c90 = q(cf); mon_combo_meds.append(cm)
        lpd = np.log(cf) / nd
        print(f"MON1095 {name} cost=0.500% {d0}->{d1} ret_days={nd} combo_fac_med={cm:.4f} combo_fac_p10={c10:.4f} combo_fac_p90={c90:.4f} combo_fac_mean={np.mean(cf):.4f} log_fac_med={np.log(cm):.4f} log_per_day_of_med={np.log(cm)/nd:.5f} log_per_day_med={np.median(lpd):.5f} log_per_day_p10={np.percentile(lpd,10):.5f} log_per_day_p90={np.percentile(lpd,90):.5f} seeds_fac_lt1={int((cf<1).sum())}/30 seeds_fac_gt1={int((cf>1).sum())}/30 cost_mon_med={np.median(cs):.4f} cost_S3base_med={np.median(csb):.4f} ew_fac={ew[i1]/ew[i0]:.4f} ew_log_per_day={np.log(ew[i1]/ew[i0])/nd:.5f}")
        for i, leg in enumerate(("cold", "w4", "panic")):
            fm, f10, f90 = q(lf[leg]); em, e10, e90 = q(ex[:, i]); sm, s10, s90 = q(sh[:, i])
            bm, b10, b90 = q(exb[:, i])
            le = leg_eq[leg]
            dr = le[:, i0 + 1:i1 + 1] / le[:, i0:i1] - 1
            print(f"MON1095 {name} {leg} fac_med={fm:.4f} fac_p10={f10:.4f} fac_p90={f90:.4f} fac_mean={np.mean(lf[leg]):.4f} log_fac_med={np.log(fm):.4f} log_per_day_of_med={np.log(fm)/nd:.5f} "
                  f"exact_mon_med={em:.4f} exact_mon_p10={e10:.4f} exact_mon_p90={e90:.4f} exact_mon_mean={np.mean(ex[:,i]):.4f} "
                  f"exact_S3base_med={bm:.4f} exact_S3base_p10={b10:.4f} exact_S3base_p90={b90:.4f} exact_S3base_per_day_med={bm/nd:.5f} "
                  f"share_of_mon_move_med={sm:.4f} share_p10={s10:.4f} share_p90={s90:.4f} seeds_fac_lt1={int((lf[leg]<1).sum())}/30 "
                  f"daily_mean_med={np.median(dr.mean(1)):.4f} daily_sd_med={np.median(dr.std(1,ddof=1)):.4f} neg_day_share_med={np.median((dr<0).mean(1)):.4f} zero_day_share_med={np.median((dr==0).mean(1)):.4f}")
        print(f"SUM1095 {name} exact_mon_med_sum={sum(np.median(ex[:,i]) for i in range(3)):.4f} plus_cost_mon_med={np.median(cs):.4f} combo_gain_med={cm-1:.4f} exact_S3base_med_sum={sum(np.median(exb[:,i]) for i in range(3)):.4f} share_med_sum={sum(np.median(sh[:,i]) for i in range(3)):.4f} (medians not additive; per-seed identity asserted)")
        mon_rows.append((name, nd, cm, np.log(cm)/nd,
                         [float(np.median(exb[:, i])) for i in range(3)],
                         [float(np.median(exb[:, i]))/nd for i in range(3)]))
    cum_b = np.zeros((30, 3)); cum_c = np.zeros(30)
    for name, d0, d1 in MONTHS:
        i0, i1 = didx[d0], didx[d1]
        cf, lf, ex, cs, exb, csb, sh = seg_stats(eqs_net, contribs, cost_terms, leg_eq, i0, i1, ibase)
        cum_b += exb; cum_c += csb
        cum_combo = eqs_net[:, i1] / eqs_net[:, ibase]
        print(f"CUM1095 cum_to={d1} combo_cum_fac_med={np.median(cum_combo):.4f} cum_exact_S3base_cold_med={np.median(cum_b[:,0]):.4f} cum_exact_S3base_w4_med={np.median(cum_b[:,1]):.4f} cum_exact_S3base_panic_med={np.median(cum_b[:,2]):.4f} cum_cost_S3base_med={np.median(cum_c):.4f} ew_cum_fac={ew[i1]/ew[ibase]:.4f}")
    direct = contribs[:, :, ibase:iend].sum(axis=2) / eqs_net[:, ibase][:, None]
    direct_cst = cost_terms[:, ibase:iend].sum(axis=1) / eqs_net[:, ibase]
    assert np.max(np.abs(sum_exact_b - direct)) < 1e-12
    assert np.max(np.abs(sum_cst_b - direct_cst)) < 1e-12
    got = dict(combo=float(np.median(eqs_net[:, iend] / eqs_net[:, ibase])),
               cold=float(np.median(sum_exact_b[:, 0])),
               w4=float(np.median(sum_exact_b[:, 1])),
               panic=float(np.median(sum_exact_b[:, 2])),
               cost=float(np.median(sum_cst_b)),
               cold_fac=float(np.median(leg_eq["cold"][:, iend] / leg_eq["cold"][:, ibase])),
               w4_fac=float(np.median(leg_eq["w4"][:, iend] / leg_eq["w4"][:, ibase])),
               panic_fac=float(np.median(leg_eq["panic"][:, iend] / leg_eq["panic"][:, ibase])),
               ew=float(ew[iend] / ew[ibase]))
    for k, v in got.items():
        assert abs(v - S3_1090[k]) < 5e-5, (k, v, S3_1090[k])
    print(f"RECON1095 S3_2026-08-31->12-07 ret_days={iend-ibase} combo_fac_med={got['combo']:.4f} sum_exact_S3base_cold_med={got['cold']:.4f} sum_exact_S3base_w4_med={got['w4']:.4f} sum_exact_S3base_panic_med={got['panic']:.4f} sum_cost_S3base_med={got['cost']:.4f} "
          f"cold_fac_med={got['cold_fac']:.4f} w4_fac_med={got['w4_fac']:.4f} panic_fac_med={got['panic_fac']:.4f} ew_fac={got['ew']:.4f} "
          f"matches_1090_S3_4dp=YES (1090 combo={S3_1090['combo']:.4f} cold={S3_1090['cold']:.4f} w4={S3_1090['w4']:.4f} panic={S3_1090['panic']:.4f} cost={S3_1090['cost']:.4f} ew={S3_1090['ew']:.4f})")
    chained_seed = np.prod([eqs_net[:, didx[d1]] / eqs_net[:, didx[d0]] for _, d0, d1 in MONTHS], axis=0)
    whole = eqs_net[:, iend] / eqs_net[:, ibase]
    assert np.max(np.abs(chained_seed - whole)) < 1e-12
    print(f"CHAIN1095 mon_combo_fac_meds={'/'.join(f'{m:.4f}' for m in mon_combo_meds)} product_of_meds={np.prod(mon_combo_meds):.4f} S3_fac_med={np.median(whole):.4f} (per-seed chaining asserted exact; product of medians need not equal median of product)")
    sep_nov_days = sum(r[1] for r in mon_rows[:3])
    cum_nov = float(np.median(eqs_net[:, didx["2026-11-30"]] / eqs_net[:, ibase]))
    print(f"RATE1095 log_per_day_of_med Sep={mon_rows[0][3]:.5f} Oct={mon_rows[1][3]:.5f} Nov={mon_rows[2][3]:.5f} Dec_partial5d={mon_rows[3][3]:.5f} pooled_SepNov_cum_fac_med={cum_nov:.4f} pooled_SepNov_log_per_day={np.log(cum_nov)/sep_nov_days:.5f} S3_log_per_day={np.log(got['combo'])/(iend-ibase):.5f} "
          + " ".join(f"exact_S3base_per_day_{leg}=" + "/".join(f"{r[5][i]:.5f}" for r in mon_rows) for i, leg in enumerate(("cold", "w4", "panic"))))
    print("ASSERT1095 per-seed month exact_mon+cost == combo month factor-1 (4 months); sum of monthly S3-base exact+cost == direct S3 attribution per seed and medians match 1090 S3 (combo/exact/cost/leg fac/ew) at 4dp; per-seed month factor chaining == S3 factor; month ret_days 21+17+21+5=64")
    print("TRIALS1095 trials=1; descriptive monthly decomposition of 1090 S3 only, 0 new parameters, 0 search; S3 endpoints inherited from 1090, month boundaries are calendar month-end last trading days; legs/rebalance inherited 945/949/955 via 981, panel 942 ext")
    print("NOTE1095 S3 endpoints ex-post (1090/1086 trough 2026-12-07 known only after the fact), not tradable signals; December segment is 5-day partial to trough, not a full month, per-day rate noisy and endpoint-selected (trough day is the segment end by construction, which mechanically flatters an 'acceleration' read); month-base exact denominator=month-start equity, S3-base denominator=2026-08-31 equity and is the only basis adding across months / reconciling to 1090 S3; medians across seeds not additive/multiplicative (per-seed identities asserted); sample ends 2026-12-11, post-trough path unverified beyond; 2026-12-09..11 isST placeholder False/amount NaN unverified (942, outside S3); pseudo-OOS (legs selected knowing 2021-2026 outcomes, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1095")

if __name__ == "__main__":
    main()
