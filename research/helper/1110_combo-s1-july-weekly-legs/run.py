#!/usr/bin/env python3
"""1110 combo S1 July weekly decomposition: 1100 July segment
2026-06-30->07-31 (23 ret days, S1 2026-05-22->07-31, July panic share
of July move median 0.8279) split by ISO calendar week (Mon-Sun)
last-trading-day checkpoints derived from panel dates; per-week combo
factor median + three-leg exact contribution median, plus weekly
distribution of the 0.8279 panic share (panic share of each week move,
week panic July-base exact as share of July panic total, cumulative);
descriptive only. Paper only, no orders.
Engine ~/workspace/helper981/run.py, panel ~/workspace/helper942 ext to
2026-12-11 (12-09..11 isST placeholder False unverified).
Week-base exact = drift-weighted daily attribution sum (981 combine_attr)/
combo_eq[week start], cost separate, asserted exact+cost == week factor-1
per seed. July-base exact = same sum/combo_eq[2026-06-30]; only July-base
adds across weeks; asserted per seed sum == direct July attribution and
medians match 1100 July printed values at 4dp (combo 0.9666, exact cold/
w4/panic 0.0000/-0.0056/-0.0277, cost -0.0002, leg fac 1.0000/0.9831/
0.9170, ew 0.9700, panic share 0.8279, w4 share 0.1687; from
~/workspace/helper1100/output.txt MON1100 2026-07).
trials=1, zero new parameters, zero search. Offline local npz only."""
import os, hashlib, warnings, importlib.util, datetime
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

JUL_1100 = dict(combo=0.9666, cold=0.0000, w4=-0.0056, panic=-0.0277,
               cost=-0.0002, cold_fac=1.0000, w4_fac=0.9831, panic_fac=0.9170,
               ew=0.9700, ret_days=23, panic_share=0.8279, w4_share=0.1687)
JUL = ("2026-06-30", "2026-07-31")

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
    print("CONV1110 legs=945/949/955 frozen via 981 (cold_A 8slot hold10/W4 open[.96,.97] next-close/panic LD>=50 3slot hold10); eq sleeve1/3 monthly rebalance prior close, drift, net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); July 2026-06-30->06-30 inherited from 1100 (S1 main-drop month), split at ISO calendar-week last trading days derived from panel; week combo/leg factor=eq[end]/eq[start]; week-base exact=drift-weighted daily attribution sum/combo_eq[week start] + cost separate, asserted ==factor-1 per seed; July-base exact=same sum/combo_eq[2026-06-30], only basis adding across weeks, asserted vs 1100 July; panic-share weekly distribution: panic share of week move + week panic July-base exact share of July panic total + cumulative; descriptive only")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1110 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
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
            print(f"LEG1110 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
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
        print(f"COMBO1110 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in ("cold", "w4", "panic"):
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1110 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981/1090 P2 (4dp); combine_attr==combine asserted per seed/tier")

    _dl = list(dates)
    didx = {d: _dl.index(d) for d in JUL}
    ibase, iend = didx[JUL[0]], didx[JUL[1]]
    assert iend - ibase == JUL_1100["ret_days"] == 23
    # ISO calendar-week checkpoints: last trading day of each Mon-Sun week
    # among July return days; final checkpoint forced = 2026-07-31.
    ret_ds = _dl[ibase + 1:iend + 1]
    wk_ends = []
    for j, d in enumerate(ret_ds):
        iso = datetime.date.fromisoformat(d).isocalendar()[:2]
        nxt = ret_ds[j + 1] if j + 1 < len(ret_ds) else None
        if nxt is None or datetime.date.fromisoformat(nxt).isocalendar()[:2] != iso:
            wk_ends.append(d)
    bounds = [JUL[0]] + wk_ends
    WEEKS = [(f"W{k+1}", bounds[k], bounds[k + 1]) for k in range(len(wk_ends))]
    assert sum(_dl.index(d1) - _dl.index(d0) for _, d0, d1 in WEEKS) == 23
    print("WEEKS1110 " + " ".join(
        f"{n}:{d0}->{d1}({datetime.date.fromisoformat(d1).strftime('%a')},ret_days={_dl.index(d1)-_dl.index(d0)})"
        for n, d0, d1 in WEEKS) + " boundaries=ISO-week last trading day in panel, final=month-end 2026-07-31")

    for cost in eng.COSTS:
        legs, leg_eq, eqs_net, contribs, cost_terms = store[cost]
        for name, d0, d1 in WEEKS:
            i0, i1 = _dl.index(d0), _dl.index(d1)
            cf, lf, ex, cs, exb, csb, sh = seg_stats(eqs_net, contribs, cost_terms, leg_eq, i0, i1, ibase)
            print(f"TIERWEEK1110 cost={cost:.3%} wk={name} {d0}->{d1} ret_days={i1-i0} combo_fac_med={np.median(cf):.4f} log_per_day_med={np.log(np.median(cf))/(i1-i0):.5f} "
                  + " ".join(f"{leg}_fac_med={np.median(lf[leg]):.4f}" for leg in ("cold", "w4", "panic"))
                  + " " + " ".join(f"exact_wk_{leg}_med={np.median(ex[:,i]):.4f}" for i, leg in enumerate(("cold", "w4", "panic")))
                  + " " + " ".join(f"exact_jul_{leg}_med={np.median(exb[:,i]):.4f}" for i, leg in enumerate(("cold", "w4", "panic")))
                  + f" cost_wk_med={np.median(cs):.4f} ew_fac={ew[i1]/ew[i0]:.4f}")

    cost = 0.005
    legs, leg_eq, eqs_net, contribs, cost_terms = store[cost]
    sum_exact_b = np.zeros((30, 3)); sum_cst_b = np.zeros(30)
    wk_combo_meds = []; wk_rows = []
    for name, d0, d1 in WEEKS:
        i0, i1 = _dl.index(d0), _dl.index(d1); nd = i1 - i0
        cf, lf, ex, cs, exb, csb, sh = seg_stats(eqs_net, contribs, cost_terms, leg_eq, i0, i1, ibase)
        sum_exact_b += exb; sum_cst_b += csb
        cm, c10, c90 = q(cf); wk_combo_meds.append(cm)
        lpd = np.log(cf) / nd
        print(f"WEEK1110 {name} cost=0.500% {d0}->{d1} ret_days={nd} combo_fac_med={cm:.4f} combo_fac_p10={c10:.4f} combo_fac_p90={c90:.4f} combo_fac_mean={np.mean(cf):.4f} log_fac_med={np.log(cm):.4f} log_per_day_of_med={np.log(cm)/nd:.5f} log_per_day_med={np.median(lpd):.5f} seeds_fac_lt1={int((cf<1).sum())}/30 seeds_fac_gt1={int((cf>1).sum())}/30 cost_wk_med={np.median(cs):.4f} cost_julbase_med={np.median(csb):.4f} ew_fac={ew[i1]/ew[i0]:.4f} ew_log_per_day={np.log(ew[i1]/ew[i0])/nd:.5f}")
        for i, leg in enumerate(("cold", "w4", "panic")):
            fm, f10, f90 = q(lf[leg]); em, e10, e90 = q(ex[:, i]); sm, s10, s90 = q(sh[:, i])
            bm, b10, b90 = q(exb[:, i])
            le = leg_eq[leg]
            dr = le[:, i0 + 1:i1 + 1] / le[:, i0:i1] - 1
            print(f"WEEK1110 {name} {leg} fac_med={fm:.4f} fac_p10={f10:.4f} fac_p90={f90:.4f} log_per_day_of_med={np.log(fm)/nd:.5f} "
                  f"exact_wk_med={em:.4f} exact_wk_p10={e10:.4f} exact_wk_p90={e90:.4f} "
                  f"exact_julbase_med={bm:.4f} exact_julbase_p10={b10:.4f} exact_julbase_p90={b90:.4f} exact_julbase_per_day_med={bm/nd:.5f} "
                  f"share_of_wk_move_med={sm:.4f} share_p10={s10:.4f} share_p90={s90:.4f} seeds_fac_lt1={int((lf[leg]<1).sum())}/30 "
                  f"neg_day_share_med={np.median((dr<0).mean(1)):.4f} zero_day_share_med={np.median((dr==0).mean(1)):.4f}")
        print(f"SUM1110 {name} exact_wk_med_sum={sum(np.median(ex[:,i]) for i in range(3)):.4f} plus_cost_wk_med={np.median(cs):.4f} combo_gain_med={cm-1:.4f} exact_julbase_med_sum={sum(np.median(exb[:,i]) for i in range(3)):.4f} share_med_sum={sum(np.median(sh[:,i]) for i in range(3)):.4f} (medians not additive; per-seed identity asserted)")
        wk_rows.append((name, nd, cm, np.log(cm)/nd,
                        [float(np.median(exb[:, i])) for i in range(3)]))
    cum_b = np.zeros((30, 3)); cum_c = np.zeros(30)
    for name, d0, d1 in WEEKS:
        i0, i1 = _dl.index(d0), _dl.index(d1)
        cf, lf, ex, cs, exb, csb, sh = seg_stats(eqs_net, contribs, cost_terms, leg_eq, i0, i1, ibase)
        cum_b += exb; cum_c += csb
        cum_combo = eqs_net[:, i1] / eqs_net[:, ibase]
        print(f"CUM1110 cum_to={d1} combo_cum_fac_med={np.median(cum_combo):.4f} cum_exact_julbase_cold_med={np.median(cum_b[:,0]):.4f} cum_exact_julbase_w4_med={np.median(cum_b[:,1]):.4f} cum_exact_julbase_panic_med={np.median(cum_b[:,2]):.4f} cum_cost_julbase_med={np.median(cum_c):.4f} ew_cum_fac={ew[i1]/ew[ibase]:.4f}")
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
        assert abs(v - JUL_1100[k]) < 5e-5, (k, v, JUL_1100[k])
    print(f"RECON1110 July_2026-06-30->07-31 ret_days={iend-ibase} combo_fac_med={got['combo']:.4f} sum_exact_julbase_cold_med={got['cold']:.4f} sum_exact_julbase_w4_med={got['w4']:.4f} sum_exact_julbase_panic_med={got['panic']:.4f} sum_cost_julbase_med={got['cost']:.4f} "
          f"cold_fac_med={got['cold_fac']:.4f} w4_fac_med={got['w4_fac']:.4f} panic_fac_med={got['panic_fac']:.4f} ew_fac={got['ew']:.4f} "
          f"matches_1100_July_4dp=YES (1100 combo={JUL_1100['combo']:.4f} cold={JUL_1100['cold']:.4f} w4={JUL_1100['w4']:.4f} panic={JUL_1100['panic']:.4f} cost={JUL_1100['cost']:.4f} ew={JUL_1100['ew']:.4f})")
    chained_seed = np.prod([eqs_net[:, _dl.index(d1)] / eqs_net[:, _dl.index(d0)] for _, d0, d1 in WEEKS], axis=0)
    whole = eqs_net[:, iend] / eqs_net[:, ibase]
    assert np.max(np.abs(chained_seed - whole)) < 1e-12
    print(f"CHAIN1110 wk_combo_fac_meds={'/'.join(f'{m:.4f}' for m in wk_combo_meds)} product_of_meds={np.prod(wk_combo_meds):.4f} July_fac_med={np.median(whole):.4f} (per-seed chaining asserted exact; product of medians need not equal median of product)")
    print("RATE1110 log_per_day_of_med " + " ".join(f"{r[0]}={r[3]:.5f}" for r in wk_rows)
          + f" July_log_per_day={np.log(got['combo'])/(iend-ibase):.5f} "
          + " ".join(f"exact_julbase_per_day_{leg}=" + "/".join(f"{r[4][i]/r[1]:.5f}" for r in wk_rows) for i, leg in enumerate(("cold", "w4", "panic"))))

    # Panic-share 0.8279 weekly distribution (0.5%): per week panic
    # share of that week's combo move (week-base exact/(week factor-1),
    # per-seed ratio median) and week panic July-base exact as share of
    # July total panic July-base exact (per-seed ratio median; adds to 1
    # per seed across weeks), plus cumulative July-to-date panic share.
    jul_move = whole - 1
    panic_share_jul = direct[:, 2] / jul_move
    w4_share_jul = direct[:, 1] / jul_move
    assert abs(float(np.median(panic_share_jul)) - JUL_1100["panic_share"]) < 5e-5
    assert abs(float(np.median(w4_share_jul)) - JUL_1100["w4_share"]) < 5e-5
    print(f"PANICSHARE1110 July panic_share_of_July_move_med={np.median(panic_share_jul):.4f} p10={np.percentile(panic_share_jul,10):.4f} p90={np.percentile(panic_share_jul,90):.4f} w4_share_med={np.median(w4_share_jul):.4f} cold_share_med={np.median(direct[:,0]/jul_move):.4f} matches_1100_July_panic_share_0.8279=YES")
    cum_panic_b = np.zeros(30); cum_move_b = np.zeros(30); wk_panic_tot_share = []
    for name, d0, d1 in WEEKS:
        i0, i1 = _dl.index(d0), _dl.index(d1)
        cf, lf, ex, cs, exb, csb, sh = seg_stats(eqs_net, contribs, cost_terms, leg_eq, i0, i1, ibase)
        wk_share_panic_tot = exb[:, 2] / direct[:, 2]
        wk_share_w4_tot = exb[:, 1] / direct[:, 1]
        wk_panic_tot_share.append(float(np.median(wk_share_panic_tot)))
        cum_panic_b += exb[:, 2]; cum_move_b += exb.sum(1) + csb
        print(f"PANICWK1110 {name} {d0}->{d1} ret_days={i1-i0} panic_share_of_wk_move_med={np.median(sh[:,2]):.4f} panic_share_p10={np.percentile(sh[:,2],10):.4f} panic_share_p90={np.percentile(sh[:,2],90):.4f} w4_share_of_wk_move_med={np.median(sh[:,1]):.4f} cold_share_of_wk_move_med={np.median(sh[:,0]):.4f} "
              f"panic_exact_julbase_med={np.median(exb[:,2]):.4f} panic_share_of_July_panic_total_med={np.median(wk_share_panic_tot):.4f} panic_share_of_July_panic_total_p10={np.percentile(wk_share_panic_tot,10):.4f} panic_share_of_July_panic_total_p90={np.percentile(wk_share_panic_tot,90):.4f} "
              f"w4_share_of_July_w4_total_med={np.median(wk_share_w4_tot):.4f} cum_panic_exact_julbase_med={np.median(cum_panic_b):.4f} cum_panic_share_of_cum_move_med={np.median(cum_panic_b/cum_move_b):.4f} cum_panic_share_of_July_panic_total_med={np.median(cum_panic_b/direct[:,2]):.4f}")
    print(f"PANICDISTSUM1110 wk_panic_share_of_July_panic_total_meds={'/'.join(f'{v:.4f}' for v in wk_panic_tot_share)} sum_of_meds={sum(wk_panic_tot_share):.4f} (per-seed weekly shares sum to 1 exactly by construction; medians need not)")
    # full July daily table for audit
    day_ret = eqs_net[:, ibase + 1:iend + 1] / eqs_net[:, ibase:iend] - 1
    med_ret = np.median(day_ret, axis=0)
    for j in range(iend - ibase):
        t = ibase + j; d = _dl[t + 1]
        ex_day = contribs[:, :, t] / eqs_net[:, t][:, None]
        cs_day = cost_terms[:, t] / eqs_net[:, t]
        assert np.max(np.abs(ex_day.sum(1) + cs_day - day_ret[:, j])) < 1e-9
        ex_jul = contribs[:, :, t] / eqs_net[:, ibase][:, None]
        print(f"DAY1110 date={d}({datetime.date.fromisoformat(d).strftime('%a')}) combo_ret_med={med_ret[j]:.4f} ew_ret={ew[t+1]/ew[t]-1:.4f} "
              + " ".join(f"exact_jul_{leg}_med={np.median(ex_jul[:,i]):.4f}" for i, leg in enumerate(("cold", "w4", "panic"))))
    print("ASSERT1110 per-seed week exact_wk+cost == combo week factor-1 (all weeks); sum of weekly July-base exact+cost == direct July attribution per seed and medians match 1100 July (combo/exact/cost/leg fac/ew) at 4dp; July panic share median 0.8279 and w4 share 0.1687 match 1100; per-seed week factor chaining == July factor; week ret_days sum=23; per-seed daily exact_day+cost == daily combo return (23 July days)")
    print("TRIALS1110 trials=1; descriptive weekly decomposition of 1100 July (S1 2026-05-22->07-31, July panic-share 0.8279 month) + panic-share weekly distribution only, 0 new parameters, 0 search; July endpoints inherited from 1100, week boundaries ISO calendar-week last trading days; legs/rebalance inherited 945/949/955 via 981, panel 942 ext")
    print("NOTE1110 July segment ex-post (S1 endpoints from 1090/1086), not a tradable signal; first/last weeks may be partial to month boundaries, per-day rate noisy; week-base exact denominator=week-start equity, July-base denominator=2026-06-30 equity and is the only basis adding across weeks/days / reconciling to 1100 July; panic share of week move can exceed 1 or be negative when legs offset or week move near zero, read with exact contributions; medians across seeds not additive/multiplicative (per-seed identities asserted); cold leg flat all July (gate closed) so weekly/daily cold exact identically 0 is mechanical, not immunity evidence; 2026-12-09..11 isST placeholder False/amount NaN unverified (942, outside July); pseudo-OOS (legs selected knowing 2021-2026 outcomes, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1110")

if __name__ == "__main__":
    main()
