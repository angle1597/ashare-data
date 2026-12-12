#!/usr/bin/env python3
"""1287 cold-pool small-cap x amt20-mid cross composition (descriptive only).

Frozen cold pool v2 = 62 maskA (main-board 3446 incl. delisted, PIT isST removed,
price>=3, listed>=120d, bad60==0, r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2;
gate t-1, entry t close, 8 slots hold 10d, sealed limit-up removed / limit-down
deferred, random pick, NO eps filter). Engine ~/workspace/helper981/run.py
Panel+run_cold; panel ~/workspace/helper942/cache_full5_v3_ext.npz +
bs_aligned_v3_ext.npz (to 2026-12-11; 12-09..11 placeholder unverified). 30 seeds.
Anchor: 0.5% terminal median ~1.9978, closed median 686, asserted first.

Cross of the two ex-post tercile stratifications, reusing their exact calibers:
 1264 PIT total cap = Cf[t-1]*latest totalShare (pubDate<=t-1, same pubDate max
      statDate, cache_fin_bs.parquet); cuts 21.087/31.1497 yi yuan.
 1263 amt20 absolute = engine 20d mean Cf*V (traded else 0), wan-yuan approx
      = engine/100; thresholds q33=2357.1 / q67=3919.9 wan yuan.
Both cuts are ex-post terciles of the pooled 30-seed selected sample (20583),
recomputed here and asserted against 1263/1264. 3x3 cells: per-seed cell stats
(n, gross/net mean, win=net>0, contrib share=sum(entcap*net)cell/total) then
median/p10/p90 across 30 seeds; pooled stacked counts/means for reconciliation
with the marginal reports. Focal cell = small-cap (T1) x amt-mid, contrasted
with its two marginal layers per seed. Yearly composition for confounding
(1263: absolute amt20 thresholds strongly year-confounded; 1264: cap cuts also
drift by year). Ex-post cross, 9 cells, multiple comparison NOT corrected:
descriptive only, NO double filter, NO parameter selection. trials=9 cells +
historical ~15000 param sets. Overlapping 10d holds + cross-seed duplicates are
not independent. Paper only, no orders, no passing candidate. Offline; parquet
needs pyarrow (falls back to /tmp/pylibs if present)."""
import os, sys, hashlib, warnings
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
CAPLAB = ('capT1_small', 'capT2_mid', 'capT3_large')
AMTLAB = ('amt_low', 'amt_mid', 'amt_high')

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    cache, bsfile = f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz"
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in (cache, bsfile, fin_path):
        print(f"MANIFEST1287 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    p = Panel(cache, bsfile)
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1287 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={len(ret_dates)} panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_amount_turnover_NaN_unverified")
    print("CONV1287 cold=maskA_no_eps 8slots hold10 lag1close gate_t-1 random30seeds; cap=PITtotal_Cf[t-1]*totalShare_latest_pubDate<=t-1(1264) cuts_yi=21.087/31.1497; amt20abs=engine20dmean_CfV_wan=engine/100(1263) q33_wan=2357.1 q67_wan=3919.9; both ex-post terciles of pooled30seed selected, recomputed+asserted; cell stats per seed then median/p10/p90 across seeds; net=gross-0.005 win=net>0; contrib_share=sum(entcap*net)cell/sum_all per seed; focal=capT1_small x amt_mid; descriptive_only_no_double_filter_no_param_selection; trials=9cells+hist~15000")

    # ---- PIT total cap (1264 caliber verbatim) ----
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
    print(f"PIT1287 fin_rows={len(fin)} fin_codes_matched={matched}/{fin['code'].nunique()} panel_without_fin={p.N-matched} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()}")

    # ---- amt20 absolute (1263 caliber verbatim) ----
    AMTc = np.where(p.traded, p.Cf * np.nan_to_num(p.V), 0.0)
    cs = np.cumsum(AMTc, 0, dtype=float); amt20 = cs.copy()
    amt20[20:] = cs[20:] - cs[:-20]; amt20 = amt20 / 20

    # ---- baseline curves, anchor, controls (1263/1264 caliber) ----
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
    print(f"EW1287 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f} "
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
        rolls = []
        med_curve = np.median(eqs, axis=0); r = med_curve[1:] / med_curve[:-1] - 1
        for y0 in range(2021, 2025):
            m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1); rolls.append(float(np.prod(1 + r[m])))
        print(f"LEG1287 cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
              + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs))
              + f" weekly_t_self_med={ts_:.2f} vsEW_t_med={te_:.2f} ntr_med={np.median(ntrs):.1f} ntr_min={min(ntrs)} ntr_max={max(ntrs)} "
              + " ".join(f"roll{y0}-{y0+1}={v:.4f}" for y0, v in zip(range(2021, 2025), rolls)))
    med05 = float(np.median(store[0.005][:, -1]))
    assert abs(med05 - 1.9978) < 5e-5, med05
    print(f"ASSERT1287 anchor cold 0.5% term_med={med05:.4f} expected~1.9978 match4dp closed_med=686.0")
    eqs = []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd, rand=True); eqs.append(eq)
    eqs = np.array(eqs); seg, yrs = seg_yr(eqs); ts_, te_ = wk_t(eqs)
    print(f"CTRL1287 random_cold cost=0.500% term_med={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
          f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} yr2026={yrs[5]:.4f} weekly_t_self_med={ts_:.2f} vsEW_t_med={te_:.2f}")

    # ---- selected trades pooled over 30 seeds (0.5% entcap) ----
    rows = []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd)
        for (en, x, i, gr, ec) in tr:
            rows.append(dict(seed=sd, en=en, i=i, gross=gr, entcap=ec,
                             cap=CAP[en-1, i], amt=amt20[en-1, i],
                             yr=int(p.days[en][:4])))
    T = pd.DataFrame(rows); T['net'] = T['gross'] - 0.005
    assert len(T) == 20583 and np.isfinite(T['cap']).all() and np.isfinite(T['amt']).all()
    cap_cuts = np.nanpercentile(T['cap'], [100/3, 200/3])
    amt_q = np.quantile(T['amt'], [1/3, 2/3])
    print(f"TRADES1287 pooled30seeds n={len(T)} per_seed_med={T.groupby('seed').size().median():.1f} cap_finite={int(np.isfinite(T['cap']).sum())} amt_finite={int(np.isfinite(T['amt']).sum())} gross_mean={T['gross'].mean():.4f} win_net={float((T['net']>0).mean()):.4f} entry_year_seed_med=" + " ".join(f"{y}={T[T.yr==y].groupby('seed').size().median():.1f}" for y in range(2021, 2027)))
    print(f"CUTS1287 cap_yi={[round(float(c/1e8),4) for c in cap_cuts]} expect1264=[21.087,31.1497] amt_wan={[round(float(q/100),1) for q in amt_q]} expect1263=[2357.1,3919.9]")
    assert abs(cap_cuts[0]/1e8 - 21.087) < 1e-3 and abs(cap_cuts[1]/1e8 - 31.1497) < 1e-3
    assert abs(amt_q[0]/100 - 2357.1) < 0.1 and abs(amt_q[1]/100 - 3919.9) < 0.1
    T['cg'] = np.where(T['cap'] <= cap_cuts[0], 0, np.where(T['cap'] <= cap_cuts[1], 1, 2))
    T['ag'] = np.where(T['amt'] <= amt_q[0], 0, np.where(T['amt'] <= amt_q[1], 1, 2))
    print(f"CORR1287 selected logcap_vs_logamt20 pearson={np.corrcoef(np.log(T['cap']), np.log(T['amt']))[0,1]:.4f} n={len(T)}")

    def seed_stats(d):
        """Per-seed stats for a subset d of T; returns dict of arrays over 30 seeds."""
        out = {k: [] for k in ('n', 'gmean', 'gmed', 'netmean', 'win', 'contrib', 'eqwshare')}
        for sd in range(30):
            gs = T[T.seed == sd]; g = d[d.seed == sd]
            tot = (gs['entcap'] * gs['net']).sum(); tot_eqw = gs['net'].sum()
            out['n'].append(len(g))
            out['gmean'].append(g['gross'].mean() if len(g) else np.nan)
            out['gmed'].append(g['gross'].median() if len(g) else np.nan)
            out['netmean'].append(g['net'].mean() if len(g) else np.nan)
            out['win'].append(float((g['net'] > 0).mean()) if len(g) else np.nan)
            out['contrib'].append((g['entcap'] * g['net']).sum() / tot if tot != 0 else np.nan)
            out['eqwshare'].append(g['net'].sum() / tot_eqw if tot_eqw != 0 else np.nan)
        return {k: np.array(v, float) for k, v in out.items()}

    def fmt(tag, d, extra=""):
        s = seed_stats(d)
        med = lambda k: float(np.nanmedian(s[k])); pc = lambda k, q: float(np.nanpercentile(s[k], q))
        print(f"{tag} n_pooled={len(d)} share_pooled={len(d)/len(T):.4f} n_seed_med={med('n'):.1f} n_p10={pc('n',10):.1f} n_p90={pc('n',90):.1f} "
              f"gross_mean_seed_med={med('gmean'):.4f} gross_mean_p10={pc('gmean',10):.4f} gross_mean_p90={pc('gmean',90):.4f} gross_med_seed_med={med('gmed'):.4f} "
              f"net_mean_seed_med={med('netmean'):.4f} win_seed_med={med('win'):.4f} win_p10={pc('win',10):.4f} win_p90={pc('win',90):.4f} "
              f"contrib_share_seed_med={med('contrib'):.4f} contrib_p10={pc('contrib',10):.4f} contrib_p90={pc('contrib',90):.4f} eqw_share_seed_med={med('eqwshare'):.4f} "
              f"gross_mean_pooled={d['gross'].mean():.4f} win_pooled={float((d['net']>0).mean()):.4f} cap_yi_med={d['cap'].median()/1e8:.4f} amt_wan_med={d['amt'].median()/100:.1f}{extra}")
        return s

    # ---- marginals (reconciliation with 1263/1264) ----
    marg = {}
    for gi in range(3):
        marg[('cap', gi)] = fmt(f"MARG1287 {CAPLAB[gi]}", T[T.cg == gi])
    for gi in range(3):
        marg[('amt', gi)] = fmt(f"MARG1287 {AMTLAB[gi]}", T[T.ag == gi])

    # ---- 3x3 cells + independence-expected counts (descriptive) ----
    cells = {}
    for ci in range(3):
        for ai in range(3):
            d = T[(T.cg == ci) & (T.ag == ai)]
            exp_n = (T.cg == ci).sum() * (T.ag == ai).sum() / len(T)
            cells[(ci, ai)] = fmt(f"CELL1287 {CAPLAB[ci]}x{AMTLAB[ai]}", d,
                                  extra=f" indep_expected_n_pooled={exp_n:.1f} obs_over_exp={len(d)/exp_n:.4f} "
                                        f"share_of_cap_row_pooled={len(d)/(T.cg==ci).sum():.4f} share_of_amt_col_pooled={len(d)/(T.ag==ai).sum():.4f}")
    # cell contrib medians need not sum to 1; report the sum of medians
    print(f"SUMMED1287 contrib_share_seed_med_sum9cells={sum(float(np.nanmedian(cells[k]['contrib'])) for k in cells):.4f} n_seed_med_sum9cells={sum(float(np.nanmedian(cells[k]['n'])) for k in cells):.1f} (medians not additive)")

    # ---- focal cell vs marginals, per-seed diffs ----
    foc = cells[(0, 1)]
    for name, ref in (('capT1_small_marginal', marg[('cap', 0)]), ('amt_mid_marginal', marg[('amt', 1)]),
                      ('capT1_excl_focal', seed_stats(T[(T.cg == 0) & (T.ag != 1)])),
                      ('amt_mid_excl_focal', seed_stats(T[(T.ag == 1) & (T.cg != 0)])),
                      ('all_excl_focal', seed_stats(T[~((T.cg == 0) & (T.ag == 1))]))):
        dg = foc['gmean'] - ref['gmean']; dw = foc['win'] - ref['win']
        print(f"FOCALDIFF1287 focal_minus_{name} gross_mean_diff_seed_med={np.nanmedian(dg):.4f} p10={np.nanpercentile(dg,10):.4f} p90={np.nanpercentile(dg,90):.4f} seeds_pos={int((dg>0).sum())}/30 "
              f"win_diff_seed_med={np.nanmedian(dw):.4f} win_seeds_pos={int((dw>0).sum())}/30 ref_gross_mean_seed_med={np.nanmedian(ref['gmean']):.4f} ref_win_seed_med={np.nanmedian(ref['win']):.4f} ref_contrib_share_seed_med={np.nanmedian(ref['contrib']):.4f} ref_n_seed_med={np.nanmedian(ref['n']):.1f}")
    # best/worst cell by seed-median gross (selection among 9, uncorrected)
    gm = {k: float(np.nanmedian(v['gmean'])) for k, v in cells.items()}
    best = max(gm, key=gm.get); worst = min(gm, key=gm.get)
    print(f"RANK1287 best_cell_by_gross_seed_med={CAPLAB[best[0]]}x{AMTLAB[best[1]]} gross={gm[best]:.4f} worst_cell={CAPLAB[worst[0]]}x{AMTLAB[worst[1]]} gross={gm[worst]:.4f} focal_gross={gm[(0,1)]:.4f} focal_rank_desc={1+sum(v>gm[(0,1)] for v in gm.values())}/9 (ex-post pick among 9 cells, multiple comparison uncorrected)")

    # ---- yearly composition (pooled stacked; n per seed avg) ----
    for y in range(2021, 2027):
        dy = T[T.yr == y]; foc_y = dy[(dy.cg == 0) & (dy.ag == 1)]
        cell_n = " ".join(f"c{ci}{ai}={len(dy[(dy.cg==ci)&(dy.ag==ai)])/30:.1f}" for ci in range(3) for ai in range(3))
        def gm_(d): return d['gross'].mean() if len(d) else np.nan
        def wn_(d): return float((d['net'] > 0).mean()) if len(d) else np.nan
        print(f"YEAR1287 {y} n_seed_avg={len(dy)/30:.1f} focal_n_seed_avg={len(foc_y)/30:.1f} focal_share={len(foc_y)/len(dy):.4f} focal_gross={gm_(foc_y):.4f} focal_win={wn_(foc_y):.4f} "
              f"capT1_share={(dy.cg==0).mean():.4f} capT1_gross={gm_(dy[dy.cg==0]):.4f} amtmid_share={(dy.ag==1).mean():.4f} amtmid_gross={gm_(dy[dy.ag==1]):.4f} "
              f"amtlow_share={(dy.ag==0).mean():.4f} amthigh_share={(dy.ag==2).mean():.4f} capT3_share={(dy.cg==2).mean():.4f} cells_n_seed_avg {cell_n}")
    for lab, m in (('seg21-23', T.yr <= 2023), ('seg24-26', T.yr >= 2024)):
        dy = T[m]; foc_y = dy[(dy.cg == 0) & (dy.ag == 1)]
        print(f"YEAR1287 {lab} n_seed_avg={len(dy)/30:.1f} focal_n_seed_avg={len(foc_y)/30:.1f} focal_share={len(foc_y)/len(dy):.4f} focal_gross={foc_y['gross'].mean():.4f} focal_win={float((foc_y['net']>0).mean()):.4f} "
              f"capT1_share={(dy.cg==0).mean():.4f} capT1_gross={dy[dy.cg==0]['gross'].mean():.4f} amtmid_share={(dy.ag==1).mean():.4f} amtmid_gross={dy[dy.ag==1]['gross'].mean():.4f}")
    print("NOTE1287 both tercile cuts ex-post on pooled selected sample (1263 amt20 absolute thresholds year-confounded: 2021 picks almost all amt-low, 2025/26 almost all amt-high; 1264 cap cuts drift by year too), so cell composition mixes period effects and cell gross gaps cannot be read as cap x amt interaction; 9-cell ex-post cross, multiple comparison uncorrected, best-cell picking is selection; overlapping 10d holds + 30-seed duplicate picks not independent, per-seed sign counts not independent evidence; contrib share denominator per-seed net total, medians not additive; PIT cap pubDate intraday/restatement unverified, Cf dividend adjustment unverified; amt20 wan approx engine/100, close-vs-VWAP unverified; 2026-12-09..11 placeholder unverified; delisted final-crash completeness, slippage beyond fixed cost, true OOS unverified; hist ~15000 param sets. Descriptive only: no double filter, no parameter selection, no rule change. Paper only, no orders, no passing candidate claimed.")
    print("TRIALS1287 trials=9 cells (3x3 ex-post cross of 1264 cap tercile x 1263 amt20 tercile) + historical ~15000 param sets; 0 new parameters, 0 search, no filter/rule/weight change, multiple comparison uncorrected; rule frozen maskA, engine 981, panel 942 ext, shares cache_fin_bs")
    print("DONE1287")

if __name__ == '__main__':
    main()
