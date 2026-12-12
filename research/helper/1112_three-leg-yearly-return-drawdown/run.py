#!/usr/bin/env python3
"""1112 three-leg combo yearly return/drawdown table 2021-2026 at 0.5% cost,
with legs and main-board equal-weight control. Descriptive only.
Engine ~/workspace/helper981/run.py (legs 945/949/955 frozen, combo sleeve
1/3 monthly rebalance prior close, drift, net tau*c, 30 paired seeds cold s
+ W4 s + panic deterministic). Panel ~/workspace/helper942 ext to
2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN,
unverified). Window 2021-01-04..2026-12-11 (1106 convention).
Definitions declared once, not searched:
- Year Y = return-days whose date year is Y (2021 from 2021-01-05 return,
  base 2021-01-04 close; 2026 to 2026-12-11, incomplete year).
- Year factor per seed = prod(1+daily ret) over year return-days; headline
  median across 30 seeds (panic deterministic, repeated), p10/p90 shown.
- Within-year MDD per seed = mdd of eq segment from base day (last eq day
  before year's first return day; 2021: 2021-01-04) to year's last day,
  running peak inside the year only (not carried from prior years).
- Weekly t per year: weekly_log (W-FRI bins, Friday label year = Y) log
  returns, t = mean/(sd(ddof=1)/sqrt(n)); vsEW = same on aligned weekly
  log diff vs main-board EW; median across seeds. Boundary weeks belong
  to the year of their Friday label.
- Random control (0.5% only): same engine rand=True legs (cold: eligible
  pool instead of maskA, same gate/slots/hold; W4: random main-board pick
  on same signal days, open buy/next-close sell; panic: random pool on
  same trigger days), 30 paired seeds, same 1/3 monthly rebalance net.
- Reconciliation asserted: combo term medians 0.25/0.5/1% =
  3.3397/2.6656/1.6991; 0.5% leg term medians cold 1.9978 / W4 3.4146 /
  panic 2.2082; 0.5% yearly factor medians = 1106 CURVE959 yr values for
  combo and legs; per-seed product of yearly factors = terminal value.
trials=1, zero new parameters. Offline, paper only, no orders."""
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
# 1106 CURVE959 yr values at 0.5% (reconciliation)
YR_REF = {
    "combo": [1.2555, 1.2038, 1.1418, 1.1831, 1.3873, 0.9457],
    "cold":  [0.9793, 1.0905, 1.0271, 1.2014, 1.4338, 1.0275],
    "w4":    [1.5208, 1.2967, 1.3429, 1.1454, 1.3436, 0.8550],
    "panic": [1.3301, 1.1554, 1.0280, 1.1423, 1.3179, 0.9284],
}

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
    """30 paired seeds; panic repeated if deterministic (1 row)."""
    panic = legs["panic"] if len(legs["panic"]) == 30 else np.repeat(legs["panic"], 30, axis=0)
    eqs, turns = [], []
    for sd in range(30):
        lr = np.array([legs["cold"][sd][1:] / legs["cold"][sd][:-1] - 1,
                       legs["w4"][sd][1:] / legs["w4"][sd][:-1] - 1,
                       panic[sd][1:] / panic[sd][:-1] - 1])
        eq, tn, _ = eng.combine(lr, dates, "eq", cost)
        eqs.append(eq); turns += tn
    return np.array(eqs), turns

def yearly(name, eqs, dates, ret_yrs, ew_w):
    """eqs (S,T) -> print YEAR1112 lines; return dict year->(fac_med,mdd_med)."""
    eqs = np.atleast_2d(np.asarray(eqs, float))
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    # weekly log per seed once
    wk = [eng.weekly_log(eqs[k], dates) for k in range(len(eqs))]
    out = {}
    fac_all = []
    for y in YEARS:
        idx = np.where(ret_yrs == y)[0]
        fac = np.prod(1 + rets[:, idx], axis=1)
        fac_all.append(fac)
        seg = eqs[:, idx[0]:idx[-1] + 2]  # base eq day .. year last day
        mdds = np.array([eng.mdd(s / s[0]) for s in seg])
        ts, te, nw = [], [], None
        for k in range(len(eqs)):
            lw = wk[k][wk[k].index.year == y]
            nw = len(lw)
            v = lw.values
            ts.append(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))) if len(v) > 2 and v.std(ddof=1) > 0 else np.nan)
            df = pd.concat([lw, ew_w[ew_w.index.year == y]], axis=1, join='inner').dropna()
            d = (df.iloc[:, 0] - df.iloc[:, 1]).values
            te.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))) if len(d) > 2 and d.std(ddof=1) > 0 else np.nan)
        out[y] = (med(fac), med(mdds))
        print(f"YEAR1112 {name} year={y} ndays={len(idx)} first_ret={dates[idx[0]+1]} last={dates[idx[-1]+1]} "
              f"fac_med={med(fac):.4f} fac_p10={pct(fac,10):.4f} fac_p90={pct(fac,90):.4f} "
              f"mdd_inyear_med={med(mdds):.4f} mdd_p10={pct(mdds,10):.4f} mdd_p90={pct(mdds,90):.4f} "
              f"nweeks={nw} weekly_t_self_med={med(ts):.2f} weekly_t_self_p10={pct(ts,10):.2f} weekly_t_self_p90={pct(ts,90):.2f} "
              f"vsEW_t_med={med(te):.2f} vsEW_t_p10={pct(te,10):.2f} vsEW_t_p90={pct(te,90):.2f} nseeds={len(eqs)}")
    # per-seed product of yearly factors == terminal (exact identity)
    prod = np.prod(np.array(fac_all), axis=0)
    assert np.allclose(prod, eqs[:, -1] / eqs[:, 0], rtol=1e-9), name
    print(f"YEARPROD1112 {name} prod_of_yearly_fac_medians={np.prod([out[y][0] for y in YEARS]):.4f} "
          f"term_med={med(eqs[:,-1]):.4f} per_seed_identity=True (medians need not multiply to term median)")
    return out

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1112 legs=945/949/955 frozen via 981; eq sleeve1/3 monthly rebalance prior close drift net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); yearly table at 0.5% only, P2 tiers 0.25/0.5/1% reconciliation; year=return-day calendar year (2021 base 2021-01-04, 2026 to 2026-12-11 incomplete); fac=prod daily rets in year, median 30 paired seeds; in-year MDD peak reset at year base; weekly t W-FRI Friday-label year, log rets, vsEW aligned diff; random control rand=True legs same days/slots/holds 0.5% 30 paired seeds")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1112 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    store = {}
    expected = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    leg_expected_05 = {"cold": 1.9978, "w4": 3.4146, "panic": 2.2082}
    for cost in eng.COSTS:
        legs, ntr0 = run_legs(p, a, b, cost, by)
        for leg in LEGS:
            tm, t10, t90 = eng.stats(legs[leg][:, -1])
            if cost == 0.005:
                assert abs(tm - leg_expected_05[leg]) < 5e-5, (leg, tm)
            print(f"LEG1112 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(legs[leg])}")
        eqs_net, turns = combine30(legs, dates, cost)
        leg_eq = {"cold": legs["cold"], "w4": legs["w4"],
                  "panic": np.repeat(legs["panic"], 30, axis=0)}
        store[cost] = (legs, leg_eq, eqs_net)
        term_med = med(eqs_net[:, -1])
        assert abs(term_med - expected[cost]) < 5e-5, (cost, term_med)
        dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs_net])
        print(f"COMBO1112 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={pct(eqs_net[:,-1],10):.4f} p90={pct(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(turns):.4f} n_rebal_per_seed={len(turns)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1112 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 and 0.5% legs cold/w4/panic = 1.9978/3.4146/2.2082 match 1106 P2 (4dp)")

    # ---- yearly table at 0.5% ----
    legs, leg_eq, eqs_net = store[0.005]
    series = {"combo": eqs_net, "cold": leg_eq["cold"], "w4": leg_eq["w4"],
              "panic": leg_eq["panic"], "ew": ew[None, :]}
    results = {}
    for name, eqs in series.items():
        results[name] = yearly(name, eqs, dates, ret_yrs, ew_w)
    for name, ref in YR_REF.items():
        for y, rv in zip(YEARS, ref):
            assert abs(results[name][y][0] - rv) < 5e-5, (name, y, results[name][y][0], rv)
    print("ASSERT1112 yearly fac_med combo/cold/w4/panic 2021-2026 all match 1106 CURVE959 yr values (4dp); per-seed yearly product identity holds")
    # yearly excess vs EW (median factor ratio) + best/worst year summary
    for name in ("combo", "cold", "w4", "panic"):
        ratios = [results[name][y][0] / results["ew"][y][0] for y in YEARS]
        print(f"EXCESS1112 {name} fac_ratio_vsEW_medfac " +
              " ".join(f"yr{y}={r:.4f}" for y, r in zip(YEARS, ratios)) +
              f" years_fac_gt1={sum(1 for y in YEARS if results[name][y][0] > 1)}/6 years_beat_ew={sum(1 for r in ratios if r > 1)}/6 "
              f"worst_year={min(YEARS, key=lambda y: results[name][y][0])} best_year={max(YEARS, key=lambda y: results[name][y][0])} "
              f"deepest_inyear_mdd_med={min(results[name][y][1] for y in YEARS):.4f} deepest_year={min(YEARS, key=lambda y: results[name][y][1])}")
    print(f"EXCESS1112 ew years_fac_gt1={sum(1 for y in YEARS if results['ew'][y][0] > 1)}/6 "
          f"worst_year={min(YEARS, key=lambda y: results['ew'][y][0])} best_year={max(YEARS, key=lambda y: results['ew'][y][0])} "
          f"deepest_inyear_mdd={min(results['ew'][y][1] for y in YEARS):.4f} deepest_year={min(YEARS, key=lambda y: results['ew'][y][1])}")

    # ---- random control at 0.5% ----
    rlegs, rntr0 = run_legs(p, a, b, 0.005, by, rand=True)
    for leg in LEGS:
        tm, t10, t90 = eng.stats(rlegs[leg][:, -1])
        print(f"RANDLEG1112 {leg} cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in rlegs[leg]])[0]:.4f} ntr_seed0={rntr0[leg]} nseeds=30")
    reqs, rturns = combine30(rlegs, dates, 0.005)
    dm, d10, d90 = eng.stats([eng.mdd(e) for e in reqs])
    print(f"RANDCOMBO1112 eq3net cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} p90={pct(reqs[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} turn_mean={np.mean(rturns):.4f} n_rebal_per_seed={len(rturns)//30}")
    eng.summarize("randcombo cost=0.500%", reqs, dates, ret_yrs, ew_w)
    # combo vs random paired-seed weekly diff t (same seed index pairing)
    ts = []
    for k in range(30):
        lw = eng.weekly_log(eqs_net[k], dates); rw = eng.weekly_log(reqs[k], dates)
        df = pd.concat([lw, rw], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    print(f"RANDDIFF1112 combo_vs_randcombo paired_seed_weekly_logdiff_t_med={med(ts):.2f} p10={pct(ts,10):.2f} p90={pct(ts,90):.2f} nweeks={len(d)} term_ratio_medfac={med(eqs_net[:,-1])/med(reqs[:,-1]):.4f}")
    yearly("randcombo", reqs, dates, ret_yrs, ew_w)

    print("TRIALS1112 trials=1; descriptive yearly factor/in-year MDD/weekly-t table at 0.5% plus EW and random controls only, 0 new parameters, 0 search; legs/rebalance inherited 945/949/955 via 981, panel 942 ext, yearly convention = 1106 CURVE959 yr")
    print("NOTE1112 2021 starts 2021-01-04 base (first return 2021-01-05), 2026 incomplete to 2026-12-11, yearly factors not annualised and not comparable as full years at the edges; in-year MDD resets peak at year base, so it understates drawdown carried across year boundary and differs from full-window MDD; weekly t per year uses ~52 W-FRI bins (2026 fewer), boundary week assigned by Friday label, small-sample t is descriptive not significance proof; median yearly factors need not multiply to terminal median (per-seed identity asserted, YEARPROD1112); panic leg deterministic so its p10=p90; random control inherits engine rand pools (cold eligible/mask gate, W4 random main-board on signal days, panic random pool on trigger days) and is not a tradable strategy; 12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1112")

if __name__ == "__main__":
    main()
