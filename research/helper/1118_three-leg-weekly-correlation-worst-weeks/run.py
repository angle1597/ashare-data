#!/usr/bin/env python3
"""1118 three-leg weekly correlation + worst-10 combo weeks.
Descriptive only, paper only, no orders. trials=1, zero new parameters.
Engine ~/workspace/helper981/run.py (legs 945/949/955 frozen, combo sleeve
1/3 monthly rebalance prior close, drift, net tau*c, 30 paired seeds
cold s + W4 s + panic deterministic). Panel ~/workspace/helper942 ext to
2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN,
unverified). Window 2021-01-04..2026-12-11. P2 tiers 0.25/0.5/1%
reconciliation; correlation/worst-week analysis at 0.5% (tier correlation
medians also printed, ranking fixed at 0.5%).
Definitions declared once, not searched:
- Week = ISO calendar week (Mon-Sun); checkpoints = last trading day of
  each ISO week among return days, week start = previous checkpoint
  (initial start 2021-01-04). Covers all 1439 return days exactly
  (asserted). This differs from engine weekly_log (W-FRI resample diff,
  nweeks=297): that drops the first partial week and weeks after empty
  holiday bins; ISO checkpoints here lose no return day (1110 convention).
- Weekly log return per leg/combo/EW = log(eq[week end]/eq[week start]).
- Correlation headline = Pearson corr over all weeks per seed (cold s,
  W4 s, panic deterministic), then median/p10/p90 across 30 seeds.
  Pointwise-median对照 = weekly log of pointwise median equity curve per
  leg (panic = itself), one 3x3 Pearson matrix. Extra对照 = correlation
  of per-week median-across-seeds weekly log series.
- Worst 10 weeks ranked by median across seeds of combo weekly log
  return ascending (ties: earlier week first; ranking fixed, no search).
  Per-week exact contribution same as 1110: week-base (denominator =
  combo eq at week start) drift-weighted daily attribution sum
  (981 combine_attr) + rebalance cost separate, asserted
  exact sum + cost == week factor - 1 per seed. Shares = exact/(factor-1)
  per seed, median across seeds. Week-base contributions do NOT add
  across weeks.
- Assert combo 0.5% terminal median 2.6656 (and 0.25/1% 3.3397/1.6991).
Offline local npz only."""
import os, hashlib, warnings, importlib.util, datetime
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, p): return float(np.percentile(np.asarray(v, float), p))
def q3(v): return med(v), pct(v, 10), pct(v, 90)

LEGS = ("cold", "w4", "panic")
PAIRS = [(0, 1), (0, 2), (1, 2)]

def corr_matrix(X):
    """X (3,nweeks) -> 3x3 Pearson."""
    return np.corrcoef(X)

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} ret_days={len(ret_dates)} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1118 legs=945/949/955 frozen via 981; eq sleeve1/3 monthly rebalance prior close drift net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); week=ISO Mon-Sun, checkpoints=last trading day of each ISO week among return days, start=prev checkpoint (2021-01-04 initial), covers all return days (1110 convention; engine weekly_log W-FRI nweeks=297 drops first+holiday-adjacent, not used for ranking); weekly log=log(eq[end]/eq[start]); corr headline=Pearson per seed over all weeks then 30-seed median/p10/p90, pointwise-median对照=weekly log of pointwise median equity curve, extra=per-week median weekly-log series; worst10 ranked by seed-median combo weekly log asc; exact contribution week-base same as 1110 (combine_attr sum/combo_eq[week start], cost separate, asserted ==factor-1 per seed), shares=exact/(factor-1) per-seed median; analysis 0.5% (tier corr medians printed); descriptive only")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1118 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks_weekly_log={len(ew_w)} yr2026_fac={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")

    # ---- ISO week checkpoints (eq coordinates: 0..len(dates)-1) ----
    bounds = [0]  # eq indices of week starts; checkpoints appended
    for j, d in enumerate(ret_dates):
        iso = datetime.date.fromisoformat(d).isocalendar()[:2]
        nxt = ret_dates[j + 1] if j + 1 < len(ret_dates) else None
        if nxt is None or datetime.date.fromisoformat(nxt).isocalendar()[:2] != iso:
            bounds.append(j + 1)  # eq index of this return day
    weeks = [(bounds[k], bounds[k + 1]) for k in range(len(bounds) - 1)]
    ndays_wk = np.array([e - s for s, e in weeks])
    assert bounds[-1] == len(dates) - 1 and ndays_wk.sum() == len(ret_dates)
    print(f"WEEKS1118 nweeks_iso={len(weeks)} first={dates[weeks[0][0]]}->{dates[weeks[0][1]]}({ndays_wk[0]}d) last={dates[weeks[-1][0]]}->{dates[weeks[-1][1]]}({ndays_wk[-1]}d) ret_days_covered={int(ndays_wk.sum())} ndays_dist=" +
          " ".join(f"{k}d:{v}" for k, v in sorted(Counter(ndays_wk.tolist()).items())) +
          f" nweeks_weekly_log_engine={len(ew_w)} (differs: W-FRI diff drops first partial + post-empty-holiday weeks)")

    store = {}
    expected = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    for cost in eng.COSTS:
        legs = {}; ntr0 = {}
        for leg in LEGS:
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
            print(f"LEG1118 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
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
        if cost == 0.005:
            assert abs(term_med - 2.6656) < 5e-5
        dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs_net])
        print(f"COMBO1118 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1118 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches P2 (4dp); combine_attr==combine asserted per seed/tier")

    starts = np.array([s for s, _ in weeks]); ends = np.array([e for _, e in weeks])
    def weekly_log_all(leg_eq, eqs_net):
        """-> leg_wlog (30,3,nweeks), combo_wlog (30,nweeks)"""
        lw = np.stack([np.log(leg_eq[leg][:, ends] / leg_eq[leg][:, starts])
                       for leg in LEGS], axis=1)
        cw = np.log(eqs_net[:, ends] / eqs_net[:, starts])
        return lw, cw
    ew_wlog = np.log(ew[ends] / ew[starts])

    # ---- correlation, all tiers (headline 0.5%) ----
    for cost in eng.COSTS:
        legs, leg_eq, eqs_net, contribs, cost_terms = store[cost]
        lw, cw = weekly_log_all(leg_eq, eqs_net)
        per_seed = np.array([corr_matrix(lw[s]) for s in range(30)])  # 30,3,3
        med_curve_wlog = np.stack([
            np.log(np.median(leg_eq[leg], axis=0)[ends] /
                   np.median(leg_eq[leg], axis=0)[starts]) for leg in LEGS])
        c_point = corr_matrix(med_curve_wlog)
        c_medseries = corr_matrix(np.median(lw, axis=0))
        for i, j in PAIRS:
            m, lo, hi = q3(per_seed[:, i, j])
            print(f"CORR1118 cost={cost:.3%} pair={LEGS[i]}-{LEGS[j]} seed_median={m:.4f} p10={lo:.4f} p90={hi:.4f} min={per_seed[:,i,j].min():.4f} max={per_seed[:,i,j].max():.4f} pointwise_median_curve={c_point[i,j]:.4f} median_weekly_log_series={c_medseries[i,j]:.4f} nweeks={len(weeks)}")
        if cost == 0.005:
            print("CORRMAT1118 seed_median_matrix rows/cols=cold,w4,panic")
            mm = np.median(per_seed, axis=0)
            for i in range(3):
                print(f"CORRMAT1118 seed_median {LEGS[i]} " + " ".join(f"{mm[i,j]:.4f}" for j in range(3)))
            for i in range(3):
                print(f"CORRMAT1118 pointwise_median_curve {LEGS[i]} " + " ".join(f"{c_point[i,j]:.4f}" for j in range(3)))
            for i in range(3):
                print(f"CORRMAT1118 median_weekly_log_series {LEGS[i]} " + " ".join(f"{c_medseries[i,j]:.4f}" for j in range(3)))
            # leg weekly log descriptives + zero-week mechanism
            for li, leg in enumerate(LEGS):
                x = lw[:, li, :]
                print(f"WLEG1118 {leg} weekly_log_mean_med={med(x.mean(axis=1)):.4f} weekly_log_std_med={med(x.std(axis=1, ddof=1)):.4f} weekly_log_median_med={med(np.median(x, axis=1)):.4f} zero_week_share_med={med((x==0).mean(axis=1)):.4f} neg_week_share_med={med((x<0).mean(axis=1)):.4f} pos_week_share_med={med((x>0).mean(axis=1)):.4f} worst_week_log_med={med(x.min(axis=1)):.4f} best_week_log_med={med(x.max(axis=1)):.4f}")
            print(f"WLEG1118 combo weekly_log_mean_med={med(cw.mean(axis=1)):.4f} weekly_log_std_med={med(cw.std(axis=1, ddof=1)):.4f} neg_week_share_med={med((cw<0).mean(axis=1)):.4f} worst_week_log_med={med(cw.min(axis=1)):.4f} best_week_log_med={med(cw.max(axis=1)):.4f}")
            print(f"WLEG1118 ew weekly_log_mean={ew_wlog.mean():.4f} weekly_log_std={ew_wlog.std(ddof=1):.4f} neg_week_share={(ew_wlog<0).mean():.4f} worst_week_log={ew_wlog.min():.4f} best_week_log={ew_wlog.max():.4f}")
            for i, j in PAIRS:
                xi, xj = lw[:, i, :], lw[:, j, :]
                print(f"CO1118 pair={LEGS[i]}-{LEGS[j]} both_neg_share_med={med(((xi<0)&(xj<0)).mean(axis=1)):.4f} both_zero_share_med={med(((xi==0)&(xj==0)).mean(axis=1)):.4f} either_zero_share_med={med(((xi==0)|(xj==0)).mean(axis=1)):.4f} both_nonzero_share_med={med(((xi!=0)&(xj!=0)).mean(axis=1)):.4f} corr_both_nonzero_weeks_only_seed_median={med([np.corrcoef(xi[s][(xi[s]!=0)&(xj[s]!=0)], xj[s][(xi[s]!=0)&(xj[s]!=0)])[0,1] for s in range(30)]):.4f} both_nonzero_n_med={med(((xi!=0)&(xj!=0)).sum(axis=1)):.1f}")
            neg_all = (lw < 0).all(axis=1)
            print(f"CO1118 all3_neg_week_share_med={med(neg_all.mean(axis=1)):.4f} all3_neg_weeks_med={med(neg_all.sum(axis=1)):.1f} combo_neg_and_all3_neg_share_med={med(((cw<0)&neg_all).mean(axis=1)):.4f}")

    # ---- worst 10 combo weeks, 0.5% ----
    legs, leg_eq, eqs_net, contribs, cost_terms = store[0.005]
    lw, cw = weekly_log_all(leg_eq, eqs_net)
    rank_key = np.median(cw, axis=0)
    order = sorted(range(len(weeks)), key=lambda k: (rank_key[k], k))
    worst = order[:10]
    # pointwise median combo curve对照 ranking
    med_combo = np.median(eqs_net, axis=0)
    med_combo_wlog = np.log(med_combo[ends] / med_combo[starts])
    worst_point = sorted(range(len(weeks)), key=lambda k: (med_combo_wlog[k], k))[:10]
    print(f"WORSTSET1118 rank_by=seed_median_combo_weekly_log worst10_week_idx={worst} pointwise_median_curve_worst10_idx={worst_point} overlap={len(set(worst)&set(worst_point))}/10")
    for rank, k in enumerate(worst, 1):
        s, e = weeks[k]
        fac = eqs_net[:, e] / eqs_net[:, s]
        exact = contribs[:, :, s:e].sum(axis=2) / eqs_net[:, s][:, None]
        cst = cost_terms[:, s:e].sum(axis=1) / eqs_net[:, s]
        assert np.max(np.abs(exact.sum(1) + cst - (fac - 1))) < 1e-9
        share = exact / (fac - 1)[:, None]
        leg_fac = {leg: leg_eq[leg][:, e] / leg_eq[leg][:, s] for leg in LEGS}
        fm, flo, fhi = q3(fac)
        print(f"WORST1118 rank={rank} week={dates[s]}->{dates[e]} ret_days={e-s} combo_fac_med={fm:.4f} fac_p10={flo:.4f} fac_p90={fhi:.4f} combo_wlog_med={rank_key[k]:.4f} combo_wlog_p10={pct(cw[:,k],10):.4f} combo_wlog_p90={pct(cw[:,k],90):.4f} pointwise_median_curve_wlog={med_combo_wlog[k]:.4f} seeds_combo_neg={int((cw[:,k]<0).sum())}/30 ew_fac={ew[e]/ew[s]:.4f} ew_wlog={ew_wlog[k]:.4f} cost_exact_med={med(cst):.4f}")
        for li, leg in enumerate(LEGS):
            em, elo, ehi = q3(exact[:, li]); sm, slo, shi = q3(share[:, li])
            print(f"WORSTLEG1118 rank={rank} leg={leg} leg_fac_med={med(leg_fac[leg]):.4f} leg_wlog_med={med(lw[:,li,k]):.4f} exact_weekbase_med={em:.4f} exact_p10={elo:.4f} exact_p90={ehi:.4f} share_med={sm:.4f} share_p10={slo:.4f} share_p90={shi:.4f} seeds_leg_neg={int((lw[:,li,k]<0).sum())}/30 seeds_leg_zero={int((lw[:,li,k]==0).sum())}/30")
    # aggregate over the fixed worst-10 set (per seed, then median)
    wlog_sum10 = cw[:, worst].sum(axis=1)
    neg_wlog_sum = np.where(cw < 0, cw, 0).sum(axis=1)
    total_wlog = cw.sum(axis=1)
    print(f"WORSTAGG1118 worst10_combo_wlog_sum_med={med(wlog_sum10):.4f} p10={pct(wlog_sum10,10):.4f} p90={pct(wlog_sum10,90):.4f} share_of_all_neg_weekly_wlog_med={med(wlog_sum10/neg_wlog_sum):.4f} total_combo_wlog_med={med(total_wlog):.4f} neg_weeks_med={med((cw<0).sum(axis=1)):.1f} worst10_years=" +
          ",".join(f"{y}:{c}" for y, c in sorted(Counter(dates[weeks[k][1]][:4] for k in worst).items())) +
          f" worst10_ew_wlog_sum={ew_wlog[worst].sum():.4f} worst10_ew_fac_prod={np.exp(ew_wlog[worst].sum()):.4f}")
    # dominant leg by median exact contribution per worst week
    dom = []
    for k in worst:
        s, e = weeks[k]
        exact = contribs[:, :, s:e].sum(axis=2) / eqs_net[:, s][:, None]
        dom.append(LEGS[int(np.argmin(np.median(exact, axis=0)))])
    print("WORSTDOM1118 dominant_most_negative_median_exact_by_rank=" + ",".join(dom) +
          " counts=" + ",".join(f"{leg}:{dom.count(leg)}" for leg in LEGS))
    # best 5 for scale only
    for rank, k in enumerate(order[-5:][::-1], 1):
        s, e = weeks[k]
        print(f"BEST1118 rank={rank} week={dates[s]}->{dates[e]} ret_days={e-s} combo_fac_med={med(eqs_net[:,e]/eqs_net[:,s]):.4f} combo_wlog_med={rank_key[k]:.4f} ew_fac={ew[e]/ew[s]:.4f}")
    print("ASSERT1118 worst10 exact+cost==factor-1 asserted per seed/week; ISO weeks cover all 1439 return days; combo 0.5% term_med=2.6656")
    print("TRIALS1118 trials=1; descriptive weekly correlation + worst-10 combo weeks only, 0 new parameters, 0 search; legs/rebalance inherited 945/949/955 via 981, panel 942 ext, exact contribution 1110")
    print("NOTE1118 Pearson on weekly log incl zero (empty-sleeve) weeks: zero-inflation attenuates correlation mechanically, both-nonzero corr printed as mechanism对照 not headline; cold/W4 seed pairing by index (independent draws, common market); pointwise-median-curve is not a tradable curve and its weekly log need not match seed-median weekly log; worst10 selected ex post by seed-median combo weekly log, contributions descriptive not predictive, week-base exact does not add across weeks, shares >1/<0 mean offsetting legs; short holiday weeks (ndays dist printed) have smaller weekly moves mechanically and are under-represented in worst10; last week ends 2026-12-11 with 12-09..11 isST placeholder False/amount NaN unverified (942) - check if in worst10; pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1118")

if __name__ == "__main__":
    main()
