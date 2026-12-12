#!/usr/bin/env python3
"""1096 composition of 2026 exactly-two-negative-leg days by leg pair, descriptive only.
Engine imported from ~/workspace/helper981/run.py (legs 945/949/955 frozen,
combo sleeve 1/3 monthly rebalance prior close, drift, net tau*c, 30 paired
seeds cold s + W4 s + panic deterministic). Panel ~/workspace/helper942 ext
to 2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN, unverified).
P2 tiers 0.25/0.5/1% for reconciliation; 2026 analysis at 0.5% only.
Definitions declared once, not searched (identical sign convention to 1091):
- 2026 return days: return date in calendar 2026 (228 days); leg/combo daily
  ret = eq[t]/eq[t-1]-1 (combo net, rebalance cost included).
- Sign strict: negative r<0, zero r==0 exactly, positive r>0; zero is not neg.
- Exactly-2-neg day partitioned by the negative pair: cold_w4 (panic>=0),
  cold_panic (w4>=0), w4_panic (cold>=0); within each pair, third leg split
  zero vs positive. Per seed counts/shares/returns, headline = median across
  30 seeds (per-seed median, as 1091; NOT sign of median return). Secondary =
  pointwise median daily-return series partition.
- Combo daily return per pair: mean/median/sum/worst, share of exact2 combo
  sum and of all combo-negative sum, combo-neg day share, <=-1/-2/-3% counts;
  leg daily mean of the two negative legs and of the third leg.
- Reconciliation vs 1091 asserted: combo term medians 3 tiers; exact2 count
  median 43.0, all3neg 2.0; both-neg pair medians cold_w4 10.0 / cold_panic
  22.0 / w4_panic 17.0; exact2 combo mean -0.0122 / sum -0.5277; per-seed
  identities partition sum = exact2 and both-neg(pair) = exact2(pair)+all3neg.
trials=1, zero new parameters. Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

PAIRS = [(0, 1, 2, "cold_w4"), (0, 2, 1, "cold_panic"), (1, 2, 0, "w4_panic")]
LEGS = ("cold", "w4", "panic")

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1096 legs=945/949/955 frozen via 981; eq sleeve1/3 monthly rebalance prior close drift net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); 2026 analysis 0.5% only; sign strict r<0 neg, r==0 zero, r>0 pos (1091 convention); exactly-2-neg partitioned by negative pair cold_w4/cold_panic/w4_panic, third leg >=0 split zero/pos; headline=median across 30 seeds of per-seed stats (per-seed median); secondary=pointwise median daily-return series; descriptive only")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1096 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} yr2026_fac={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")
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
            print(f"LEG1096 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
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
        print(f"COMBO1096 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1096 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981/1091 P2 (4dp)")

    # ---- 2026, 0.5% ----
    legs, leg_eq, eqs_net = store[0.005]
    idx26 = np.where(ret_yrs == 2026)[0]
    d26 = [ret_dates[i] for i in idx26]
    n = len(idx26)
    LR = np.stack([leg_eq[leg][:, 1:] / leg_eq[leg][:, :-1] - 1 for leg in LEGS], axis=1)[:, :, idx26]
    CR = (eqs_net[:, 1:] / eqs_net[:, :-1] - 1)[:, idx26]
    assert LR.shape == (30, 3, n) and CR.shape == (30, n) and n == 228
    print(f"DAYS1096 2026 return_days={n} first={d26[0]} last={d26[-1]} months=" +
          " ".join(f"{m}:{c}" for m, c in sorted(Counter(x[:7] for x in d26).items())))

    neg = LR < 0; zero = LR == 0; pos = LR > 0
    nneg = neg.sum(axis=1)                        # (30,n)
    exact2 = nneg == 2
    all3 = nneg == 3
    cnt2 = exact2.sum(axis=1).astype(float)
    cnt3 = all3.sum(axis=1).astype(float)
    assert abs(np.median(cnt2) - 43.0) < 1e-9, np.median(cnt2)
    assert abs(np.median(cnt3) - 2.0) < 1e-9, np.median(cnt3)
    # 1091 COND exact2 combo mean/sum
    mean2 = np.array([CR[s][exact2[s]].mean() for s in range(30)])
    sum2 = np.array([CR[s][exact2[s]].sum() for s in range(30)])
    med2 = np.array([np.median(CR[s][exact2[s]]) for s in range(30)])
    assert abs(np.median(mean2) - (-0.0122)) < 5e-5, np.median(mean2)
    assert abs(np.median(sum2) - (-0.5277)) < 5e-5, np.median(sum2)
    print(f"EXACT2_1096 count_med={np.median(cnt2):.1f} count_p10={np.percentile(cnt2,10):.1f} count_p90={np.percentile(cnt2,90):.1f} share_all_med={np.median(cnt2/n):.4f} combo_mean_med={np.median(mean2):.4f} combo_median_med={np.median(med2):.4f} combo_sum_med={np.median(sum2):.4f} all3neg_count_med={np.median(cnt3):.1f} (1091: exact2 43.0/0.1886 mean -0.0122 median -0.0085 sum -0.5277; all3 2.0)")

    negsum_all = np.array([CR[s][CR[s] < 0].sum() for s in range(30)])  # negative
    exp_both = {"cold_w4": 10.0, "cold_panic": 22.0, "w4_panic": 17.0}
    pair_masks = {}
    for i, j, k, nm in PAIRS:
        m = neg[:, i] & neg[:, j] & ~neg[:, k]     # exactly this pair negative
        pair_masks[nm] = m
        both = neg[:, i] & neg[:, j]               # incl all3neg (1091 PAIR)
        # per-seed identities
        assert np.array_equal(both.sum(axis=1), m.sum(axis=1) + all3.sum(axis=1)), nm
        cnt = m.sum(axis=1).astype(float)
        both_cnt = both.sum(axis=1).astype(float)
        assert abs(np.median(both_cnt) - exp_both[nm]) < 1e-9, (nm, np.median(both_cnt))
        cm, c10, c90 = q(cnt)
        sh_all = cnt / n; sh2 = cnt / cnt2
        # third-leg state within pair
        cnt_z = (m & zero[:, k]).sum(axis=1).astype(float)
        cnt_p = (m & pos[:, k]).sum(axis=1).astype(float)
        assert np.array_equal(cnt_z + cnt_p, cnt)
        # combo return stats per seed
        cmean = np.array([CR[s][m[s]].mean() if m[s].any() else np.nan for s in range(30)])
        cmed = np.array([np.median(CR[s][m[s]]) if m[s].any() else np.nan for s in range(30)])
        csum = np.array([CR[s][m[s]].sum() for s in range(30)])
        cworst = np.array([CR[s][m[s]].min() if m[s].any() else np.nan for s in range(30)])
        cbest = np.array([CR[s][m[s]].max() if m[s].any() else np.nan for s in range(30)])
        cneg_share = np.array([(CR[s][m[s]] < 0).mean() if m[s].any() else np.nan for s in range(30)])
        share_of2 = csum / sum2                    # both negative sums typically
        share_of_negsum = csum / negsum_all
        thr = {t: np.array([(CR[s][m[s]] <= t).sum() for s in range(30)], float) for t in (-0.01, -0.02, -0.03)}
        # leg means: two negative legs + third leg
        lm = {}
        for li, lname in [(i, LEGS[i]), (j, LEGS[j]), (k, LEGS[k])]:
            lm[lname] = np.array([LR[s, li][m[s]].mean() if m[s].any() else np.nan for s in range(30)])
        third_mean_when_pos = np.array([LR[s, k][m[s] & pos[s, k]].mean()
                                        if (m[s] & pos[s, k]).any() else np.nan for s in range(30)])
        print(f"PAIR1096 {nm} third={LEGS[k]} count_med={cm:.1f} count_p10={c10:.1f} count_p90={c90:.1f} count_min={cnt.min():.0f} count_max={cnt.max():.0f} "
              f"share_all228_med={np.median(sh_all):.4f} share_of_exact2_med={np.median(sh2):.4f} share_of_exact2_p10={np.percentile(sh2,10):.4f} share_of_exact2_p90={np.percentile(sh2,90):.4f} "
              f"third_zero_count_med={np.median(cnt_z):.1f} third_pos_count_med={np.median(cnt_p):.1f} third_zero_share_of_pair_med={np.median(cnt_z/np.maximum(cnt,1)):.4f} "
              f"both_neg_incl_all3_count_med={np.median(both_cnt):.1f} (1091 PAIR {exp_both[nm]:.1f})")
        print(f"PAIRRET1096 {nm} combo_mean_med={np.nanmedian(cmean):.4f} combo_mean_p10={np.nanpercentile(cmean,10):.4f} combo_mean_p90={np.nanpercentile(cmean,90):.4f} "
              f"combo_median_med={np.nanmedian(cmed):.4f} combo_sum_med={np.median(csum):.4f} combo_sum_p10={np.percentile(csum,10):.4f} combo_sum_p90={np.percentile(csum,90):.4f} "
              f"combo_worst_med={np.nanmedian(cworst):.4f} combo_best_med={np.nanmedian(cbest):.4f} combo_neg_share_med={np.nanmedian(cneg_share):.4f} "
              f"share_of_exact2_combo_sum_med={np.median(share_of2):.4f} share_of_all_combo_negsum_med={np.median(share_of_negsum):.4f} "
              f"le_-0.01_count_med={np.median(thr[-0.01]):.1f} le_-0.02_count_med={np.median(thr[-0.02]):.1f} le_-0.03_count_med={np.median(thr[-0.03]):.1f}")
        print(f"PAIRLEG1096 {nm} {LEGS[i]}_mean_med={np.nanmedian(lm[LEGS[i]]):.4f} {LEGS[j]}_mean_med={np.nanmedian(lm[LEGS[j]]):.4f} third_{LEGS[k]}_mean_med={np.nanmedian(lm[LEGS[k]]):.4f} third_{LEGS[k]}_mean_when_pos_med={np.nanmedian(third_mean_when_pos):.4f}")
    # partition identity per seed + median-sum note
    part_sum = sum(pair_masks[nm].sum(axis=1) for _, _, _, nm in PAIRS)
    assert np.array_equal(part_sum, exact2.sum(axis=1))
    med_parts = [float(np.median(pair_masks[nm].sum(axis=1))) for _, _, _, nm in PAIRS]
    print(f"PART1096 per_seed_partition_sum_equals_exact2=True median_parts_cold_w4/cold_panic/w4_panic={med_parts[0]:.1f}/{med_parts[1]:.1f}/{med_parts[2]:.1f} sum_of_medians={sum(med_parts):.1f} median_exact2={np.median(cnt2):.1f} (medians need not sum to median total in general)")
    # combo-sum partition identity per seed
    csum_parts = sum(np.array([CR[s][pair_masks[nm][s]].sum() for s in range(30)]) for _, _, _, nm in PAIRS)
    assert np.allclose(csum_parts, sum2)
    print(f"PART1096 per_seed_combo_sum_partition_equals_exact2_sum=True median_exact2_combo_sum={np.median(sum2):.4f}")
    print("ASSERT1096 exact2 median 43.0, all3neg 2.0, both-neg pair medians 10.0/22.0/17.0, exact2 combo mean -0.0122 sum -0.5277 all match 1091; per-seed partition identities hold")

    # monthly pair counts (per-seed median)
    months = sorted(set(x[:7] for x in d26))
    for mo in months:
        mj = np.array([x[:7] == mo for x in d26])
        parts = " ".join(f"{nm}_med={np.median(pair_masks[nm][:, mj].sum(axis=1)):.1f}" for _, _, _, nm in PAIRS)
        print(f"MONTH1096 {mo} days={int(mj.sum())} exact2_med={np.median(exact2[:, mj].sum(axis=1)):.1f} {parts} combo_sum_exact2_med={np.median([CR[s][mj & exact2[s]].sum() for s in range(30)]):.4f}")

    # pointwise median series (secondary, 1091 MEDSERIES exact2=42)
    med_lr = np.median(LR, axis=0); med_cr = np.median(CR, axis=0)
    mneg = med_lr < 0; mnneg = mneg.sum(axis=0)
    assert int((mnneg == 2).sum()) == 42 and int((mnneg == 3).sum()) == 2
    for i, j, k, nm in PAIRS:
        m = mneg[i] & mneg[j] & ~mneg[k]
        print(f"MEDSERIES1096 {nm} days={int(m.sum())} share_of_exact2_42={m.sum()/42:.4f} third_zero_days={int((m & (med_lr[k]==0)).sum())} third_pos_days={int((m & (med_lr[k]>0)).sum())} "
              f"combo_mean={med_cr[m].mean() if m.any() else float('nan'):.4f} combo_median={np.median(med_cr[m]) if m.any() else float('nan'):.4f} combo_sum={med_cr[m].sum():.4f} combo_worst={med_cr[m].min() if m.any() else float('nan'):.4f} combo_neg_days={int((med_cr[m]<0).sum())}")
    print(f"MEDSERIES1096 exact2_days=42 all3neg_days=2 exact2_combo_mean={med_cr[mnneg==2].mean():.4f} exact2_combo_sum={med_cr[mnneg==2].sum():.4f} (1091 MEDSERIES neg2=42 neg3=2)")
    # worst exact2 days on median series, labelled by pair
    idx2 = [t for t in range(n) if mnneg[t] == 2]
    for rank, t in enumerate(sorted(idx2, key=lambda x: med_cr[x])[:5], 1):
        pair = [nm for i, j, k, nm in PAIRS if mneg[i, t] and mneg[j, t]][0]
        print(f"WORSTEXACT2_1096 rank={rank} date={d26[t]} pair={pair} med_combo_ret={med_cr[t]:.4f} med_cold={med_lr[0,t]:.4f} med_w4={med_lr[1,t]:.4f} med_panic={med_lr[2,t]:.4f} seeds_exact2={int(exact2[:,t].sum())}/30 seeds_combo_neg={int((CR[:,t]<0).sum())}/30 ew_ret={p.mret[a+1+idx26[t]]:.4f}")
    for sd in range(30):
        print(f"SEED1096 seed={sd} exact2={int(cnt2[sd])} " +
              " ".join(f"{nm}={int(pair_masks[nm][sd].sum())}" for _, _, _, nm in PAIRS) +
              f" all3neg={int(cnt3[sd])} exact2_combo_sum={sum2[sd]:.4f}")
    print("TRIALS1096 trials=1; descriptive composition of 2026 exactly-two-negative days by leg pair + combo daily return only, 0 new parameters, 0 search; legs/rebalance inherited 945/949/955 via 981, panel 942 ext, sign convention 1091")
    print("NOTE1096 per-seed median headline (1091 convention; sign of median != median of signs, median-series secondary reported separately); pair medians are medians of per-seed counts, partition identity holds per seed not necessarily across medians; combo return includes monthly rebalance tau*c on rebalance days and sleeve drift weights, so pair combo means are not 1/3-weighted leg means exactly; third leg >=0 mixes empty-sleeve zero days with positive days (split reported); 2026 incomplete to 2026-12-11, Dec partial, 12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1096")

if __name__ == "__main__":
    main()
