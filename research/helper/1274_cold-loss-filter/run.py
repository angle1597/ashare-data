#!/usr/bin/env python3
"""1274 cold-pool v2 loss-filter comparison: no filter (anchor) vs loss filters.
Frozen: 62 maskA (main-board 3446 incl delisted, PIT isST excl, price>=3,
listed>=120d, bad60==0, elig-inner r20 pct>0.6 & off60 pct<=0.2 & amt20
pct<=0.2); gate main EW>MA20 judged t-1, entry t close, 8 slots hold10 close
sell, sealed-LU excl / LD-suspension defer, random pick when pool>free slots.
Engine helper981 Panel+run_cold verbatim; panel helper942 ext to 2026-12-11
(2026-12-09..11 isST placeholder False, amount missing, unverified).
Loss definitions (PIT: latest pubDate<=signal day t-1, cache_fin_bs.parquet):
  eps  = epsTTM>0 (1132 cell re-checked on extended panel)
  np   = latest report (annual or quarterly) netProfit>0; netProfit is
         year-to-date cumulative within fiscal year (statDate quarter mix
         printed), NOT TTM and NOT single-quarter
  ann  = latest annual report (statDate month=12) netProfit>0
Each definition x missing handling: excl (missing/NaN dropped) vs keep
(missing retained, only known-loss dropped). Anchor = no filter.
Descriptive only: does not change frozen rules (1216 memo: eps two-leg is the
only paper line, cold single leg not upgraded). 30 seeds, costs 0.25/0.5/1%.
Offline; pyarrow from /tmp/pylibs if present. Paper only, no orders."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1274 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; b8 = p.di["2026-12-08"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(d[:4]) for d in ret_dates])
    print(f"WINDOW1274 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_amount_missing_unverified")
    print("CONV1274 anchor=maskA no filter; eps=maskA&PIT epsTTM>0; np=maskA&PIT latest-report netProfit>0 "
          "(YTD cumulative, not TTM/single-quarter); ann=maskA&PIT latest-annual(statDate Dec) netProfit>0; "
          "PIT latest pubDate<=signal t-1, same-day-pub tie-break latest statDate, intraday timing unverified; "
          "each x missing excl/keep; gate EW>MA20 t-1, t close entry, 8slot hold10, sealedLU excl/LD-susp defer, rng pick; "
          "30 seeds paired across cells; descriptive only, no frozen-rule change (1216 memo)")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'statDate', 'netProfit', 'epsTTM'])
    for c in ('netProfit', 'epsTTM'):
        fin[c] = pd.to_numeric(fin[c], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin['statDate'] = fin['statDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate', 'statDate'])
    print(f"FIN1274 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
          f"statDate={fin['statDate'].min()}..{fin['statDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())} "
          f"netProfit_nan={int(fin['netProfit'].isna().sum())} annual_rows={int((fin['statDate'].str[5:7]=='12').sum())}")
    days_arr = np.array(p.days); sym_idx = {s: i for i, s in enumerate(p.syms)}
    def build(frame, col):
        """PIT forward-fill latest pubDate<=day; also returns pub/stat of that row."""
        val = np.full((p.T, p.N), np.nan); pub = np.full((p.T, p.N), '', dtype=object)
        stat = np.full((p.T, p.N), '', dtype=object); matched = 0
        for code, g in frame.groupby('code', sort=False):
            sym = code.replace('.', '')
            if sym not in sym_idx:
                continue
            matched += 1
            k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
            ok = k >= 0; kk = np.maximum(k, 0)
            val[:, sym_idx[sym]] = np.where(ok, g[col].values.astype(float)[kk], np.nan)
            pub[:, sym_idx[sym]] = np.where(ok, g['pubDate'].values[kk], '')
            stat[:, sym_idx[sym]] = np.where(ok, g['statDate'].values[kk], '')
        return val, pub, stat, matched
    eps, eps_pub, eps_stat, m1 = build(fin, 'epsTTM')
    npv, np_pub, np_stat, m2 = build(fin, 'netProfit')
    annv, ann_pub, ann_stat, m3 = build(fin[fin['statDate'].str[5:7] == '12'], 'netProfit')
    print(f"FINMATCH1274 codes_matched_to_panel eps={m1} np={m2} annual={m3} of {fin['code'].nunique()} fin codes")

    base = p.maskA.copy()
    defs = [('eps', eps), ('np', npv), ('ann', annv)]
    cells = [('anchor', base)]
    for nm, x in defs:
        cells.append((f'{nm}_excl', base & np.isfinite(x) & (x > 0)))
        cells.append((f'{nm}_keep', base & ~(np.isfinite(x) & (x <= 0))))
    sl = slice(a, b + 1)
    n0 = int(base[sl].sum())
    for nm, x in defs:
        pos = int((base[sl] & np.isfinite(x[sl]) & (x[sl] > 0)).sum())
        loss = int((base[sl] & np.isfinite(x[sl]) & (x[sl] <= 0)).sum())
        miss = int((base[sl] & ~np.isfinite(x[sl])).sum())
        print(f"POOL1274 {nm} maskA_cells={n0} pos_cells={pos} kept={pos/n0:.4f} loss_cells={loss}={loss/n0:.4f} "
              f"missing_cells={miss} signal_days_anchor={int((base[sl].sum(1)>0).sum())} "
              f"signal_days_pos={int(((base & np.isfinite(x) & (x>0))[sl].sum(1)>0).sum())}")
    for nm, mask in cells[1:]:
        twin = nm.replace('_keep', '_excl')
        if nm.endswith('_keep'):
            same = bool(np.array_equal(mask, dict(cells)[twin]))
            print(f"MISSING1274 {nm} identical_to_{twin}={same} (pool missing=0 => excl/keep same mask, results shared)")
    # overlap of loss flags inside pool + latest-report stat quarter / staleness
    pool = base[sl]
    el = pool & np.isfinite(eps[sl]) & (eps[sl] <= 0)
    nl = pool & np.isfinite(npv[sl]) & (npv[sl] <= 0)
    al = pool & np.isfinite(annv[sl]) & (annv[sl] <= 0)
    print(f"OVERLAP1274 pool={n0} eps_loss={int(el.sum())} np_loss={int(nl.sum())} ann_loss={int(al.sum())} "
          f"eps&np={int((el&nl).sum())} eps_only={int((el&~nl).sum())} np_only={int((nl&~el).sum())} "
          f"eps&ann={int((el&al).sum())} np&ann={int((nl&al).sum())} neither_eps_np={int((pool&~el&~nl).sum())}")
    qs = pd.Series(np_stat[sl][pool]).str[5:7].value_counts().to_dict()
    day_idx = np.arange(a, b + 1)
    # map pubDate to last panel day <= pubDate (pub may fall on non-trading day)
    uniq_pub = {x: int(np.searchsorted(days_arr, x, side='right') - 1) for x in np.unique(np_pub[sl][pool]) if x}
    pub_idx = np.vectorize(lambda x: uniq_pub.get(x, -1))(np_pub[sl])
    age = (day_idx[:, None] - pub_idx)[pool & (pub_idx >= 0)]
    print(f"NPSTAT1274 latest_report_stat_month_mix_in_pool={ {k:int(qs.get(k,0)) for k in ('03','06','09','12')} } "
          f"pub_age_panel_days_med={np.median(age):.1f} p90={np.percentile(age,90):.1f} max={age.max()} "
          f"(age=panel trading days since last panel day <=pubDate)")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = h.weekly_log(ew, dates)
    ew_y = {y: float(np.prod(1 + p.mret[a+1:b+1][ret_yrs == y])) for y in range(2021, 2027)}
    print(f"EW1274 term={ew[-1]:.4f} mdd={h.mdd(ew):.4f} nweeks={len(ew_w)} "
          + " ".join(f"yr{y}={ew_y[y]:.4f}" for y in range(2021, 2027)))

    # fast equivalent of h.weekly_log (W-FRI last, log, diff): week-end indices once
    _dummy = pd.Series(np.zeros(len(dates)), index=pd.to_datetime(dates))
    _wk = _dummy.resample('W-FRI').last()
    _labels = _wk.index
    _pos = {d: i for i, d in enumerate(pd.to_datetime(dates))}
    # last trading-day index in each W-FRI bin: bin label is the Friday >= date
    _lab_of = pd.to_datetime(dates) + pd.to_timedelta((4 - pd.to_datetime(dates).dayofweek) % 7, unit='D')
    _end_idx = []
    for lab in _labels:
        cand = np.where(_lab_of == lab)[0]
        _end_idx.append(int(cand[-1]) if len(cand) else -1)
    _end_idx = np.array(_end_idx)
    # empty W-FRI bins (full-holiday weeks) -> NaN -> dropped by diff/dropna, as helper981
    _wcache = {}
    def weekly_logs(eqs):
        if id(eqs) not in _wcache:
            lv = np.log(np.maximum(eqs[:, np.maximum(_end_idx, 0)], 1e-12))
            lv[:, _end_idx < 0] = np.nan
            _wcache[id(eqs)] = [pd.Series(np.diff(lv[k]), index=_labels[1:]).dropna() for k in range(len(eqs))]
        return _wcache[id(eqs)]
    def weekly_ts(eqs, other=None):
        ts = []
        for k in range(len(eqs)):
            lw = weekly_logs(eqs)[k]
            if other is None:
                v = lw.values
            else:
                df = pd.concat([lw, other[k] if isinstance(other, list) else other],
                               axis=1, join='inner').dropna()
                v = (df.iloc[:, 0] - df.iloc[:, 1]).values
            ts.append(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))
        return ts

    # run unique masks only (keep==excl shares), map back to all 7 cells
    uniq = {}
    for nm, mask in cells:
        key = mask.tobytes()
        uniq.setdefault(key, (nm, mask))
    print(f"CELLS1274 cells={len(cells)} unique_masks={len(uniq)} names={[nm for nm,_ in cells]}")
    store = {}   # (cell, cost) -> (eqs, ntrs)
    for cost in h.COSTS:
        for key, (nm, mask) in uniq.items():
            p.maskA = mask
            eqs, ntrs = [], []
            for sd in range(30):
                eq, tr = h.run_cold(p, a, b, cost, sd)
                eqs.append(eq); ntrs.append(len(tr))
            for cn, cm in cells:
                if cm.tobytes() == key:
                    store[(cn, cost)] = (np.array(eqs), ntrs)
        p.maskA = base
    # random-elig control 0.5%
    reqs, rntrs = [], []
    for sd in range(30):
        eq, tr = h.run_cold(p, a, b, 0.005, sd, rand=True)
        reqs.append(eq); rntrs.append(len(tr))
    reqs = np.array(reqs)
    rand_w = weekly_logs(reqs)
    _ref = h.weekly_log(reqs[0], dates)
    assert len(_ref) == len(rand_w[0]) and np.max(np.abs(_ref.values - rand_w[0].values)) < 1e-12
    print(f"CHECK1274 fast_weekly_log_vs_helper981 maxdiff={np.max(np.abs(_ref.values-rand_w[0].values)):.2e} nweeks={len(_ref)}")
    tm, t10, t90 = h.stats(reqs[:, -1])
    print(f"RAND1274 elig_random cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={h.stats([h.mdd(e) for e in reqs])[0]:.4f} ntr_med={np.median(rntrs):.1f} ntr_seed0={rntrs[0]}")

    anchor_eqs = {c: store[('anchor', c)][0] for c in h.COSTS}
    for nm, _ in cells:
        for cost in h.COSTS:
            eqs, ntrs = store[(nm, cost)]
            rets = eqs[:, 1:] / eqs[:, :-1] - 1
            tm, t10, t90 = h.stats(eqs[:, -1]); dm, d10, d90 = h.stats([h.mdd(e) for e in eqs])
            seg = {s: [np.prod(1 + rets[k, m]) for k in range(30)]
                   for s, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
            yrs = {y: np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(30)])
                   for y in range(2021, 2027)}
            t_self = weekly_ts(eqs); t_ew = weekly_ts(eqs, ew_w)
            extra = ""
            if cost == 0.005:
                extra = f" vsRAND_t_med={np.median(weekly_ts(eqs, rand_w)):.2f}"
            med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
            roll = {f"{y0}-{y0+1}": float(np.prod(1 + r[(ret_yrs >= y0) & (ret_yrs <= y0 + 1)]))
                    for y0 in range(2021, 2025)}
            # paired vs anchor, same seed & cost
            ae = anchor_eqs[cost]
            dterm = eqs[:, -1] - ae[:, -1]
            dmdd = np.array([h.mdd(e) for e in eqs]) - np.array([h.mdd(e) for e in ae])
            print(f"CURVE1274 {nm} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                  f"seg21-23={np.median(seg['21-23']):.4f} seg21-23_p10={np.percentile(seg['21-23'],10):.4f} seg21-23_p90={np.percentile(seg['21-23'],90):.4f} "
                  f"seg24-26={np.median(seg['24-26']):.4f} seg24-26_p10={np.percentile(seg['24-26'],10):.4f} seg24-26_p90={np.percentile(seg['24-26'],90):.4f} "
                  + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={np.median(t_self):.2f} vsEW_t_med={np.median(t_ew):.2f}{extra} "
                  f"ntr_med={np.median(ntrs):.1f} ntr_seed0={ntrs[0]} ntr_min={min(ntrs)} ntr_max={max(ntrs)} "
                  f"paired_dterm_vs_anchor_med={np.median(dterm):+.4f} p10={np.percentile(dterm,10):+.4f} p90={np.percentile(dterm,90):+.4f} "
                  f"paired_dmdd_vs_anchor_med={np.median(dmdd):+.4f} p10={np.percentile(dmdd,10):+.4f} p90={np.percentile(dmdd,90):+.4f} "
                  + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
    # paired weekly log-diff t vs anchor at 0.5% (same seed)
    anch_w = weekly_logs(anchor_eqs[0.005])
    for nm, _ in cells[1:]:
        eqs, _ = store[(nm, 0.005)]
        print(f"PAIRED1274 {nm} cost=0.500% weekly_logdiff_vs_anchor_t_med={np.median(weekly_ts(eqs, anch_w)):.2f} "
              f"seeds_term_above_anchor={int((eqs[:,-1]>anchor_eqs[0.005][:,-1]).sum())}/30 "
              f"seeds_mdd_better_than_anchor={int((np.array([h.mdd(e) for e in eqs])>np.array([h.mdd(e) for e in anchor_eqs[0.005]])).sum())}/30")
    # anchor + 1132 re-check asserts
    am = float(np.median(anchor_eqs[0.005][:, -1])); adm = float(np.median([h.mdd(e) for e in anchor_eqs[0.005]]))
    em = float(np.median(store[('eps_excl', 0.005)][0][:, -1]))
    edm = float(np.median([h.mdd(e) for e in store[('eps_excl', 0.005)][0]]))
    print(f"ANCHOR1274 anchor_term_med_0.5={am:.4f} expected1.9978 diff={am-1.9978:+.4f} anchor_mdd_med={adm:.4f} expected-0.2458 "
          f"ntr_seed0={store[('anchor',0.005)][1][0]} expected687")
    print(f"RECHECK1132 eps_excl_term_med_0.5={em:.4f} expected1132_1.9868 diff={em-1.9868:+.4f} eps_mdd_med={edm:.4f} expected-0.1923 "
          f"ntr_seed0={store[('eps_excl',0.005)][1][0]} expected613")
    assert abs(am - 1.9978) < 5e-5 and abs(adm + 0.2458) < 5e-5 and store[('anchor', 0.005)][1][0] == 687
    assert abs(em - 1.9868) < 5e-5 and abs(edm + 0.1923) < 5e-5 and store[('eps_excl', 0.005)][1][0] == 613
    # truncated sensitivity 0.5% (drop placeholder days), unique masks
    for key, (nm, mask) in uniq.items():
        p.maskA = mask
        terms, mdds, n0_ = [], [], None
        for sd in range(30):
            eq, tr = h.run_cold(p, a, b8, 0.005, sd)
            terms.append(eq[-1]); mdds.append(h.mdd(eq))
            if sd == 0: n0_ = len(tr)
        print(f"TRUNC1274 {nm} to2026-12-08 cost=0.500% term_med={np.median(terms):.4f} "
              f"p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} mdd_med={np.median(mdds):.4f} ntr_seed0={n0_}")
    p.maskA = base
    print("TRIALS1274 trials=6 filter cells (3 loss definitions x 2 missing handlings; missing=0 in pool so 3 unique filter masks) "
          "+1 anchor; descriptive comparison only, 0 threshold search (sign cut only, pre-existing 1132 eps cell + netProfit sign), "
          "no frozen-rule change; rules known on 2021-2026 sample, hist ~15000 param-set selection bias not removed, pseudo-OOS")
    print("NOTE1274 2026-12-09..11 isST placeholder False/amount missing unverified (trunc sensitivity above); "
          "fin PIT pubDate<=t-1 same-day intraday timing unverified; netProfit YTD-cumulative not TTM, latest-report mixes stat quarters; "
          "restated financials / pubDate revisions unverified; delisted final-crash completeness unverified; dividend adjustment unverified; "
          "slippage beyond fixed cost unverified; 8-slot leg conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1274")

if __name__ == "__main__":
    main()
