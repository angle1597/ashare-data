#!/usr/bin/env python3
"""1128 three-leg combo at 1% roundtrip cost: still positive? Per-leg breakeven cost.

Method/convention inherited from 1113 (~/workspace/helper1113/run.py): each leg
(cold/W4/panic, frozen 945/949/955 via engine ~/workspace/helper981/run.py)
re-run at total roundtrip cost c, combined sleeve 1/3, monthly rebalance at
prior close, drift intra-month, rebalance deduct tau*c with c=same tier.
Cost grid declared here once: 0.25/0.5/1/1.5/2/3% roundtrip (trials=6 grid
tiers, all reported, no best-tier picking, 0 new strategy parameters).
Panel ~/workspace/helper942 ext to 2026-12-11 (12-09..11 isST placeholder
False, amount/turnover NaN, unverified). Window 2021-01-04..2026-12-11,
30 paired seeds (cold s + W4 s + panic deterministic).
Assert combo term_med at 1% = 1.6991 (known, 1106/1113); also 0.25/0.5% =
3.3397/2.6656. Per-leg (and combo) breakeven cost where term_med=1 and
term_med=EW term: log-linear INTERPOLATION between bracketing measured grid
tiers only -- interpolated, NOT measured. If target not bracketed within the
grid, reported UNVERIFIED_beyond_grid with no extrapolated number.
Random control at 1% only: engine rand=True legs, 30 paired seeds.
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
COSTS = [0.0025, 0.005, 0.01, 0.015, 0.02, 0.03]  # trials=6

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
    eqs, turns_all = [], []
    for sd in range(30):
        pi = sd if legs["panic"].shape[0] > 1 else 0
        lr = np.array([legs["cold"][sd][1:] / legs["cold"][sd][:-1] - 1,
                       legs["w4"][sd][1:] / legs["w4"][sd][:-1] - 1,
                       legs["panic"][pi][1:] / legs["panic"][pi][:-1] - 1])
        eq, turns, _ = eng.combine(lr, dates, "eq", cost)
        eqs.append(eq); turns_all += turns
    return np.array(eqs), turns_all

def breakeven(costs, vals, target):
    """Log-linear interpolation between bracketing measured tiers only.
    Returns (cost or None, kind). No extrapolation number beyond grid."""
    lv, lt = np.log(np.asarray(vals, float)), np.log(target)
    for i in range(len(costs) - 1):
        if (lv[i] - lt) * (lv[i + 1] - lt) <= 0 and lv[i] != lv[i + 1]:
            c = costs[i] + (lt - lv[i]) * (costs[i + 1] - costs[i]) / (lv[i + 1] - lv[i])
            return float(c), f"INTERP_between_{costs[i]:.3%}_{costs[i+1]:.3%}_NOT_MEASURED"
    return None, "UNVERIFIED_beyond_grid_no_extrapolation"

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1128 grid roundtrip cost 0.25/0.5/1/1.5/2/3% (trials=6); legs re-run at total cost then sleeve1/3 monthly rebalance prior close drift net tau*c c=same tier (1113/1106); 30 paired seeds cold s+W4 s+panic deterministic; panel 942 ext 12-09..11 isST placeholder False unverified; breakeven=log-linear interp between bracketing grid tiers NOT measured, beyond grid UNVERIFIED no extrapolation")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1128 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} yr2026_fac={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")

    expected = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    res = {}
    for cost in COSTS:
        legs, ntr0 = run_legs(p, a, b, cost, by)
        for leg in LEGS:
            tm, t10, t90 = eng.stats(legs[leg][:, -1])
            dm, d10, d90 = eng.stats([eng.mdd(e) for e in legs[leg]])
            print(f"LEG1128 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_seed0={ntr0[leg]} nseeds={legs[leg].shape[0]} share_gt1={float((legs[leg][:,-1]>1).mean()):.4f} share_gtEW={float((legs[leg][:,-1]>ew[-1]).mean()):.4f}")
        eqs, turns_all = combine30(legs, dates, cost)
        tm, t10, t90 = eng.stats(eqs[:, -1])
        dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs])
        if cost in expected:
            assert abs(tm - expected[cost]) < 5e-5, (cost, tm)
        print(f"COMBO1128 eq3net cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} share_gt1={float((eqs[:,-1]>1).mean()):.4f} share_gtEW={float((eqs[:,-1]>ew[-1]).mean()):.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs, dates, ret_yrs, ew_w)
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
        res[cost] = dict(legs=legs, eqs=eqs, tm=tm, t10=t10, dm=dm,
                         leg_tm={l: eng.stats(legs[l][:, -1])[0] for l in LEGS},
                         leg_t10={l: eng.stats(legs[l][:, -1])[1] for l in LEGS},
                         leg_dm={l: eng.stats([eng.mdd(e) for e in legs[l]])[0] for l in LEGS})
    print("ASSERT1128 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches known (4dp), 1% anchor asserted")

    r1 = res[0.01]
    print(f"AT1PCT1128 combo term_med={r1['tm']:.4f} p10={r1['t10']:.4f} mdd_med={r1['dm']:.4f} ew_term={ew[-1]:.4f} ew_mdd={eng.mdd(ew):.4f} "
          f"combo_positive_med={r1['tm']>1} combo_beats_EW_med={r1['tm']>ew[-1]} share_gt1={float((r1['eqs'][:,-1]>1).mean()):.4f} share_gtEW={float((r1['eqs'][:,-1]>ew[-1]).mean()):.4f} "
          + " ".join(f"{l}_term_med={r1['leg_tm'][l]:.4f} {l}_p10={r1['leg_t10'][l]:.4f} {l}_mdd_med={r1['leg_dm'][l]:.4f} {l}_positive={r1['leg_tm'][l]>1} {l}_beatsEW={r1['leg_tm'][l]>ew[-1]}" for l in LEGS))

    # monotonicity check (breakeven interp validity)
    for name, vals in [("combo", [res[c]['tm'] for c in COSTS])] + \
                      [(l, [res[c]['leg_tm'][l] for c in COSTS]) for l in LEGS]:
        mono = all(vals[i] > vals[i + 1] for i in range(len(vals) - 1))
        print(f"MONO1128 {name} term_med_strictly_decreasing_in_cost={mono} vals=" + "/".join(f"{v:.4f}" for v in vals))

    # breakevens: combo + per leg, targets 1 and EW; interp only
    series = [("combo", [res[c]['tm'] for c in COSTS])] + \
             [(l, [res[c]['leg_tm'][l] for c in COSTS]) for l in LEGS]
    for name, vals in series:
        for tgt_name, tgt in [("term_med=1", 1.0), ("term_med=EW", float(ew[-1]))]:
            c, kind = breakeven(COSTS, vals, tgt)
            cstr = f"{c:.4%}" if c is not None else "UNVERIFIED"
            print(f"BREAKEVEN1128 {name} {tgt_name} target={tgt:.4f} breakeven_roundtrip_cost={cstr} kind={kind}")
    # also combo p10=1 for context
    c, kind = breakeven(COSTS, [res[x]['t10'] for x in COSTS], 1.0)
    print(f"BREAKEVEN1128 combo_p10 term_p10=1 target=1.0000 breakeven_roundtrip_cost={f'{c:.4%}' if c is not None else 'UNVERIFIED'} kind={kind}")

    # slopes per leg (cost sensitivity)
    for name, vals in series:
        slopes = [(np.log(vals[i+1]) - np.log(vals[i])) / ((COSTS[i+1]-COSTS[i])*100) * 0.1
                  for i in range(len(COSTS)-1)]
        print(f"SLOPE1128 {name} dln_term_med_per_+0.1pp_cost segments=" + "/".join(f"{s:.4f}" for s in slopes))

    # random control at 1%
    rlegs, rntr0 = run_legs(p, a, b, 0.01, by, rand=True)
    reqs, _ = combine30(rlegs, dates, 0.01)
    tm, t10, t90 = eng.stats(reqs[:, -1]); dm, d10, d90 = eng.stats([eng.mdd(e) for e in reqs])
    print(f"RAND1128 eq3net_rand cost=1.000% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          + " ".join(f"{l}_rand_term_med={eng.stats(rlegs[l][:,-1])[0]:.4f} ntr_seed0={rntr0[l]}" for l in LEGS))
    eng.summarize("eq3net_rand cost=1.000%", reqs, dates, ret_yrs, ew_w)
    ts = []
    for sd in range(30):
        lw = eng.weekly_log(r1['eqs'][sd], dates)
        rw = eng.weekly_log(reqs[sd], dates)
        df = pd.concat([lw, rw], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        ts.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    print(f"DIFFT1128 combo_vs_random_weekly_t_med_at1pct={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f}")

    print("TRIALS1128 trials=6 cost grid tiers (0.25/0.5/1/1.5/2/3% roundtrip); all reported, no best-tier picking, 0 new strategy parameters")
    print("NOTE1128 cost modelled as uniform roundtrip cost on every leg trade + rebalance tau*c at same tier; real slippage/impact trade/size/liquidity dependent, unverified; W4 auction-band fill unverified (higher cost may also change fill rate, not modelled); breakeven is log-linear interpolation between measured grid tiers NOT measured, beyond grid UNVERIFIED (no extrapolation); 12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1128")

if __name__ == "__main__":
    main()
