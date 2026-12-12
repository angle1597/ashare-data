#!/usr/bin/env python3
"""1264 cold-pool market-cap tercile contrast (descriptive, paper only, no orders).

Frozen cold pool v2 = 62 maskA (main-board 3446 incl. delisted, PIT isST removed,
price>=3, listed>=120d, bad60==0, r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2;
gate t-1, entry t close, 8 slots hold 10d, sealed limit-up removed / limit-down
deferred, random pick, NO eps filter). Engine ~/workspace/helper981/run.py
Panel+run_cold; panel ~/workspace/helper942/cache_full5_v3_ext.npz +
bs_aligned_v3_ext.npz (to 2026-12-11; 12-09..11 placeholder unverified). 30 seeds.
Anchor: 0.5% terminal median ~1.9978 reproduced first and asserted.

Market-cap field audit (this item): the two panel npz have no share/cap field
(1027), BUT local cache_fin_bs.parquet has totalShare/liqaShare with
pubDate/statDate, so PIT cap = Cf[t-1] * latest totalShare with pubDate<=t-1
(same pubDate: max statDate) is constructible; float cap likewise with
liqaShare. cache_float.pkl is a dateless snapshot (no PIT), not used.
Primary contrast: ex-post terciles of PIT total cap among selected closed
trades pooled over 30 seeds (equal counts by construction), descriptive only,
no filter rule. Secondary: elig-universe cap-percentile tercile, float-cap
tercile, amt20-percentile tercile (proxy != cap). Overlapping holds and
cross-seed duplicate picks are not independent; naive t is inflated.
trials=1 descriptive; historical ~15000 param-set selection bias not removed.
Offline: reads local files only. Needs pyarrow for parquet (falls back to
/tmp/pylibs if present)."""
import os, sys, hashlib, pickle, warnings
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
def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    cache, bsfile = f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz"
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    float_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_float.pkl')
    for f in (cache, bsfile, fin_path, float_path):
        print(f"MANIFEST1264 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    for f in (cache, bsfile, f"{ext}/turn_aligned_v3_ext.npz"):
        d = np.load(f); print(f"FIELDS1264 {os.path.basename(f)} keys={sorted(d.files)}")
    p = Panel(cache, bsfile)
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1264 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={len(ret_dates)} panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_amount_turnover_NaN_unverified")
    print("CONV1264 cold=maskA_no_eps 8slots hold10 lag1close gate_t-1 random30seeds; PITcap_total=Cf[t-1]*totalShare_latest_pubDate<=t-1(same_pub_max_statDate) cap_float=Cf[t-1]*liqaShare; primary=expost_terciles_of_PITtotalcap_among_selected_closed_trades_pooled30seeds descriptive_no_filter; net=gross-0.005 win=net>0; contrib_share=sum(entcap*net)_tercile/sum_all per seed; trials=1")

    # ---- market-cap field audit ----
    fin = pd.read_parquet(fin_path)
    print(f"FIN1264 rows={len(fin)} cols={list(fin.columns)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} statDate={fin['statDate'].min()}..{fin['statDate'].max()}")
    for c in ('totalShare', 'liqaShare'):
        raw = fin[c]; num = pd.to_numeric(raw, errors='coerce'); fin[c] = num
        print(f"SHARE1264 {c} nan={int(num.isna().sum())} le0={int((num<=0).sum())} min={num.min():.4g} med={num.median():.4g} max={num.max():.4g}")
    print(f"SHARE1264 liqa_gt_total={int((fin['liqaShare']>fin['totalShare']*1.0001).sum())} dup_code_pubDate={int(fin.duplicated(['code','pubDate']).sum())} dup_code_statDate={int(fin.duplicated(['code','statDate']).sum())}")
    fin = fin.sort_values(['code', 'pubDate', 'statDate'])
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    days_arr = np.array(p.days)
    TS = np.full((p.T, p.N), np.nan); LS = np.full((p.T, p.N), np.nan)
    matched = 0
    for code, g in fin.groupby('code'):
        sym = str(code).replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values.astype(str), days_arr, side='right') - 1
        for arr, col in ((TS, 'totalShare'), (LS, 'liqaShare')):
            vals = g[col].values.astype(float)
            arr[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"PIT1264 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()} panel_syms={p.N} panel_without_fin={p.N-matched}")
    sl = slice(a, b+1)
    for nm, arr in (('totalShare', TS), ('liqaShare', LS)):
        print(f"COVER1264 {nm} finite_frac elig={np.isfinite(arr[sl][p.elig[sl]]).mean():.6f} maskA={np.isfinite(arr[sl][p.maskA[sl]]).mean():.6f} elig_cells={int(p.elig[sl].sum())} maskA_cells={int(p.maskA[sl].sum())}")
    # cache_float.pkl: dateless snapshot audit (not used)
    try:
        fl = pickle.load(open(float_path, 'rb'))
        latest = fin.groupby('code').tail(1).set_index('code')
        hit_t = hit_l = ncmp = 0
        for code6, v in fl.items():
            for pref in ('sh.', 'sz.'):
                code = pref + str(code6)
                if code in latest.index:
                    ncmp += 1
                    if abs(v - latest.loc[code, 'totalShare']) <= 0.01 * max(1.0, abs(v)): hit_t += 1
                    if abs(v - latest.loc[code, 'liqaShare']) <= 0.01 * max(1.0, abs(v)): hit_l += 1
                    break
        print(f"FLOATPKL1264 type=dict n={len(fl)} dateless_snapshot_no_PIT_not_used match_latest_totalShare_within1pct={hit_t}/{ncmp} match_latest_liqaShare_within1pct={hit_l}/{ncmp}")
    except Exception as e:
        print(f"FLOATPKL1264 audit_failed={type(e).__name__} not_used_unverified")

    CAP = p.Cf * TS; CAPF = p.Cf * LS
    # amt20 percentile pa recomputed exactly as Panel.build (for proxy contrast)
    AMTc = np.where(p.traded, p.Cf * np.nan_to_num(p.V), 0.0)
    cs = np.cumsum(AMTc, 0, dtype=float); amt20 = cs.copy(); amt20[20:] = cs[20:] - cs[:-20]; amt20 = amt20 / 20
    def pct_within(x, el):
        P_ = np.full_like(x, np.nan, dtype=float)
        for t in range(p.T):
            idx = np.where(el[t] & np.isfinite(x[t]))[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o + 0.5) / len(idx)
        return P_
    pa = pct_within(amt20, p.elig)
    cap_pct = pct_within(CAP, p.elig)
    for nm, m in (('elig', p.elig), ('maskA', p.maskA)):
        v = CAP[sl][m[sl]]; v = v[np.isfinite(v)] / 1e8
        print(f"CAPDIST1264 {nm} n={len(v)} cap_yi p10={np.percentile(v,10):.2f} p25={np.percentile(v,25):.2f} med={np.median(v):.2f} p75={np.percentile(v,75):.2f} p90={np.percentile(v,90):.2f}")
    mv = p.maskA[sl]
    lc = np.log(CAP[sl][mv]); pav = pa[sl][mv]; ok = np.isfinite(lc) & np.isfinite(pav)
    print(f"CORR1264 maskA_cells logcap_vs_amt20pa pearson={np.corrcoef(lc[ok], pav[ok])[0,1]:.4f} n={int(ok.sum())} cap_pct_in_elig_maskA_med={np.nanmedian(cap_pct[sl][mv]):.4f} p10={np.nanpercentile(cap_pct[sl][mv],10):.4f} p90={np.nanpercentile(cap_pct[sl][mv],90):.4f}")

    # ---- baseline cold, anchor, controls ----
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
    print(f"EW1264 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f} "
          + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), seg_yr(ew[None, :])[1]))
          + f" seg21-23={seg_yr(ew[None,:])[0][0]:.4f} seg24-26={seg_yr(ew[None,:])[0][1]:.4f}")
    store = {}
    for cost in COSTS:
        eqs, ntrs = [], []
        for sd in range(30):
            eq, tr = run_cold(p, a, b, cost, sd); eqs.append(eq); ntrs.append(len(tr))
        eqs = np.array(eqs); store[cost] = eqs
        tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
        seg, yrs = seg_yr(eqs); ts_, te_ = wk_t(eqs)
        print(f"LEG1264 cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
              + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs))
              + f" weekly_t_self_med={ts_:.2f} vsEW_t_med={te_:.2f} ntr_med={np.median(ntrs):.1f} ntr_min={min(ntrs)} ntr_max={max(ntrs)}")
    med05 = float(np.median(store[0.005][:, -1]))
    assert abs(med05 - 1.9978) < 5e-5, med05
    print(f"ASSERT1264 anchor cold 0.5% term_med={med05:.4f} expected~1.9978 match4dp")
    # random-cold control (elig pool, same gate/slots/hold, no maskA), 0.5%
    eqs = []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd, rand=True); eqs.append(eq)
    eqs = np.array(eqs); seg, yrs = seg_yr(eqs); ts_, te_ = wk_t(eqs)
    print(f"CTRL1264 random_cold cost=0.500% term_med={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
          f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} yr2026={yrs[5]:.4f} weekly_t_self_med={ts_:.2f} vsEW_t_med={te_:.2f}")
    # rolling 24m on median curve, 0.5% (pseudo-OOS)
    med_curve = np.median(store[0.005], axis=0); r = med_curve[1:] / med_curve[:-1] - 1
    rolls = []
    for y0 in range(2021, 2025):
        m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1); rolls.append(float(np.prod(1 + r[m])))
    print("ROLL1264 24m_median_curve_cost0.500% " + " ".join(f"{y0}-{y0+1}={v:.4f}" for y0, v in zip(range(2021, 2025), rolls)) + " pseudo_OOS")

    # ---- selected trades pooled over 30 seeds (0.5% entcap) ----
    rows = []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd)
        for (en, x, i, gr, ec) in tr:
            rows.append(dict(seed=sd, en=en, x=x, i=i, gross=gr, entcap=ec,
                             cap=CAP[en-1, i], capf=CAPF[en-1, i],
                             cap_pct=cap_pct[en-1, i], pa=pa[en-1, i],
                             yr=int(p.days[en][:4])))
    T = pd.DataFrame(rows); T['net'] = T['gross'] - 0.005
    print(f"TRADES1264 pooled30seeds n={len(T)} per_seed_med={T.groupby('seed').size().median():.1f} cap_finite={int(np.isfinite(T['cap']).sum())} capf_finite={int(np.isfinite(T['capf']).sum())} "
          f"cap_yi_med={T['cap'].median()/1e8:.2f} cap_pct_med={T['cap_pct'].median():.4f} pa_med={T['pa'].median():.4f} gross_mean={T['gross'].mean():.4f} win_net={float((T['net']>0).mean()):.4f}")
    okc = T[np.isfinite(T['cap']) & np.isfinite(T['pa'])]
    print(f"CORR1264 selected logcap_vs_pa pearson={np.corrcoef(np.log(okc['cap']), okc['pa'])[0,1]:.4f} logcap_vs_gross={np.corrcoef(np.log(okc['cap']), okc['gross'])[0,1]:.4f} pa_vs_gross={np.corrcoef(okc['pa'], okc['gross'])[0,1]:.4f} n={len(okc)}")

    def tercile_report(name, key, labels=('T1_small', 'T2_mid', 'T3_large')):
        d = T[np.isfinite(T[key])].copy()
        qs = np.nanpercentile(d[key], [100/3, 200/3])
        d['grp'] = np.where(d[key] <= qs[0], 0, np.where(d[key] <= qs[1], 1, 2))
        unit = 1e8 if key in ('cap', 'capf') else 1.0
        print(f"TERCILE1264 {name} key={key} cuts={[round(float(q/unit),4) for q in qs]} unit={'yi_yuan' if unit>1 else 'pct'} n={len(d)} missing={len(T)-len(d)}")
        per_seed_diff = []
        for sd, g in d.groupby('seed'):
            m = g.groupby('grp')['gross'].mean()
            if 0 in m and 2 in m: per_seed_diff.append(m[2] - m[0])
        for gi, lab in enumerate(labels):
            g = d[d['grp'] == gi]
            contrib_seed = []
            for sd, gs in d.groupby('seed'):
                tot = (gs['entcap'] * gs['net']).sum()
                part = (gs.loc[gs['grp'] == gi, 'entcap'] * gs.loc[gs['grp'] == gi, 'net']).sum()
                contrib_seed.append(part / tot if tot != 0 else np.nan)
            print(f"TERC1264 {name} {lab} n_pooled={len(g)} n_seed_med={g.groupby('seed').size().median():.1f} share={len(g)/len(d):.4f} "
                  f"key_med={g[key].median()/unit:.4f} key_min={g[key].min()/unit:.4f} key_max={g[key].max()/unit:.4f} "
                  f"gross_mean={g['gross'].mean():.4f} gross_med={g['gross'].median():.4f} net_mean={g['net'].mean():.4f} "
                  f"win_net={float((g['net']>0).mean()):.4f} win_gross={float((g['gross']>0).mean()):.4f} "
                  f"t_gross_naive={tstat(g['gross']):.2f} contrib_share_seed_med={np.nanmedian(contrib_seed):.4f} "
                  f"contrib_pooled={(g['entcap']*g['net']).sum():.4f} entcap_mean={g['entcap'].mean():.4f}")
        print(f"TERCDIFF1264 {name} T3_minus_T1_gross_mean_pooled={d[d.grp==2]['gross'].mean()-d[d.grp==0]['gross'].mean():.4f} per_seed_diff_med={np.median(per_seed_diff):.4f} per_seed_diff_pos={sum(v>0 for v in per_seed_diff)}/30")
        return d

    dcap = tercile_report('totalcap', 'cap')
    tercile_report('floatcap', 'capf')
    tercile_report('amt20pa_proxy', 'pa', labels=('T1_lowamt', 'T2_midamt', 'T3_hiamt'))
    # elig-universe cap percentile tercile (PIT rank, unbalanced by construction)
    d = T[np.isfinite(T['cap_pct'])].copy()
    d['grp'] = np.where(d['cap_pct'] <= 1/3, 0, np.where(d['cap_pct'] <= 2/3, 1, 2))
    for gi, lab in enumerate(('U1_pct<=1/3', 'U2_mid', 'U3_pct>2/3')):
        g = d[d['grp'] == gi]
        print(f"UTERC1264 {lab} n_pooled={len(g)} share={len(g)/len(d):.4f} cap_yi_med={g['cap'].median()/1e8:.2f} gross_mean={g['gross'].mean():.4f} gross_med={g['gross'].median():.4f} net_mean={g['net'].mean():.4f} win_net={float((g['net']>0).mean()):.4f} t_gross_naive={tstat(g['gross']):.2f}")
    # yearly / segment stability, primary total-cap tercile (pooled cuts)
    for period, m in [('2021', dcap.yr == 2021), ('2022', dcap.yr == 2022), ('2023', dcap.yr == 2023),
                      ('2024', dcap.yr == 2024), ('2025', dcap.yr == 2025), ('2026', dcap.yr == 2026),
                      ('seg21-23', dcap.yr <= 2023), ('seg24-26', dcap.yr >= 2024)]:
        parts = []
        for gi in range(3):
            g = dcap[m & (dcap.grp == gi)]
            parts.append(f"T{gi+1}_n={len(g)}_gross={g['gross'].mean():.4f}_win={float((g['net']>0).mean()):.4f}")
        print(f"YEARTERC1264 {period} " + " ".join(parts))
    print("NOTE1264 PIT cap uses latest totalShare/liqaShare with pubDate<=t-1 (same pubDate max statDate); pubDate intraday timing unverified; share counts as reported in cache_fin_bs (units=shares, spot-checked 600000), restatement/backfill in cache unverified; price Cf dividend adjustment unverified so cap level approximate, tercile rank robust to monotone price scaling only within same day not across days; ex-post tercile cuts on pooled selected trades, descriptive only, no filter; overlapping 10d holds + 30-seed duplicate picks not independent, naive t inflated; amt20 pa is turnover proxy not cap (1027), slot-hunger confound applies to any filtered rerun which was NOT run; 2026-12-09..11 placeholder unverified; delisted final-crash completeness, slippage beyond fixed cost, true OOS unverified; hist ~15000 param sets. Paper only, no orders, no passing candidate claimed.")
    print("TRIALS1264 trials=1; descriptive PIT-cap tercile stratification of frozen cold picks only, 0 new parameters, 0 search, no rule/filter/weight change; rule frozen maskA, engine 981, panel 942 ext, shares cache_fin_bs")
    print("DONE1264")

if __name__ == '__main__':
    main()
