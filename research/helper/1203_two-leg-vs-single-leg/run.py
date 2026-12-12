#!/usr/bin/env python3
"""1203 eps two-leg vs single legs: risk/return, daily correlation, MDD.
Descriptive only, trials=1, zero new parameters, no search. Paper only.
Legs frozen: eps-cold (1132 maskA & PIT epsTTM>0, 8 slots hold10 lag1 close,
gate t-1) + panic (LD>=50, 3 slots hold10 t+1 close); two-leg sleeve 1/2 each,
monthly rebalance at prior close, intra-month drift, rebalance cost tau*c
(1137 combine_k). Single legs = same leg curves at full weight (no rebalance).
30 paired seeds (epscold seed s + panic deterministic). Costs 0.25/0.5/1%.
Panel 942 ext to 2026-12-11 (12-09..11 isST placeholder False, amt NaN,
unverified). Window 2021-01-04..2026-12-11.
Risk stats per seed then median/p10/p90 across seeds (panic deterministic,
1 run, repeated only for paired diffs). Daily rets = eq diff ratios dated
dates[1:]; ann vol = std(ddof=1)*sqrt(252); Sharpe rf=0 mean/std*sqrt(252);
Sortino downside dev over all days (min(r,0)); CAGR = term^(252/ndays_ret)-1;
Calmar = CAGR/|MDD| per seed. Corr = Pearson on daily simple rets (weekly =
W-FRI log rets), per seed vs panic/EW then median. Anchors asserted 4dp:
two-leg 2.5198/2.1780/1.6293, epscold 2.3912/1.9868/1.3652,
panic 0.5% 2.2082 (also 0.25/1% 2.4369/1.8118 from 1153), random two-leg
0.5% 1.1660. Requires pyarrow (/tmp/pylibs auto-added). Offline."""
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
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def combine_k(leg_rets, dates, rebal_cost):
    """1137/1153 verbatim."""
    R = leg_rets.T; k = R.shape[1]
    months = [d[:7] for d in dates]
    w = np.full(k, 1.0/k); val = 1.0; eq = [1.0]; turns = []
    for t in range(len(R)):
        if months[t+1] != months[t]:
            target = np.full(k, 1.0/k)
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            val *= (1 - turn * rebal_cost)
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns

def risk_stats(eqs, dates):
    """Per-seed risk stats -> dict of arrays."""
    eqs = np.asarray(eqs, float); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    n = rets.shape[1]
    out = {}
    out['term'] = eqs[:, -1]
    out['cagr'] = eqs[:, -1] ** (252.0 / n) - 1
    out['vol'] = rets.std(axis=1, ddof=1) * np.sqrt(252)
    out['sharpe'] = rets.mean(axis=1) / rets.std(axis=1, ddof=1) * np.sqrt(252)
    dd = np.sqrt((np.minimum(rets, 0) ** 2).mean(axis=1))
    out['sortino'] = rets.mean(axis=1) / dd * np.sqrt(252)
    out['mdd'] = np.array([eng.mdd(e) for e in eqs])
    out['calmar'] = out['cagr'] / np.abs(out['mdd'])
    out['hit'] = (rets > 0).mean(axis=1)
    out['worst_day'] = rets.min(axis=1)
    out['best_day'] = rets.max(axis=1)
    # MDD peak->trough length in trading days, and trough date index
    lens, troughs = [], []
    for e in eqs:
        pk = np.maximum.accumulate(e); ddn = e / pk - 1
        tr = int(np.argmin(ddn)); pk_i = int(np.argmax(e[:tr + 1])) if tr > 0 else 0
        lens.append(tr - pk_i); troughs.append(tr)
    out['mdd_len'] = np.array(lens, float); out['mdd_trough_idx'] = np.array(troughs, float)
    # monthly factors
    months = np.array([d[:7] for d in dates[1:]])
    mf = np.array([[np.prod(1 + rets[k, months == m]) for m in sorted(set(months))]
                   for k in range(len(eqs))])
    out['worst_month'] = mf.min(axis=1); out['best_month'] = mf.max(axis=1)
    out['neg_month_share'] = (mf < 1).mean(axis=1)
    return out

def corr_per_seed(eqs_a, eqs_b, dates, weekly=False, mask=None):
    """Pearson corr per seed (a seed k vs b seed k; b may be 1 row)."""
    def rets_of(eqs):
        if weekly:
            return np.array([eng.weekly_log(e, dates).values for e in eqs])
        return eqs[:, 1:] / eqs[:, :-1] - 1
    A, B = rets_of(np.asarray(eqs_a, float)), rets_of(np.asarray(eqs_b, float))
    if len(B) == 1:
        B = np.repeat(B, len(A), axis=0)
    if mask is not None and not weekly:
        A, B = A[:, mask], B[:, mask]
    return np.array([np.corrcoef(A[k], B[k])[0, 1] for k in range(len(A))])

def beta_per_seed(eqs, ew):
    R = eqs[:, 1:] / eqs[:, :-1] - 1; e = ew[1:] / ew[:-1] - 1
    return np.array([np.cov(R[k], e, ddof=1)[0, 1] / np.var(e, ddof=1)
                     for k in range(len(R))])

def paired_weekly_t(eqs_a, eqs_b, dates):
    ts = []
    for k in range(len(eqs_a)):
        lw = eng.weekly_log(eqs_a[k], dates)
        rw = eng.weekly_log(eqs_b[k if len(eqs_b) > 1 else 0], dates)
        df = pd.concat([lw, rw], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    return med(ts), pct(ts, 10), pct(ts, 90), len(d)

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1203 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1203 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"panic_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1203 eps-two=epscold(1132 maskA&PIT_epsTTM>0)+panic sleeve1/2 monthly rebalance "
          "prior close drift tau*c (1137); single legs same curves full weight; 30 paired seeds "
          "panic deterministic; risk per seed then median/p10/p90; daily Pearson corr simple rets, "
          "weekly W-FRI log; Sharpe/Sortino rf=0 ann252; trials=1 descriptive 0 new params")

    # eps PIT panel, verbatim 1153 construction
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1203 rows={len(fin)} codes={fin['code'].nunique()} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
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
    print(f"EPS1203 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1)
    n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1203 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} "
          f"signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1203 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)
    ew_risk = risk_stats(ew[None, :], dates)
    print("RISK1203 mainboardEW cost=na " + " ".join(
        f"{k}={v[0]:.4f}" for k, v in ew_risk.items() if k != 'mdd_trough_idx')
        + f" mdd_trough={dates[int(ew_risk['mdd_trough_idx'][0])]}")

    exp_two = {0.0025: 2.5198, 0.005: 2.1780, 0.01: 1.6293}
    exp_leg = {0.0025: dict(epscold=2.3912, panic=2.4369),
               0.005: dict(epscold=1.9868, panic=2.2082),
               0.01: dict(epscold=1.3652, panic=1.8118)}
    store = {}
    for cost in eng.COSTS:
        curves = {}
        for leg in ("epscold", "panic"):
            p.maskA = mask_eps if leg == "epscold" else mask_orig
            seeds = range(30) if leg == "epscold" else [0]
            eqs, ntr = [], []
            for sd in seeds:
                if leg == "panic":
                    eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
                else:
                    eq, tr = eng.run_cold(p, a, b, cost, sd)
                eqs.append(eq); ntr.append(len(tr))
            curves[leg] = np.array(eqs)
            tm = med(curves[leg][:, -1])
            assert abs(tm - exp_leg[cost][leg]) < 5e-5, (leg, cost, tm)
            print(f"LEG1203 {leg} cost={cost:.3%} term_med={tm:.4f} expected={exp_leg[cost][leg]:.4f} "
                  f"ntr_seed0={ntr[0]} ntr_med={np.median(ntr):.1f} nseeds={len(eqs)}")
        p.maskA = mask_orig
        two, turns_all = [], []
        for sd in range(30):
            lr = np.array([curves["epscold"][sd][1:]/curves["epscold"][sd][:-1]-1,
                           curves["panic"][0][1:]/curves["panic"][0][:-1]-1])
            eq, tn = combine_k(lr, dates, cost)
            two.append(eq); turns_all += tn
        curves["two"] = np.array(two)
        tm = med(curves["two"][:, -1])
        assert abs(tm - exp_two[cost]) < 5e-5, (cost, tm)
        print(f"COMBO1203 eps-two cost={cost:.3%} term_med={tm:.4f} expected={exp_two[cost]:.4f} "
              f"turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        store[cost] = curves

        # risk table per curve
        risks = {}
        for name in ("two", "epscold", "panic"):
            r = risk_stats(curves[name], dates); risks[name] = r
            parts = []
            for k in ("term", "cagr", "vol", "sharpe", "sortino", "mdd", "calmar",
                      "hit", "worst_day", "best_day", "mdd_len",
                      "worst_month", "best_month", "neg_month_share"):
                m_, l_, h_ = q(r[k])
                parts.append(f"{k}_med={m_:.4f} {k}_p10={l_:.4f} {k}_p90={h_:.4f}")
            print(f"RISK1203 {name} cost={cost:.3%} " + " ".join(parts)
                  + f" mdd_trough_med_date={dates[int(np.median(r['mdd_trough_idx']))]} "
                    f"seeds_ge2={int((r['term']>=2).sum())}/{len(r['term'])}")
        # diversification arithmetic (medians; paired where seedwise)
        vol_two, vol_e, vol_p = med(risks['two']['vol']), med(risks['epscold']['vol']), float(risks['panic']['vol'][0])
        mdd_two, mdd_e, mdd_p = med(risks['two']['mdd']), med(risks['epscold']['mdd']), float(risks['panic']['mdd'][0])
        print(f"DIV1203 cost={cost:.3%} vol_two={vol_two:.4f} vol_eps={vol_e:.4f} vol_panic={vol_p:.4f} "
              f"avg_leg_vol={(vol_e+vol_p)/2:.4f} vol_two_over_avg={vol_two/((vol_e+vol_p)/2):.4f} "
              f"vol_two_over_minleg={vol_two/min(vol_e,vol_p):.4f} "
              f"mdd_two={mdd_two:.4f} mdd_eps={mdd_e:.4f} mdd_panic={mdd_p:.4f} "
              f"mdd_two_minus_worseleg={mdd_two-min(mdd_e,mdd_p):+.4f} "
              f"mdd_two_minus_betterleg={mdd_two-max(mdd_e,mdd_p):+.4f} "
              f"term_two={med(risks['two']['term']):.4f} term_eps={med(risks['epscold']['term']):.4f} "
              f"term_panic={float(risks['panic']['term'][0]):.4f} "
              f"geomean_leg_terms={np.sqrt(med(risks['epscold']['term'])*float(risks['panic']['term'][0])):.4f} "
              f"sharpe_two={med(risks['two']['sharpe']):.4f} sharpe_eps={med(risks['epscold']['sharpe']):.4f} "
              f"sharpe_panic={float(risks['panic']['sharpe'][0]):.4f} "
              f"calmar_two={med(risks['two']['calmar']):.4f} calmar_eps={med(risks['epscold']['calmar']):.4f} "
              f"calmar_panic={float(risks['panic']['calmar'][0]):.4f}")
        # correlations
        ew_ret = ew[1:] / ew[:-1] - 1
        for nm, A, B in (("eps_vs_panic", curves["epscold"], curves["panic"]),
                         ("two_vs_eps", curves["two"], curves["epscold"]),
                         ("two_vs_panic", curves["two"], curves["panic"]),
                         ("two_vs_EW", curves["two"], ew[None, :]),
                         ("eps_vs_EW", curves["epscold"], ew[None, :]),
                         ("panic_vs_EW", curves["panic"], ew[None, :])):
            cd = corr_per_seed(A, B, dates); cw = corr_per_seed(A, B, dates, weekly=True)
            c1 = corr_per_seed(A, B, dates, mask=ret_yrs <= 2023)
            c2 = corr_per_seed(A, B, dates, mask=ret_yrs >= 2024)
            cdn = corr_per_seed(A, B, dates, mask=ew_ret < 0)
            cup = corr_per_seed(A, B, dates, mask=ew_ret >= 0)
            print(f"CORR1203 {nm} cost={cost:.3%} daily_med={med(cd):.4f} daily_p10={pct(cd,10):.4f} "
                  f"daily_p90={pct(cd,90):.4f} weekly_med={med(cw):.4f} seg21_23_med={med(c1):.4f} "
                  f"seg24_26_med={med(c2):.4f} EWdown_days_med={med(cdn):.4f} EWup_days_med={med(cup):.4f} "
                  f"n_EWdown={int((ew_ret<0).sum())} n_EWup={int((ew_ret>=0).sum())}")
        for name in ("two", "epscold", "panic"):
            bt = beta_per_seed(curves[name], ew)
            print(f"BETA1203 {name} cost={cost:.3%} beta_vs_EW_med={med(bt):.4f} "
                  f"beta_p10={pct(bt,10):.4f} beta_p90={pct(bt,90):.4f}")
        # paired diffs two vs each single
        for leg in ("epscold", "panic"):
            leg30 = np.repeat(curves[leg], 30, axis=0) if leg == "panic" else curves[leg]
            ratio = curves["two"][:, -1] / leg30[:, -1]
            mdd_diff = np.array([eng.mdd(e) for e in curves["two"]]) - \
                       np.array([eng.mdd(e) for e in leg30])
            tm_, t10_, t90_, nw_ = paired_weekly_t(curves["two"], leg30, dates)
            print(f"PAIR1203 two_vs_{leg} cost={cost:.3%} term_ratio_med={med(ratio):.4f} "
                  f"ratio_p10={pct(ratio,10):.4f} ratio_p90={pct(ratio,90):.4f} "
                  f"seeds_two_ge={int((ratio>=1).sum())}/30 "
                  f"mdd_diff_med={med(mdd_diff):+.4f} mdd_diff_p10={pct(mdd_diff,10):+.4f} "
                  f"mdd_diff_p90={pct(mdd_diff,90):+.4f} seeds_mdd_shallower={int((mdd_diff>0).sum())}/30 "
                  f"weekly_logdiff_t_med={tm_:.2f} t_p10={t10_:.2f} t_p90={t90_:.2f} nweeks={nw_}")
    print("ASSERT1203 two-leg 0.25/0.5/1% = 2.5198/2.1780/1.6293, epscold = 2.3912/1.9868/1.3652, "
          "panic = 2.4369/2.2082/1.8118: all match (4dp)")

    # 0.5% detail: summarize (yearly/seg/weekly t/rolling) + yearly corr
    curves = store[0.005]
    for name in ("two", "epscold", "panic"):
        eqs = np.repeat(curves[name], 30, axis=0) if name == "panic" else curves[name]
        eng.summarize(f"{name} cost=0.500%", eqs, dates, ret_yrs, ew_w)
    for y in range(2021, 2027):
        cd = corr_per_seed(curves["epscold"], curves["panic"], dates, mask=ret_yrs == y)
        print(f"CORRYR1203 eps_vs_panic yr={y} daily_med={med(cd):.4f} p10={pct(cd,10):.4f} "
              f"p90={pct(cd,90):.4f} ndays={int((ret_yrs==y).sum())} (0.5%)")
    # exposure/idle: share of days leg eq flat (no position MTM change is approx;
    # exact flat = daily ret 0) descriptive
    for name in ("two", "epscold", "panic"):
        eqs = curves[name]; rets = eqs[:, 1:] / eqs[:, :-1] - 1
        print(f"FLAT1203 {name} cost=0.500% zero_ret_day_share_med={med((rets==0).mean(axis=1)):.4f} "
              f"pos_day_share_med={med((rets>0).mean(axis=1)):.4f} neg_day_share_med={med((rets<0).mean(axis=1)):.4f}")

    # random two-leg control 0.5% (1134/1137 verbatim pools, no eps mask)
    p.maskA = mask_orig
    rlegs = {}
    eqs = []
    for sd in range(30):
        eq, _ = eng.run_cold(p, a, b, 0.005, sd, rand=True); eqs.append(eq)
    rlegs["cold"] = np.array(eqs)
    eqs = []
    for sd in range(30):
        eq, _, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True); eqs.append(eq)
    rlegs["panic"] = np.array(eqs)
    reqs, rturns = [], []
    for sd in range(30):
        lr = np.array([rlegs["cold"][sd][1:]/rlegs["cold"][sd][:-1]-1,
                       rlegs["panic"][sd][1:]/rlegs["panic"][sd][:-1]-1])
        eq, tn = combine_k(lr, dates, 0.005); reqs.append(eq); rturns += tn
    req = np.array(reqs)
    assert abs(med(req[:, -1]) - 1.1660) < 5e-5, med(req[:, -1])
    rr = risk_stats(req, dates)
    print(f"RAND1203 rand-two-leg cost=0.500% term_med={med(req[:,-1]):.4f} p10={pct(req[:,-1],10):.4f} "
          f"p90={pct(req[:,-1],90):.4f} mdd_med={med(rr['mdd']):.4f} vol_med={med(rr['vol']):.4f} "
          f"sharpe_med={med(rr['sharpe']):.4f} turn_mean={np.mean(rturns):.4f} anchor1134=1.1660")
    eng.summarize("rand-two-leg cost=0.500%", req, dates, ret_yrs, ew_w)
    for name in ("two", "epscold"):
        tm_, t10_, t90_, nw_ = paired_weekly_t(curves[name], req, dates)
        print(f"RANDDIFF1203 {name}_vs_randtwo paired_seed_weekly_logdiff_t_med={tm_:.2f} "
              f"p10={t10_:.2f} p90={t90_:.2f} nweeks={nw_} "
              f"term_ratio_medfac={med(curves[name][:,-1])/med(req[:,-1]):.4f}")
    tm_, t10_, t90_, nw_ = paired_weekly_t(np.repeat(curves["panic"], 30, axis=0), req, dates)
    print(f"RANDDIFF1203 panic_vs_randtwo paired_seed_weekly_logdiff_t_med={tm_:.2f} "
          f"p10={t10_:.2f} p90={t90_:.2f} nweeks={nw_} "
          f"term_ratio_medfac={float(curves['panic'][0,-1])/med(req[:,-1]):.4f} (panic deterministic vs 30 rand seeds)")

    print("TRIALS1203 trials=1; descriptive two-leg vs single-leg risk/corr/MDD only, 0 new "
          "parameters, 0 search, no rule/filter/weight change; eps filter frozen 1132, legs/"
          "rebalance inherited 945/949/955 via 981/1137, panel 942 ext; hist ~15000 param sets "
          "selection bias not removed")
    print("NOTE1203 single-leg = same leg curve at full weight (capital fully in one sleeve; "
          "two-leg holds both sleeves 1/2, idle cash inside a leg stays idle in both); panic "
          "deterministic so its p10/p90 = point value and paired diffs share one panic path; "
          "corr includes joint idle/flat days (gate closed / no panic trigger) which mechanically "
          "raises correlation vs invested-days-only (unverified alternative); Sharpe/Sortino rf=0, "
          "daily rets autocorrelated via 10d holds so ann scaling descriptive; legs selected "
          "knowing 2021-2026: in-sample/pseudo-OOS, true OOS unverified; 2026 incomplete to "
          "2026-12-11, 2021 from 2021-01-04 base; fin PIT pubDate<=signal (same-day pub intraday "
          "timing unverified); 2026-12-09..11 isST placeholder False/amount NaN unverified (942); "
          "delisted final-crash completeness unverified; dividend adjustment unverified; slippage "
          "beyond fixed cost unverified; rebalance tau*c combined convention unverified; random "
          "control inherits engine rand pools (unfiltered elig), not tradable; two sleeves "
          "conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1203")

if __name__ == "__main__":
    main()
