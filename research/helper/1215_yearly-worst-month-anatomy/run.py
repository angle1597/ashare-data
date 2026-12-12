#!/usr/bin/env python3
"""1215 eps two-leg worst-5-month anatomy. Descriptive, trials=1, 0 new params.
Legs frozen as 1203: eps-cold (1132 maskA & PIT epsTTM>0, 8 slots hold10 lag1
close, gate t-1) + panic (LD>=50, 3 slots hold10 t+1 close); sleeve 1/2 each,
monthly rebalance prior close, drift, tau*c. 30 paired seeds, panic determ.
Panel 942 ext to 2026-12-11. Monthly factor = prod daily rets dated in month;
ranking by median across 30 seeds at 0.5% (main), 0.25/1% tiers attached.
Exact leg contribution: drift-weighted daily attribution + rebalance cost
separate, asserted sum+cost == combo factor-1 per seed (981 method, k=2).
Ticket anatomy: trades overlapping month, month MTM pnl / leg prior-close
equity (964/981 identity, asserted vs leg monthly factor); combo ticket
contrib approx = (1+rebal_cost_rel)/2 * leg contrib (drift ignored, approx).
epscold tickets differ by seed: aggregate by symbol across 30 seeds (sum of
leg contrib over seed-occurrences) + seed0 worst list; panic deterministic.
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
        print(f"MANIFEST1215 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    months_arr = np.array([x[:7] for x in ret_dates])
    months = sorted(set(months_arr))
    print(f"WINDOW1215 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} nmonths={len(months)} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"panic_days_in_window={int((p.nDN[a:b]>=50).sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1215 eps-two=epscold(1132)+panic sleeve1/2 monthly rebalance prior close drift tau*c; "
          "monthly factor=prod daily rets in month, rank by 30-seed median at 0.5%; exact leg contrib="
          "drift-weighted daily attribution+cost separate asserted; ticket month MTM pnl/leg prior-close eq "
          "asserted, combo ticket approx=(1+cost_rel)/2*leg; trials=1 descriptive 0 new params")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1215 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1215 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1215 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1215 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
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
            print(f"LEG1215 {leg} cost={cost:.3%} term_med={tm:.4f} expected={exp_leg[cost][leg]:.4f} "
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
        print(f"COMBO1215 eps-two cost={cost:.3%} term_med={tm:.4f} expected={exp_two[cost]:.4f} "
              f"term_p10={pct(curves['two'][:,-1],10):.4f} term_p90={pct(curves['two'][:,-1],90):.4f} "
              f"mdd_med={med([eng.mdd(e) for e in curves['two']]):.4f} "
              f"turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} "
              f"seeds_ge2={int((curves['two'][:,-1]>=2).sum())}/30")
        store[cost] = (curves, trades, np.array(contribs), np.array(cost_terms))
    print("ASSERT1215 anchors two 2.5198/2.1780/1.6293 epscold 2.3912/1.9868/1.3652 panic 2.4369/2.2082/1.8118 all match 4dp")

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
    worst5 = rank05[:5]
    print(f"RANK1215 nmonths={len(months)} neg_months_med={sum(med(mf[0.005]['two'][m])<1 for m in months)} "
          f"worst10=" + " ".join(f"{m}:{med(mf[0.005]['two'][m]):.4f}" for m in rank05[:10]) +
          f" best5=" + " ".join(f"{m}:{med(mf[0.005]['two'][m]):.4f}" for m in rank05[-5:][::-1]))
    logs = {m: float(np.log(med(mf[0.005]["two"][m]))) for m in months}
    neg_log = sum(v for v in logs.values() if v < 0); pos_log = sum(v for v in logs.values() if v > 0)
    print(f"SHARE1215 worst5_prod_of_medians={np.exp(sum(logs[m] for m in worst5)):.4f} "
          f"worst5_log_sum={sum(logs[m] for m in worst5):.4f} neg_log_sum_all={neg_log:.4f} "
          f"worst5_share_of_neg_log={sum(logs[m] for m in worst5)/neg_log:.4f} pos_log_sum={pos_log:.4f} "
          f"prod_all_monthly_medians={np.exp(sum(logs.values())):.4f} term_med={med(curves['two'][:,-1]):.4f}")
    for y in range(2021, 2027):
        ym = [m for m in months if m.startswith(str(y))]
        wm = min(ym, key=lambda m: med(mf[0.005]["two"][m]))
        print(f"YEARWORST1215 yr={y} worst_month={wm} two_med={med(mf[0.005]['two'][wm]):.4f} "
              f"two_p10={pct(mf[0.005]['two'][wm],10):.4f} two_p90={pct(mf[0.005]['two'][wm],90):.4f} "
              f"epscold_med={med(mf[0.005]['epscold'][wm]):.4f} panic={mf[0.005]['panic'][wm][0]:.4f} "
              f"ew={ew_m[wm][0]:.4f} rank_overall={rank05.index(wm)+1}/{len(months)} nmonths_yr={len(ym)}")
    for cost in (0.0025, 0.01):
        rk = sorted(months, key=lambda m: med(mf[cost]["two"][m]))
        print(f"RANKTIER1215 cost={cost:.3%} worst5=" + " ".join(f"{m}:{med(mf[cost]['two'][m]):.4f}" for m in rk[:5]) +
              f" overlap_with_0.5pct_worst5={len(set(rk[:5])&set(worst5))}/5")

    def trade_value(leg, tr, t, cost, at_exit=False):
        en, x, i, r, capb = tr[0], tr[1], tr[2], tr[3], tr[4]
        if at_exit: return capb * (1 + r - cost)
        if leg == "epscold": return capb * p.P[t, i] / p.P[en, i]
        return capb * p.Cf[t, i] / p.Cf[en, i]

    for rank_i, mo in enumerate(worst5, 1):
        idx = [t for t, x in enumerate(ret_dates) if x[:7] == mo]
        m_start = a + idx[0] + 1; m_end = a + idx[-1] + 1; prior = m_start - 1
        v0 = curves["two"][:, idx[0]]
        exact = contribs[:, :, idx].sum(axis=2) / v0[:, None]  # (30,2)
        cst = cost_terms[:, idx].sum(axis=1) / v0
        assert np.max(np.abs(exact.sum(1) + cst - (mf[0.005]["two"][mo] - 1))) < 1e-9
        two = mf[0.005]["two"][mo]
        print(f"WORST1215 rank={rank_i} month={mo} ndays={len(idx)} {p.days[m_start]}..{p.days[m_end]} "
              f"two_med={med(two):.4f} two_p10={pct(two,10):.4f} two_p90={pct(two,90):.4f} two_mean={np.mean(two):.4f} "
              f"seeds_neg={int((two<1).sum())}/30 epscold_med={med(mf[0.005]['epscold'][mo]):.4f} "
              f"epscold_p10={pct(mf[0.005]['epscold'][mo],10):.4f} epscold_p90={pct(mf[0.005]['epscold'][mo],90):.4f} "
              f"epscold_seeds_neg={int((mf[0.005]['epscold'][mo]<1).sum())}/30 panic={mf[0.005]['panic'][mo][0]:.4f} "
              f"ew={ew_m[mo][0]:.4f} panic_trigger_days_in_month={int((p.nDN[m_start:m_end+1]>=50).sum())} "
              f"exact_epscold_med={med(exact[:,0]):.4f} exact_epscold_mean={np.mean(exact[:,0]):.4f} "
              f"exact_panic_med={med(exact[:,1]):.4f} exact_panic_mean={np.mean(exact[:,1]):.4f} "
              f"cost_med={med(cst):.4f} approx_epscold_med={med((mf[0.005]['epscold'][mo]-1)/2):.4f} "
              f"approx_panic={(mf[0.005]['panic'][mo][0]-1)/2:.4f} "
              f"share_epscold_of_loss_med={med(exact[:,0]/(two-1)):.4f} share_panic_of_loss_med={med(exact[:,1]/(two-1)):.4f}")
        for cost in (0.0025, 0.01):
            print(f"TIER1215 rank={rank_i} month={mo} cost={cost:.3%} two_med={med(mf[cost]['two'][mo]):.4f} "
                  f"two_p10={pct(mf[cost]['two'][mo],10):.4f} two_p90={pct(mf[cost]['two'][mo],90):.4f} "
                  f"epscold_med={med(mf[cost]['epscold'][mo]):.4f} panic={mf[cost]['panic'][mo][0]:.4f} "
                  f"rank_at_tier={sorted(months, key=lambda m: med(mf[cost]['two'][m])).index(mo)+1}")
        # ticket anatomy per leg
        for li, leg in enumerate(("epscold", "panic")):
            nseeds = 30 if leg == "epscold" else 1
            rows, by_sym = [], defaultdict(list)
            for sd in range(nseeds):
                trs = trades[leg][sd]
                ov = [tr for tr in trs if tr[0] <= m_end and tr[1] >= m_start]
                leg_eq0 = float(curves[leg][sd, idx[0]]); leg_eq1 = float(curves[leg][sd, idx[-1]+1])
                pnls = []
                for tr in ov:
                    base = trade_value(leg, tr, prior, 0.005) if tr[0] < m_start else tr[4]
                    endv = trade_value(leg, tr, tr[1], 0.005, at_exit=True) if tr[1] <= m_end \
                        else trade_value(leg, tr, m_end, 0.005)
                    pnls.append((endv - base, tr))
                assert abs(sum(v for v, _ in pnls) - (leg_eq1 - leg_eq0)) < 1e-9, (mo, leg, sd)
                scale = (1 + (cst[sd] if leg == "epscold" else med(cst))) / 2 / leg_eq0
                ctr = sorted([(v/leg_eq0, v*scale, tr) for v, tr in pnls])
                for lc, cc, tr in ctr:
                    by_sym[p.syms[tr[2]]].append((lc, cc, sd, tr))
                rows.append(dict(nov=len(ov), nent=sum(m_start <= tr[0] <= m_end for tr in trs),
                    nexit=sum(m_start <= tr[1] <= m_end for tr in trs),
                    npos=sum(c[0] > 0 for c in ctr), nneg=sum(c[0] < 0 for c in ctr),
                    sumpos=sum(c[0] for c in ctr if c[0] > 0), sumneg=sum(c[0] for c in ctr if c[0] < 0),
                    worst=ctr[0] if ctr else (0.0, 0.0, None), best=ctr[-1] if ctr else (0.0, 0.0, None)))
            def m_(k): return med([r[k] for r in rows])
            print(f"TRADE1215 month={mo} leg={leg} nseeds={nseeds} overlap_med={m_('nov'):.1f} "
                  f"entered_med={m_('nent'):.1f} exited_med={m_('nexit'):.1f} pos_med={m_('npos'):.1f} neg_med={m_('nneg'):.1f} "
                  f"sum_pos_legcontrib_med={m_('sumpos'):.4f} sum_neg_legcontrib_med={m_('sumneg'):.4f} "
                  f"worst_ticket_legcontrib_med={med([r['worst'][0] for r in rows]):.4f} "
                  f"worst_ticket_comboapprox_med={med([r['worst'][1] for r in rows]):.4f} "
                  f"best_ticket_legcontrib_med={med([r['best'][0] for r in rows]):.4f}")
            agg = sorted(((sum(x[0] for x in v), len(v), sym, min(x[0] for x in v)) for sym, v in by_sym.items()))
            for ssum, cnt, sym, wmin in agg[:5]:
                if ssum >= 0: break
                print(f"LOSSSYM1215 month={mo} leg={leg} sym={sym} seed_occurrences={cnt} "
                      f"sum_legcontrib_across_seeds={ssum:.4f} mean_per_occurrence={ssum/cnt:.4f} worst_single={wmin:.4f}")
            r0 = rows[0]
            if r0['worst'][2] is not None:
                tr = r0['worst'][2]
                print(f"WORSTTICKET1215 month={mo} leg={leg} seed0 sym={p.syms[tr[2]]} entry={p.days[tr[0]]} "
                      f"exit={p.days[tr[1]]} full_trade_gross_r={tr[3]:.4f} month_legcontrib={r0['worst'][0]:.4f} "
                      f"month_comboapprox={r0['worst'][1]:.4f} seed0_overlap={r0['nov']}")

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
    print(f"RAND1215 rand-two cost=0.500% term_med={med(req[:,-1]):.4f} p10={pct(req[:,-1],10):.4f} "
          f"p90={pct(req[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in req]):.4f} turn_mean={np.mean(rturns):.4f} "
          f"worst_month_med_of_medians={min(months, key=lambda m: med(rmf[m]))}:{min(med(rmf[m]) for m in months):.4f} anchor1203=1.1660")
    for mo in worst5:
        print(f"RANDMONTH1215 month={mo} rand_two_med={med(rmf[mo]):.4f} rand_p10={pct(rmf[mo],10):.4f} rand_p90={pct(rmf[mo],90):.4f}")
    eng.summarize("rand-two-leg cost=0.500%", req, dates, ret_yrs, ew_w)

    print("TRIALS1215 trials=1; descriptive worst-5-month anatomy only, 0 new parameters, 0 search, "
          "no rule/filter/weight change; eps filter frozen 1132, legs/rebalance inherited 945/949/955 via 981/1137/1203, "
          "panel 942 ext; hist ~15000 param sets selection bias not removed; worst months selected ex post on same sample")
    print("NOTE1215 ranking by 30-seed median monthly factor (seedwise worst month may differ); medians not additive; "
          "ticket combo contrib is 1/2 approx ignoring intra-month drift (exact leg contrib asserted separately); "
          "epscold symbol sums aggregate across seeds (same symbol in many seeds), not a single portfolio; "
          "panic deterministic; 2021-01 partial month from 2021-01-04 base, 2026-12 partial to 12-11 (9 trading days), "
          "both ranked as months; fin PIT pubDate<=signal (same-day intraday timing unverified); "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); delisted final-crash completeness, "
          "dividend adjustment, slippage beyond fixed cost, rebalance tau*c convention unverified; "
          "two sleeves conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1215")

if __name__ == "__main__":
    main()
