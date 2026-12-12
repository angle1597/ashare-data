#!/usr/bin/env python3
"""1113 three-leg combo slippage stress: extra single-side slippage +0.2%/+0.5%.

SLIPPAGE CONVENTION (declared once here, not searched): extra single-side
slippage s is equivalent to raising every roundtrip cost from the 0.5% base
by 2*s (buy side + sell side), i.e. total roundtrip cost tiers 0.9% (s=0.2%)
and 1.5% (s=0.5%). Each of the three legs (cold/W4/panic, frozen 945/949/955
via engine ~/workspace/helper981/run.py) is re-run at that total cost, then
combined sleeve 1/3, monthly rebalance at prior close, drift intra-month,
rebalance deduct tau*c with c = same total cost tier (1106 convention).
Reference tiers 0.25%/0.5%/1.0% re-run identically for the cost curve.
Panel ~/workspace/helper942 ext to 2026-12-11 (12-09..11 isST placeholder
False, amount/turnover NaN, unverified). Window 2021-01-04..2026-12-11,
30 paired seeds (cold s + W4 s + panic deterministic).
Knee/breakeven: slopes of ln(term_med) and mdd_med between consecutive
measured tiers (0.25/0.5/0.9/1.0/1.5%); breakeven cost where term_med=1
(and =EW term, and p10=1) by log-linear interpolation between bracketing
measured tiers, or log-linear extrapolation from the last two tiers if
outside the measured range -- interpolation/extrapolation, NOT measured,
boundary unverified. Optional combo-layer approximation: rebalance-turnover
only, extra factor prod(1-tau*2s) applied to the 0.5% combo; it excludes
leg-level trade slippage, labelled approximation, not comparable to main.
Random control at 0.5% only: engine rand=True legs, 30 paired seeds.
trials=5 cost tiers, reported as-is, no best-tier picking. Assert 0.5%
combo term_med=2.6656 (and 0.25/1.0% = 3.3397/1.6991, 1106 P2).
Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
LEGS = ("cold", "w4", "panic")
COSTS = [0.0025, 0.005, 0.009, 0.01, 0.015]   # trials=5
SLIP = {0.009: 0.002, 0.015: 0.005}           # extra single-side vs 0.5% base

def run_legs(p, a, b, cost, by, rand=False):
    legs, ntr0 = {}, {}
    for leg in LEGS:
        seeds = range(30) if (leg in ("cold", "w4") or rand) else [0]
        eqs = []
        for sd in seeds:
            if leg == "cold": eq, tr_ = eng.run_cold(p, a, b, cost, sd, rand=rand)
            elif leg == "w4": eq, tr_ = eng.run_w4(p, a, b, cost, sd, by, rand=rand)
            else: eq, tr_, _ = eng.run_panic(p, a, b, cost, sd, rand=rand)
            eqs.append(eq)
            if sd == 0: ntr0[leg] = len(tr_)
        legs[leg] = np.array(eqs)
    return legs, ntr0

def combine30(legs, dates, cost):
    eqs, turns_all, turns_seed = [], [], []
    for sd in range(30):
        pi = sd if legs["panic"].shape[0] > 1 else 0
        lr = np.array([legs["cold"][sd][1:] / legs["cold"][sd][:-1] - 1,
                       legs["w4"][sd][1:] / legs["w4"][sd][:-1] - 1,
                       legs["panic"][pi][1:] / legs["panic"][pi][:-1] - 1])
        eq, turns, _ = eng.combine(lr, dates, "eq", cost)
        eqs.append(eq); turns_all += turns; turns_seed.append(turns)
    return np.array(eqs), turns_all, turns_seed

def breakeven(costs, vals, target):
    """log-linear interp between bracketing tiers; else extrapolate last two.
    Returns (cost, kind). vals decreasing in cost assumed checked by caller."""
    lv, lt = np.log(np.asarray(vals, float)), np.log(target)
    for i in range(len(costs) - 1):
        if (lv[i] - lt) * (lv[i + 1] - lt) <= 0 and lv[i] != lv[i + 1]:
            c = costs[i] + (lt - lv[i]) * (costs[i + 1] - costs[i]) / (lv[i + 1] - lv[i])
            return float(c), f"interp_between_{costs[i]:.3%}_{costs[i+1]:.3%}"
    i = len(costs) - 2
    c = costs[i] + (lt - lv[i]) * (costs[i + 1] - costs[i]) / (lv[i + 1] - lv[i])
    return float(c), "EXTRAPOLATION_beyond_measured_range_unverified"

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1113 slip: extra single-side s == roundtrip cost 0.5%+2s (s=0.2%->0.9%, s=0.5%->1.5%); legs re-run at total cost then sleeve1/3 monthly rebalance prior close drift net tau*c c=same tier (1106); ref tiers 0.25/0.5/1.0% same method; 30 paired seeds cold s+W4 s+panic deterministic; panel 942 ext 12-09..11 isST placeholder False unverified; breakeven=log-linear interp/extrapolation not measured; approx=rebalance-turnover-only labelled")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1113 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} yr2026_fac={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")

    expected = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    res = {}   # cost -> dict
    for cost in COSTS:
        legs, ntr0 = run_legs(p, a, b, cost, by)
        for leg in LEGS:
            tm, t10, t90 = eng.stats(legs[leg][:, -1])
            dm, d10, d90 = eng.stats([eng.mdd(e) for e in legs[leg]])
            print(f"LEG1113 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_seed0={ntr0[leg]} nseeds={legs[leg].shape[0]}")
        eqs, turns_all, turns_seed = combine30(legs, dates, cost)
        tm, t10, t90 = eng.stats(eqs[:, -1])
        dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs])
        if cost in expected:
            assert abs(tm - expected[cost]) < 5e-5, (cost, tm)
        slip = SLIP.get(cost)
        print(f"COMBO1113 eq3net cost={cost:.3%} extra_single_side_slip={'base' if cost==0.005 else ('%+.3f%%' % (slip*100) if slip else 'ref')} "
              f"term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs, dates, ret_yrs, ew_w)
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
        res[cost] = dict(legs=legs, eqs=eqs, tm=tm, t10=t10, t90=t90, dm=dm,
                         turns_seed=turns_seed,
                         leg_tm={l: eng.stats(legs[l][:, -1])[0] for l in LEGS},
                         leg_dm={l: eng.stats([eng.mdd(e) for e in legs[l]])[0] for l in LEGS})
    print("ASSERT1113 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 1106 P2 (4dp)")

    base = res[0.005]
    # ---- stress deltas vs 0.5% base ----
    for cost in COSTS:
        r = res[cost]
        print(f"DELTA1113 cost={cost:.3%} term_med={r['tm']:.4f} vs_base_ratio={r['tm']/base['tm']:.4f} "
              f"term_p10={r['t10']:.4f} mdd_med={r['dm']:.4f} mdd_vs_base_pp={(r['dm']-base['dm'])*100:+.2f} "
              f"share_seeds_term_gt1={float((r['eqs'][:,-1]>1).mean()):.4f} share_seeds_term_gtEW={float((r['eqs'][:,-1]>ew[-1]).mean()):.4f} "
              + " ".join(f"{l}_term_med={r['leg_tm'][l]:.4f} {l}_vs_base={r['leg_tm'][l]/base['leg_tm'][l]:.4f} {l}_mdd_med={r['leg_dm'][l]:.4f}" for l in LEGS))
    # paired per-seed ratio stressed/base (same seeds)
    for cost in (0.009, 0.015):
        ratio = res[cost]['eqs'][:, -1] / base['eqs'][:, -1]
        print(f"PAIRED1113 cost={cost:.3%} extra_single_side={SLIP[cost]:.3%} term_ratio_med={np.median(ratio):.4f} "
              f"p10={np.percentile(ratio,10):.4f} p90={np.percentile(ratio,90):.4f} min={ratio.min():.4f} max={ratio.max():.4f}")

    # ---- knee: segment slopes ----
    for i in range(len(COSTS) - 1):
        c0, c1 = COSTS[i], COSTS[i + 1]
        dpp = (c1 - c0) * 100
        slope = (np.log(res[c1]['tm']) - np.log(res[c0]['tm'])) / dpp
        mslope = (res[c1]['dm'] - res[c0]['dm']) * 100 / dpp
        print(f"SLOPE1113 {c0:.3%}->{c1:.3%} dln_term_med_per_+0.1pp_cost={slope*0.1:.4f} "
              f"term_med_factor_per_+0.1pp={np.exp(slope*0.1):.4f} mdd_pp_per_+0.1pp_cost={mslope*0.1:+.3f} "
              + " ".join(f"{l}_dln_per_0.1pp={(np.log(res[c1]['leg_tm'][l])-np.log(res[c0]['leg_tm'][l]))/dpp*0.1:.4f}" for l in LEGS))
    mono = all(res[COSTS[i]]['tm'] > res[COSTS[i + 1]]['tm'] for i in range(len(COSTS) - 1))
    print(f"MONO1113 term_med_strictly_decreasing_in_cost={mono}")

    # ---- breakeven (interp/extrapolation, not measured) ----
    tms = [res[c]['tm'] for c in COSTS]; t10s = [res[c]['t10'] for c in COSTS]
    for name, vals, tgt in [("combo_term_med=1", tms, 1.0),
                            ("combo_term_med=EW", tms, float(ew[-1])),
                            ("combo_term_p10=1", t10s, 1.0)] + \
                           [(f"{l}_term_med=1", [res[c]['leg_tm'][l] for c in COSTS], 1.0) for l in LEGS]:
        c, kind = breakeven(COSTS, vals, tgt)
        print(f"BREAKEVEN1113 {name} target={tgt:.4f} cost_est={c:.4%} extra_single_side_vs_0.5base={(c-0.005)/2:+.4%} kind={kind} NOT_MEASURED")
    # mdd at stressed tiers vs EW mdd
    for cost in COSTS:
        print(f"MDDCMP1113 cost={cost:.3%} combo_mdd_med={res[cost]['dm']:.4f} ew_mdd={eng.mdd(ew):.4f} shallower_than_EW={res[cost]['dm']>eng.mdd(ew)}")

    # ---- optional approx: rebalance-turnover-only slippage (labelled) ----
    for s in (0.002, 0.005):
        fac = np.array([np.prod([1 - tau * 2 * s for tau in ts]) for ts in base['turns_seed']])
        approx_tm = float(np.median(base['eqs'][:, -1] * fac))
        main_tm = res[round(0.005 + 2 * s, 6)]['tm']
        print(f"APPROX1113 rebalance_turnover_only extra_single_side={s:.3%} approx_term_med={approx_tm:.4f} "
              f"main_leg_rerun_term_med={main_tm:.4f} approx_overstates_by_factor={approx_tm/main_tm:.4f} "
              f"NOTE excludes leg trade slippage, approximation only, not comparable")

    # ---- random control 0.5% ----
    rlegs, rntr0 = run_legs(p, a, b, 0.005, by, rand=True)
    reqs, rturns, _ = combine30(rlegs, dates, 0.005)
    tm, t10, t90 = eng.stats(reqs[:, -1]); dm, d10, d90 = eng.stats([eng.mdd(e) for e in reqs])
    print(f"RAND1113 eq3net_rand cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          + " ".join(f"{l}_rand_term_med={eng.stats(rlegs[l][:,-1])[0]:.4f} ntr_seed0={rntr0[l]}" for l in LEGS))
    eng.summarize("eq3net_rand cost=0.500%", reqs, dates, ret_yrs, ew_w)
    # weekly diff t: combo vs EW (in summarize), combo vs random paired seeds
    ts = []
    for sd in range(30):
        lw = eng.weekly_log(base['eqs'][sd], dates)
        rw = eng.weekly_log(reqs[sd], dates)
        df = pd.concat([lw, rw], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        ts.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    print(f"DIFFT1113 combo_vs_random_weekly_t_med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} (vsEW in CURVE959 eq3net cost=0.500% line)")

    print("TRIALS1113 trials=5 cost tiers (0.25/0.5/0.9/1.0/1.5% roundtrip = base0.5% + extra single-side -0.125/0/+0.2/+0.25/+0.5%); all reported, no best-tier picking, 0 new strategy parameters")
    print("NOTE1113 slippage modelled only as uniform extra roundtrip cost 2s on every leg trade + rebalance tau*c at same tier; real slippage is trade/size/liquidity dependent, unverified; W4 auction-band fill unverified (extra slippage may also change fill rate, not modelled); breakeven beyond 1.5% is log-linear extrapolation NOT measured, boundary unverified; approx line excludes leg trades; 12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1113")

if __name__ == "__main__":
    main()
