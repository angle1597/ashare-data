#!/usr/bin/env python3
"""1126 luck-removal: three-leg combo terminal after zeroing the 3 largest
2026 combo daily gains. Two declared calibers, both reported:
 A median-series-dated: top-3 dates of pointwise median (30 seeds) 2026 combo
   daily return; same 3 dates zeroed for every seed.
 B per-seed-own: each seed's own top-3 2026 combo days zeroed.
Zeroing = that day's combo return set to 0, equity rebuilt by cumprod over
full window (no re-simulation of legs/rebalance; descriptive haircut only).
Sequential k=1,2,3 also reported. Engine ~/workspace/helper981/run.py
(legs 945/949/955 frozen, combo sleeve 1/3 monthly rebalance prior close,
drift, net tau*c, 30 paired seeds cold s + W4 s + panic deterministic).
Panel ~/workspace/helper942 ext to 2026-12-11 (12-09..11 isST placeholder
False, amount/turnover NaN, unverified). P2 tiers 0.25/0.5/1% reconciliation;
removal analysis at 0.5% only. Assert original term_med 2.6656 and 2026
factor median 0.9457 (1106 P2). trials=1, zero new parameters.
Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, p): return float(np.percentile(np.asarray(v, float), p))

LEGS = ("cold", "w4", "panic")

def rebuild(CRfull, zero_idx_per_seed):
    """CRfull (30,T-1); zero listed return-indices per seed; return eqs (30,T)."""
    R = CRfull.copy()
    for s, idxs in enumerate(zero_idx_per_seed):
        R[s, list(idxs)] = 0.0
    return np.concatenate([np.ones((30, 1)), np.cumprod(1 + R, axis=1)], axis=1), R

def report(tag, eqs, R, ret_yrs, base_term, base_fac26, base_mdd):
    term = eqs[:, -1]
    mdds = np.array([eng.mdd(e) for e in eqs])
    fac26 = np.array([np.prod(1 + R[s, ret_yrs == 2026]) for s in range(30)])
    print(f"{tag} term_med={med(term):.4f} term_p10={pct(term,10):.4f} term_p90={pct(term,90):.4f} "
          f"term_min={term.min():.4f} term_max={term.max():.4f} "
          f"ratio_to_orig_per_seed_med={med(term/base_term):.4f} ratio_p10={pct(term/base_term,10):.4f} ratio_p90={pct(term/base_term,90):.4f} "
          f"mdd_med={med(mdds):.4f} mdd_p10={pct(mdds,10):.4f} mdd_p90={pct(mdds,90):.4f} mdd_delta_med={med(mdds-base_mdd):.4f} "
          f"yr2026_fac_med={med(fac26):.4f} yr2026_fac_p10={pct(fac26,10):.4f} yr2026_fac_p90={pct(fac26,90):.4f} "
          f"yr2026_ratio_med={med(fac26/base_fac26):.4f}")
    return term, mdds, fac26

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1126 legs=945/949/955 frozen via 981; eq sleeve1/3 monthly rebalance prior close drift net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); removal at 0.5% only; A=median-series top3 2026 dates zeroed for all seeds, B=per-seed own top3 zeroed; zeroing sets combo daily ret=0 and cumprod rebuild, legs/rebalance not re-simulated; sequential k=1/2/3; headline=median across 30 seeds")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1126 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} yr2026_fac={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")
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
            print(f"LEG1126 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:] / legs["cold"][sd][:-1] - 1,
                           legs["w4"][sd][1:] / legs["w4"][sd][:-1] - 1,
                           legs["panic"][0][1:] / legs["panic"][0][:-1] - 1])
            eq, turns, _ = eng.combine(lr, dates, "eq", cost)
            eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net)
        leg_eq = {"cold": legs["cold"], "w4": legs["w4"],
                  "panic": np.repeat(legs["panic"], 30, axis=0)}
        store[cost] = (legs, leg_eq, eqs_net)
        term_med = float(np.median(eqs_net[:, -1]))
        assert abs(term_med - expected[cost]) < 5e-5, (cost, term_med)
        dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs_net])
        print(f"COMBO1126 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1126 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981/1106 P2 (4dp)")

    # ---- 2026 removal, 0.5% ----
    legs, leg_eq, eqs_net = store[0.005]
    CRfull = eqs_net[:, 1:] / eqs_net[:, :-1] - 1          # (30,T-1)
    idx26 = np.where(ret_yrs == 2026)[0]
    d26 = [ret_dates[i] for i in idx26]
    n = len(idx26); assert n == 228
    CR = CRfull[:, idx26]                                   # (30,228)
    LR = np.stack([leg_eq[leg][:, 1:] / leg_eq[leg][:, :-1] - 1 for leg in LEGS], axis=1)[:, :, idx26]
    base_term = eqs_net[:, -1].copy()
    base_mdd = np.array([eng.mdd(e) for e in eqs_net])
    base_fac26 = np.array([np.prod(1 + CR[s]) for s in range(30)])
    assert abs(med(base_term) - 2.6656) < 5e-5, med(base_term)
    assert abs(med(base_fac26) - 0.9457) < 5e-5, med(base_fac26)
    print(f"DAYS1126 2026 return_days={n} first={d26[0]} last={d26[-1]}")
    report("ORIG1126", eqs_net, CRfull, ret_yrs, base_term, base_fac26, base_mdd)
    print(f"ASSERT1126 orig term_med={med(base_term):.4f} (2.6656) yr2026_fac_med={med(base_fac26):.4f} (0.9457) mdd_med={med(base_mdd):.4f} match 1106 P2")

    # A: median-series top dates
    med_cr = np.median(CR, axis=0)
    orderA = list(np.argsort(-med_cr))                      # positions in 2026
    # B: per-seed own order
    orderB = [list(np.argsort(-CR[s])) for s in range(30)]
    own_top3_sets = [set(orderB[s][:3]) for s in range(30)]

    for rank, t in enumerate(orderA[:10], 1):
        in_own = sum(1 for s in range(30) if t in own_top3_sets[s])
        ranks = [orderB[s].index(t) + 1 for s in range(30)]
        print(f"TOPA1126 rank={rank} date={d26[t]} med_combo_ret={med_cr[t]:.4f} seed_ret_med={med(CR[:,t]):.4f} seed_ret_p10={pct(CR[:,t],10):.4f} seed_ret_p90={pct(CR[:,t],90):.4f} seed_ret_min={CR[:,t].min():.4f} seed_ret_max={CR[:,t].max():.4f} "
              f"med_cold={med(LR[:,0,t]):.4f} med_w4={med(LR[:,1,t]):.4f} med_panic={med(LR[:,2,t]):.4f} ew_ret={p.mret[a+1+idx26[t]]:.4f} seeds_own_top3={in_own}/30 own_rank_med={med(ranks):.1f} own_rank_min={min(ranks)} own_rank_max={max(ranks)}")
    # B selected-date frequency
    cntB = Counter()
    for s in range(30):
        for t in orderB[s][:3]: cntB[t] += 1
    print(f"FREQB1126 distinct_dates_in_own_top3={len(cntB)} total_slots={sum(cntB.values())}")
    for t, c in sorted(cntB.items(), key=lambda kv: (-kv[1], kv[0]))[:15]:
        print(f"FREQBDAY1126 date={d26[t]} seeds_selected={c}/30 med_combo_ret={med_cr[t]:.4f} med_cold={med(LR[:,0,t]):.4f} med_w4={med(LR[:,1,t]):.4f} med_panic={med(LR[:,2,t]):.4f} ew_ret={p.mret[a+1+idx26[t]]:.4f}")
    # removed-return magnitudes
    remA = np.array([CR[s, orderA[:3]] for s in range(30)])
    remB = np.array([CR[s, orderB[s][:3]] for s in range(30)])
    for nm, rem in (("A", remA), ("B", remB)):
        fac = np.prod(1 + rem, axis=1)
        print(f"REMOVED1126 caliber={nm} removed_ret_sum_med={med(rem.sum(axis=1)):.4f} removed_ret_sum_p10={pct(rem.sum(axis=1),10):.4f} removed_ret_sum_p90={pct(rem.sum(axis=1),90):.4f} "
              f"removed_factor_med={med(fac):.4f} removed_factor_p10={pct(fac,10):.4f} removed_factor_p90={pct(fac,90):.4f} "
              f"top1_med={med(rem[:,0]):.4f} top2_med={med(rem[:,1]):.4f} top3_med={med(rem[:,2]):.4f} all_positive_seeds={int((rem>0).all(axis=1).sum())}/30")
    print(f"OVERLAP1126 A_dates={[d26[t] for t in orderA[:3]]} per_seed_overlap_with_own_top3_med={med([len(set(orderA[:3]) & own_top3_sets[s]) for s in range(30)]):.1f} "
          f"overlap_dist={dict(sorted(Counter(len(set(orderA[:3]) & own_top3_sets[s]) for s in range(30)).items()))}")

    for k in (1, 2, 3):
        eqA, RA = rebuild(CRfull, [idx26[orderA[:k]]] * 30)
        report(f"REMOVEA1126 k={k}", eqA, RA, ret_yrs, base_term, base_fac26, base_mdd)
        eqB, RB = rebuild(CRfull, [idx26[orderB[s][:k]] for s in range(30)])
        report(f"REMOVEB1126 k={k}", eqB, RB, ret_yrs, base_term, base_fac26, base_mdd)
        # identity: term ratio == 1/prod(1+removed) per seed
        assert np.allclose(eqA[:, -1] / base_term, 1 / np.prod(1 + np.array([CR[s, orderA[:k]] for s in range(30)]), axis=1))
        assert np.allclose(eqB[:, -1] / base_term, 1 / np.prod(1 + np.array([CR[s, orderB[s][:k]] for s in range(30)]), axis=1))
    print("ASSERT1126 term ratio == 1/prod(1+removed rets) per seed both calibers k=1/2/3 (zeroing identity)")
    # context: 2026 positive/negative day sums, share of top3 in gross positive
    pos_sum = np.array([CR[s][CR[s] > 0].sum() for s in range(30)])
    neg_sum = np.array([CR[s][CR[s] < 0].sum() for s in range(30)])
    print(f"CONTEXT1126 yr2026 pos_days_med={med([(CR[s]>0).sum() for s in range(30)]):.1f} neg_days_med={med([(CR[s]<0).sum() for s in range(30)]):.1f} zero_days_med={med([(CR[s]==0).sum() for s in range(30)]):.1f} "
          f"pos_sum_med={med(pos_sum):.4f} neg_sum_med={med(neg_sum):.4f} "
          f"A_top3_share_of_pos_sum_med={med(remA.sum(axis=1)/pos_sum):.4f} B_top3_share_of_pos_sum_med={med(remB.sum(axis=1)/pos_sum):.4f} "
          f"med_series_top3_sum={med_cr[orderA[:3]].sum():.4f} med_series_pos_sum={med_cr[med_cr>0].sum():.4f}")
    for s in range(30):
        print(f"SEED1126 seed={s} orig_term={base_term[s]:.4f} orig_fac26={base_fac26[s]:.4f} "
              f"A_dates={','.join(d26[t] for t in orderA[:3])} A_removed={','.join(f'{x:.4f}' for x in remA[s])} "
              f"B_dates={','.join(d26[t] for t in orderB[s][:3])} B_removed={','.join(f'{x:.4f}' for x in remB[s])}")
    print("TRIALS1126 trials=1; descriptive luck-removal haircut only (3 largest 2026 combo days, two declared calibers), 0 new parameters, 0 search; legs/rebalance inherited 945/949/955 via 981, panel 942 ext")
    print("NOTE1126 zeroing is an accounting haircut, not a re-simulation: legs, sleeve weights, rebalance turnover/cost and subsequent compounding base are not re-run, term ratio is exactly 1/prod(1+removed); A dates fixed by median series (sign/rank of median != median of ranks, overlap reported), B is the harsher per-seed ex-post maximum (each seed loses its own best days, selection bias upward in haircut); only 2026 days removed, earlier years' best days untouched, so this tests 2026 luck concentration not whole-sample luck; 2026 incomplete to 2026-12-11, Dec partial, 12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1126")

if __name__ == "__main__":
    main()
