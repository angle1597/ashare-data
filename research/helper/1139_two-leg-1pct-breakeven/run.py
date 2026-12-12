#!/usr/bin/env python3
"""1139 two-leg (cold+panic, no W4) cost stress: 1% terminal + breakeven interp.

Descriptive only, trials=1 (one descriptive question; cost grid tiers are
measurement points, all reported, no best-tier picking, 0 new strategy
parameters, no rule change). Two-leg convention identical to 1134: sleeve
1/2 cold + 1/2 panic, monthly rebalance at prior close on first trading day
of month, drift intra-month, rebalance deduct tau*c, tau=0.5*sum|target-w|,
c=same cost tier. Legs frozen 945/955 via engine ~/workspace/helper981/run.py.
Panel ~/workspace/helper942 ext to 2026-12-11 (12-09..11 isST placeholder
False, amount/turnover NaN, unverified). Window 2021-01-04..2026-12-11.
30 paired seeds: cold seed s + panic deterministic repeated.
Cost grid same as 1128: 0.25/0.5/1/1.5/2/3% roundtrip. Breakeven (term_med=1
and term_med=EW) by 1128 method: log-linear INTERPOLATION between bracketing
measured grid tiers only, NOT measured; beyond grid UNVERIFIED, no
extrapolation. Per-leg (cold/panic) breakevens cross-checked vs 1128
asserted values cold 1.3151% / panic 2.4857% (term_med=1); two-leg 0.5%/1%
term_med asserted vs 1134 (2.2019/1.6043), three-leg 1% 1.6991 is 1128/1134
known value cited, not recomputed here (no W4 leg run).
Random control at 1% only: engine rand=True cold+panic, same 1/2 rebalance.
Yearly/segment/weekly-t/rolling conventions = 1134/eng.summarize.
Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
pd = eng.pd

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, p): return float(np.percentile(np.asarray(v, float), p))

LEGS = ("cold", "panic")
COSTS = [0.0025, 0.005, 0.01, 0.015, 0.02, 0.03]
YEARS = list(range(2021, 2027))

def run_legs(p, a, b, cost, rand=False):
    legs, ntr0 = {}, {}
    for leg in LEGS:
        seeds = range(30) if (leg == "cold" or rand) else [0]
        eqs = []
        for sd in seeds:
            if leg == "cold": eq, tr_ = eng.run_cold(p, a, b, cost, sd, rand=rand)
            else: eq, tr_, _ = eng.run_panic(p, a, b, cost, sd, rand=rand)
            eqs.append(eq)
            if sd == 0: ntr0[leg] = len(tr_)
        legs[leg] = np.array(eqs)
    return legs, ntr0

def combine_k(leg_rets, dates, rebal_cost):
    """Mirror 1134 combine_k: target 1/k, monthly rebalance prior close,
    drift, deduct tau*c."""
    R = leg_rets.T
    k = R.shape[1]
    months = [d[:7] for d in dates]
    w = np.full(k, 1.0 / k); val = 1.0; eq = [1.0]; turns = []
    for t in range(len(R)):
        if months[t + 1] != months[t]:
            target = np.full(k, 1.0 / k)
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            val *= (1 - turn * rebal_cost)
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns

def combine_seeds(legs, dates, cost):
    rows = {n: legs[n] if len(legs[n]) == 30 else np.repeat(legs[n], 30, axis=0)
            for n in LEGS}
    eqs, turns = [], []
    for sd in range(30):
        lr = np.array([rows[n][sd][1:] / rows[n][sd][:-1] - 1 for n in LEGS])
        eq, tn = combine_k(lr, dates, cost)
        eqs.append(eq); turns += tn
    return np.array(eqs), turns

def breakeven(costs, vals, target):
    """1128 method: log-linear interpolation between bracketing measured
    tiers only. Returns (cost or None, kind). No extrapolation."""
    lv, lt = np.log(np.asarray(vals, float)), np.log(target)
    for i in range(len(costs) - 1):
        if (lv[i] - lt) * (lv[i + 1] - lt) <= 0 and lv[i] != lv[i + 1]:
            c = costs[i] + (lt - lv[i]) * (costs[i + 1] - costs[i]) / (lv[i + 1] - lv[i])
            return float(c), f"INTERP_between_{costs[i]:.3%}_{costs[i+1]:.3%}_NOT_MEASURED"
    return None, "UNVERIFIED_beyond_grid_no_extrapolation"

def yearly(name, eqs, dates, ret_yrs, ew_w):
    eqs = np.atleast_2d(np.asarray(eqs, float))
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    wk = [eng.weekly_log(eqs[k], dates) for k in range(len(eqs))]
    out, fac_all = {}, []
    for y in YEARS:
        idx = np.where(ret_yrs == y)[0]
        fac = np.prod(1 + rets[:, idx], axis=1); fac_all.append(fac)
        seg = eqs[:, idx[0]:idx[-1] + 2]
        mdds = np.array([eng.mdd(s / s[0]) for s in seg])
        ts, te, nw = [], [], None
        for k in range(len(eqs)):
            lw = wk[k][wk[k].index.year == y]; nw = len(lw); v = lw.values
            ts.append(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))
            df = pd.concat([lw, ew_w[ew_w.index.year == y]], axis=1, join='inner').dropna()
            d = (df.iloc[:, 0] - df.iloc[:, 1]).values
            te.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
        out[y] = (med(fac), med(mdds))
        print(f"YEAR1139 {name} year={y} ndays={len(idx)} first_ret={dates[idx[0]+1]} last={dates[idx[-1]+1]} "
              f"fac_med={med(fac):.4f} fac_p10={pct(fac,10):.4f} fac_p90={pct(fac,90):.4f} "
              f"mdd_inyear_med={med(mdds):.4f} mdd_p10={pct(mdds,10):.4f} mdd_p90={pct(mdds,90):.4f} "
              f"nweeks={nw} weekly_t_self_med={med(ts):.2f} vsEW_t_med={med(te):.2f} nseeds={len(eqs)}")
    prod = np.prod(np.array(fac_all), axis=0)
    assert np.allclose(prod, eqs[:, -1] / eqs[:, 0], rtol=1e-9), name
    print(f"YEARPROD1139 {name} prod_of_yearly_fac_medians={np.prod([out[y][0] for y in YEARS]):.4f} "
          f"term_med={med(eqs[:,-1]):.4f} per_seed_identity=True")
    return out

def paired_weekly_t(eqs_a, eqs_b, dates):
    ts = []
    for k in range(30):
        lw = eng.weekly_log(eqs_a[k], dates); rw = eng.weekly_log(eqs_b[k], dates)
        df = pd.concat([lw, rw], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    return med(ts), pct(ts, 10), pct(ts, 90), len(d)

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1139 two-leg=cold+panic sleeve1/2 each monthly rebalance prior close drift net tau*c (1134); cost grid 0.25/0.5/1/1.5/2/3% roundtrip same tiers as 1128, all reported; legs 945/955 frozen via 981; panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); 30 paired seeds cold s + panic deterministic; breakeven=1128 log-linear interp between bracketing tiers NOT measured, beyond grid UNVERIFIED no extrapolation; random control rand=True cold+panic 1% 30 paired seeds same 1/2 rebalance; yearly/segment/weekly/roll = 1134/eng.summarize conventions")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1139 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp2 = {0.0025: 2.5765, 0.005: 2.2019, 0.01: 1.6043}  # 1134 two-leg
    leg_exp = {0.005: {"cold": 1.9978, "panic": 2.2082},
               0.01: {"cold": 1.3029, "panic": 1.8118}}     # 1134 legs
    be_exp_1128 = {"cold": 0.013151, "panic": 0.024857}     # 1128 term_med=1
    res = {}
    for cost in COSTS:
        legs, ntr0 = run_legs(p, a, b, cost)
        for leg in LEGS:
            tm, t10, t90 = eng.stats(legs[leg][:, -1])
            if cost in leg_exp:
                assert abs(tm - leg_exp[cost][leg]) < 5e-5, (leg, cost, tm)
            print(f"LEG1139 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} "
                  f"nseeds={len(legs[leg])} share_gt1={float((legs[leg][:,-1]>1).mean()):.4f} "
                  f"share_gtEW={float((legs[leg][:,-1]>ew[-1]).mean()):.4f}")
        eq2, turns2 = combine_seeds(legs, dates, cost)
        if cost in exp2:
            assert abs(med(eq2[:, -1]) - exp2[cost]) < 5e-5, (cost, med(eq2[:, -1]))
        dm, d10, d90 = eng.stats([eng.mdd(e) for e in eq2])
        print(f"COMBO1139 two-leg-noW4 cost={cost:.3%} term_med={med(eq2[:,-1]):.4f} p10={pct(eq2[:,-1],10):.4f} "
              f"p90={pct(eq2[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"turn_mean={np.mean(turns2):.4f} n_rebal_per_seed={len(turns2)//30} "
              f"share_gt1={float((eq2[:,-1]>1).mean()):.4f} share_gtEW={float((eq2[:,-1]>ew[-1]).mean()):.4f}")
        eng.summarize(f"two-leg-noW4 cost={cost:.3%}", eq2, dates, ret_yrs, ew_w)
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
        res[cost] = dict(legs=legs, eq2=eq2, tm=med(eq2[:, -1]),
                         t10=pct(eq2[:, -1], 10), dm=dm,
                         leg_tm={l: eng.stats(legs[l][:, -1])[0] for l in LEGS},
                         leg_dm={l: eng.stats([eng.mdd(e) for e in legs[l]])[0] for l in LEGS})
    print("ASSERT1139 two-leg term_med 0.25/0.5/1% = 2.5765/2.2019/1.6043 and legs cold/panic 0.5% = 1.9978/2.2082, 1% = 1.3029/1.8118 match 1134 (4dp)")

    r1 = res[0.01]
    print(f"AT1PCT1139 two-leg term_med={r1['tm']:.4f} p10={r1['t10']:.4f} mdd_med={r1['dm']:.4f} "
          f"ew_term={ew[-1]:.4f} ew_mdd={eng.mdd(ew):.4f} two_positive_med={r1['tm']>1} "
          f"two_beats_EW_med={r1['tm']>ew[-1]} share_gt1={float((r1['eq2'][:,-1]>1).mean()):.4f} "
          f"share_gtEW={float((r1['eq2'][:,-1]>ew[-1]).mean()):.4f} "
          f"three_leg_1pct_term_med_1128_1134=1.6991 ratio_two_over_three={r1['tm']/1.6991:.4f} "
          + " ".join(f"{l}_term_med={r1['leg_tm'][l]:.4f} {l}_mdd_med={r1['leg_dm'][l]:.4f}" for l in LEGS))

    series = [("two-leg", [res[c]['tm'] for c in COSTS])] + \
             [(l, [res[c]['leg_tm'][l] for c in COSTS]) for l in LEGS]
    for name, vals in series:
        mono = all(vals[i] > vals[i + 1] for i in range(len(vals) - 1))
        print(f"MONO1139 {name} term_med_strictly_decreasing_in_cost={mono} vals=" +
              "/".join(f"{v:.4f}" for v in vals))
    for name, vals in series:
        for tgt_name, tgt in [("term_med=1", 1.0), ("term_med=EW", float(ew[-1]))]:
            c, kind = breakeven(COSTS, vals, tgt)
            cstr = f"{c:.4%}" if c is not None else "UNVERIFIED"
            extra = ""
            if name in be_exp_1128 and tgt_name == "term_med=1" and c is not None:
                extra = (f" vs1128={be_exp_1128[name]:.4%} diff_pp={(c-be_exp_1128[name])*100:+.4f} "
                         f"match_4dp={abs(c-be_exp_1128[name])<5e-7}")
            if name == "two-leg" and tgt_name == "term_med=1" and c is not None:
                extra = f" vs1128_three_leg_combo=1.5894% diff_pp={(c-0.015894)*100:+.4f}"
            print(f"BREAKEVEN1139 {name} {tgt_name} target={tgt:.4f} breakeven_roundtrip_cost={cstr} kind={kind}{extra}")
    c, kind = breakeven(COSTS, [res[x]['t10'] for x in COSTS], 1.0)
    print(f"BREAKEVEN1139 two-leg_p10 term_p10=1 target=1.0000 breakeven_roundtrip_cost={f'{c:.4%}' if c is not None else 'UNVERIFIED'} kind={kind}")
    for name, vals in series:
        slopes = [(np.log(vals[i+1]) - np.log(vals[i])) / ((COSTS[i+1]-COSTS[i])*100) * 0.1
                  for i in range(len(COSTS)-1)]
        print(f"SLOPE1139 {name} dln_term_med_per_+0.1pp_cost segments=" +
              "/".join(f"{s:.4f}" for s in slopes))

    # yearly at 1%
    legs, eq2 = r1['legs'], r1['eq2']
    series_y = {"two-leg-noW4": eq2, "cold": legs["cold"],
                "panic": np.repeat(legs["panic"], 30, axis=0), "ew": ew[None, :]}
    results = {name: yearly(name, eqs, dates, ret_yrs, ew_w)
               for name, eqs in series_y.items()}
    for y in YEARS:
        print(f"YEARCMP1139 year={y} two_fac_med={results['two-leg-noW4'][y][0]:.4f} "
              f"cold_fac_med={results['cold'][y][0]:.4f} panic_fac={results['panic'][y][0]:.4f} "
              f"ew_fac={results['ew'][y][0]:.4f} two_ratio_vsEW={results['two-leg-noW4'][y][0]/results['ew'][y][0]:.4f} "
              f"two_mdd_inyear_med={results['two-leg-noW4'][y][1]:.4f}")

    # random control two-leg at 1%
    rlegs, rntr0 = run_legs(p, a, b, 0.01, rand=True)
    for leg in LEGS:
        tm, t10, t90 = eng.stats(rlegs[leg][:, -1])
        print(f"RANDLEG1139 {leg} cost=1.000% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={eng.stats([eng.mdd(e) for e in rlegs[leg]])[0]:.4f} ntr_seed0={rntr0[leg]} nseeds=30")
    req2, rturns = combine_seeds(rlegs, dates, 0.01)
    dm, d10, d90 = eng.stats([eng.mdd(e) for e in req2])
    print(f"RANDCOMBO1139 two-leg-noW4 cost=1.000% term_med={med(req2[:,-1]):.4f} p10={pct(req2[:,-1],10):.4f} "
          f"p90={pct(req2[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"turn_mean={np.mean(rturns):.4f} n_rebal_per_seed={len(rturns)//30}")
    eng.summarize("rand-two-leg cost=1.000%", req2, dates, ret_yrs, ew_w)
    tm_, t10_, t90_, nw_ = paired_weekly_t(eq2, req2, dates)
    print(f"RANDDIFF1139 two_vs_randtwo paired_seed_weekly_logdiff_t_med={tm_:.2f} p10={t10_:.2f} p90={t90_:.2f} "
          f"nweeks={nw_} term_ratio_medfac={med(eq2[:,-1])/med(req2[:,-1]):.4f}")
    yearly("rand-two-leg", req2, dates, ret_yrs, ew_w)

    print("TRIALS1139 trials=1; descriptive two-leg (cold+panic 1/2) cost stress only: 1% terminal/drawdown/yearly + breakeven interpolation, cost grid tiers are measurement points all reported, 0 new parameters, 0 search, no rule change; legs/rebalance inherited 945/955 via 981, panel 942 ext, conventions = 1134, breakeven method = 1128")
    print("NOTE1139 breakeven is log-linear interpolation between measured grid tiers NOT measured, beyond grid UNVERIFIED (no extrapolation); cost modelled uniform roundtrip on every leg trade + rebalance tau*c same tier, real slippage/impact unverified; 2026 incomplete to 2026-12-11, 2021 from 2021-01-04 base; in-year MDD peak resets at year base; weekly t descriptive; median yearly factors need not multiply to terminal median (per-seed identity asserted); panic deterministic p10=p90; random control inherits engine rand pools, not tradable; 12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; rebalance tau*c combined convention unverified; two sleeves simultaneously conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1139")

if __name__ == "__main__":
    main()
