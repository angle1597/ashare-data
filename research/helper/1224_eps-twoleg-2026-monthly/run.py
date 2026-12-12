#!/usr/bin/env python3
"""1224 eps two-leg 2026 monthly composition. Descriptive, trials=1, 0 new params.
1215 worst-5 months: 3 fall in 2026 (2026-10/06/07); this item lays out every
2026 month (Jan..Dec-11 partial) by leg: monthly factor, log, exact drift-
weighted leg contribution + share of monthly move, cumulative-from-2025-12-31
curves per leg vs combo vs EW vs random two-leg. Legs frozen as 1203/1215:
eps-cold (1132 maskA & PIT epsTTM>0, 8 slots hold10 lag1 close, gate t-1) +
panic (LD>=50, 3 slots hold10 t+1 close); sleeve 1/2 each, monthly rebalance
prior close, drift, tau*c. 30 paired seeds, panic deterministic. Panel 942 ext
to 2026-12-11. Monthly factor = prod daily rets dated in month; 0.5% main,
0.25/1% tiers attached. Exact leg contribution asserted sum+cost == factor-1
per seed, monthly (rel month-start) and cumulative 2026 (rel 2026-start).
Share = exact/(two-1) per seed then median (unstable near zero move).
Anchors asserted: two 2.5198/2.1780/1.6293, epscold 2.3912/1.9868/1.3652,
panic 2.4369/2.2082/1.8118, random two 0.5% 1.1660. Paper only. Offline."""
import os, sys, hashlib, warnings, importlib.util
from collections import defaultdict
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

def combine_attr_k(leg_rets, dates, rebal_cost):
    R = leg_rets.T; k = R.shape[1]; months = [d[:7] for d in dates]
    w = np.full(k, 1.0/k); val = 1.0; eq = [1.0]; turns = []
    contrib = np.zeros((k, len(R))); cost_term = np.zeros(len(R))
    for t in range(len(R)):
        if months[t+1] != months[t]:
            target = np.full(k, 1.0/k)
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            cost_term[t] = -turn * rebal_cost * val
            val *= (1 - turn * rebal_cost)
        r = float(w @ R[t]); contrib[:, t] = val * w * R[t]
        val *= (1 + r); eq.append(val); w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns, contrib, cost_term

def month_factors(eqs, months_arr, months):
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    return {m: np.prod(1 + rets[:, months_arr == m], axis=1) for m in months}

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1224 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    months_arr = np.array([x[:7] for x in ret_dates])
    months = sorted(set(months_arr))
    print(f"WINDOW1224 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} nmonths={len(months)} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"panic_days_in_window={int((p.nDN[a:b]>=50).sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1224 eps-two=epscold(1132)+panic sleeve1/2 monthly rebalance prior close drift tau*c; "
          "monthly factor=prod daily rets in month, 2026 monthly composition, 0.5% main tiers attached; exact leg contrib="
          "drift-weighted daily attribution+cost separate asserted; share=exact/(two-1) per seed median; "
          "cum rel to 2025-12-31 close; trials=1 descriptive 0 new params")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1224 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1224 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1224 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1224 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)
    ew_m = month_factors(ew[None, :], months_arr, months)

    exp_two = {0.0025: 2.5198, 0.005: 2.1780, 0.01: 1.6293}
    exp_leg = {0.0025: dict(epscold=2.3912, panic=2.4369),
               0.005: dict(epscold=1.9868, panic=2.2082),
               0.01: dict(epscold=1.3652, panic=1.8118)}
    store = {}
    for cost in eng.COSTS:
        curves, trades = {}, {}
        for leg in ("epscold", "panic"):
            p.maskA = mask_eps if leg == "epscold" else mask_orig
            seeds = range(30) if leg == "epscold" else [0]
            eqs, trs = [], []
            for sd in seeds:
                if leg == "panic": eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
                else: eq, tr = eng.run_cold(p, a, b, cost, sd)
                eqs.append(eq); trs.append(tr)
            curves[leg] = np.array(eqs); trades[leg] = trs
            tm = med(curves[leg][:, -1])
            assert abs(tm - exp_leg[cost][leg]) < 5e-5, (leg, cost, tm)
            print(f"LEG1224 {leg} cost={cost:.3%} term_med={tm:.4f} expected={exp_leg[cost][leg]:.4f} "
                  f"term_p10={pct(curves[leg][:,-1],10):.4f} term_p90={pct(curves[leg][:,-1],90):.4f} "
                  f"mdd_med={med([eng.mdd(e) for e in curves[leg]]):.4f} "
                  f"ntr_seed0={len(trs[0])} ntr_med={np.median([len(t) for t in trs]):.1f} nseeds={len(eqs)}")
        p.maskA = mask_orig
        two, turns_all, contribs, cost_terms = [], [], [], []
        for sd in range(30):
            lr = np.array([curves["epscold"][sd][1:]/curves["epscold"][sd][:-1]-1,
                           curves["panic"][0][1:]/curves["panic"][0][:-1]-1])
            eq, tn, ct, cst = combine_attr_k(lr, dates, cost)
            two.append(eq); turns_all += tn; contribs.append(ct); cost_terms.append(cst)
        curves["two"] = np.array(two)
        tm = med(curves["two"][:, -1])
        assert abs(tm - exp_two[cost]) < 5e-5, (cost, tm)
        print(f"COMBO1224 eps-two cost={cost:.3%} term_med={tm:.4f} expected={exp_two[cost]:.4f} "
              f"term_p10={pct(curves['two'][:,-1],10):.4f} term_p90={pct(curves['two'][:,-1],90):.4f} "
              f"mdd_med={med([eng.mdd(e) for e in curves['two']]):.4f} "
              f"turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} "
              f"seeds_ge2={int((curves['two'][:,-1]>=2).sum())}/30")
        store[cost] = (curves, trades, np.array(contribs), np.array(cost_terms))
    print("ASSERT1224 anchors two 2.5198/2.1780/1.6293 epscold 2.3912/1.9868/1.3652 panic 2.4369/2.2082/1.8118 all match 4dp")

    # 0.5% summarize for P2 (seg/yearly/weekly t/rolling)
    curves, trades, contribs, cost_terms = store[0.005]
    for name in ("two", "epscold", "panic"):
        eqs = np.repeat(curves[name], 30, axis=0) if name == "panic" else curves[name]
        eng.summarize(f"{name} cost=0.500%", eqs, dates, ret_yrs, ew_w)

    # monthly factors all tiers
    mf = {}
    for cost in eng.COSTS:
        cv = store[cost][0]
        mf[cost] = {name: month_factors(np.repeat(cv[name], 30, axis=0) if name == "panic" else cv[name],
                                        months_arr, months)
                    for name in ("two", "epscold", "panic")}
    rank05 = sorted(months, key=lambda m: med(mf[0.005]["two"][m]))
    print(f"RANK1224 nmonths={len(months)} neg_months_med={sum(med(mf[0.005]['two'][m])<1 for m in months)} "
          f"worst10=" + " ".join(f"{m}:{med(mf[0.005]['two'][m]):.4f}" for m in rank05[:10]) +
          f" best5=" + " ".join(f"{m}:{med(mf[0.005]['two'][m]):.4f}" for m in rank05[-5:][::-1]))
    logs_all = {m: float(np.log(med(mf[0.005]["two"][m]))) for m in months}
    neg_log_all = sum(v for v in logs_all.values() if v < 0)
    print(f"SHARE1224 worst5_log_sum={sum(logs_all[m] for m in rank05[:5]):.4f} neg_log_sum_all={neg_log_all:.4f} "
          f"worst5_share_of_neg_log={sum(logs_all[m] for m in rank05[:5])/neg_log_all:.4f} "
          f"worst5_in_2026={sum(m.startswith('2026') for m in rank05[:5])}/5 months_in_2026=" +
          ",".join(m for m in rank05[:5] if m.startswith('2026')))

    # random two-leg control 0.5% (1203 verbatim)
    p.maskA = mask_orig; rlegs = {}
    eqs = []
    for sd in range(30):
        eq, _ = eng.run_cold(p, a, b, 0.005, sd, rand=True); eqs.append(eq)
    rlegs["cold"] = np.array(eqs); eqs = []
    for sd in range(30):
        eq, _, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True); eqs.append(eq)
    rlegs["panic"] = np.array(eqs); reqs, rturns = [], []
    for sd in range(30):
        lr = np.array([rlegs["cold"][sd][1:]/rlegs["cold"][sd][:-1]-1,
                       rlegs["panic"][sd][1:]/rlegs["panic"][sd][:-1]-1])
        eq, tn, _, _ = combine_attr_k(lr, dates, 0.005); reqs.append(eq); rturns += tn
    req = np.array(reqs)
    assert abs(med(req[:, -1]) - 1.1660) < 5e-5, med(req[:, -1])
    rmf = month_factors(req, months_arr, months)
    print(f"RAND1224 rand-two cost=0.500% term_med={med(req[:,-1]):.4f} p10={pct(req[:,-1],10):.4f} "
          f"p90={pct(req[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in req]):.4f} turn_mean={np.mean(rturns):.4f} "
          f"worst_month_med_of_medians={min(months, key=lambda m: med(rmf[m]))}:{min(med(rmf[m]) for m in months):.4f} anchor1203=1.1660")
    for mo in ["2026-06","2026-07","2026-10"]:
        print(f"RANDMONTH1224 month={mo} rand_two_med={med(rmf[mo]):.4f} rand_p10={pct(rmf[mo],10):.4f} rand_p90={pct(rmf[mo],90):.4f}")
    eng.summarize("rand-two-leg cost=0.500%", req, dates, ret_yrs, ew_w)

    # ---- 2026 monthly composition (0.5% main, tiers attached) ----
    rmf = month_factors(req, months_arr, months)
    m26 = [m for m in months if m.startswith("2026-")]
    idx26 = [t for t, x in enumerate(ret_dates) if x.startswith("2026-")]
    v_start = curves["two"][:, idx26[0]]          # equity at 2025-12-31 close, per seed
    v_start_eps = curves["epscold"][:, idx26[0]]
    v_start_pan = float(curves["panic"][0, idx26[0]])
    ew_start = float(ew[idx26[0]])
    rand_start = req[:, idx26[0]]
    rows = []
    cum_exact = np.zeros((30, 2)); cum_cost = np.zeros(30)
    for mo in m26:
        idx = [t for t, x in enumerate(ret_dates) if x[:7] == mo]
        m_start = a + idx[0] + 1; m_end = a + idx[-1] + 1
        v0 = curves["two"][:, idx[0]]
        exact = contribs[:, :, idx].sum(axis=2) / v0[:, None]      # rel to month-start equity
        cst = cost_terms[:, idx].sum(axis=1) / v0
        assert np.max(np.abs(exact.sum(1) + cst - (mf[0.005]["two"][mo] - 1))) < 1e-9
        exact26 = contribs[:, :, idx].sum(axis=2) / v_start[:, None]  # rel to 2026-start equity
        cst26 = cost_terms[:, idx].sum(axis=1) / v_start
        cum_exact += exact26; cum_cost += cst26
        two = mf[0.005]["two"][mo]; epsm = mf[0.005]["epscold"][mo]; pan = mf[0.005]["panic"][mo][0]
        cum_two = curves["two"][:, idx[-1] + 1] / v_start
        cum_eps = curves["epscold"][:, idx[-1] + 1] / v_start_eps
        cum_pan = float(curves["panic"][0, idx[-1] + 1]) / v_start_pan
        cum_ew = float(ew[idx[-1] + 1]) / ew_start
        cum_rand = req[:, idx[-1] + 1] / rand_start
        assert np.max(np.abs(cum_exact.sum(1) + cum_cost - (cum_two - 1))) < 1e-9
        ov_eps = med([sum(tr[0] <= m_end and tr[1] >= m_start for tr in trades["epscold"][sd]) for sd in range(30)])
        ov_pan = sum(tr[0] <= m_end and tr[1] >= m_start for tr in trades["panic"][0])
        ent_eps = med([sum(m_start <= tr[0] <= m_end for tr in trades["epscold"][sd]) for sd in range(30)])
        ent_pan = sum(m_start <= tr[0] <= m_end for tr in trades["panic"][0])
        r = dict(month=mo, ndays=len(idx), d0=p.days[m_start], d1=p.days[m_end],
            two_med=med(two), two_p10=pct(two,10), two_p90=pct(two,90), two_mean=float(np.mean(two)),
            seeds_neg=int((two<1).sum()), eps_med=med(epsm), eps_p10=pct(epsm,10), eps_p90=pct(epsm,90),
            eps_seeds_neg=int((epsm<1).sum()), panic=float(pan), ew=float(ew_m[mo][0]),
            rand_med=med(rmf[mo]), rand_p10=pct(rmf[mo],10), rand_p90=pct(rmf[mo],90),
            log_two=float(np.log(med(two))), log_eps=float(np.log(med(epsm))), log_panic=float(np.log(pan)),
            log_ew=float(np.log(ew_m[mo][0])), log_rand=float(np.log(med(rmf[mo]))),
            exact_eps=med(exact[:,0]), exact_panic=med(exact[:,1]), cost=med(cst),
            share_eps=med(exact[:,0]/(two-1)), share_panic=med(exact[:,1]/(two-1)),
            trig=int((p.nDN[m_start:m_end+1]>=50).sum()), ov_eps=ov_eps, ov_pan=ov_pan,
            ent_eps=ent_eps, ent_pan=ent_pan,
            two025=med(mf[0.0025]["two"][mo]), eps025=med(mf[0.0025]["epscold"][mo]), pan025=float(mf[0.0025]["panic"][mo][0]),
            two100=med(mf[0.01]["two"][mo]), eps100=med(mf[0.01]["epscold"][mo]), pan100=float(mf[0.01]["panic"][mo][0]),
            cum_two=med(cum_two), cum_two_p10=pct(cum_two,10), cum_two_p90=pct(cum_two,90),
            cum_eps=med(cum_eps), cum_panic=cum_pan, cum_ew=cum_ew, cum_rand=med(cum_rand),
            cum_log_two=float(np.log(med(cum_two))), cum_log_eps=float(np.log(med(cum_eps))),
            cum_log_panic=float(np.log(cum_pan)), cum_log_ew=float(np.log(cum_ew)),
            cum_exact_eps=med(cum_exact[:,0]), cum_exact_panic=med(cum_exact[:,1]), cum_cost=med(cum_cost),
            cum_share_eps=med(cum_exact[:,0]/(cum_two-1)), cum_share_panic=med(cum_exact[:,1]/(cum_two-1)))
        rows.append(r)
        print(f"MONTH1224 month={mo} ndays={r['ndays']} {r['d0']}..{r['d1']} "
              f"two_med={r['two_med']:.4f} two_p10={r['two_p10']:.4f} two_p90={r['two_p90']:.4f} two_mean={r['two_mean']:.4f} seeds_neg={r['seeds_neg']}/30 "
              f"epscold_med={r['eps_med']:.4f} epscold_p10={r['eps_p10']:.4f} epscold_p90={r['eps_p90']:.4f} epscold_seeds_neg={r['eps_seeds_neg']}/30 "
              f"panic={r['panic']:.4f} ew={r['ew']:.4f} rand_two_med={r['rand_med']:.4f} rand_p10={r['rand_p10']:.4f} rand_p90={r['rand_p90']:.4f} "
              f"log_two={r['log_two']:.4f} log_epscold={r['log_eps']:.4f} log_panic={r['log_panic']:.4f} log_ew={r['log_ew']:.4f} log_rand={r['log_rand']:.4f} "
              f"exact_epscold_med={r['exact_eps']:.4f} exact_panic_med={r['exact_panic']:.4f} cost_med={r['cost']:.4f} "
              f"share_epscold_of_move_med={r['share_eps']:.4f} share_panic_of_move_med={r['share_panic']:.4f} "
              f"panic_trigger_days={r['trig']} overlap_epscold_med={r['ov_eps']:.1f} overlap_panic={r['ov_pan']} "
              f"entered_epscold_med={r['ent_eps']:.1f} entered_panic={r['ent_pan']} "
              f"tier025_two={r['two025']:.4f} tier025_epscold={r['eps025']:.4f} tier025_panic={r['pan025']:.4f} "
              f"tier100_two={r['two100']:.4f} tier100_epscold={r['eps100']:.4f} tier100_panic={r['pan100']:.4f}")
        print(f"CUM1224 month={mo} cum_two_med={r['cum_two']:.4f} cum_two_p10={r['cum_two_p10']:.4f} cum_two_p90={r['cum_two_p90']:.4f} "
              f"cum_epscold_med={r['cum_eps']:.4f} cum_panic={r['cum_panic']:.4f} cum_ew={r['cum_ew']:.4f} cum_rand_med={r['cum_rand']:.4f} "
              f"cum_log_two={r['cum_log_two']:.4f} cum_log_epscold={r['cum_log_eps']:.4f} cum_log_panic={r['cum_log_panic']:.4f} cum_log_ew={r['cum_log_ew']:.4f} "
              f"cum_exact_epscold_med={r['cum_exact_eps']:.4f} cum_exact_panic_med={r['cum_exact_panic']:.4f} cum_cost_med={r['cum_cost']:.4f} "
              f"cum_share_epscold_med={r['cum_share_eps']:.4f} cum_share_panic_med={r['cum_share_panic']:.4f}")
    # 2026 year summary
    last = rows[-1]
    neg26 = [r for r in rows if r['two_med'] < 1]; pos26 = [r for r in rows if r['two_med'] >= 1]
    worst26 = sorted(rows, key=lambda r: r['two_med'])[:3]
    neg_log26 = sum(r['log_two'] for r in neg26); pos_log26 = sum(r['log_two'] for r in pos26)
    print(f"YEAR1224 yr=2026_to_2026-12-11 nmonths={len(rows)} neg_months_med={len(neg26)} pos_months_med={len(pos26)} "
          f"yr_two_med={last['cum_two']:.4f} yr_two_p10={last['cum_two_p10']:.4f} yr_two_p90={last['cum_two_p90']:.4f} "
          f"yr_epscold_med={last['cum_eps']:.4f} yr_panic={last['cum_panic']:.4f} yr_ew={last['cum_ew']:.4f} yr_rand_med={last['cum_rand']:.4f} "
          f"yr_log_two={last['cum_log_two']:.4f} yr_log_epscold={last['cum_log_eps']:.4f} yr_log_panic={last['cum_log_panic']:.4f} yr_log_ew={last['cum_log_ew']:.4f} "
          f"sum_monthly_log_two={sum(r['log_two'] for r in rows):.4f} prod_monthly_medians={float(np.exp(sum(r['log_two'] for r in rows))):.4f} "
          f"neg_log_sum={neg_log26:.4f} pos_log_sum={pos_log26:.4f} "
          f"worst3_2026=" + " ".join(f"{r['month']}:{r['two_med']:.4f}" for r in worst26) +
          f" worst3_log_sum={sum(r['log_two'] for r in worst26):.4f} worst3_share_of_2026_neg_log={sum(r['log_two'] for r in worst26)/neg_log26:.4f} "
          f"best_month_2026={max(rows, key=lambda r: r['two_med'])['month']}:{max(r['two_med'] for r in rows):.4f}")
    print(f"YEARATTR1224 exact_epscold_2026_med={last['cum_exact_eps']:.4f} exact_panic_2026_med={last['cum_exact_panic']:.4f} "
          f"cost_2026_med={last['cum_cost']:.4f} net_move_med={last['cum_two']-1:.4f} "
          f"share_epscold_of_net_med={last['cum_share_eps']:.4f} share_panic_of_net_med={last['cum_share_panic']:.4f} "
          f"epscold_neg_months={sum(r['eps_med']<1 for r in rows)} epscold_flat_months={sum(abs(r['eps_med']-1)<5e-5 for r in rows)} "
          f"panic_neg_months={sum(r['panic']<1 for r in rows)} panic_flat_months={sum(abs(r['panic']-1)<5e-5 for r in rows)} "
          f"both_legs_neg_months={sum(r['eps_med']<1 and r['panic']<1 for r in rows)} "
          f"eps_pos_panic_neg_months={sum(r['eps_med']>1 and r['panic']<1 for r in rows)} "
          f"eps_neg_panic_pos_months={sum(r['eps_med']<1 and r['panic']>1 for r in rows)} "
          f"panic_trigger_days_2026={sum(r['trig'] for r in rows)}")
    gross = {}
    for li, leg in enumerate(("epscold", "panic")):
        per_seed_month = []
        for mo in m26:
            idx = [t for t, x in enumerate(ret_dates) if x[:7] == mo]
            per_seed_month.append(contribs[:, li, :][:, idx].sum(axis=1) / v_start)
        M = np.array(per_seed_month)  # (12,30)
        gross[leg] = (med(np.where(M > 0, M, 0).sum(axis=0)), med(np.where(M < 0, M, 0).sum(axis=0)))
    print(f"GROSS1224 epscold_pos_months_exact_med={gross['epscold'][0]:.4f} epscold_neg_months_exact_med={gross['epscold'][1]:.4f} "
          f"panic_pos_months_exact_med={gross['panic'][0]:.4f} panic_neg_months_exact_med={gross['panic'][1]:.4f} "
          f"(rel to 2026-start equity, per-seed sum over months by sign then median)")
    cum_series = [r['cum_two'] for r in rows]
    print(f"CUMPATH1224 monthend_cum_two_med_max={max(cum_series):.4f} at={rows[int(np.argmax(cum_series))]['month']} "
          f"min={min(cum_series):.4f} at={rows[int(np.argmin(cum_series))]['month']} "
          f"cum_epscold_max={max(r['cum_eps'] for r in rows):.4f} at={rows[int(np.argmax([r['cum_eps'] for r in rows]))]['month']} "
          f"cum_panic_max={max(r['cum_panic'] for r in rows):.4f} at={rows[int(np.argmax([r['cum_panic'] for r in rows]))]['month']} "
          f"cum_panic_min={min(r['cum_panic'] for r in rows):.4f} at={rows[int(np.argmin([r['cum_panic'] for r in rows]))]['month']}")
    for cost in (0.0025, 0.01):
        cv = store[cost][0]
        yt = med(cv["two"][:, idx26[-1]+1] / cv["two"][:, idx26[0]])
        ye = med(cv["epscold"][:, idx26[-1]+1] / cv["epscold"][:, idx26[0]])
        yp = float(cv["panic"][0, idx26[-1]+1] / cv["panic"][0, idx26[0]])
        rk26 = sorted(m26, key=lambda m: med(mf[cost]["two"][m]))
        print(f"YEARTIER1224 cost={cost:.3%} yr2026_two_med={yt:.4f} yr2026_epscold_med={ye:.4f} yr2026_panic={yp:.4f} "
              f"worst3_2026=" + " ".join(f"{m}:{med(mf[cost]['two'][m]):.4f}" for m in rk26[:3]))
    csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "monthly2026.csv")
    pd.DataFrame(rows).to_csv(csv_path, index=False, float_format="%.6f")
    print(f"CSV1224 wrote {csv_path} rows={len(rows)}")


    print("TRIALS1224 trials=1; descriptive 2026 monthly composition only, 0 new parameters, 0 search, "
          "no rule/filter/weight change; eps filter frozen 1132, legs/rebalance inherited 945/949/955 via 981/1137/1203/1215, "
          "panel 942 ext; hist ~15000 param sets selection bias not removed; 2026 singled out ex post because 3 of worst-5 months fall in 2026 (1215)")
    print("NOTE1224 monthly factor=prod daily rets dated in month; 2026-12 partial to 12-11 (9 trading days); "
          "exact leg contrib=drift-weighted daily attribution rel to month-start (MONTH) or 2026-start (CUM/YEAR) equity, "
          "asserted sum+cost=factor-1 per seed; share=exact/(two-1) per seed then median, unstable when monthly move near zero "
          "and can exceed 1 or go negative when legs offset; medians not additive (prod of monthly medians != yr median); "
          "overlap/entered counted from closed trades only, positions still open at 2026-12-11 absent from trade list so 2026-12 counts understate (epscold factor 1.0091 yet overlap_med 0); "
          "panic deterministic; fin PIT pubDate<=signal (same-day intraday timing unverified); "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); delisted final-crash completeness, "
          "dividend adjustment, slippage beyond fixed cost, rebalance tau*c convention unverified; "
          "two sleeves conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1224")

if __name__ == "__main__":
    main()
