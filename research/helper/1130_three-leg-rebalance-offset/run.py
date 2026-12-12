#!/usr/bin/env python3
"""1130 three-leg combo monthly-rebalance day offset robustness: 5 phase
offsets of the rebalance schedule, terminal/drawdown distribution.
Engine ~/workspace/helper981/run.py (legs 945/949/955 frozen: cold_A 8 slots
hold10 lag1 close gate t-1; W4 open [0.96,0.97] next-close; panic LD>=50
3 slots hold10 t+1 close; sleeve 1/3, monthly rebalance at prior close,
intra-period drift, rebalance cost tau*c deducted, 949 net convention,
30 paired seeds cold s + W4 s + panic deterministic). Panel
~/workspace/helper942 ext to 2026-12-11 (2026-12-09..11 isST placeholder
False, amount/turnover NaN, unverified). Window 2021-01-04..2026-12-11.
Offset definition declared once (phase shift, NOT monthly nth-day clamp):
current rebalance effective return-days are the first trading day of each
month (rebalance at its prior close, 981 combine). Offset k in
{0,5,10,15,20} shifts EVERY such effective return-day by +k trading days
(return-index +k), executed at the prior close of the shifted day; target
weights stay 1/3, drift and tau*c unchanged, legs unchanged. Initial
weights 1/3 at window start, so the first rebalance is also delayed by k;
a shifted rebalance whose effective day falls beyond the window end is
dropped (count reported per offset; affects only the final Dec-2026
rebalance for large k). Approx calendar reading: k=0/5/10/15/20 ~
monthly 1st/6th/11th/16th/21st trading day, but the phase-shift rule above
is canonical (no skip/clamp in short months, spacing between rebalances
preserved exactly). trials=5 offsets, all reported, no picking the best;
cost tiers 0.25/0.5/1% are P2 reporting tiers, not extra trials.
Assert offset0 reproduces P2 combo terminal medians 3.3397/2.6656/1.6991
and is curve-identical to 981 combine. Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

OFFSETS = [0, 5, 10, 15, 20]
LEGS = ("cold", "w4", "panic")

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def combine_offset(leg_rets, dates, offset, rebal_cost):
    """leg_rets (3,T-1) dated dates[1:]. Same arithmetic as 981 combine
    mode='eq', except rebalance effective return-indices are the
    first-of-month return-indices shifted by +offset trading days."""
    R = leg_rets.T; n = len(R)
    months = [d[:7] for d in dates]
    base = [t for t in range(n) if months[t + 1] != months[t]]
    rebal = {t + offset for t in base if t + offset < n}
    w = np.array([1/3, 1/3, 1/3]); val = 1.0; eq = [1.0]; turns = []
    for t in range(n):
        if t in rebal:
            target = np.array([1/3, 1/3, 1/3])
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            val *= (1 - turn * rebal_cost)
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns, sorted(rebal), base

def curve_stats(eqs, dates, ret_yrs, ew_w):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    seg = {}
    for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
        seg[nm] = float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
    yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y])
                                for k in range(len(eqs))])) for y in range(2021, 2027)}
    ts, te = [], []
    for k in range(len(eqs)):
        lw = eng.weekly_log(eqs[k], dates)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    roll = {}
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
    for y0 in range(2021, 2025):
        m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1)
        roll[f"{y0}-{y0+1}"] = float(np.prod(1 + r[m]))
    return seg, yrs, float(np.median(ts)), float(np.median(te)), roll

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1130 legs=945/949/955 frozen via 981 combine; eq sleeve1/3, drift, net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); offset=phase shift of every first-of-month rebalance effective return-day by +0/+5/+10/+15/+20 trading days, executed prior close of shifted day, target 1/3 unchanged, legs unchanged; initial 1/3 so first rebalance delayed by k; shifted rebalance beyond window end dropped (count reported); approx monthly 1st/6th/11th/16th/21st trading day, phase-shift rule canonical (no skip/clamp, spacing preserved); trials=5 all reported no picking; tiers 0.25/0.5/1% P2 reporting")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1130 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} yr2026_fac={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")
    # rebalance schedule per offset (cost/seed independent)
    months = [d[:7] for d in dates]
    base = [t for t in range(len(ret_dates)) if months[t + 1] != months[t]]
    for k in OFFSETS:
        reb = [t + k for t in base if t + k < len(ret_dates)]
        spill = sum(1 for t0, t in zip(base, reb) if ret_dates[t][:7] != ret_dates[t0][:7]) \
            if k else 0
        gaps = np.diff(reb)
        print(f"REBAL1130 offset={k} n_rebal={len(reb)} dropped_beyond_end={len(base)-len(reb)} "
              f"first_eff={ret_dates[reb[0]]} last_eff={ret_dates[reb[-1]]} "
              f"spill_into_next_month={spill} gap_min={int(gaps.min())} gap_med={float(np.median(gaps)):.1f} gap_max={int(gaps.max())}")
    expected = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    results = {}  # (cost, offset) -> dict
    for cost in eng.COSTS:
        legs = {}; ntr0 = {}
        for leg in LEGS:
            seeds = range(30) if leg in ("cold", "w4") else [0]
            eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = eng.run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = eng.run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
                eqs.append(eq)
                if sd == 0: ntr0[leg] = len(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = eng.stats(legs[leg][:, -1])
            print(f"LEG1130 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
        for leg in LEGS:
            seg, yrs, tself, tew, roll = curve_stats(legs[leg], dates, ret_yrs, ew_w)
            print(f"LEGSTAT1130 {leg} cost={cost:.3%} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
                  + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={tself:.2f} vsEW_t_med={tew:.2f} "
                  + " ".join(f"roll{kk}={vv:.4f}" for kk, vv in roll.items()))
        leg_rets = [np.array([legs["cold"][sd][1:] / legs["cold"][sd][:-1] - 1,
                              legs["w4"][sd][1:] / legs["w4"][sd][:-1] - 1,
                              legs["panic"][0][1:] / legs["panic"][0][:-1] - 1])
                    for sd in range(30)]
        for k in OFFSETS:
            eqs_net = []; turns_all = []
            for sd in range(30):
                eq, turns, _, _ = combine_offset(leg_rets[sd], dates, k, cost)
                eqs_net.append(eq); turns_all += turns
                if k == 0:
                    eq_chk, _, _ = eng.combine(leg_rets[sd], dates, "eq", cost)
                    assert np.max(np.abs(eq - eq_chk)) < 1e-12
            eqs_net = np.array(eqs_net)
            term = eqs_net[:, -1]
            tm, t10, t90 = eng.stats(term)
            dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs_net])
            seg, yrs, tself, tew, roll = curve_stats(eqs_net, dates, ret_yrs, ew_w)
            nreb = len(turns_all) // 30
            results[(cost, k)] = dict(term_med=tm, mdd_med=dm, eqs=eqs_net)
            print(f"OFFSET1130 cost={cost:.3%} offset={k} term_med={tm:.4f} term_p10={t10:.4f} term_p90={t90:.4f} term_mean={term.mean():.4f} term_min={term.min():.4f} term_max={term.max():.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={nreb} "
                  f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
                  + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={tself:.2f} vsEW_t_med={tew:.2f} "
                  + " ".join(f"roll{kk}={vv:.4f}" for kk, vv in roll.items()))
        assert abs(results[(cost, 0)]["term_med"] - expected[cost]) < 5e-5, \
            (cost, results[(cost, 0)]["term_med"])
    print("ASSERT1130 offset0 term_med 0.25/0.5/1% = "
          + "/".join(f"{results[(c,0)]['term_med']:.4f}" for c in eng.COSTS)
          + " matches P2 3.3397/2.6656/1.6991 (4dp); offset0 curve identical to 981 combine (maxdiff<1e-12, asserted per seed/tier)")
    # distribution across the 5 offsets, per tier + relative to offset0
    for cost in eng.COSTS:
        tms = np.array([results[(cost, k)]["term_med"] for k in OFFSETS])
        dms = np.array([results[(cost, k)]["mdd_med"] for k in OFFSETS])
        print(f"DIST1130 cost={cost:.3%} term_med_by_offset=" + "/".join(f"{v:.4f}" for v in tms)
              + f" min={tms.min():.4f} max={tms.max():.4f} median_of5={np.median(tms):.4f} mean_of5={tms.mean():.4f} "
              f"range={tms.max()-tms.min():.4f} max_over_min={tms.max()/tms.min():.4f} range_over_median={(tms.max()-tms.min())/np.median(tms):.4f} "
              f"argmin_offset={OFFSETS[int(np.argmin(tms))]} argmax_offset={OFFSETS[int(np.argmax(tms))]} "
              f"mdd_med_by_offset=" + "/".join(f"{v:.4f}" for v in dms)
              + f" mdd_min_worst={dms.min():.4f} mdd_max_best={dms.max():.4f} mdd_range={dms.max()-dms.min():.4f}")
        for k in OFFSETS:
            r = results[(cost, k)]
            print(f"REL1130 cost={cost:.3%} offset={k} term_med_ratio_vs_offset0={r['term_med']/results[(cost,0)]['term_med']:.4f} "
                  f"term_med_diff_vs_offset0={r['term_med']-results[(cost,0)]['term_med']:+.4f} "
                  f"mdd_med_diff_vs_offset0={r['mdd_med']-results[(cost,0)]['mdd_med']:+.4f}")
    # per-seed paired comparison vs offset0 at 0.5% (same seeds, only schedule differs)
    base_eqs = results[(0.005, 0)]["eqs"]
    for k in OFFSETS:
        eqs = results[(0.005, k)]["eqs"]
        ratio = eqs[:, -1] / base_eqs[:, -1]
        print(f"PAIRED1130 cost=0.500% offset={k} per_seed_term_ratio_vs_offset0 med={np.median(ratio):.4f} "
              f"p10={np.percentile(ratio,10):.4f} p90={np.percentile(ratio,90):.4f} min={ratio.min():.4f} max={ratio.max():.4f} "
              f"seeds_above_offset0={int((ratio>1).sum())}/30")
    print("TRIALS1130 trials=5; offsets 0/+5/+10/+15/+20 trading days all reported, no picking the best, no other schedule searched; legs/target/drift/cost inherited 945/949/955 via 981 combine, panel 942 ext; cost tiers are P2 reporting, not trials")
    print("NOTE1130 phase-shift definition: spacing preserved, short months not skipped/clamped, so +15/+20 rebalances often land in the following calendar month (spill counts in REBAL1130) and the final Dec-2026 rebalance is dropped beyond window end for offsets whose shifted day exceeds 2026-12-11; first rebalance delayed by k (initial 1/3 drift longer); offset comparison therefore mixes pure phase with start/end truncation, counts reported; 5 offsets are 5 correlated schedules on one sample, distribution is schedule sensitivity not a sampling distribution, best-of-5 would be selection bias; Dec2026 partial to 2026-12-11, 2026-12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026 outcomes, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1130")

if __name__ == "__main__":
    main()
