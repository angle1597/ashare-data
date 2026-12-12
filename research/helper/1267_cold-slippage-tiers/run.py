#!/usr/bin/env python3
"""1267 cold-pool v2 (62 maskA, no eps) total-cost tiers 0.3/0.5/1% (slippage folded
into roundtrip cost, deducted at exit by frozen helper981 run_cold); 0.25% run only
as anchor reproduction. Panel 942 ext to 2026-12-11 (12-09..11 isST placeholder
False, amount/turnover NaN, unverified). 30 paired seeds (same seed across costs;
picks identical across costs since cost does not affect selection - asserted via
equal trade counts/entries per seed). Breakeven cost for terminal median=2 by
linear interpolation on (cost, median terminal) between bracketing tiers, plus
log-terminal interpolation and per-seed interpolation distribution as checks;
interpolation is descriptive, no extra cost tier was backtested for it.
Descriptive only, trials=3 cells, no parameter selection. Paper, offline."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
TIERS = [0.003, 0.005, 0.01]; ANCHOR_COST = 0.0025; SEEDS = list(range(30))
OLD1028 = {0.003: 2.3697, 0.005: 1.9978, 0.01: 1.3029}; OLD_BE = 0.004987

def mdd(eq):
    pk = np.maximum.accumulate(eq); return float((eq/pk-1).min())
def q(v):
    v = np.asarray(v, float)
    return (float(np.median(v)), float(np.percentile(v,10)),
            float(np.percentile(v,90)), float(v.min()), float(v.max()))
def weekly_log(eq, dates):
    s = pd.Series(np.log(np.maximum(eq,1e-12)), index=pd.to_datetime(dates))
    return s.resample('W-FRI').last().diff().dropna()
def period_factor(eqs, ret_yrs, mask):
    rets = eqs[:,1:]/eqs[:,:-1]-1
    return np.prod(1+rets[:,mask], axis=1)
def interp_be(costs, terms, target=2.0, log=False):
    """Linear interp of cost at term=target between bracketing points; None if unbracketed."""
    y = np.log(terms) if log else np.asarray(terms, float)
    t = np.log(target) if log else target
    for i in range(len(costs)-1):
        if (y[i]-t)*(y[i+1]-t) <= 0 and y[i] != y[i+1]:
            return float(costs[i] + (t-y[i])*(costs[i+1]-costs[i])/(y[i+1]-y[i]))
    return None

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST1267 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1267 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} main={int(p.main.sum())} N={p.N}")
    print("CONV1267 cold v2=62 maskA (main3446 incl delisted,PIT isST excl,price>=3,listed>=120d,bad60==0,r20pct>0.6&off60pct<=0.2&amt20pct<=0.2), gate t-1 (EW>MA20), entry t close, 8 slots hold10 close exit, sealed-LU excl/LD-suspension defer, rng.choice pick, NO eps filter/NO stoploss; slippage folded into total roundtrip cost tiers 0.3/0.5/1% deducted at exit (0.25% anchor-check only); 30 paired seeds; panel942ext to 2026-12-11, 12-09..11 isST placeholder/amount missing UNVERIFIED; real slippage UNVERIFIED (close-fill assumption)")
    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1267 term={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={period_factor(ew[None,:],ret_yrs,ret_yrs<=2023)[0]:.4f} seg24-26={period_factor(ew[None,:],ret_yrs,ret_yrs>=2024)[0]:.4f} "
          + " ".join(f"yr{y}={period_factor(ew[None,:],ret_yrs,ret_yrs==y)[0]:.4f}" for y in range(2021,2027))
          + f" weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f} nweeks={len(ew_w)}")
    store = {}
    for cost in [ANCHOR_COST] + TIERS:
        eqs = []; ntrs = []; entries = []
        for sd in SEEDS:
            eq, tr = eng.run_cold(p, a, b, cost, sd)
            eqs.append(eq); ntrs.append(len(tr)); entries.append([(x[0],x[1],x[2]) for x in tr])
        eqs = np.array(eqs); store[cost] = (eqs, ntrs, entries)
        tm,t10,t90,tmin,tmax = q(eqs[:,-1])
        dm,d10,d90,_,_ = q([mdd(e) for e in eqs])
        s1 = q(period_factor(eqs,ret_yrs,ret_yrs<=2023)); s2 = q(period_factor(eqs,ret_yrs,ret_yrs>=2024))
        yrs = {y: q(period_factor(eqs,ret_yrs,ret_yrs==y)) for y in range(2021,2027)}
        ts = []; te = []
        for k in range(30):
            lw = weekly_log(eqs[k], dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df = pd.concat([lw,ew_w],axis=1,join='inner').dropna()
            diff = (df.iloc[:,0]-df.iloc[:,1]).values
            te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        roll = []; med = np.median(eqs,axis=0); r = med[1:]/med[:-1]-1
        for y0 in range(2021,2025):
            m = (ret_yrs>=y0)&(ret_yrs<=y0+1); roll.append(float(np.prod(1+r[m])))
        tag = "ANCHORCOST" if cost == ANCHOR_COST else "CELL"
        print(f"{tag}1267 cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={tmin:.4f} max={tmax:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23_med={s1[0]:.4f} p10={s1[1]:.4f} p90={s1[2]:.4f} seg24-26_med={s2[0]:.4f} p10={s2[1]:.4f} p90={s2[2]:.4f} "
              + " ".join(f"yr{y}={yrs[y][0]:.4f}" for y in range(2021,2027))
              + f" weekly_t_self_med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} vsEW_t_med={np.median(te):.2f} p10={np.percentile(te,10):.2f} p90={np.percentile(te,90):.2f} "
              f"ntr_med={np.median(ntrs):.1f} ntr_min={min(ntrs)} ntr_max={max(ntrs)} ntr_seed0={ntrs[0]} frac_term_ge2={np.mean(eqs[:,-1]>=2):.4f} n_ge2={int((eqs[:,-1]>=2).sum())}/30 "
              + " ".join(f"roll{y0}-{y0+1}={roll[y0-2021]:.4f}" for y0 in range(2021,2025)))
    # picks identical across costs (cost cannot affect selection in run_cold)
    base_entries = store[TIERS[0]][2]
    for cost in TIERS[1:] + [ANCHOR_COST]:
        assert store[cost][2] == base_entries, cost
    print("ASSERT1267 trade_entries_identical_across_costs_30seeds PASS")
    # anchor reproduction (given: 0.25/0.5/1% med 2.4714/1.9978/1.3029, mdd@0.5 -0.2458, segs 1.0942/1.7973, weekly t 1.35/1.10)
    exp = {0.0025:2.4714, 0.005:1.9978, 0.01:1.3029}
    for cost, e in exp.items():
        got = float(np.median(store[cost][0][:,-1]))
        assert abs(got-e) < 5e-5, (cost, got, e)
        print(f"ANCHOR1267 cost={cost:.3%} term_med={got:.4f} expected={e:.4f} diff={got-e:+.4f} PASS")
    eqs5 = store[0.005][0]
    dm5 = float(np.median([mdd(e) for e in eqs5]))
    s1 = float(np.median(period_factor(eqs5,ret_yrs,ret_yrs<=2023)))
    s2 = float(np.median(period_factor(eqs5,ret_yrs,ret_yrs>=2024)))
    assert abs(dm5-(-0.2458)) < 5e-5 and abs(s1-1.0942) < 5e-5 and abs(s2-1.7973) < 5e-5
    print(f"ANCHOR1267 cost=0.500% mdd_med={dm5:.4f} expected=-0.2458 seg21-23={s1:.4f} expected=1.0942 seg24-26={s2:.4f} expected=1.7973 PASS")
    # breakeven interpolation on median curve (tiers only) + checks
    meds = [float(np.median(store[c][0][:,-1])) for c in TIERS]
    be_lin = interp_be(TIERS, meds); be_log = interp_be(TIERS, meds, log=True)
    per_seed = []
    for k in range(30):
        terms = [float(store[c][0][k,-1]) for c in TIERS]
        v = interp_be(TIERS, terms)
        if v is not None: per_seed.append(v)
    ps = q(per_seed) if per_seed else (float('nan'),)*5
    print(f"BREAKEVEN1267 median_curve tiers=" + "/".join(f"{c:.3%}:{m:.4f}" for c,m in zip(TIERS,meds))
          + f" be_linear={be_lin:.4%} be_logterm={be_log:.4%} target_term=2.0000 bracket=0.300%-0.500% "
          f"per_seed_be_n={len(per_seed)}/30 per_seed_be_med={ps[0]:.4%} p10={ps[1]:.4%} p90={ps[2]:.4%} min={ps[3]:.4%} max={ps[4]:.4%} "
          f"(linear interp on cost between bracketing tiers; per-seed = same interp seed by seed, seeds with term<2 already at 0.3% or >=2 at 1% unbracketed/excluded)")
    # sensitivity slopes
    print(f"SLOPE1267 dterm_med_per_+0.1pp_cost 0.3->0.5:{(meds[1]-meds[0])/2:+.4f} 0.5->1.0:{(meds[2]-meds[1])/5:+.4f} ratio_1.0/0.3={meds[2]/meds[0]:.4f} ratio_0.5/0.3={meds[1]/meds[0]:.4f}")
    # vs old 1028
    for c in TIERS:
        got = float(np.median(store[c][0][:,-1]))
        print(f"OLD1028_1267 cost={c:.3%} term_med_now={got:.4f} term_med_1028={OLD1028[c]:.4f} diff={got-OLD1028[c]:+.4f}")
    print(f"OLD1028_1267 breakeven_now_linear={be_lin:.4%} breakeven_1028={OLD_BE:.4%} diff_pp={(be_lin-OLD_BE)*100:+.4f}")
    # random-elig control at tiers
    for cost in TIERS:
        eqs = []; ntrs = []
        for sd in SEEDS:
            eq, tr = eng.run_cold(p, a, b, cost, sd, rand=True); eqs.append(eq); ntrs.append(len(tr))
        eqs = np.array(eqs); tm,t10,t90,_,_ = q(eqs[:,-1]); dm,_,_,_,_ = q([mdd(e) for e in eqs])
        print(f"RAND1267 elig cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
              f"seg21-23={q(period_factor(eqs,ret_yrs,ret_yrs<=2023))[0]:.4f} seg24-26={q(period_factor(eqs,ret_yrs,ret_yrs>=2024))[0]:.4f} "
              + " ".join(f"yr{y}={q(period_factor(eqs,ret_yrs,ret_yrs==y))[0]:.4f}" for y in range(2021,2027))
              + f" ntr_med={np.median(ntrs):.1f}")
    print("TRIALS1267 trials=3 cells (total cost 0.3/0.5/1%, 0.5=frozen anchor; 0.25% anchor-reproduction only, not a tier); descriptive cost sensitivity, no tier selected, frozen cost assumption not changed; breakeven is interpolation between backtested tiers, not a backtested tier; multiple comparisons across 3 tiers x segments/years NOT corrected; historical ~15000 param-set selection bias not eliminated")
    print("NOTE1267 same-sample descriptive; pseudo-OOS rolling only, true OOS unverified; 2026 to 12-11 incomplete, 12-09..11 placeholder unverified; delisted final-crash completeness, dividend adjustment unverified; REAL slippage unverified - close-fill assumption, cost is a flat roundtrip deduction at exit, intraday impact/auction fill not modelled; seed pairing exact across costs (identical entries asserted). Paper only, no orders, no candidate.")
    print("DONE1267")

if __name__ == "__main__":
    main()
