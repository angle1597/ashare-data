#!/usr/bin/env python3
"""1134 two-leg combo without W4: cold+panic equal weight vs three-leg.
Descriptive only, trials=1, zero new parameters, no rule change.
Engine ~/workspace/helper981/run.py (legs 945/949/955 frozen via 981, as in
1112). Panel ~/workspace/helper942 ext to 2026-12-11 (12-09..11 isST
placeholder False, amount/turnover NaN, unverified).
Window 2021-01-04..2026-12-11 (1112 convention).
Combination convention identical to 1112 except sleeve count: equal weight
1/2 cold + 1/2 panic (three-leg 1/3 each), monthly rebalance at prior close
on first trading day of month, drift intra-month, rebalance cost tau*c with
tau=0.5*sum|target-w|, c=same cost tier. 30 paired seeds: cold seed s +
panic deterministic repeated (random control: cold rand seed s + panic rand
seed s). Three-leg recomputed in-run for reconciliation vs 1112 asserted
terminal medians 3.3397/2.6656/1.6991 and 0.5% legs cold 1.9978 /
w4 3.4146 / panic 2.2082.
Random control (0.5% only): engine rand=True cold+panic legs, same
gate/slots/holds/trigger days, same 1/2 monthly rebalance net.
Yearly/segment/weekly-t/rolling conventions = 1112/eng.summarize
(year=return-day calendar year, 2026 incomplete; weekly W-FRI log;
roll = 24m factor on median curve, pseudo-OOS).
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

LEGS = ("cold", "w4", "panic")
YEARS = list(range(2021, 2027))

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

def combine_k(leg_rets, dates, rebal_cost):
    """Mirror eng.combine mode='eq' generalised to k sleeves: target 1/k,
    monthly rebalance at prior close, drift, deduct tau*c."""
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

def leg_rets(eq):
    return eq[1:] / eq[:-1] - 1

def combine_seeds(legs, names, dates, cost):
    """30 paired seeds; deterministic leg (1 row) repeated."""
    rows = {}
    for n in names:
        rows[n] = legs[n] if len(legs[n]) == 30 else np.repeat(legs[n], 30, axis=0)
    eqs, turns = [], []
    for sd in range(30):
        lr = np.array([leg_rets(rows[n][sd]) for n in names])
        if len(names) == 3:
            eq, tn, _ = eng.combine(lr, dates, "eq", cost)
        else:
            eq, tn = combine_k(lr, dates, cost)
        eqs.append(eq); turns += tn
    return np.array(eqs), turns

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
        print(f"YEAR1134 {name} year={y} ndays={len(idx)} first_ret={dates[idx[0]+1]} last={dates[idx[-1]+1]} "
              f"fac_med={med(fac):.4f} fac_p10={pct(fac,10):.4f} fac_p90={pct(fac,90):.4f} "
              f"mdd_inyear_med={med(mdds):.4f} mdd_p10={pct(mdds,10):.4f} mdd_p90={pct(mdds,90):.4f} "
              f"nweeks={nw} weekly_t_self_med={med(ts):.2f} vsEW_t_med={med(te):.2f} nseeds={len(eqs)}")
    prod = np.prod(np.array(fac_all), axis=0)
    assert np.allclose(prod, eqs[:, -1] / eqs[:, 0], rtol=1e-9), name
    print(f"YEARPROD1134 {name} prod_of_yearly_fac_medians={np.prod([out[y][0] for y in YEARS]):.4f} "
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
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1134 two-leg=cold+panic sleeve1/2 each; three-leg=cold+w4+panic sleeve1/3 each; both monthly rebalance prior close first trading day, drift intra-month, net tau*c tau=0.5*sum|target-w| (1112/949); legs 945/949/955 frozen via 981; panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); 30 paired seeds cold s (+w4 s three-leg) + panic deterministic; random control rand=True cold+panic 0.5% 30 paired seeds same 1/2 rebalance; yearly/segment/weekly/roll = 1112/eng.summarize conventions")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1134 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    store = {}
    exp3 = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    leg_exp_05 = {"cold": 1.9978, "w4": 3.4146, "panic": 2.2082}
    for cost in eng.COSTS:
        legs, ntr0 = run_legs(p, a, b, cost, by)
        for leg in LEGS:
            tm, t10, t90 = eng.stats(legs[leg][:, -1])
            if cost == 0.005:
                assert abs(tm - leg_exp_05[leg]) < 5e-5, (leg, tm)
            print(f"LEG1134 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(legs[leg])}")
        eq2, turns2 = combine_seeds(legs, ("cold", "panic"), dates, cost)
        eq3, turns3 = combine_seeds(legs, ("cold", "w4", "panic"), dates, cost)
        assert abs(med(eq3[:, -1]) - exp3[cost]) < 5e-5, (cost, med(eq3[:, -1]))
        store[cost] = (legs, eq2, eq3)
        for nm, eqs, turns in (("two-leg-noW4", eq2, turns2), ("three-leg", eq3, turns3)):
            dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs])
            print(f"COMBO1134 {nm} cost={cost:.3%} term_med={med(eqs[:,-1]):.4f} p10={pct(eqs[:,-1],10):.4f} p90={pct(eqs[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns):.4f} n_rebal_per_seed={len(turns)//30}")
            eng.summarize(f"{nm} cost={cost:.3%}", eqs, dates, ret_yrs, ew_w)
        print(f"DEP1134 cost={cost:.3%} term_ratio_two_over_three_medfac={med(eq2[:,-1])/med(eq3[:,-1]):.4f} "
              f"paired_seed_term_ratio_med={med(eq2[:,-1]/eq3[:,-1]):.4f} paired_ratio_p10={pct(eq2[:,-1]/eq3[:,-1],10):.4f} paired_ratio_p90={pct(eq2[:,-1]/eq3[:,-1],90):.4f} "
              f"seeds_two_ge_three={int((eq2[:,-1]>=eq3[:,-1]).sum())}/30 "
              f"mdd_diff_two_minus_three_med={med([eng.mdd(e) for e in eq2])-med([eng.mdd(e) for e in eq3]):.4f}")
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1134 three-leg term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 and 0.5% legs cold/w4/panic = 1.9978/3.4146/2.2082 match 1112 (4dp)")

    # yearly at 0.5%
    legs, eq2, eq3 = store[0.005]
    series = {"two-leg-noW4": eq2, "three-leg": eq3,
              "cold": legs["cold"], "w4": legs["w4"],
              "panic": np.repeat(legs["panic"], 30, axis=0), "ew": ew[None, :]}
    results = {name: yearly(name, eqs, dates, ret_yrs, ew_w) for name, eqs in series.items()}
    for y in YEARS:
        print(f"DEPYEAR1134 year={y} two_fac_med={results['two-leg-noW4'][y][0]:.4f} three_fac_med={results['three-leg'][y][0]:.4f} "
              f"ratio_two_over_three={results['two-leg-noW4'][y][0]/results['three-leg'][y][0]:.4f} "
              f"two_mdd_inyear_med={results['two-leg-noW4'][y][1]:.4f} three_mdd_inyear_med={results['three-leg'][y][1]:.4f} "
              f"ew_fac={results['ew'][y][0]:.4f} two_ratio_vsEW={results['two-leg-noW4'][y][0]/results['ew'][y][0]:.4f}")
    print(f"DEP1134 years_two_fac_gt1={sum(1 for y in YEARS if results['two-leg-noW4'][y][0]>1)}/6 "
          f"years_two_beat_ew={sum(1 for y in YEARS if results['two-leg-noW4'][y][0]>results['ew'][y][0])}/6 "
          f"years_two_ge_three={sum(1 for y in YEARS if results['two-leg-noW4'][y][0]>=results['three-leg'][y][0])}/6 "
          f"worst_year_two={min(YEARS, key=lambda y: results['two-leg-noW4'][y][0])} best_year_two={max(YEARS, key=lambda y: results['two-leg-noW4'][y][0])}")
    tm_, t10_, t90_, nw_ = paired_weekly_t(eq2, eq3, dates)
    print(f"DEP1134 two_vs_three paired_seed_weekly_logdiff_t_med={tm_:.2f} p10={t10_:.2f} p90={t90_:.2f} nweeks={nw_} (0.5%)")

    # random control two-leg at 0.5%
    rlegs, rntr0 = run_legs(p, a, b, 0.005, by, rand=True)
    for leg in ("cold", "panic"):
        tm, t10, t90 = eng.stats(rlegs[leg][:, -1])
        print(f"RANDLEG1134 {leg} cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in rlegs[leg]])[0]:.4f} ntr_seed0={rntr0[leg]} nseeds=30")
    req2, rturns = combine_seeds(rlegs, ("cold", "panic"), dates, 0.005)
    dm, d10, d90 = eng.stats([eng.mdd(e) for e in req2])
    print(f"RANDCOMBO1134 two-leg-noW4 cost=0.500% term_med={med(req2[:,-1]):.4f} p10={pct(req2[:,-1],10):.4f} p90={pct(req2[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(rturns):.4f} n_rebal_per_seed={len(rturns)//30}")
    eng.summarize("rand-two-leg cost=0.500%", req2, dates, ret_yrs, ew_w)
    tm_, t10_, t90_, nw_ = paired_weekly_t(eq2, req2, dates)
    print(f"RANDDIFF1134 two_vs_randtwo paired_seed_weekly_logdiff_t_med={tm_:.2f} p10={t10_:.2f} p90={t90_:.2f} nweeks={nw_} term_ratio_medfac={med(eq2[:,-1])/med(req2[:,-1]):.4f}")
    yearly("rand-two-leg", req2, dates, ret_yrs, ew_w)

    print("TRIALS1134 trials=1; descriptive two-leg (cold+panic 1/2) vs three-leg (1/3) only, 0 new parameters, 0 search, no rule change; legs/rebalance inherited 945/949/955 via 981, panel 942 ext, conventions = 1112")
    print("NOTE1134 removing W4 also raises cold/panic sleeve weight 1/3->1/2, so two-vs-three difference mixes W4 removal with reweighting, not a pure W4 contribution; 2026 incomplete to 2026-12-11, 2021 from 2021-01-04 base; in-year MDD peak resets at year base; weekly t descriptive; median yearly factors need not multiply to terminal median (per-seed identity asserted); panic deterministic p10=p90; random control inherits engine rand pools, not tradable; 12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; rebalance tau*c combined convention unverified; two sleeves simultaneously conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1134")

if __name__ == "__main__":
    main()
