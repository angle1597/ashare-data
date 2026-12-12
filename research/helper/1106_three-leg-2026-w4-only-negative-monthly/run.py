#!/usr/bin/env python3
"""1106 composition of 2026 W4-only-negative days (1101 neg_w4, median 26.0d):
monthly distribution, other-two-leg (cold/panic) zero/pos composition, and
combo daily return. Descriptive only, vs 1101. Engine ~/workspace/helper981
/run.py (legs 945/949/955 frozen, combo sleeve 1/3 monthly rebalance prior
close, drift, net tau*c, 30 paired seeds cold s + W4 s + panic deterministic).
Panel ~/workspace/helper942 ext to 2026-12-11 (12-09..11 isST placeholder
False, amount/turnover NaN, unverified). P2 tiers 0.25/0.5/1% reconciliation;
2026 analysis at 0.5% only.
Definitions declared once, not searched (identical to 1091/1096/1101):
- 2026 return days 228; leg/combo daily ret = eq[t]/eq[t-1]-1 (combo net).
- Sign strict: negative r<0, zero r==0 exactly, positive r>0; zero not neg.
- W4-only-negative: w4<0 and cold>=0 and panic>=0 (1101 neg_w4).
- Other-two state 4-way: cold0_panic0 / coldpos_panic0 / cold0_panicpos /
  coldpos_panicpos; also aggregated by #zero among others 2/1/0 (1101 OTHER).
- Monthly: per calendar month of the 2026 return day; per-seed count/share/
  combo mean/median/sum/neg-share, leg means, 4-state counts; headline =
  median across 30 seeds of per-seed stats; secondary = pointwise median
  series (28d in 1101), listed day by day.
- Reconciliation asserted vs 1101: combo term medians 3 tiers; exact0 91.0 /
  exact1 92.0 / exact2 43.0 / all3neg 2.0; neg_w4 26.0d, combo mean -0.0062,
  median -0.0039, sum -0.1616, share of exact1 0.2887, share of exact1 combo
  sum 0.5894, leg means cold +0.0043/w4 -0.0329/panic +0.0098, other #zero
  2/1/0 counts 10.0/13.0/4.0 with combo means -0.0113/-0.0049/+0.0007 and
  sums -0.1040/-0.0574/+0.0025, cold zero/pos 17.0/10.0, panic zero/pos
  15.0/11.0; monthly neg_w4 medians 0.5/1/2/1/1/4.5/5/2/2/2/2/3 (1101
  MONTH); median-series neg_w4 28d mean -0.0052 sum -0.1452; per-seed
  partitions (months, 4 states, #zero states) and combo-sum partitions.
trials=1, zero new parameters. Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.nanmedian(np.asarray(v, float)))
def pct(v, p): return float(np.nanpercentile(np.asarray(v, float), p))

LEGS = ("cold", "w4", "panic")
STATES = ("cold0_panic0", "coldpos_panic0", "cold0_panicpos", "coldpos_panicpos")

def stats_lines(tag, name, m, CR, LR, parent_cnt, parent_csum):
    """m (30,n) mask; print count/share/combo/leg lines; return cnt, csum."""
    n = CR.shape[1]
    cnt = m.sum(axis=1).astype(float)
    cmean = np.array([CR[s][m[s]].mean() if m[s].any() else np.nan for s in range(30)])
    cmed = np.array([np.median(CR[s][m[s]]) if m[s].any() else np.nan for s in range(30)])
    csum = np.array([CR[s][m[s]].sum() for s in range(30)])
    cworst = np.array([CR[s][m[s]].min() if m[s].any() else np.nan for s in range(30)])
    cbest = np.array([CR[s][m[s]].max() if m[s].any() else np.nan for s in range(30)])
    cneg = np.array([(CR[s][m[s]] < 0).mean() if m[s].any() else np.nan for s in range(30)])
    print(f"{tag} {name} count_med={med(cnt):.1f} count_p10={pct(cnt,10):.1f} count_p90={pct(cnt,90):.1f} count_min={cnt.min():.0f} count_max={cnt.max():.0f} "
          f"share_all228_med={med(cnt/n):.4f} share_of_parent_med={med(cnt/np.maximum(parent_cnt,1)):.4f} "
          f"share_of_parent_p10={pct(cnt/np.maximum(parent_cnt,1),10):.4f} share_of_parent_p90={pct(cnt/np.maximum(parent_cnt,1),90):.4f}")
    print(f"{tag}RET {name} combo_mean_med={med(cmean):.4f} combo_mean_p10={pct(cmean,10):.4f} combo_mean_p90={pct(cmean,90):.4f} "
          f"combo_median_med={med(cmed):.4f} combo_sum_med={med(csum):.4f} combo_sum_p10={pct(csum,10):.4f} combo_sum_p90={pct(csum,90):.4f} "
          f"combo_worst_med={med(cworst):.4f} combo_best_med={med(cbest):.4f} combo_neg_share_med={med(cneg):.4f} "
          f"share_of_parent_combo_sum_med={med(csum/parent_csum):.4f}")
    lm = " ".join(f"{LEGS[li]}_mean_med={med([LR[s,li][m[s]].mean() if m[s].any() else np.nan for s in range(30)]):.4f}" for li in range(3))
    print(f"{tag}LEG {name} {lm}")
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
    print("CONV1106 legs=945/949/955 frozen via 981; eq sleeve1/3 monthly rebalance prior close drift net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); 2026 analysis 0.5% only; sign strict r<0 neg, r==0 zero, r>0 pos (1091/1096/1101); W4-only-neg = w4<0, cold>=0, panic>=0 (1101 neg_w4); other-two 4-state cold/panic zero-pos + #zero 2/1/0 aggregate; monthly by return-day calendar month; headline=median across 30 seeds of per-seed stats; secondary=pointwise median series; descriptive only, vs 1101")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1106 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} yr2026_fac={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")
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
            print(f"LEG1106 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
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
        print(f"COMBO1106 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1106 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981/1101 P2 (4dp)")

    # ---- 2026, 0.5% ----
    legs, leg_eq, eqs_net = store[0.005]
    idx26 = np.where(ret_yrs == 2026)[0]
    d26 = [ret_dates[i] for i in idx26]
    n = len(idx26)
    LR = np.stack([leg_eq[leg][:, 1:] / leg_eq[leg][:, :-1] - 1 for leg in LEGS], axis=1)[:, :, idx26]
    CR = (eqs_net[:, 1:] / eqs_net[:, :-1] - 1)[:, idx26]
    assert LR.shape == (30, 3, n) and CR.shape == (30, n) and n == 228
    print(f"DAYS1106 2026 return_days={n} first={d26[0]} last={d26[-1]} months=" +
          " ".join(f"{m}:{c}" for m, c in sorted(Counter(x[:7] for x in d26).items())))

    neg = LR < 0; zero = LR == 0; pos = LR > 0
    nneg = neg.sum(axis=1)
    cnt_k = {k: (nneg == k).sum(axis=1).astype(float) for k in range(4)}
    for k, expv in [(0, 91.0), (1, 92.0), (2, 43.0), (3, 2.0)]:  # 1101 PARENT
        assert abs(np.median(cnt_k[k]) - expv) < 1e-9, (k, np.median(cnt_k[k]))
    exact1 = nneg == 1
    e1_csum = np.array([CR[s][exact1[s]].sum() for s in range(30)])
    assert abs(med(e1_csum) - (-0.2754)) < 5e-5
    negsum_all = np.array([CR[s][CR[s] < 0].sum() for s in range(30)])
    print(f"REF1106 exact1_count_med={med(cnt_k[1]):.1f} exact1_combo_sum_med={med(e1_csum):.4f} all_combo_negsum_med={med(negsum_all):.4f} (1101 exact1 92.0/-0.2754, negsum -1.0210)")

    # W4-only-negative and other-two states
    w4only = neg[:, 1] & ~neg[:, 0] & ~neg[:, 2]
    state_masks = {
        "cold0_panic0": w4only & zero[:, 0] & zero[:, 2],
        "coldpos_panic0": w4only & pos[:, 0] & zero[:, 2],
        "cold0_panicpos": w4only & zero[:, 0] & pos[:, 2],
        "coldpos_panicpos": w4only & pos[:, 0] & pos[:, 2],
    }
    oz = zero[:, [0, 2]].sum(axis=1)  # #zero among cold/panic
    w_cnt, w_csum = stats_lines("W4ONLY1106", "neg_w4", w4only, CR, LR, cnt_k[1], e1_csum)
    # 1101 reconciliation: count/share/combo/leg/other aggregates
    assert abs(med(w_cnt) - 26.0) < 1e-9
    assert abs(med(w_cnt / np.maximum(cnt_k[1], 1)) - 0.2887) < 5e-5
    assert abs(med([CR[s][w4only[s]].mean() for s in range(30)]) - (-0.0062)) < 5e-5
    assert abs(med([np.median(CR[s][w4only[s]]) for s in range(30)]) - (-0.0039)) < 5e-5
    assert abs(med(w_csum) - (-0.1616)) < 5e-5
    assert abs(med(w_csum / e1_csum) - 0.5894) < 5e-5
    assert abs(med(w_csum / negsum_all) - 0.1604) < 5e-5
    for li, expv in [(0, 0.0043), (1, -0.0329), (2, 0.0098)]:
        assert abs(med([LR[s, li][w4only[s]].mean() for s in range(30)]) - expv) < 5e-5, li
    print(f"SHARE1106 neg_w4 share_of_exact1_combo_sum_med={med(w_csum/e1_csum):.4f} share_of_all_combo_negsum_med={med(w_csum/negsum_all):.4f} combo_neg_share_med={med([(CR[s][w4only[s]]<0).mean() for s in range(30)]):.4f} (1101 0.5894/0.1604/0.7857)")
    for z, (ec, em, es) in [(2, (10.0, -0.0113, -0.1040)), (1, (13.0, -0.0049, -0.0574)),
                            (0, (4.0, 0.0007, 0.0025))]:  # 1101 OTHER neg_w4
        mz = w4only & (oz == z)
        c, cs = stats_lines("OTHER1106", f"neg_w4_other_zero{z}", mz, CR, LR, w_cnt, w_csum)
        assert abs(med(c) - ec) < 1e-9, (z, med(c))
        assert abs(med([CR[s][mz[s]].mean() if mz[s].any() else np.nan for s in range(30)]) - em) < 5e-5, z
        assert abs(med(cs) - es) < 5e-5, z
    for nm in STATES:
        stats_lines("STATE1106", nm, state_masks[nm], CR, LR, w_cnt, w_csum)
    # other-leg zero/pos counts + mean when pos (1101 OTHER)
    for j, (ez, ep, emp) in [(0, (17.0, 10.0, 0.0118)), (2, (15.0, 11.0, 0.0232))]:
        cz = (w4only & zero[:, j]).sum(axis=1).astype(float)
        cp = (w4only & pos[:, j]).sum(axis=1).astype(float)
        mp = med([LR[s, j][w4only[s] & pos[s, j]].mean() if (w4only[s] & pos[s, j]).any() else np.nan for s in range(30)])
        assert abs(med(cz) - ez) < 1e-9 and abs(med(cp) - ep) < 1e-9 and abs(mp - emp) < 5e-5, j
        print(f"OTHERLEG1106 {LEGS[j]} zero_count_med={med(cz):.1f} pos_count_med={med(cp):.1f} mean_when_pos_med={mp:.4f} mean_when_zero=0.0000 share_zero_of_neg_w4_med={med(cz/np.maximum(w_cnt,1)):.4f} share_pos_of_neg_w4_med={med(cp/np.maximum(w_cnt,1)):.4f}")
    # partitions per seed
    assert np.array_equal(sum(state_masks[nm].sum(axis=1) for nm in STATES), w4only.sum(axis=1))
    assert np.array_equal(sum((w4only & (oz == z)).sum(axis=1) for z in (2, 1, 0)), w4only.sum(axis=1))
    assert np.allclose(sum(np.array([CR[s][state_masks[nm][s]].sum() for s in range(30)]) for nm in STATES), w_csum)
    med_states = [med(state_masks[nm].sum(axis=1)) for nm in STATES]
    print(f"PART1106 per_seed_4state_partition=True per_seed_otherzero_partition=True per_seed_combo_sum_partition=True median_states_cold0panic0/coldpospanic0/cold0panicpos/coldpospanicpos={med_states[0]:.1f}/{med_states[1]:.1f}/{med_states[2]:.1f}/{med_states[3]:.1f} sum_of_medians={sum(med_states):.1f} median_neg_w4={med(w_cnt):.1f} (medians need not add)")

    # ---- monthly ----
    months = sorted(set(x[:7] for x in d26))
    exp_month = [0.5, 1.0, 2.0, 1.0, 1.0, 4.5, 5.0, 2.0, 2.0, 2.0, 2.0, 3.0]  # 1101 MONTH neg_w4_med
    month_masks = {}
    for mo, expv in zip(months, exp_month):
        mj = np.array([x[:7] == mo for x in d26])
        month_masks[mo] = mj
        m = w4only & mj[None, :]
        cnt = m.sum(axis=1).astype(float)
        assert abs(med(cnt) - expv) < 1e-9, (mo, med(cnt))
        csum = np.array([CR[s][m[s]].sum() for s in range(30)])
        cmean = [CR[s][m[s]].mean() if m[s].any() else np.nan for s in range(30)]
        cmed = [np.median(CR[s][m[s]]) if m[s].any() else np.nan for s in range(30)]
        cneg = [(CR[s][m[s]] < 0).mean() if m[s].any() else np.nan for s in range(30)]
        e1m = (exact1 & mj[None, :]).sum(axis=1).astype(float)
        legm = " ".join(f"{LEGS[li]}_mean_med={med([LR[s,li][m[s]].mean() if m[s].any() else np.nan for s in range(30)]):.4f}" for li in range(3))
        st = " ".join(f"{nm}_med={med((state_masks[nm] & mj[None,:]).sum(axis=1)):.1f}" for nm in STATES)
        ozc = " ".join(f"other_zero{z}_med={med((m & (oz==z)).sum(axis=1)):.1f}" for z in (2, 1, 0))
        print(f"MONTH1106 {mo} days={int(mj.sum())} neg_w4_med={med(cnt):.1f} neg_w4_p10={pct(cnt,10):.1f} neg_w4_p90={pct(cnt,90):.1f} neg_w4_min={cnt.min():.0f} neg_w4_max={cnt.max():.0f} "
              f"share_of_month_med={med(cnt/int(mj.sum())):.4f} share_of_all_neg_w4_med={med(cnt/np.maximum(w_cnt,1)):.4f} exact1_med={med(e1m):.1f} share_of_month_exact1_med={med(cnt/np.maximum(e1m,1)):.4f} "
              f"combo_mean_med={med(cmean):.4f} combo_median_med={med(cmed):.4f} combo_sum_med={med(csum):.4f} combo_sum_p10={pct(csum,10):.4f} combo_sum_p90={pct(csum,90):.4f} "
              f"share_of_neg_w4_combo_sum_med={med(csum/w_csum):.4f} combo_neg_share_med={med(cneg):.4f} {legm} {ozc} {st}")
    assert np.array_equal(sum((w4only & month_masks[mo][None, :]).sum(axis=1) for mo in months),
                          w4only.sum(axis=1))
    assert np.allclose(sum(np.array([CR[s][(w4only & month_masks[mo][None, :])[s]].sum() for s in range(30)])
                           for mo in months), w_csum)
    print(f"PART1106 monthly per_seed_partition=True per_seed_combo_sum_partition=True sum_of_monthly_medians={sum(exp_month):.1f} median_neg_w4={med(w_cnt):.1f} monthly_medians_match_1101_MONTH=True")
    # half-year / quarter rollup of the same monthly partition (descriptive)
    for nm, mos in [("2026H1", months[:6]), ("2026H2_to_1211", months[6:]),
                    ("2026Q1", months[0:3]), ("2026Q2", months[3:6]),
                    ("2026Q3", months[6:9]), ("2026Q4_to_1211", months[9:])]:
        mj = np.array([x[:7] in mos for x in d26])
        m = w4only & mj[None, :]
        cnt = m.sum(axis=1).astype(float)
        csum = np.array([CR[s][m[s]].sum() for s in range(30)])
        print(f"ROLL1106 {nm} days={int(mj.sum())} neg_w4_med={med(cnt):.1f} share_of_all_neg_w4_med={med(cnt/np.maximum(w_cnt,1)):.4f} "
              f"combo_mean_med={med([CR[s][m[s]].mean() if m[s].any() else np.nan for s in range(30)]):.4f} combo_sum_med={med(csum):.4f} share_of_neg_w4_combo_sum_med={med(csum/w_csum):.4f} "
              + " ".join(f"{s}_med={med((state_masks[s] & mj[None,:]).sum(axis=1)):.1f}" for s in STATES))

    # ---- pointwise median series (secondary; 1101 neg_w4 28d) ----
    med_lr = np.median(LR, axis=0); med_cr = np.median(CR, axis=0)
    mneg = med_lr < 0; mzero = med_lr == 0; mpos = med_lr > 0
    mm = mneg[1] & ~mneg[0] & ~mneg[2]
    assert int(mm.sum()) == 28
    assert abs(med_cr[mm].mean() - (-0.0052)) < 5e-5 and abs(med_cr[mm].sum() - (-0.1452)) < 5e-5
    print(f"MEDSERIES1106 neg_w4 days={int(mm.sum())} combo_mean={med_cr[mm].mean():.4f} combo_median={np.median(med_cr[mm]):.4f} combo_sum={med_cr[mm].sum():.4f} combo_worst={med_cr[mm].min():.4f} combo_best={med_cr[mm].max():.4f} combo_neg_days={int((med_cr[mm]<0).sum())} (1101 MEDSERIES neg_w4 28d/-0.0052/-0.1452)")
    for mo in months:
        mj = np.array([x[:7] == mo for x in d26])
        sel = mm & mj
        st = " ".join(f"{nm}={int((sel & (mzero[0] if 'cold0' in nm else mpos[0]) & (mzero[2] if nm.endswith('panic0') else mpos[2])).sum())}" for nm in STATES)
        print(f"MEDMONTH1106 {mo} days={int(mj.sum())} neg_w4_days={int(sel.sum())} combo_sum={med_cr[sel].sum():.4f} combo_mean={med_cr[sel].mean() if sel.any() else float('nan'):.4f} {st}")
    for rank, t in enumerate([t for t in range(n) if mm[t]], 1):
        state = ("cold0" if mzero[0, t] else "coldpos") + "_" + ("panic0" if mzero[2, t] else "panicpos")
        print(f"MEDDAY1106 rank_chron={rank} date={d26[t]} state={state} med_combo_ret={med_cr[t]:.4f} med_cold={med_lr[0,t]:.4f} med_w4={med_lr[1,t]:.4f} med_panic={med_lr[2,t]:.4f} seeds_neg_w4={int(w4only[:,t].sum())}/30 seeds_combo_neg={int((CR[:,t]<0).sum())}/30 ew_ret={p.mret[a+1+idx26[t]]:.4f}")
    idx = [t for t in range(n) if mm[t]]
    for rank, t in enumerate(sorted(idx, key=lambda x: med_cr[x])[:5], 1):
        print(f"WORST1106 rank={rank} date={d26[t]} med_combo_ret={med_cr[t]:.4f} med_cold={med_lr[0,t]:.4f} med_w4={med_lr[1,t]:.4f} med_panic={med_lr[2,t]:.4f} seeds_neg_w4={int(w4only[:,t].sum())}/30")
    for rank, t in enumerate(sorted(idx, key=lambda x: -med_cr[x])[:5], 1):
        print(f"BEST1106 rank={rank} date={d26[t]} med_combo_ret={med_cr[t]:.4f} med_cold={med_lr[0,t]:.4f} med_w4={med_lr[1,t]:.4f} med_panic={med_lr[2,t]:.4f} seeds_neg_w4={int(w4only[:,t].sum())}/30")
    for sd in range(30):
        print(f"SEED1106 seed={sd} neg_w4={int(w4only[sd].sum())} " +
              " ".join(f"{nm}={int(state_masks[nm][sd].sum())}" for nm in STATES) +
              " months=" + "/".join(str(int((w4only & month_masks[mo][None, :])[sd].sum())) for mo in months) +
              f" combo_sum={w_csum[sd]:.4f}")
    print("ASSERT1106 neg_w4 26.0d/combo mean-median-sum/share/leg-means/other-zero 10-13-4/monthly medians/median-series 28d all match 1101; per-seed month+state partitions and combo-sum partitions hold")
    print("TRIALS1106 trials=1; descriptive monthly + other-two-leg composition of 2026 W4-only-negative days and combo daily return only, 0 new parameters, 0 search; legs/rebalance inherited 945/949/955 via 981, panel 942 ext, sign convention 1091/1096/1101")
    print("NOTE1106 per-seed median headline (1101 convention; sign of median != median of signs, median-series 28d secondary separate, do not mix); monthly/state medians are medians of per-seed counts, partition identities hold per seed not necessarily across medians; small monthly cells (0.5-5.0d median) are noisy descriptions, not rates; combo return includes monthly rebalance tau*c and sleeve drift, so combo means are not 1/3-weighted leg means exactly; zero leg days are mostly empty-sleeve days, so other-two zero/pos composition mechanically reflects which legs are in market; W4-only-neg combo can be positive when a positive other leg dominates (neg share reported); 2026 incomplete to 2026-12-11, Dec 9d partial, 12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1106")

if __name__ == "__main__":
    main()
