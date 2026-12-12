#!/usr/bin/env python3
"""1291 drift attribution for 1287 focal cell (small cap x amt20-mid), descriptive only.

Frozen cold pool v2 = 62 maskA (main-board 3446 incl. delisted, PIT isST removed,
price>=3, listed>=120d, bad60==0, r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2;
gate t-1, entry t close, 8 slots hold 10d, sealed limit-up removed / limit-down
deferred, random pick, NO eps filter). Engine ~/workspace/helper981/run.py;
panel ~/workspace/helper942/cache_full5_v3_ext.npz + bs_aligned_v3_ext.npz
(to 2026-12-11; 12-09..11 placeholder unverified). 30 seeds.
Anchors asserted first: 0.5% terminal median 1.9978, focal gross seed-med 0.0345,
focal contrib share seed-med 0.2641, focal yearly shares 2021 0.0321 / 2022
0.1597 / 2026 0.0102 (1287).

Fixed cuts reused verbatim: PIT total cap <=21.087 yi yuan (1264; cap=Cf[t-1]*
latest totalShare pubDate<=t-1, cache_fin_bs.parquet) and amt20 mid
2357.1<amt20<=3919.9 wan yuan approx (1263; engine 20d mean Cf*V /100).
Attribution (description only, NO double filter, NO parameter selection):
 (1) fixed-cut position inside each entry-year selected distribution + yearly
     terciles/medians of cap & amt20 (threshold drift vs pool level);
 (2) counterfactual focal shares: fixed/fixed (actual), yearly-cap-tercile/
     fixed-amt, fixed-cap/yearly-amt-tercile, yearly/yearly -- yearly terciles
     computed within that year's pooled selected sample (deterministic, not
     optimised; gross/win under them shown only to show it is a different set);
 (3) multiplicative split focal_share = capT1_share * P(amtmid|capT1), log-change
     decomposition 2021->2022 and 2022->2026;
 (4) candidate-pool composition: maskA stock-day cells (signal day t-1, entry
     years 2021-2026 window) focal/capT1/amtmid shares under fixed cuts vs
     selected shares -- separates pool-level drift from slot/random selection.
trials=4 share definitions (1 actual + 3 counterfactual) + 9 cells (1287) +
historical ~15000 param sets; 0 search. Overlapping holds + cross-seed duplicates
not independent. Paper only, no orders, no passing candidate. Offline."""
import os, sys, hashlib, warnings, math
warnings.filterwarnings('ignore')
try:
    import pyarrow  # noqa
except ImportError:
    if os.path.isdir('/tmp/pylibs'):
        sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
import importlib.util

ENG = os.path.expanduser('~/workspace/helper981/run.py')
spec = importlib.util.spec_from_file_location('eng981', ENG)
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
Panel, run_cold, mdd, stats, weekly_log = eng.Panel, eng.run_cold, eng.mdd, eng.stats, eng.weekly_log
COSTS = [0.0025, 0.005, 0.01]

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    cache, bsfile = f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz"
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in (cache, bsfile, fin_path):
        print(f"MANIFEST1291 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    p = Panel(cache, bsfile)
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1291 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={len(ret_dates)} panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_amount_turnover_NaN_unverified")
    print("CONV1291 cold=maskA_no_eps 8slots hold10 lag1close gate_t-1 random30seeds; focal_fixed=cap<=21.087yi(1264) & 2357.1<amt20_wan<=3919.9(1263); attribution=yearly_fixedcut_position+yearly_tercile_counterfactuals(4_share_defs)+log_split+maskA_candidate_pool_vs_selected; descriptive_only_no_double_filter_no_param_selection; trials=4share_defs+9cells1287+hist~15000")

    # PIT total cap (1264 caliber verbatim)
    fin = pd.read_parquet(fin_path)
    fin['totalShare'] = pd.to_numeric(fin['totalShare'], errors='coerce')
    fin = fin.sort_values(['code', 'pubDate', 'statDate'])
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    days_arr = np.array(p.days)
    TS = np.full((p.T, p.N), np.nan); matched = 0
    for code, g in fin.groupby('code'):
        sym = str(code).replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values.astype(str), days_arr, side='right') - 1
        vals = g['totalShare'].values.astype(float)
        TS[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    CAP = p.Cf * TS
    print(f"PIT1291 fin_rows={len(fin)} fin_codes_matched={matched}/{fin['code'].nunique()} panel_without_fin={p.N-matched} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()}")
    AMTc = np.where(p.traded, p.Cf * np.nan_to_num(p.V), 0.0)
    cs = np.cumsum(AMTc, 0, dtype=float); amt20 = cs.copy()
    amt20[20:] = cs[20:] - cs[:-20]; amt20 = amt20 / 20

    # baseline / controls (1287 caliber)
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    def seg_yr(eqs):
        rets = eqs[:, 1:] / eqs[:, :-1] - 1
        seg = [float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
               for m in (ret_yrs <= 2023, ret_yrs >= 2024)]
        yrs = [float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)]
        return seg, yrs
    def wk_t(eqs):
        ts, te = [], []
        for k in range(len(eqs)):
            lw = weekly_log(eqs[k], dates)
            ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
            te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
        return float(np.median(ts)), float(np.median(te))
    seg_e, yrs_e = seg_yr(ew[None, :])
    print(f"EW1291 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f} "
          + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs_e))
          + f" seg21-23={seg_e[0]:.4f} seg24-26={seg_e[1]:.4f}")
    store = {}
    for cost in COSTS:
        eqs, ntrs = [], []
        for sd in range(30):
            eq, tr = run_cold(p, a, b, cost, sd); eqs.append(eq); ntrs.append(len(tr))
        eqs = np.array(eqs); store[cost] = eqs
        tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
        seg, yrs = seg_yr(eqs); ts_, te_ = wk_t(eqs)
        med_curve = np.median(eqs, axis=0); r = med_curve[1:] / med_curve[:-1] - 1
        rolls = [float(np.prod(1 + r[(ret_yrs >= y0) & (ret_yrs <= y0 + 1)])) for y0 in range(2021, 2025)]
        print(f"LEG1291 cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
              + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs))
              + f" weekly_t_self_med={ts_:.2f} vsEW_t_med={te_:.2f} ntr_med={np.median(ntrs):.1f} ntr_min={min(ntrs)} ntr_max={max(ntrs)} "
              + " ".join(f"roll{y0}-{y0+1}={v:.4f}" for y0, v in zip(range(2021, 2025), rolls)))
    med05 = float(np.median(store[0.005][:, -1]))
    assert abs(med05 - 1.9978) < 5e-5, med05
    eqs = []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd, rand=True); eqs.append(eq)
    eqs = np.array(eqs); seg, yrs = seg_yr(eqs); ts_, te_ = wk_t(eqs)
    print(f"CTRL1291 random_cold cost=0.500% term_med={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
          f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} yr2026={yrs[5]:.4f} weekly_t_self_med={ts_:.2f} vsEW_t_med={te_:.2f}")

    # selected trades pooled 30 seeds
    rows = []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd)
        for (en, x, i, gr, ec) in tr:
            rows.append(dict(seed=sd, en=en, i=i, gross=gr, entcap=ec,
                             cap=CAP[en-1, i], amt=amt20[en-1, i], yr=int(p.days[en][:4])))
    T = pd.DataFrame(rows); T['net'] = T['gross'] - 0.005
    assert len(T) == 20583 and np.isfinite(T['cap']).all() and np.isfinite(T['amt']).all()
    cap_cuts = np.nanpercentile(T['cap'], [100/3, 200/3])
    amt_q = np.quantile(T['amt'], [1/3, 2/3])
    print(f"TRADES1291 pooled30seeds n={len(T)} per_seed_med={T.groupby('seed').size().median():.1f} gross_mean={T['gross'].mean():.4f} win_net={float((T['net']>0).mean()):.4f} entry_year_seed_med=" + " ".join(f"{y}={T[T.yr==y].groupby('seed').size().median():.1f}" for y in range(2021, 2027)))
    print(f"CUTS1291 cap_yi={[round(float(c/1e8),4) for c in cap_cuts]} expect1264=[21.087,31.1497] amt_wan={[round(float(q/100),1) for q in amt_q]} expect1263=[2357.1,3919.9]")
    assert abs(cap_cuts[0]/1e8 - 21.087) < 1e-3 and abs(cap_cuts[1]/1e8 - 31.1497) < 1e-3
    assert abs(amt_q[0]/100 - 2357.1) < 0.1 and abs(amt_q[1]/100 - 3919.9) < 0.1
    T['cg'] = np.where(T['cap'] <= cap_cuts[0], 0, np.where(T['cap'] <= cap_cuts[1], 1, 2))
    T['ag'] = np.where(T['amt'] <= amt_q[0], 0, np.where(T['amt'] <= amt_q[1], 1, 2))
    T['focal'] = (T.cg == 0) & (T.ag == 1)

    # focal anchor per-seed (1287)
    gm, ct, nn = [], [], []
    for sd in range(30):
        gs = T[T.seed == sd]; g = gs[gs.focal]
        gm.append(g['gross'].mean()); nn.append(len(g))
        ct.append((g['entcap']*g['net']).sum()/(gs['entcap']*gs['net']).sum())
    print(f"ANCHOR1291 term_med={med05:.4f} expect1287=1.9978 focal_n_seed_med={np.median(nn):.1f} focal_gross_seed_med={np.median(gm):.4f} expect1287=0.0345 focal_contrib_seed_med={np.median(ct):.4f} expect1287=0.2641 focal_share_pooled={T.focal.mean():.4f}")
    assert abs(np.median(gm) - 0.0345) < 5e-5 and abs(np.median(ct) - 0.2641) < 5e-5

    # (1)+(2)+(3) yearly: fixed-cut position, yearly terciles, counterfactuals, log split
    yrinfo = {}
    for y in range(2021, 2027):
        dy = T[T.yr == y]
        cap_y = np.nanpercentile(dy['cap'], [100/3, 200/3]); amt_y = np.quantile(dy['amt'], [1/3, 2/3])
        cap_small_yr = dy['cap'].values <= cap_y[0]
        amt_mid_yr = (dy['amt'].values > amt_y[0]) & (dy['amt'].values <= amt_y[1])
        cap_small_fx = (dy.cg.values == 0); amt_mid_fx = (dy.ag.values == 1)
        def sh(mask): return float(np.mean(mask))
        def gr(mask): return float(dy['gross'].values[mask].mean()) if mask.sum() else float('nan')
        def wn(mask): return float((dy['net'].values[mask] > 0).mean()) if mask.sum() else float('nan')
        combos = {
            'ff': cap_small_fx & amt_mid_fx, 'yf': cap_small_yr & amt_mid_fx,
            'fy': cap_small_fx & amt_mid_yr, 'yy': cap_small_yr & amt_mid_yr}
        yrinfo[y] = dict(n=len(dy), focal=sh(combos['ff']),
                         capT1=sh(cap_small_fx), amtmid=sh(amt_mid_fx),
                         cond=float(combos['ff'].sum()/max(cap_small_fx.sum(), 1)))
        print(f"YEAR1291 {y} n_seed_avg={len(dy)/30:.1f} focal_share={sh(combos['ff']):.4f} focal_n_seed_avg={combos['ff'].sum()/30:.1f} focal_gross={gr(combos['ff']):.4f} focal_win={wn(combos['ff']):.4f} "
              f"capT1_share={sh(cap_small_fx):.4f} amtmid_share={sh(amt_mid_fx):.4f} amtlow_share={float((dy.ag==0).mean()):.4f} amthigh_share={float((dy.ag==2).mean()):.4f} "
              f"P_amtmid_given_capT1={yrinfo[y]['cond']:.4f} P_capT1_given_amtmid={combos['ff'].sum()/max(amt_mid_fx.sum(),1):.4f}")
        print(f"DIST1291 {y} cap_yi_p33={cap_y[0]/1e8:.4f} p50={dy['cap'].median()/1e8:.4f} p67={cap_y[1]/1e8:.4f} fixed21.087_over_yearp33={cap_cuts[0]/cap_y[0]:.4f} fixedcut_pctile_in_year={sh(cap_small_fx):.4f} "
              f"amt_wan_p33={amt_y[0]/100:.1f} p50={dy['amt'].median()/100:.1f} p67={amt_y[1]/100:.1f} fixed2357.1_over_yearp33={amt_q[0]/amt_y[0]:.4f} fixed3919.9_over_yearp67={amt_q[1]/amt_y[1]:.4f} "
              f"fixed_amt_lo_pctile={float((dy.ag==0).mean()):.4f} fixed_amt_hi_pctile={float((dy.ag<=1).mean()):.4f}")
        print(f"CF1291 {y} share_ff_actual={sh(combos['ff']):.4f} share_yCap_fAmt={sh(combos['yf']):.4f} share_fCap_yAmt={sh(combos['fy']):.4f} share_yy_yearly={sh(combos['yy']):.4f} "
              f"gross_ff={gr(combos['ff']):.4f} gross_yCap_fAmt={gr(combos['yf']):.4f} gross_fCap_yAmt={gr(combos['fy']):.4f} gross_yy={gr(combos['yy']):.4f} "
              f"win_ff={wn(combos['ff']):.4f} win_yy={wn(combos['yy']):.4f} n_seed_avg_yy={combos['yy'].sum()/30:.1f}")
    for y, exp in ((2021, 0.0321), (2022, 0.1597), (2026, 0.0102)):
        assert abs(yrinfo[y]['focal'] - exp) < 5e-5, (y, yrinfo[y]['focal'])
    print("ASSERT1291 focal yearly shares 2021=0.0321 2022=0.1597 2026=0.0102 match1287")
    for y0, y1 in ((2021, 2022), (2022, 2026), (2021, 2026)):
        d_tot = math.log(yrinfo[y1]['focal']/yrinfo[y0]['focal'])
        d_cap = math.log(yrinfo[y1]['capT1']/yrinfo[y0]['capT1'])
        d_cond = math.log(yrinfo[y1]['cond']/yrinfo[y0]['cond'])
        print(f"LOGSPLIT1291 {y0}->{y1} focal_share {yrinfo[y0]['focal']:.4f}->{yrinfo[y1]['focal']:.4f} ratio={yrinfo[y1]['focal']/yrinfo[y0]['focal']:.4f} "
              f"dlog_total={d_tot:.4f} dlog_capT1share={d_cap:.4f} dlog_P_amtmid_given_capT1={d_cond:.4f} sum_check={d_cap+d_cond:.4f} "
              f"capT1 {yrinfo[y0]['capT1']:.4f}->{yrinfo[y1]['capT1']:.4f} cond {yrinfo[y0]['cond']:.4f}->{yrinfo[y1]['cond']:.4f} amtmid {yrinfo[y0]['amtmid']:.4f}->{yrinfo[y1]['amtmid']:.4f}")
    # pooled counterfactual summary (yearly cuts applied within year, then pooled)
    yy_mask = np.zeros(len(T), bool); yf_mask = np.zeros(len(T), bool); fy_mask = np.zeros(len(T), bool)
    for y in range(2021, 2027):
        m = (T.yr.values == y); dy = T[m]
        cap_y = np.nanpercentile(dy['cap'], [100/3, 200/3]); amt_y = np.quantile(dy['amt'], [1/3, 2/3])
        cs_yr = dy['cap'].values <= cap_y[0]
        am_yr = (dy['amt'].values > amt_y[0]) & (dy['amt'].values <= amt_y[1])
        yy_mask[m] = cs_yr & am_yr
        yf_mask[m] = cs_yr & (dy.ag.values == 1)
        fy_mask[m] = (dy.cg.values == 0) & am_yr
    for lab, mask in (('ff_actual', T.focal.values), ('yCap_fAmt', yf_mask),
                      ('fCap_yAmt', fy_mask), ('yy_yearly', yy_mask)):
        d = T[mask]
        print(f"POOLCF1291 {lab} share={mask.mean():.4f} n_pooled={int(mask.sum())} gross_mean_pooled={d['gross'].mean():.4f} win_pooled={float((d['net']>0).mean()):.4f} cap_yi_med={d['cap'].median()/1e8:.4f} amt_wan_med={d['amt'].median()/100:.1f}")

    # (4) candidate pool: maskA stock-days, signal day in [a-1, b-1], year = entry year (signal+1 trading day approx by signal year label below)
    # Use signal-day year for pool; entry-year selected above differs only at year boundaries.
    sig_years = np.array([int(x[:4]) for x in p.days])
    for y in range(2021, 2027):
        rows_y = np.where((sig_years == y) & (np.arange(p.T) >= a-1) & (np.arange(p.T) <= b-1))[0]
        m = p.maskA[rows_y]
        capv = CAP[rows_y][m]; amtv = amt20[rows_y][m]
        fin_m = np.isfinite(capv)
        capv, amtv = capv[fin_m], amtv[fin_m]
        cap_small = capv <= cap_cuts[0]
        amt_mid = (amtv > amt_q[0]) & (amtv <= amt_q[1])
        print(f"POOL1291 maskA_signalyear{y} cells={int(m.sum())} cap_finite={int(fin_m.sum())} focal_share={float((cap_small&amt_mid).mean()):.4f} "
              f"capT1_share={float(cap_small.mean()):.4f} amtmid_share={float(amt_mid.mean()):.4f} amtlow_share={float((amtv<=amt_q[0]).mean()):.4f} amthigh_share={float((amtv>amt_q[1]).mean()):.4f} "
              f"cap_yi_p33={np.nanpercentile(capv,100/3)/1e8:.4f} cap_yi_p50={np.median(capv)/1e8:.4f} amt_wan_p33={np.quantile(amtv,1/3)/100:.1f} amt_wan_p50={np.median(amtv)/100:.1f} amt_wan_p67={np.quantile(amtv,2/3)/100:.1f} "
              f"selected_focal_share_entryyear={yrinfo[y]['focal']:.4f} selected_capT1={yrinfo[y]['capT1']:.4f} selected_amtmid={yrinfo[y]['amtmid']:.4f}")
    print("NOTE1291 yearly-tercile counterfactuals are deterministic redefinitions for attribution only, not candidate filters; gross under yy is a different stock set each year and must not be compared as improvement; fixed cuts ex-post pooled terciles (1263/1264), focal cell ex-post best of 9 (1287), multiple comparison uncorrected; candidate pool = maskA stock-days (same stock repeats across days, gate/slot/held/limit-up exclusions not applied, signal-year vs entry-year boundary diff); selected pooled 30-seed duplicates + overlapping 10d holds not independent; PIT cap pubDate intraday/restatement unverified, Cf dividend adjustment unverified, amt20 wan approx engine/100 close-vs-VWAP unverified; 2026 incomplete to 12-11, 2026-12-09..11 placeholder unverified; delisted final-crash completeness, slippage beyond fixed cost, true OOS unverified; hist ~15000. Descriptive only: no double filter, no parameter selection, no rule change. Paper only, no orders, no passing candidate claimed.")
    print("TRIALS1291 trials=4 share definitions (fixed/fixed actual + 3 yearly-tercile counterfactuals, deterministic, 0 search) + 9 cells (1287) + historical ~15000 param sets; 0 new parameters, no filter/rule/weight change; rule frozen maskA, engine 981, panel 942 ext, shares cache_fin_bs")
    print("DONE1291")

if __name__ == '__main__':
    main()
