#!/usr/bin/env python3
"""1101 composition of 2026 exactly-one-negative and zero-negative (all
non-negative) three-leg days, descriptive only. Complement to 1096 (exactly-
two-negative 43d by pair). Engine ~/workspace/helper981/run.py (legs
945/949/955 frozen, combo sleeve 1/3 monthly rebalance prior close, drift,
net tau*c, 30 paired seeds cold s + W4 s + panic deterministic). Panel
~/workspace/helper942 ext to 2026-12-11 (12-09..11 isST placeholder False,
amount/turnover NaN, unverified). P2 tiers 0.25/0.5/1% reconciliation;
2026 analysis at 0.5% only.
Definitions declared once, not searched (identical to 1091/1096):
- 2026 return days 228; leg/combo daily ret = eq[t]/eq[t-1]-1 (combo net).
- Sign strict: negative r<0, zero r==0 exactly, positive r>0; zero not neg.
- Exactly-1-neg partitioned by the negative leg: neg_cold/neg_w4/neg_panic
  (other two >=0); within each, other-two state by #zero (2/1/0) and each
  other leg zero/pos counts. Zero-neg (0 neg) split all_pos (3 pos) vs
  has_zero by #zero 1/2/3 (3 = all zero).
- Per seed counts/shares/returns, headline = median across 30 seeds
  (per-seed median, as 1091/1096); secondary = pointwise median series.
- Combo daily return per class: mean/median/sum/worst/best, combo-neg share,
  share of parent-class combo sum, share of all combo-neg sum (exact1) /
  all combo-pos sum (exact0); leg daily means.
- Reconciliation asserted vs 1091/1096: combo term medians 3 tiers;
  exact0 91.0 / exact1 92.0 / exact2 43.0 / all3neg 2.0 medians; all3pos
  7.0, all3zero 12.5; COND exact1 mean -0.0030 sum -0.2754, exact0 mean
  0.0091 sum 0.8257, exact2 mean -0.0122 sum -0.5277; 1096 exact2 pair
  medians cold_w4 8.0/cold_panic 20.0/w4_panic 15.0; per-seed identity
  0neg+exact1+exact2+all3neg=228 and partitions/combo-sum partitions.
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
def med(v): return float(np.nanmedian(np.asarray(v, float)))

LEGS = ("cold", "w4", "panic")

def class_stats(name, m, CR, LR, parent_sum, ref_sum, ref_label):
    """m (30,n) mask; print count/share/combo/leg lines; return cnt, csum."""
    n = CR.shape[1]
    cnt = m.sum(axis=1).astype(float)
    cmean = np.array([CR[s][m[s]].mean() if m[s].any() else np.nan for s in range(30)])
    cmed = np.array([np.median(CR[s][m[s]]) if m[s].any() else np.nan for s in range(30)])
    csum = np.array([CR[s][m[s]].sum() for s in range(30)])
    cworst = np.array([CR[s][m[s]].min() if m[s].any() else np.nan for s in range(30)])
    cbest = np.array([CR[s][m[s]].max() if m[s].any() else np.nan for s in range(30)])
    cneg = np.array([(CR[s][m[s]] < 0).mean() if m[s].any() else np.nan for s in range(30)])
    cpos = np.array([(CR[s][m[s]] > 0).mean() if m[s].any() else np.nan for s in range(30)])
    cm, c10, c90 = q(cnt)
    print(f"CLASS1101 {name} count_med={cm:.1f} count_p10={c10:.1f} count_p90={c90:.1f} count_min={cnt.min():.0f} count_max={cnt.max():.0f} "
          f"share_all228_med={med(cnt/n):.4f} share_of_parent_med={med(cnt/np.maximum(parent_sum[1],1)):.4f} "
          f"share_of_parent_p10={np.percentile(cnt/np.maximum(parent_sum[1],1),10):.4f} share_of_parent_p90={np.percentile(cnt/np.maximum(parent_sum[1],1),90):.4f} parent={parent_sum[0]}")
    print(f"CLASSRET1101 {name} combo_mean_med={med(cmean):.4f} combo_mean_p10={np.nanpercentile(cmean,10):.4f} combo_mean_p90={np.nanpercentile(cmean,90):.4f} "
          f"combo_median_med={med(cmed):.4f} combo_sum_med={med(csum):.4f} combo_sum_p10={np.percentile(csum,10):.4f} combo_sum_p90={np.percentile(csum,90):.4f} "
          f"combo_worst_med={med(cworst):.4f} combo_best_med={med(cbest):.4f} combo_neg_share_med={med(cneg):.4f} combo_pos_share_med={med(cpos):.4f} "
          f"share_of_parent_combo_sum_med={med(csum/parent_sum[2]):.4f} share_of_{ref_label}_med={med(csum/ref_sum):.4f}")
    lm = " ".join(f"{LEGS[li]}_mean_med={med([LR[s,li][m[s]].mean() if m[s].any() else np.nan for s in range(30)]):.4f}" for li in range(3))
    print(f"CLASSLEG1101 {name} {lm}")
    return cnt, csum

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1101 legs=945/949/955 frozen via 981; eq sleeve1/3 monthly rebalance prior close drift net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); 2026 analysis 0.5% only; sign strict r<0 neg, r==0 zero, r>0 pos (1091/1096 convention); exactly-1-neg by negative leg neg_cold/neg_w4/neg_panic with other-two zero/pos state; zero-neg split all_pos vs has_zero by nzero 1/2/3; headline=median across 30 seeds of per-seed stats; secondary=pointwise median series; descriptive only, complement to 1096 exact2")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1101 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} yr2026_fac={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")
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
            print(f"LEG1101 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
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
        print(f"COMBO1101 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1101 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981/1091/1096 P2 (4dp)")

    # ---- 2026, 0.5% ----
    legs, leg_eq, eqs_net = store[0.005]
    idx26 = np.where(ret_yrs == 2026)[0]
    d26 = [ret_dates[i] for i in idx26]
    n = len(idx26)
    LR = np.stack([leg_eq[leg][:, 1:] / leg_eq[leg][:, :-1] - 1 for leg in LEGS], axis=1)[:, :, idx26]
    CR = (eqs_net[:, 1:] / eqs_net[:, :-1] - 1)[:, idx26]
    assert LR.shape == (30, 3, n) and CR.shape == (30, n) and n == 228
    print(f"DAYS1101 2026 return_days={n} first={d26[0]} last={d26[-1]} months=" +
          " ".join(f"{m}:{c}" for m, c in sorted(Counter(x[:7] for x in d26).items())))

    neg = LR < 0; zero = LR == 0; pos = LR > 0
    nneg = neg.sum(axis=1); nzero = zero.sum(axis=1); npos = pos.sum(axis=1)
    assert np.array_equal(nneg + nzero + npos, np.full((30, n), 3))
    masks = {k: nneg == k for k in range(4)}   # 0,1,2,3 neg
    cnt = {k: masks[k].sum(axis=1).astype(float) for k in range(4)}
    # per-seed identity 0+1+2+3 = 228
    assert np.array_equal(cnt[0] + cnt[1] + cnt[2] + cnt[3], np.full(30, 228.0))
    exp_cnt = {0: 91.0, 1: 92.0, 2: 43.0, 3: 2.0}   # 1091 SIGN, 1096 exact2/all3
    for k in range(4):
        assert abs(np.median(cnt[k]) - exp_cnt[k]) < 1e-9, (k, np.median(cnt[k]))
    csum = {k: np.array([CR[s][masks[k][s]].sum() for s in range(30)]) for k in range(4)}
    cmean = {k: np.array([CR[s][masks[k][s]].mean() for s in range(30)]) for k in range(4)}
    cmed = {k: np.array([np.median(CR[s][masks[k][s]]) for s in range(30)]) for k in range(4)}
    exp_cond = {0: (0.0091, 0.0056, 0.8257), 1: (-0.0030, -0.0026, -0.2754),
                2: (-0.0122, -0.0085, -0.5277)}   # 1091 COND / 1096
    for k, (em, ed, es) in exp_cond.items():
        assert abs(np.median(cmean[k]) - em) < 5e-5, (k, np.median(cmean[k]))
        assert abs(np.median(cmed[k]) - ed) < 5e-5, (k, np.median(cmed[k]))
        assert abs(np.median(csum[k]) - es) < 5e-5, (k, np.median(csum[k]))
    # combo-sum partition = total combo daily-return sum, per seed
    assert np.allclose(csum[0] + csum[1] + csum[2] + csum[3], CR.sum(axis=1))
    for k in range(4):
        print(f"PARENT1101 neg_legs={k} count_med={np.median(cnt[k]):.1f} count_p10={np.percentile(cnt[k],10):.1f} count_p90={np.percentile(cnt[k],90):.1f} "
              f"share_all228_med={med(cnt[k]/n):.4f} combo_mean_med={np.median(cmean[k]):.4f} combo_median_med={np.median(cmed[k]):.4f} combo_sum_med={np.median(csum[k]):.4f} "
              f"combo_neg_share_med={med([(CR[s][masks[k][s]]<0).mean() for s in range(30)]):.4f}")
    print(f"IDENT1101 per_seed_0neg_plus_exact1_plus_exact2_plus_all3neg_equals_228=True median_counts_0/1/2/3={np.median(cnt[0]):.1f}/{np.median(cnt[1]):.1f}/{np.median(cnt[2]):.1f}/{np.median(cnt[3]):.1f} sum_of_medians={sum(np.median(cnt[k]) for k in range(4)):.1f} (1091 SIGN 91.0/92.0/43.0/2.0; 1096 exact2 43.0 all3 2.0)")
    # 1096 exact2 pair medians re-asserted
    for (i, j, kk, nm, expv) in [(0,1,2,"cold_w4",8.0),(0,2,1,"cold_panic",20.0),(1,2,0,"w4_panic",15.0)]:
        m = neg[:, i] & neg[:, j] & ~neg[:, kk]
        assert abs(np.median(m.sum(axis=1)) - expv) < 1e-9, nm
    print("ASSERT1101 exact2 pair medians cold_w4/cold_panic/w4_panic=8.0/20.0/15.0 match 1096")

    negsum_all = np.array([CR[s][CR[s] < 0].sum() for s in range(30)])
    possum_all = np.array([CR[s][CR[s] > 0].sum() for s in range(30)])
    print(f"REF1101 all_combo_negsum_med={med(negsum_all):.4f} all_combo_possum_med={med(possum_all):.4f} combo_neg_days_med={med((CR<0).sum(axis=1)):.1f} combo_pos_days_med={med((CR>0).sum(axis=1)):.1f} combo_zero_days_med={med((CR==0).sum(axis=1)):.1f}")

    # ---- exactly-1-neg by negative leg ----
    e1_masks = {}
    for i in range(3):
        others = [j for j in range(3) if j != i]
        m = neg[:, i] & ~neg[:, others[0]] & ~neg[:, others[1]]
        e1_masks[i] = m
        class_stats(f"neg_{LEGS[i]}", m, CR, LR, ("exact1", cnt[1], csum[1]),
                    negsum_all, "all_combo_negsum")
        # other-two state: #zero among others 2/1/0
        oz = zero[:, others].sum(axis=1)
        parts = []
        for z in (2, 1, 0):
            mz = m & (oz == z)
            cz = mz.sum(axis=1).astype(float)
            sz = np.array([CR[s][mz[s]].sum() for s in range(30)])
            mz_mean = [CR[s][mz[s]].mean() if mz[s].any() else np.nan for s in range(30)]
            parts.append(f"other_zero{z}_count_med={med(cz):.1f} other_zero{z}_share_of_class_med={med(cz/np.maximum(m.sum(axis=1),1)):.4f} other_zero{z}_combo_mean_med={med(mz_mean):.4f} other_zero{z}_combo_sum_med={med(sz):.4f}")
        assert np.array_equal(sum((m & (oz == z)).sum(axis=1) for z in (2, 1, 0)), m.sum(axis=1))
        oc = " ".join(f"{LEGS[j]}_zero_count_med={med((m & zero[:,j]).sum(axis=1)):.1f} {LEGS[j]}_pos_count_med={med((m & pos[:,j]).sum(axis=1)):.1f} {LEGS[j]}_mean_when_pos_med={med([LR[s,j][m[s]&pos[s,j]].mean() if (m[s]&pos[s,j]).any() else np.nan for s in range(30)]):.4f}" for j in others)
        print(f"OTHER1101 neg_{LEGS[i]} " + " ".join(parts) + " " + oc)
    assert np.array_equal(sum(e1_masks[i].sum(axis=1) for i in range(3)), cnt[1])
    e1_csum_parts = sum(np.array([CR[s][e1_masks[i][s]].sum() for s in range(30)]) for i in range(3))
    assert np.allclose(e1_csum_parts, csum[1])
    med_e1 = [float(np.median(e1_masks[i].sum(axis=1))) for i in range(3)]
    print(f"PART1101 exact1 per_seed_partition=True median_parts_neg_cold/neg_w4/neg_panic={med_e1[0]:.1f}/{med_e1[1]:.1f}/{med_e1[2]:.1f} sum_of_medians={sum(med_e1):.1f} median_exact1={np.median(cnt[1]):.1f} per_seed_combo_sum_partition=True median_exact1_combo_sum={np.median(csum[1]):.4f}")

    # ---- zero-neg: all_pos vs has_zero by nzero ----
    z_masks = {}
    allpos = masks[0] & (npos == 3)
    z_masks["all_pos"] = allpos
    assert abs(np.median(allpos.sum(axis=1)) - 7.0) < 1e-9   # 1091 all3pos
    class_stats("zero_neg_all_pos", allpos, CR, LR, ("zero_neg", cnt[0], csum[0]),
                possum_all, "all_combo_possum")
    haszero = masks[0] & (nzero >= 1)
    class_stats("zero_neg_has_zero", haszero, CR, LR, ("zero_neg", cnt[0], csum[0]),
                possum_all, "all_combo_possum")
    for z in (1, 2, 3):
        mz = masks[0] & (nzero == z)
        z_masks[f"nzero{z}"] = mz
        class_stats(f"zero_neg_nzero{z}", mz, CR, LR, ("zero_neg", cnt[0], csum[0]),
                    possum_all, "all_combo_possum")
        # which legs are zero/pos within nzero=z
        oc = " ".join(f"{LEGS[j]}_zero_count_med={med((mz & zero[:,j]).sum(axis=1)):.1f} {LEGS[j]}_pos_count_med={med((mz & pos[:,j]).sum(axis=1)):.1f}" for j in range(3))
        print(f"ZEROSTATE1101 nzero{z} {oc}")
    allzero = masks[0] & (nzero == 3)
    assert abs(np.median(allzero.sum(axis=1)) - 12.5) < 1e-9  # 1091 all3zero
    assert np.array_equal(allpos.sum(axis=1) + haszero.sum(axis=1), cnt[0])
    assert np.array_equal(sum(z_masks[f"nzero{z}"].sum(axis=1) for z in (1, 2, 3)), haszero.sum(axis=1))
    z_csum_parts = np.array([CR[s][allpos[s]].sum() for s in range(30)]) + \
                   np.array([CR[s][haszero[s]].sum() for s in range(30)])
    assert np.allclose(z_csum_parts, csum[0])
    print(f"PART1101 zero_neg per_seed_partition_allpos_plus_haszero=True median_all_pos={med(allpos.sum(axis=1)):.1f} median_has_zero={med(haszero.sum(axis=1)):.1f} median_nzero1/2/3={med(z_masks['nzero1'].sum(axis=1)):.1f}/{med(z_masks['nzero2'].sum(axis=1)):.1f}/{med(z_masks['nzero3'].sum(axis=1)):.1f} median_zero_neg={np.median(cnt[0]):.1f} per_seed_combo_sum_partition=True median_zero_neg_combo_sum={np.median(csum[0]):.4f} (1091 all3pos 7.0 all3zero 12.5)")
    print("ASSERT1101 counts 91.0/92.0/43.0/2.0, COND exact0/exact1/exact2 mean+median+sum, all3pos 7.0, all3zero 12.5 all match 1091/1096; per-seed 228 identity and partitions hold")

    # monthly exact1-by-leg + zero-neg split (per-seed median)
    months = sorted(set(x[:7] for x in d26))
    for mo in months:
        mj = np.array([x[:7] == mo for x in d26])
        parts = " ".join(f"neg_{LEGS[i]}_med={med(e1_masks[i][:, mj].sum(axis=1)):.1f}" for i in range(3))
        print(f"MONTH1101 {mo} days={int(mj.sum())} exact1_med={med(masks[1][:, mj].sum(axis=1)):.1f} {parts} zero_neg_med={med(masks[0][:, mj].sum(axis=1)):.1f} all_pos_med={med(allpos[:, mj].sum(axis=1)):.1f} has_zero_med={med(haszero[:, mj].sum(axis=1)):.1f} combo_sum_exact1_med={med([CR[s][mj & masks[1][s]].sum() for s in range(30)]):.4f} combo_sum_zero_neg_med={med([CR[s][mj & masks[0][s]].sum() for s in range(30)]):.4f}")

    # pointwise median series (secondary; 1091 neg1=91 neg0=93 neg2=42 neg3=2)
    med_lr = np.median(LR, axis=0); med_cr = np.median(CR, axis=0)
    mneg = med_lr < 0; mzero = med_lr == 0; mpos = med_lr > 0
    mnneg = mneg.sum(axis=0); mnzero = mzero.sum(axis=0)
    assert int((mnneg == 1).sum()) == 91 and int((mnneg == 0).sum()) == 93
    assert int((mnneg == 2).sum()) == 42 and int((mnneg == 3).sum()) == 2
    for i in range(3):
        others = [j for j in range(3) if j != i]
        m = mneg[i] & ~mneg[others[0]] & ~mneg[others[1]]
        print(f"MEDSERIES1101 neg_{LEGS[i]} days={int(m.sum())} share_of_exact1_91={m.sum()/91:.4f} combo_mean={med_cr[m].mean() if m.any() else float('nan'):.4f} combo_median={np.median(med_cr[m]) if m.any() else float('nan'):.4f} combo_sum={med_cr[m].sum():.4f} combo_worst={med_cr[m].min() if m.any() else float('nan'):.4f} combo_neg_days={int((med_cr[m]<0).sum())}")
    for nm, m in [("zero_neg_all_pos", (mnneg == 0) & (mpos.sum(axis=0) == 3)),
                  ("zero_neg_has_zero", (mnneg == 0) & (mnzero >= 1)),
                  ("zero_neg_nzero1", (mnneg == 0) & (mnzero == 1)),
                  ("zero_neg_nzero2", (mnneg == 0) & (mnzero == 2)),
                  ("zero_neg_nzero3", (mnneg == 0) & (mnzero == 3))]:
        print(f"MEDSERIES1101 {nm} days={int(m.sum())} share_of_zero_neg_93={m.sum()/93:.4f} combo_mean={med_cr[m].mean() if m.any() else float('nan'):.4f} combo_median={np.median(med_cr[m]) if m.any() else float('nan'):.4f} combo_sum={med_cr[m].sum():.4f} combo_best={med_cr[m].max() if m.any() else float('nan'):.4f} combo_neg_days={int((med_cr[m]<0).sum())}")
    print(f"MEDSERIES1101 exact1_days=91 zero_neg_days=93 exact2_days=42 all3neg_days=2 exact1_combo_mean={med_cr[mnneg==1].mean():.4f} exact1_combo_sum={med_cr[mnneg==1].sum():.4f} zero_neg_combo_mean={med_cr[mnneg==0].mean():.4f} zero_neg_combo_sum={med_cr[mnneg==0].sum():.4f} (1091 MEDSERIES neg1=91 neg0=93 neg2=42 neg3=2)")
    idx1 = [t for t in range(n) if mnneg[t] == 1]
    for rank, t in enumerate(sorted(idx1, key=lambda x: med_cr[x])[:5], 1):
        leg = LEGS[int(np.where(mneg[:, t])[0][0])]
        print(f"WORSTEXACT1_1101 rank={rank} date={d26[t]} neg_leg={leg} med_combo_ret={med_cr[t]:.4f} med_cold={med_lr[0,t]:.4f} med_w4={med_lr[1,t]:.4f} med_panic={med_lr[2,t]:.4f} seeds_exact1={int(masks[1][:,t].sum())}/30 seeds_combo_neg={int((CR[:,t]<0).sum())}/30 ew_ret={p.mret[a+1+idx26[t]]:.4f}")
    idx0 = [t for t in range(n) if mnneg[t] == 0]
    for rank, t in enumerate(sorted(idx0, key=lambda x: -med_cr[x])[:5], 1):
        print(f"BESTZERONEG_1101 rank={rank} date={d26[t]} nzero_medseries={int(mnzero[t])} med_combo_ret={med_cr[t]:.4f} med_cold={med_lr[0,t]:.4f} med_w4={med_lr[1,t]:.4f} med_panic={med_lr[2,t]:.4f} seeds_zero_neg={int(masks[0][:,t].sum())}/30 seeds_combo_pos={int((CR[:,t]>0).sum())}/30 ew_ret={p.mret[a+1+idx26[t]]:.4f}")
    for sd in range(30):
        print(f"SEED1101 seed={sd} zero_neg={int(cnt[0][sd])} exact1={int(cnt[1][sd])} " +
              " ".join(f"neg_{LEGS[i]}={int(e1_masks[i][sd].sum())}" for i in range(3)) +
              f" all_pos={int(allpos[sd].sum())} has_zero={int(haszero[sd].sum())} exact2={int(cnt[2][sd])} all3neg={int(cnt[3][sd])} exact1_combo_sum={csum[1][sd]:.4f} zero_neg_combo_sum={csum[0][sd]:.4f}")
    print("TRIALS1101 trials=1; descriptive composition of 2026 exactly-one-negative (by negative leg) and zero-negative (all_pos vs has_zero) days + combo daily return only, 0 new parameters, 0 search; legs/rebalance inherited 945/949/955 via 981, panel 942 ext, sign convention 1091/1096")
    print("NOTE1101 per-seed median headline (1091/1096 convention; sign of median != median of signs, median-series secondary separate); class medians are medians of per-seed counts, partition identities hold per seed not necessarily across medians; combo return includes monthly rebalance tau*c and sleeve drift, so class combo means are not 1/3-weighted leg means exactly; zero leg days are mostly empty-sleeve days, so exact1/zero-neg composition mechanically reflects which legs are in market; exact0 combo can still be negative on rebalance-cost days and exact1 combo can be positive when a positive other leg dominates (shares reported); 2026 incomplete to 2026-12-11, Dec partial, 12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1101")

if __name__ == "__main__":
    main()
