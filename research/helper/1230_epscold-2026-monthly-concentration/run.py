#!/usr/bin/env python3
"""1230 eps-cold 2026 monthly trade-count / concentration. Descriptive, trials=1, 0 new params.
Frozen eps-cold as 1224/1132: maskA & PIT epsTTM>0 (pubDate<=signal t-1), 8 slots
hold10 lag1 close entry, gate t-1 (EW>MA20), 30 seeds random draw, panel 942 ext
to 2026-12-11. Monthly grouping = ENTRY month of CLOSED trades only
(engine run_cold trade tuple (ent_idx, exit_idx, code_idx, gross_r, entcap);
positions still open at 2026-12-11 are absent, so 2026-12 entries undercounted).
Per-trade net contribution (absolute equity P&L, start equity=1):
  contrib_i = entcap_i * (r_i - cost),  cost=0.5% main.
Per seed x entry-month: n_entry, distinct codes, n_pos=#(contrib>0),
pos_share=n_pos/n_entry (nan if n_entry=0),
top5_pos_share = sum of largest min(5,n_pos) POSITIVE contribs /
                 sum of ALL positive contribs that seed-month (nan if n_pos=0;
                 identically 1 when 1<=n_pos<=5, flagged via n_pos),
HHI_pos = sum (pos_i/pos_sum)^2 (nan if n_pos=0).
Cross-seed median/p10/p90 over defined seeds; n_defined reported.
Monthly factor = prod daily rets dated in month (0.5%); 2026 factor asserted
=1.1661 (1224) and full-period three-tier anchors 2.3912/1.9868/1.3652 asserted.
Entry-month contrib sums do NOT equal monthly factor-1 (timing/compounding/open
positions); asserted only: pos+neg=net, 0<=top5<=pos_sum, share in [0,1],
distinct<=n_entry, monthly n_entry sums to 2026-entry closed total per seed,
prod of monthly factors per seed = 2026 factor per seed. Paper only. Offline."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return float(np.median(v)) if len(v) else float('nan')
def pct(v, p):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return float(np.percentile(v, p)) if len(v) else float('nan')
def ndef(v): return int(np.isfinite(np.asarray(v, float)).sum())

def seed_month_stats(trades, p, cost, months26):
    """trades: list per seed. Returns dict month -> dict of per-seed arrays."""
    out = {}
    for mo in months26 + ["2026-ALL"]:
        rows = []
        for trs in trades:
            sel = [tr for tr in trs
                   if p.days[tr[0]].startswith("2026-")
                   and (mo == "2026-ALL" or p.days[tr[0]][:7] == mo)]
            contrib = np.array([tr[4] * (tr[3] - cost) for tr in sel], float)
            pos = np.sort(contrib[contrib > 0])[::-1]
            neg = contrib[contrib < 0]
            n = len(sel); npos = len(pos)
            top5 = float(pos[:5].sum()) if npos else float('nan')
            pos_sum = float(pos.sum()) if npos else 0.0
            share = top5 / pos_sum if npos else float('nan')
            hhi = float(((pos / pos_sum) ** 2).sum()) if npos else float('nan')
            # self-consistency asserts (per seed-month)
            assert len({tr[2] for tr in sel}) <= n
            assert abs((pos_sum + float(neg.sum())) - float(contrib.sum())) < 1e-12
            if npos:
                assert -1e-12 <= top5 <= pos_sum + 1e-12
                assert 0.0 <= share <= 1.0 + 1e-12
                assert 0.0 < hhi <= 1.0 + 1e-12
                if npos <= 5: assert abs(share - 1.0) < 1e-12
            rows.append(dict(
                n_entry=n, distinct=len({tr[2] for tr in sel}), n_pos=npos,
                pos_share=(npos / n if n else float('nan')),
                top5_share=share, hhi=hhi,
                net_contrib=float(contrib.sum()), pos_contrib=pos_sum,
                neg_contrib=float(neg.sum()),
                top5_contrib=(top5 if npos else 0.0),
                max_pos=(float(pos[0]) if npos else float('nan')),
                med_net_r=(float(np.median([tr[3] - cost for tr in sel]))
                           if n else float('nan'))))
        out[mo] = {k: np.array([r[k] for r in rows], float) for k in rows[0]}
    return out

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1230 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    months_arr = np.array([x[:7] for x in ret_dates])
    months26 = sorted({x[:7] for x in ret_dates if x.startswith("2026-")})
    print(f"WINDOW1230 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"months2026={len(months26)} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1230 epscold=maskA&PIT_epsTTM>0 8slots hold10 lag1close gate_t-1 30seeds; "
          "group=entry_month closed_trades_only (open_at_2026-12-11 absent, Dec undercounted); "
          "contrib_i=entcap_i*(r_i-cost) abs equity PnL start=1 cost=0.5% main; "
          "pos_share=n_pos/n_entry; top5_pos_share=sum_top5_positive_contrib/sum_all_positive_contrib "
          "per seed-month (=1 iff 1<=n_pos<=5, nan iff n_pos=0); HHI_pos=sum(pos_i/pos_sum)^2; "
          "cross-seed median/p10/p90 over defined seeds; monthly_factor=prod daily rets in month; "
          "trials=1 descriptive 0 new params")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1230 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1230 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1230 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1230 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    store = {}
    p.maskA = mask_eps
    for cost in eng.COSTS:
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd); eqs.append(eq); trs.append(tr)
        eqs = np.array(eqs); store[cost] = (eqs, trs)
        tm = med(eqs[:, -1])
        assert abs(tm - exp[cost]) < 5e-5, (cost, tm)
        print(f"LEG1230 epscold cost={cost:.3%} term_med={tm:.4f} expected={exp[cost]:.4f} "
              f"term_p10={pct(eqs[:,-1],10):.4f} term_p90={pct(eqs[:,-1],90):.4f} "
              f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} "
              f"mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} "
              f"ntr_seed0={len(trs[0])} ntr_med={np.median([len(t) for t in trs]):.1f} nseeds=30")
    print("ASSERT1230 anchors epscold 2.3912/1.9868/1.3652 all match 4dp")
    eqs, trades = store[0.005]
    eng.summarize("epscold cost=0.500%", eqs, dates, ret_yrs, ew_w)

    # random-cold control 0.5% (elig pool, same gate/slots/hold, no maskA/eps)
    p.maskA = mask_orig
    reqs, rtrs = [], []
    for sd in range(30):
        eq, tr = eng.run_cold(p, a, b, 0.005, sd, rand=True); reqs.append(eq); rtrs.append(tr)
    reqs = np.array(reqs)
    print(f"RAND1230 rand-cold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
          f"p90={pct(reqs[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in reqs]):.4f} "
          f"ntr_med={np.median([len(t) for t in rtrs]):.1f}")
    eng.summarize("rand-cold cost=0.500%", reqs, dates, ret_yrs, ew_w)
    p.maskA = mask_eps

    # monthly factors 0.5% + 2026 factor assert vs 1224
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    mf = {m: np.prod(1 + rets[:, months_arr == m], axis=1) for m in months26}
    idx26 = [t for t, x in enumerate(ret_dates) if x.startswith("2026-")]
    yr26 = eqs[:, idx26[-1] + 1] / eqs[:, idx26[0]]
    assert np.max(np.abs(np.prod(np.array([mf[m] for m in months26]), axis=0) - yr26)) < 1e-9
    assert abs(med(yr26) - 1.1661) < 5e-5, med(yr26)
    print(f"YEAR1230 yr2026_epscold_med={med(yr26):.4f} expected1224=1.1661 "
          f"p10={pct(yr26,10):.4f} p90={pct(yr26,90):.4f} log_med={np.log(med(yr26)):.4f} "
          f"seeds_neg={int((yr26<1).sum())}/30 prod_monthly_factors_per_seed_eq_yr26_asserted")
    for cost in (0.0025, 0.01):
        e2 = store[cost][0]
        y2 = e2[:, idx26[-1] + 1] / e2[:, idx26[0]]
        print(f"YEARTIER1230 cost={cost:.3%} yr2026_epscold_med={med(y2):.4f} p10={pct(y2,10):.4f} p90={pct(y2,90):.4f}")

    # concentration by entry month
    stats = seed_month_stats(trades, p, 0.005, months26)
    # monthly n_entry sums to 2026-ALL per seed
    assert np.allclose(sum(stats[m]["n_entry"] for m in months26), stats["2026-ALL"]["n_entry"])
    rows = []
    for mo in months26 + ["2026-ALL"]:
        s = stats[mo]
        nd = int((months_arr == mo).sum()) if mo != "2026-ALL" else len(idx26)
        f = mf[mo] if mo != "2026-ALL" else yr26
        r = dict(month=mo, ndays=nd,
                 factor_med=med(f), factor_p10=pct(f, 10), factor_p90=pct(f, 90),
                 factor_seeds_neg=int((f < 1).sum()),
                 n_entry_med=med(s["n_entry"]), n_entry_p10=pct(s["n_entry"], 10),
                 n_entry_p90=pct(s["n_entry"], 90),
                 distinct_med=med(s["distinct"]), distinct_p10=pct(s["distinct"], 10),
                 distinct_p90=pct(s["distinct"], 90),
                 n_pos_med=med(s["n_pos"]), n_pos_p10=pct(s["n_pos"], 10),
                 n_pos_p90=pct(s["n_pos"], 90),
                 pos_share_med=med(s["pos_share"]), pos_share_p10=pct(s["pos_share"], 10),
                 pos_share_p90=pct(s["pos_share"], 90), pos_share_seeds_defined=ndef(s["pos_share"]),
                 top5_share_med=med(s["top5_share"]), top5_share_p10=pct(s["top5_share"], 10),
                 top5_share_p90=pct(s["top5_share"], 90), top5_seeds_defined=ndef(s["top5_share"]),
                 seeds_npos_le5=int(((s["n_pos"] >= 1) & (s["n_pos"] <= 5)).sum()),
                 seeds_zero_entry=int((s["n_entry"] == 0).sum()),
                 hhi_med=med(s["hhi"]), hhi_p10=pct(s["hhi"], 10), hhi_p90=pct(s["hhi"], 90),
                 net_contrib_med=med(s["net_contrib"]), pos_contrib_med=med(s["pos_contrib"]),
                 neg_contrib_med=med(s["neg_contrib"]), top5_contrib_med=med(s["top5_contrib"]),
                 max_pos_med=med(s["max_pos"]), med_net_r_med=med(s["med_net_r"]))
        rows.append(r)
        print(f"MONTH1230 month={mo} ndays={nd} factor_med={r['factor_med']:.4f} "
              f"factor_p10={r['factor_p10']:.4f} factor_p90={r['factor_p90']:.4f} factor_seeds_neg={r['factor_seeds_neg']}/30 "
              f"n_entry_med={r['n_entry_med']:.1f} n_entry_p10={r['n_entry_p10']:.1f} n_entry_p90={r['n_entry_p90']:.1f} "
              f"distinct_med={r['distinct_med']:.1f} distinct_p10={r['distinct_p10']:.1f} distinct_p90={r['distinct_p90']:.1f} "
              f"n_pos_med={r['n_pos_med']:.1f} n_pos_p10={r['n_pos_p10']:.1f} n_pos_p90={r['n_pos_p90']:.1f} "
              f"pos_share_med={r['pos_share_med']:.4f} pos_share_p10={r['pos_share_p10']:.4f} pos_share_p90={r['pos_share_p90']:.4f} "
              f"pos_share_seeds_defined={r['pos_share_seeds_defined']}/30 "
              f"top5_pos_share_med={r['top5_share_med']:.4f} top5_pos_share_p10={r['top5_share_p10']:.4f} "
              f"top5_pos_share_p90={r['top5_share_p90']:.4f} top5_seeds_defined={r['top5_seeds_defined']}/30 "
              f"seeds_npos_le5={r['seeds_npos_le5']}/30 seeds_zero_entry={r['seeds_zero_entry']}/30 "
              f"hhi_pos_med={r['hhi_med']:.4f} hhi_p10={r['hhi_p10']:.4f} hhi_p90={r['hhi_p90']:.4f} "
              f"net_contrib_med={r['net_contrib_med']:.4f} pos_contrib_med={r['pos_contrib_med']:.4f} "
              f"neg_contrib_med={r['neg_contrib_med']:.4f} top5_contrib_med={r['top5_contrib_med']:.4f} "
              f"max_pos_contrib_med={r['max_pos_med']:.4f} med_trade_net_r_med={r['med_net_r_med']:.4f}")
    mrows = rows[:-1]; allr = rows[-1]
    active = [r for r in mrows if r["n_entry_med"] > 0]
    print(f"SUM1230 months2026={len(mrows)} active_months_n_entry_med_gt0={len(active)} "
          f"zero_entry_months_med=" + ",".join(r["month"] for r in mrows if r["n_entry_med"] == 0) +
          f" yr_n_entry_med={allr['n_entry_med']:.1f} yr_distinct_med={allr['distinct_med']:.1f} "
          f"yr_pos_share_med={allr['pos_share_med']:.4f} yr_top5_pos_share_med={allr['top5_share_med']:.4f} "
          f"yr_top5_p10={allr['top5_share_p10']:.4f} yr_top5_p90={allr['top5_share_p90']:.4f} "
          f"yr_hhi_med={allr['hhi_med']:.4f} yr_net_contrib_med={allr['net_contrib_med']:.4f} "
          f"yr_pos_contrib_med={allr['pos_contrib_med']:.4f} yr_neg_contrib_med={allr['neg_contrib_med']:.4f}")
    hi = max(active, key=lambda r: r["top5_share_med"]) if active else None
    lo = min(active, key=lambda r: r["top5_share_med"]) if active else None
    if hi:
        print(f"CONC1230 highest_top5_month={hi['month']}:{hi['top5_share_med']:.4f} "
              f"(n_entry_med={hi['n_entry_med']:.1f} n_pos_med={hi['n_pos_med']:.1f}) "
              f"lowest_top5_month={lo['month']}:{lo['top5_share_med']:.4f} "
              f"(n_entry_med={lo['n_entry_med']:.1f} n_pos_med={lo['n_pos_med']:.1f}) "
              f"median_of_monthly_top5_med={med([r['top5_share_med'] for r in active]):.4f} "
              f"median_of_monthly_pos_share_med={med([r['pos_share_med'] for r in active]):.4f}")
    csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "monthly_concentration.csv")
    pd.DataFrame(rows).to_csv(csv_path, index=False, float_format="%.6f")
    print(f"CSV1230 wrote {csv_path} rows={len(rows)}")
    print("TRIALS1230 trials=1; descriptive 2026 monthly concentration only, 0 new parameters, 0 search, "
          "no rule/filter/weight change; eps filter frozen 1132, engine 981 via 1224, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1230 closed trades only by entry month: positions open at 2026-12-11 absent from trade list, "
          "2026-12 entries (hold10, 9 trading days in Dec) all still open so Dec n_entry=0 in closed list "
          "while Dec factor>1; entry-month contrib sums != monthly factor-1 (cross-month holding, compounding, "
          "open positions, entcap scale grows with equity); top5 share denominator=sum positive contribs only, "
          "ignores losers, =1 trivially when n_pos<=5; medians not additive; fin PIT pubDate<=signal t-1 "
          "(same-day intraday timing unverified); 2026-12-09..11 isST placeholder False/amount NaN unverified (942); "
          "delisted final-crash completeness, dividend adjustment, slippage beyond fixed cost unverified. "
          "Paper only, no orders.")
    print("DONE1230")

if __name__ == "__main__":
    main()
