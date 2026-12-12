#!/usr/bin/env python3
"""1091 three-leg 2026 same-day negative signs + combo daily tail, descriptive only.
Engine imported from ~/workspace/helper981/run.py (legs 945/949/955 frozen,
combo sleeve 1/3 monthly rebalance prior close, drift, net tau*c, 30 paired
seeds cold s + W4 s + panic deterministic). Panel ~/workspace/helper942 ext
to 2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN, unverified).
P2 tiers 0.25/0.5/1% for reconciliation; 2026 analysis at 0.5% only.
Definitions declared once, not searched:
- 2026 return days: return date (t) in calendar 2026; leg daily ret =
  leg_eq[t]/leg_eq[t-1]-1; combo daily ret likewise from net combo eq
  (rebalance cost included on rebalance days).
- Sign strict: negative r<0, zero r==0 exactly, positive r>0. Per seed count
  days with exactly 3/2/1/0 negative legs; shares on two denominators:
  all 2026 return days, and days with >=1 leg nonzero. Also all-nonpositive
  (r<=0 all legs) variant for sign-convention reconciliation.
- Headline = median across 30 seeds of per-seed counts/shares (per-seed
  median, NOT sign of median return). Secondary = pointwise median daily
  return series (median across seeds each day) sign counts + worst-5 dates.
- Combo tail per seed: worst day, mean of worst 5, quantiles 1/5/10/25/50%,
  neg-day share, mean/sd; reported as median across seeds (p10/p90).
  Conditional combo return on all-3-neg vs exactly-2 vs <=1 neg days.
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

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1091 legs=945/949/955 frozen via 981; eq sleeve1/3 monthly rebalance prior close drift net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); 2026 analysis 0.5% only; sign strict r<0 neg, r==0 zero, r>0 pos; headline=median across 30 seeds of per-seed counts/shares (per-seed median); denominators=all 2026 return days AND >=1-leg-nonzero days; secondary=pointwise median daily-return series; descriptive only")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1091 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} yr2026_fac={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")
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
            print(f"LEG1091 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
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
        print(f"COMBO1091 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in ("cold", "w4", "panic"):
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1091 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981/1086 P2 (4dp)")

    # ---- 2026, 0.5% ----
    legs, leg_eq, eqs_net = store[0.005]
    idx26 = np.where(ret_yrs == 2026)[0]          # indices into ret arrays (0-based on dates[1:])
    d26 = [ret_dates[i] for i in idx26]
    n = len(idx26)
    # leg daily rets (30 seeds, 3 legs, n), combo daily rets (30, n)
    LR = np.stack([leg_eq[leg][:, 1:] / leg_eq[leg][:, :-1] - 1 for leg in ("cold", "w4", "panic")], axis=1)[:, :, idx26]
    CR = (eqs_net[:, 1:] / eqs_net[:, :-1] - 1)[:, idx26]
    assert LR.shape == (30, 3, n) and CR.shape == (30, n)
    print(f"DAYS1091 2026 return_days={n} first={d26[0]} last={d26[-1]} months=" +
          " ".join(f"{m}:{c}" for m, c in sorted(Counter(x[:7] for x in d26).items())))

    neg = LR < 0; zero = LR == 0; pos = LR > 0
    nneg = neg.sum(axis=1)                        # (30,n) 0..3
    any_nz = (LR != 0).any(axis=1)                # (30,n)
    all_zero = ~any_nz
    for k in (3, 2, 1, 0):
        cnt = (nneg == k).sum(axis=1).astype(float)
        sh_all = cnt / n
        sh_nz = cnt / any_nz.sum(axis=1)
        cm, c10, c90 = q(cnt); sm, s10, s90 = q(sh_all); zm, z10, z90 = q(sh_nz)
        print(f"SIGN1091 neg_legs={k} count_med={cm:.1f} count_p10={c10:.1f} count_p90={c90:.1f} count_min={cnt.min():.0f} count_max={cnt.max():.0f} "
              f"share_all_days_med={sm:.4f} share_all_p10={s10:.4f} share_all_p90={s90:.4f} "
              f"share_anynonzero_days_med={zm:.4f} share_anynonzero_p10={z10:.4f} share_anynonzero_p90={z90:.4f}")
    # >=2 neg, all-pos, all-nonpos, denominators
    for name, mask in [("ge2neg", nneg >= 2), ("all3pos", pos.all(axis=1)),
                       ("all3nonpos_le0", (LR <= 0).all(axis=1)),
                       ("all3zero", all_zero), ("any_nonzero", any_nz),
                       ("combo_neg", CR < 0), ("combo_zero", CR == 0)]:
        cnt = mask.sum(axis=1).astype(float)
        cm, c10, c90 = q(cnt); sm, s10, s90 = q(cnt / n)
        extra = ""
        if name != "any_nonzero":
            zm, z10, z90 = q(cnt / any_nz.sum(axis=1))
            extra = f" share_anynonzero_med={zm:.4f} share_anynonzero_p10={z10:.4f} share_anynonzero_p90={z90:.4f}"
        print(f"SIGN1091 {name} count_med={cm:.1f} count_p10={c10:.1f} count_p90={c90:.1f} share_all_days_med={sm:.4f} share_all_p10={s10:.4f} share_all_p90={s90:.4f}{extra}")
    # per-leg sign shares
    for i, leg in enumerate(("cold", "w4", "panic")):
        parts = []
        for nm, m in [("neg", neg[:, i]), ("zero", zero[:, i]), ("pos", pos[:, i])]:
            cnt = m.sum(axis=1).astype(float)
            parts.append(f"{nm}_count_med={np.median(cnt):.1f} {nm}_share_med={np.median(cnt/n):.4f}")
        print(f"LEGSIGN1091 {leg} " + " ".join(parts) +
              f" daily_mean_med={np.median(LR[:,i].mean(1)):.4f} daily_sd_med={np.median(LR[:,i].std(1,ddof=1)):.4f} worst_day_med={np.median(LR[:,i].min(1)):.4f} fac2026_med={np.median(np.prod(1+LR[:,i],axis=1)):.4f}")
    # pairwise both-neg
    for (i, j, nm) in [(0, 1, "cold_w4"), (0, 2, "cold_panic"), (1, 2, "w4_panic")]:
        cnt = (neg[:, i] & neg[:, j]).sum(axis=1).astype(float)
        print(f"PAIR1091 {nm}_both_neg count_med={np.median(cnt):.1f} share_all_med={np.median(cnt/n):.4f} share_anynonzero_med={np.median(cnt/any_nz.sum(axis=1)):.4f}")
    # independence benchmark (descriptive): product of per-seed neg shares
    ind = np.prod(neg.mean(axis=2), axis=1)
    obs = (nneg == 3).mean(axis=1)
    print(f"INDEP1091 all3neg_share_obs_med={np.median(obs):.4f} product_of_leg_neg_shares_med={np.median(ind):.4f} ratio_med={np.median(obs/ind):.4f} (descriptive only, legs share market days, not a test)")

    # combo tail per seed
    qs = [1, 5, 10, 25, 50, 75, 90, 95, 99]
    per_q = {qq: np.percentile(CR, qq, axis=1) for qq in qs}
    worst = CR.min(axis=1); w5mean = np.sort(CR, axis=1)[:, :5].mean(axis=1)
    w10mean = np.sort(CR, axis=1)[:, :10].mean(axis=1)
    best = CR.max(axis=1); b5mean = np.sort(CR, axis=1)[:, -5:].mean(axis=1)
    for nm, v in [("worst_day", worst), ("worst5_mean", w5mean), ("worst10_mean", w10mean),
                  ("best_day", best), ("best5_mean", b5mean),
                  ("daily_mean", CR.mean(axis=1)), ("daily_sd", CR.std(axis=1, ddof=1))]:
        m, p10, p90 = q(v)
        print(f"TAIL1091 combo {nm} med={m:.4f} p10={p10:.4f} p90={p90:.4f} min={v.min():.4f} max={v.max():.4f}")
    print("TAIL1091 combo quantiles_med " + " ".join(f"p{qq}={np.median(per_q[qq]):.4f}" for qq in qs))
    print("TAIL1091 combo quantiles_p10 " + " ".join(f"p{qq}={np.percentile(per_q[qq],10):.4f}" for qq in qs))
    print("TAIL1091 combo quantiles_p90 " + " ".join(f"p{qq}={np.percentile(per_q[qq],90):.4f}" for qq in qs))
    for thr in (-0.01, -0.02, -0.03):
        cnt = (CR <= thr).sum(axis=1).astype(float)
        print(f"TAIL1091 combo_le_{thr:.2f} count_med={np.median(cnt):.1f} count_p10={np.percentile(cnt,10):.1f} count_p90={np.percentile(cnt,90):.1f} share_med={np.median(cnt/n):.4f}")
    fac26 = np.prod(1 + CR, axis=1)
    print(f"TAIL1091 combo fac2026_med={np.median(fac26):.4f} fac_p10={np.percentile(fac26,10):.4f} fac_p90={np.percentile(fac26,90):.4f} neg_days_share_med={np.median((CR<0).mean(1)):.4f}")
    # conditional combo return by neg-leg count
    for k in (3, 2, 1, 0):
        means, meds, sums = [], [], []
        for sd in range(30):
            m = nneg[sd] == k
            means.append(CR[sd][m].mean() if m.any() else np.nan)
            meds.append(np.median(CR[sd][m]) if m.any() else np.nan)
            sums.append(CR[sd][m].sum())
        print(f"COND1091 neg_legs={k} combo_daily_mean_med={np.nanmedian(means):.4f} combo_daily_median_med={np.nanmedian(meds):.4f} combo_sum_med={np.median(sums):.4f}")
    negsum_share = np.array([CR[sd][nneg[sd] == 3].sum() / CR[sd][CR[sd] < 0].sum() for sd in range(30)])
    print(f"COND1091 all3neg_days_share_of_combo_negative_sum_med={np.median(negsum_share):.4f} p10={np.percentile(negsum_share,10):.4f} p90={np.percentile(negsum_share,90):.4f}")

    # pointwise median daily-return series (secondary)
    med_lr = np.median(LR, axis=0)                # (3,n)
    med_cr = np.median(CR, axis=0)                # (n,)
    mneg = (med_lr < 0).sum(axis=0)
    many_nz = (med_lr != 0).any(axis=0)
    print(f"MEDSERIES1091 n={n} any_nonzero_days={int(many_nz.sum())} " +
          " ".join(f"neg{k}_days={int((mneg==k).sum())} neg{k}_share_all={(mneg==k).mean():.4f} neg{k}_share_anynonzero={(mneg==k).sum()/many_nz.sum():.4f}" for k in (3, 2, 1, 0)) +
          f" combo_neg_days={int((med_cr<0).sum())} combo_neg_share={(med_cr<0).mean():.4f}")
    print("MEDSERIES1091 combo_quantiles " + " ".join(f"p{qq}={np.percentile(med_cr,qq):.4f}" for qq in qs))
    worst_idx = np.argsort(med_cr)[:5]
    for rank, j in enumerate(sorted(worst_idx, key=lambda x: med_cr[x]), 1):
        print(f"WORST5_1091 rank={rank} date={d26[j]} med_combo_ret={med_cr[j]:.4f} "
              f"med_cold={med_lr[0,j]:.4f} med_w4={med_lr[1,j]:.4f} med_panic={med_lr[2,j]:.4f} "
              f"seeds_all3neg={int((nneg[:,j]==3).sum())}/30 seeds_ge2neg={int((nneg[:,j]>=2).sum())}/30 seeds_combo_neg={int((CR[:,j]<0).sum())}/30 "
              f"combo_ret_p10={np.percentile(CR[:,j],10):.4f} combo_ret_p90={np.percentile(CR[:,j],90):.4f} ew_ret={p.mret[a+1+idx26[j]]:.4f}")
    best_idx = np.argsort(med_cr)[-3:]
    for rank, j in enumerate(sorted(best_idx, key=lambda x: -med_cr[x]), 1):
        print(f"BEST3_1091 rank={rank} date={d26[j]} med_combo_ret={med_cr[j]:.4f} med_cold={med_lr[0,j]:.4f} med_w4={med_lr[1,j]:.4f} med_panic={med_lr[2,j]:.4f} seeds_all3pos={int(pos[:,:,j].all(axis=1).sum())}/30")
    # all-3-neg days on median series, listed
    a3 = [d26[j] for j in range(n) if mneg[j] == 3]
    print(f"MEDSERIES1091 all3neg_dates_medseries={','.join(a3) if a3 else 'none'}")
    # monthly breakdown per-seed median
    months = sorted(set(x[:7] for x in d26))
    for mo in months:
        mj = np.array([x[:7] == mo for x in d26])
        cnt3 = (nneg[:, mj] == 3).sum(axis=1).astype(float)
        cnt2 = (nneg[:, mj] == 2).sum(axis=1).astype(float)
        cfac = np.prod(1 + CR[:, mj], axis=1)
        print(f"MONTH1091 {mo} days={int(mj.sum())} all3neg_count_med={np.median(cnt3):.1f} all3neg_share_med={np.median(cnt3/mj.sum()):.4f} "
              f"exact2neg_count_med={np.median(cnt2):.1f} exact2neg_share_med={np.median(cnt2/mj.sum()):.4f} combo_fac_med={np.median(cfac):.4f} combo_worst_day_med={np.median(CR[:,mj].min(axis=1)):.4f}")
    # seed-level table for audit (compact)
    for sd in range(30):
        print(f"SEED1091 seed={sd} all3neg={int((nneg[sd]==3).sum())} exact2neg={int((nneg[sd]==2).sum())} any_nonzero={int(any_nz[sd].sum())} combo_worst={CR[sd].min():.4f} combo_worst_date={d26[int(np.argmin(CR[sd]))]} combo_p5={np.percentile(CR[sd],5):.4f} fac2026={fac26[sd]:.4f}")
    print("TRIALS1091 trials=1; descriptive 2026 three-leg same-day negative signs + combo daily tail only, 0 new parameters, 0 search; legs/rebalance inherited 945/949/955 via 981, panel 942 ext")
    print("NOTE1091 helper1078 not present locally (~/workspace/helper1078 absent at run time) so sign-convention reconciliation vs 1078 unverified; strict r<0 used here, all-nonpositive (<=0) variant reported for reconciliation; zero returns are mostly empty-sleeve days, sign counts mechanically depressed by zero days hence dual denominators; per-seed median headline, median-series secondary (sign of median != median of signs); 2026 incomplete to 2026-12-11, Dec partial, 12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1091")

if __name__ == "__main__":
    main()
