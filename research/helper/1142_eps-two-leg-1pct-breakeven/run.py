#!/usr/bin/env python3
"""1142 eps two-leg (eps-cold+panic, 1137) cost stress: 1% terminal +
breakeven interpolation, per-leg vs 1139/1128.

Descriptive only, trials=1 (one descriptive question; cost grid tiers are
measurement points, all reported, no best-tier picking, 0 new strategy
parameters, no rule change). Convention identical to 1137/1139: sleeve 1/2
eps-cold + 1/2 panic, monthly rebalance at prior close on first trading day
of month, drift intra-month, rebalance deduct tau*c, tau=0.5*sum|target-w|,
c=same cost tier. Eps-cold leg = 1132 frozen (maskA & PIT epsTTM>0, latest
pubDate<=signal day t-1, missing excluded), engine run_cold unchanged.
Orig cold leg + orig two-leg recomputed at every tier as 1139 control.
Legs frozen via engine ~/workspace/helper981/run.py. Panel
~/workspace/helper942 ext to 2026-12-11 (12-09..11 isST placeholder False,
amount/turnover NaN, unverified). Window 2021-01-04..2026-12-11.
30 paired seeds: cold-variant seed s + panic deterministic repeated.
Cost grid same as 1128/1139: 0.25/0.5/1/1.5/2/3% roundtrip. Breakeven
(term_med=1 and term_med=EW) by 1128 method: log-linear INTERPOLATION
between bracketing measured grid tiers only, NOT measured; beyond grid
UNVERIFIED, no extrapolation.
Anchors asserted (4dp, fail=stop): eps two-leg 0.25/0.5/1% term_med
2.5198/2.1780/1.6293 (1137); orig two-leg 2.5765/2.2019/1.6043 (1134/1139);
eps-cold leg 2.3912/1.9868/1.3652 (1132/1137); cold/panic legs 0.5%
1.9978/2.2082, 1% 1.3029/1.8118 (1134/1139); breakeven orig two-leg
1.7529% (1139), cold 1.3151% / panic 2.4857% (1128/1139); random two-leg
1% term_med 0.8145 (1139).
Random control at 1% only: engine rand=True cold+panic, same 1/2 rebalance
(same pools as 1139; eps mask not applied to random control).
Yearly/segment/weekly-t/rolling conventions = 1137/1139/eng.summarize.
Requires pyarrow (PYTHONPATH=/tmp/pylibs auto-added if present).
Offline, paper only, no orders."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, p): return float(np.percentile(np.asarray(v, float), p))

LEGS = ("epscold", "cold", "panic")
COSTS = [0.0025, 0.005, 0.01, 0.015, 0.02, 0.03]
YEARS = list(range(2021, 2027))

def combine_k(leg_rets, dates, rebal_cost):
    """Verbatim 1134/1137/1139 combine_k."""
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

def combine_seeds(legs, names, dates, cost):
    rows = {n: legs[n] if len(legs[n]) == 30 else np.repeat(legs[n], 30, axis=0)
            for n in names}
    eqs, turns = [], []
    for sd in range(30):
        lr = np.array([rows[n][sd][1:] / rows[n][sd][:-1] - 1 for n in names])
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
    """1137/1139 verbatim yearly decomposition."""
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
        print(f"YEAR1142 {name} year={y} ndays={len(idx)} first_ret={dates[idx[0]+1]} last={dates[idx[-1]+1]} "
              f"fac_med={med(fac):.4f} fac_p10={pct(fac,10):.4f} fac_p90={pct(fac,90):.4f} "
              f"mdd_inyear_med={med(mdds):.4f} mdd_p10={pct(mdds,10):.4f} mdd_p90={pct(mdds,90):.4f} "
              f"nweeks={nw} weekly_t_self_med={med(ts):.2f} vsEW_t_med={med(te):.2f} nseeds={len(eqs)}")
    prod = np.prod(np.array(fac_all), axis=0)
    assert np.allclose(prod, eqs[:, -1] / eqs[:, 0], rtol=1e-9), name
    print(f"YEARPROD1142 {name} prod_of_yearly_fac_medians={np.prod([out[y][0] for y in YEARS]):.4f} "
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
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1142 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1142 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1142 eps-two-leg=eps-cold(1132 maskA&PIT_epsTTM>0)+panic sleeve1/2 each; "
          "orig-two-leg=orig-cold+panic 1/2 (1139 control, recomputed every tier); "
          "monthly rebalance prior close first trading day, drift intra-month, net tau*c "
          "tau=0.5*sum|target-w| (1134/1137/1139); cost grid 0.25/0.5/1/1.5/2/3% roundtrip "
          "same tiers as 1128/1139, all reported; 30 paired seeds cold-variant s + panic "
          "deterministic; breakeven=1128 log-linear interp between bracketing tiers NOT "
          "measured, beyond grid UNVERIFIED no extrapolation; random control rand=True "
          "cold+panic 1% 30 paired seeds same 1/2 rebalance (1139 pools, no eps mask); "
          "yearly/segment/weekly/roll = 1137/1139/eng.summarize conventions")

    # eps PIT panel, verbatim 1132/1137 construction
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1142 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
          f"epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days)
    eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx:
            continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1142 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1)
    n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    loss = int((mask_orig[sl] & np.isfinite(eps[sl]) & (eps[sl] <= 0)).sum())
    miss = int((mask_orig[sl] & ~np.isfinite(eps[sl])).sum())
    print(f"POOL1142 to2026-12-11 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"loss_eps<=0={loss}={loss/n0:.4f} eps_missing={miss} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1142 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp_eps2 = {0.0025: 2.5198, 0.005: 2.1780, 0.01: 1.6293}   # 1137 eps two-leg
    exp_orig2 = {0.0025: 2.5765, 0.005: 2.2019, 0.01: 1.6043}  # 1134/1139 orig two-leg
    exp_epsleg = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}  # 1132/1137 eps-cold leg
    leg_exp = {0.005: {"cold": 1.9978, "panic": 2.2082},
               0.01: {"cold": 1.3029, "panic": 1.8118}}        # 1134/1139 legs
    be_exp = {"orig-two-leg": 0.017529, "cold": 0.013151, "panic": 0.024857}  # 1139/1128 term_med=1
    res = {}
    for cost in COSTS:
        legs, ntr0 = {}, {}
        for leg, mask in (("epscold", mask_eps), ("cold", mask_orig)):
            p.maskA = mask
            eqs = []
            for sd in range(30):
                eq, tr_ = eng.run_cold(p, a, b, cost, sd)
                eqs.append(eq)
                if sd == 0: ntr0[leg] = len(tr_)
            legs[leg] = np.array(eqs)
        p.maskA = mask_orig
        eq, tr_, _ = eng.run_panic(p, a, b, cost, 0)
        legs["panic"] = np.array([eq]); ntr0["panic"] = len(tr_)
        for leg in LEGS:
            tm, t10, t90 = eng.stats(legs[leg][:, -1])
            if leg == "epscold" and cost in exp_epsleg:
                assert abs(tm - exp_epsleg[cost]) < 5e-5, (leg, cost, tm)
            if cost in leg_exp and leg in leg_exp[cost]:
                assert abs(tm - leg_exp[cost][leg]) < 5e-5, (leg, cost, tm)
            print(f"LEG1142 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} "
                  f"nseeds={len(legs[leg])} share_gt1={float((legs[leg][:,-1]>1).mean()):.4f} "
                  f"share_gtEW={float((legs[leg][:,-1]>ew[-1]).mean()):.4f}")
        combos = {}
        for nm, names, exp in (("eps-two-leg", ("epscold", "panic"), exp_eps2),
                               ("orig-two-leg", ("cold", "panic"), exp_orig2)):
            eq2, turns2 = combine_seeds(legs, names, dates, cost)
            if cost in exp:
                assert abs(med(eq2[:, -1]) - exp[cost]) < 5e-5, (nm, cost, med(eq2[:, -1]))
            dm, d10, d90 = eng.stats([eng.mdd(e) for e in eq2])
            print(f"COMBO1142 {nm} cost={cost:.3%} term_med={med(eq2[:,-1]):.4f} p10={pct(eq2[:,-1],10):.4f} "
                  f"p90={pct(eq2[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                  f"turn_mean={np.mean(turns2):.4f} n_rebal_per_seed={len(turns2)//30} "
                  f"share_gt1={float((eq2[:,-1]>1).mean()):.4f} share_gtEW={float((eq2[:,-1]>ew[-1]).mean()):.4f}")
            eng.summarize(f"{nm} cost={cost:.3%}", eq2, dates, ret_yrs, ew_w)
            combos[nm] = dict(eq2=eq2, tm=med(eq2[:, -1]), t10=pct(eq2[:, -1], 10), dm=dm)
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
        print(f"CMP1142 cost={cost:.3%} eps_vs_orig-two-leg term_ratio_medfac="
              f"{combos['eps-two-leg']['tm']/combos['orig-two-leg']['tm']:.4f} "
              f"paired_seed_term_ratio_med={med(combos['eps-two-leg']['eq2'][:,-1]/combos['orig-two-leg']['eq2'][:,-1]):.4f} "
              f"seeds_eps_ge_orig={int((combos['eps-two-leg']['eq2'][:,-1]>=combos['orig-two-leg']['eq2'][:,-1]).sum())}/30 "
              f"mdd_diff_eps_minus_orig_med={combos['eps-two-leg']['dm']-combos['orig-two-leg']['dm']:.4f} "
              f"term_diff_medfac={combos['eps-two-leg']['tm']-combos['orig-two-leg']['tm']:+.4f}")
        res[cost] = dict(legs=legs, combos=combos,
                         leg_tm={l: eng.stats(legs[l][:, -1])[0] for l in LEGS},
                         leg_dm={l: eng.stats([eng.mdd(e) for e in legs[l]])[0] for l in LEGS})
    print("ASSERT1142 eps-two-leg term_med 0.25/0.5/1% = 2.5198/2.1780/1.6293 (1137), "
          "orig-two-leg = 2.5765/2.2019/1.6043 (1134/1139), epscold leg = 2.3912/1.9868/1.3652 "
          "(1132/1137), legs cold/panic 0.5% = 1.9978/2.2082, 1% = 1.3029/1.8118: all match (4dp)")

    r1 = res[0.01]; e1 = r1['combos']['eps-two-leg']; o1 = r1['combos']['orig-two-leg']
    print(f"AT1PCT1142 eps-two-leg term_med={e1['tm']:.4f} p10={e1['t10']:.4f} mdd_med={e1['dm']:.4f} "
          f"ew_term={ew[-1]:.4f} ew_mdd={eng.mdd(ew):.4f} eps_positive_med={e1['tm']>1} "
          f"eps_beats_EW_med={e1['tm']>ew[-1]} share_gt1={float((e1['eq2'][:,-1]>1).mean()):.4f} "
          f"share_gtEW={float((e1['eq2'][:,-1]>ew[-1]).mean()):.4f} "
          f"orig_two_leg_1pct_term_med={o1['tm']:.4f} ratio_eps_over_orig={e1['tm']/o1['tm']:.4f} "
          + " ".join(f"{l}_term_med={r1['leg_tm'][l]:.4f} {l}_mdd_med={r1['leg_dm'][l]:.4f}" for l in LEGS))
    tm_, t10_, t90_, nw_ = paired_weekly_t(e1['eq2'], o1['eq2'], dates)
    print(f"CMP1142 eps_vs_orig-two-leg paired_seed_weekly_logdiff_t_med={tm_:.2f} p10={t10_:.2f} p90={t90_:.2f} nweeks={nw_} (1%)")

    series = [("eps-two-leg", [res[c]['combos']['eps-two-leg']['tm'] for c in COSTS]),
              ("orig-two-leg", [res[c]['combos']['orig-two-leg']['tm'] for c in COSTS])] + \
             [(l, [res[c]['leg_tm'][l] for c in COSTS]) for l in LEGS]
    for name, vals in series:
        mono = all(vals[i] > vals[i + 1] for i in range(len(vals) - 1))
        print(f"MONO1142 {name} term_med_strictly_decreasing_in_cost={mono} vals=" +
              "/".join(f"{v:.4f}" for v in vals))
    for name, vals in series:
        for tgt_name, tgt in [("term_med=1", 1.0), ("term_med=EW", float(ew[-1]))]:
            c, kind = breakeven(COSTS, vals, tgt)
            cstr = f"{c:.4%}" if c is not None else "UNVERIFIED"
            extra = ""
            if name in be_exp and tgt_name == "term_med=1" and c is not None:
                assert abs(c - be_exp[name]) < 5e-7, (name, c, be_exp[name])
                extra = (f" vs1139_1128={be_exp[name]:.4%} diff_pp={(c-be_exp[name])*100:+.4f} "
                         f"match_4dp={abs(c-be_exp[name])<5e-7}")
            if name == "eps-two-leg" and tgt_name == "term_med=1" and c is not None:
                co, _ = breakeven(COSTS, dict(series)["orig-two-leg"], 1.0)
                extra = f" vs_orig_two_leg_breakeven={co:.4%} diff_pp={(c-co)*100:+.4f}"
            if name == "epscold" and tgt_name == "term_med=1" and c is not None:
                extra = f" vs_cold_breakeven=1.3151% diff_pp={(c-0.013151)*100:+.4f}"
            print(f"BREAKEVEN1142 {name} {tgt_name} target={tgt:.4f} breakeven_roundtrip_cost={cstr} kind={kind}{extra}")
    print("ASSERT1142 breakeven orig-two-leg=1.7529% (1139), cold=1.3151%, panic=2.4857% (1128/1139): all match (4dp)")
    c, kind = breakeven(COSTS, [res[x]['combos']['eps-two-leg']['t10'] for x in COSTS], 1.0)
    print(f"BREAKEVEN1142 eps-two-leg_p10 term_p10=1 target=1.0000 breakeven_roundtrip_cost={f'{c:.4%}' if c is not None else 'UNVERIFIED'} kind={kind}")
    for name, vals in series:
        slopes = [(np.log(vals[i+1]) - np.log(vals[i])) / ((COSTS[i+1]-COSTS[i])*100) * 0.1
                  for i in range(len(COSTS)-1)]
        print(f"SLOPE1142 {name} dln_term_med_per_+0.1pp_cost segments=" +
              "/".join(f"{s:.4f}" for s in slopes))

    # yearly at 1%
    legs = r1['legs']
    series_y = {"eps-two-leg": e1['eq2'], "orig-two-leg": o1['eq2'],
                "epscold": legs["epscold"], "cold": legs["cold"],
                "panic": np.repeat(legs["panic"], 30, axis=0), "ew": ew[None, :]}
    results = {name: yearly(name, eqs, dates, ret_yrs, ew_w)
               for name, eqs in series_y.items()}
    for y in YEARS:
        print(f"YEARCMP1142 year={y} eps_fac_med={results['eps-two-leg'][y][0]:.4f} "
              f"orig_fac_med={results['orig-two-leg'][y][0]:.4f} epscold_fac_med={results['epscold'][y][0]:.4f} "
              f"cold_fac_med={results['cold'][y][0]:.4f} panic_fac={results['panic'][y][0]:.4f} "
              f"ew_fac={results['ew'][y][0]:.4f} eps_ratio_vsEW={results['eps-two-leg'][y][0]/results['ew'][y][0]:.4f} "
              f"eps_ratio_vs_orig={results['eps-two-leg'][y][0]/results['orig-two-leg'][y][0]:.4f} "
              f"eps_mdd_inyear_med={results['eps-two-leg'][y][1]:.4f} "
              f"orig_mdd_inyear_med={results['orig-two-leg'][y][1]:.4f}")

    # random control two-leg at 1% (1139 pools: rand cold + rand panic, no eps mask)
    p.maskA = mask_orig
    rlegs, rntr0 = {}, {}
    eqs = []
    for sd in range(30):
        eq, tr_ = eng.run_cold(p, a, b, 0.01, sd, rand=True)
        eqs.append(eq)
        if sd == 0: rntr0["cold"] = len(tr_)
    rlegs["cold"] = np.array(eqs)
    eqs = []
    for sd in range(30):
        eq, tr_, _ = eng.run_panic(p, a, b, 0.01, sd, rand=True)
        eqs.append(eq)
        if sd == 0: rntr0["panic"] = len(tr_)
    rlegs["panic"] = np.array(eqs)
    for leg in ("cold", "panic"):
        tm, t10, t90 = eng.stats(rlegs[leg][:, -1])
        print(f"RANDLEG1142 {leg} cost=1.000% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={eng.stats([eng.mdd(e) for e in rlegs[leg]])[0]:.4f} ntr_seed0={rntr0[leg]} nseeds=30")
    req2, rturns = combine_seeds(rlegs, ("cold", "panic"), dates, 0.01)
    assert abs(med(req2[:, -1]) - 0.8145) < 5e-5, med(req2[:, -1])
    dm, d10, d90 = eng.stats([eng.mdd(e) for e in req2])
    print(f"RANDCOMBO1142 rand-two-leg cost=1.000% term_med={med(req2[:,-1]):.4f} p10={pct(req2[:,-1],10):.4f} "
          f"p90={pct(req2[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"turn_mean={np.mean(rturns):.4f} n_rebal_per_seed={len(rturns)//30} anchor1139=0.8145")
    eng.summarize("rand-two-leg cost=1.000%", req2, dates, ret_yrs, ew_w)
    tm_, t10_, t90_, nw_ = paired_weekly_t(e1['eq2'], req2, dates)
    print(f"RANDDIFF1142 eps_vs_randtwo paired_seed_weekly_logdiff_t_med={tm_:.2f} p10={t10_:.2f} p90={t90_:.2f} "
          f"nweeks={nw_} term_ratio_medfac={e1['tm']/med(req2[:,-1]):.4f}")
    yearly("rand-two-leg", req2, dates, ret_yrs, ew_w)

    print("TRIALS1142 trials=1; descriptive eps two-leg (eps-cold+panic 1/2, 1137) cost stress only: "
          "1% terminal/drawdown/yearly + breakeven interpolation + per-leg vs 1139/1128, cost grid "
          "tiers are measurement points all reported, 0 new parameters, 0 search, no rule change; "
          "eps filter frozen from 1132, legs/rebalance inherited 945/955 via 981, panel 942 ext, "
          "conventions = 1137/1139, breakeven method = 1128")
    print("NOTE1142 breakeven is log-linear interpolation between measured grid tiers NOT measured, "
          "beyond grid UNVERIFIED (no extrapolation); cost modelled uniform roundtrip on every leg "
          "trade + rebalance tau*c same tier, real slippage/impact unverified; eps filter motivated "
          "by 1125 audit of same sample and legs selected knowing 2021-2026 (hist ~15000 param "
          "sets): in-sample/pseudo-OOS, true OOS unverified; 2026 incomplete to 2026-12-11, 2021 "
          "from 2021-01-04 base; in-year MDD peak resets at year base; weekly t descriptive; median "
          "yearly factors need not multiply to terminal median (per-seed identity asserted); panic "
          "deterministic p10=p90; random control inherits engine rand pools (no eps mask), not "
          "tradable; fin PIT pubDate<=signal (same-day pub intraday timing unverified); eps missing "
          "excluded (pool missing counted above); 12-09..11 isST placeholder False/amount NaN "
          "unverified (942); delisted final-crash completeness unverified; dividend adjustment "
          "unverified; rebalance tau*c combined convention unverified; two sleeves simultaneously "
          "conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1142")

if __name__ == "__main__":
    main()
