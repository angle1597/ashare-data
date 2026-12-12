#!/usr/bin/env python3
"""1318 panic-leg deferral-chain partial-fill composition, full period:
mechanical mapping from the trigger-gap distribution to the fill rate
under occupancy fixed at exactly the frozen 10 trading days. Reuses the
1308 run verbatim (tags renumbered 1308->1318, all anchors asserted:
two-leg term 2.1780, cold 1.9978, dpanic cum12 -0.1288, deps +0.1833,
gate-closed fill 32/67, gate-open 10/12) and adds one descriptive
counterfactual section: greedy 10-day lockout on the actual 79 trigger
entry days (first fills; later trigger fills iff >=10 trading days since
the previous counterfactual fill, each fill = 3 slots occupied exactly
10 days, exit before entry on day+10), compared with the actual fill
ledger overall / by entry-day gate / by year / by segment; fill rate by
state (gap since previous counterfactual fill: step function 0 below 10,
1 at >=10) vs by marginal gap since previous trigger (sufficient but not
necessary, skipped triggers do not reset the clock); naive marginal-only
mapping confusion; cycle / skipped-age / overshoot / occupancy
accounting. Holding period is the frozen 10 only, NOT scanned.
Descriptive only, trials=1, 0 new parameters, no search, no
filter/weight/rule change, frozen legs unchanged (1216). Paper only,
no orders. Historical replay, not true OOS. Offline."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'eng981', os.path.expanduser('~/workspace/helper981/run.py'))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def combine_k(leg_rets, dates, rebal_cost):
    """1137/1203 verbatim."""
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

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1318 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(d[:4]) for d in ret_dates])
    ret_months = [d[:7] for d in ret_dates]
    print(f"WINDOW1318 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"panic_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"placeholder_2026-12-09..11_isST_False_amount_missing_unverified")
    print("CONV1318 eps-two=epscold(1132 maskA&PIT_epsTTM>0)+panic sleeve1/2 monthly rebalance "
          "prior close drift tau*c (1137/1203 combine_k); cold-single=62 maskA no-eps full weight; "
          "30 paired seeds panic deterministic; monthly factor=prod daily rets in month; "
          "cum12 rebased 2025-11-28 close; last12=2025-12..2026-11 full + 2026-12 partial separate; "
          "descriptive only, no single-leg upgrade, 1216 unchanged, trials=1; 1318 adds deferral-chain partial-fill composition: 2024-11-27 slot/deferral chain detail plus full-period partial-fill/deferral-fill counts (1313 body retained verbatim, tags renumbered)")

    # eps PIT panel, 1203/1274 construction (latest pubDate<=day; signal day t-1)
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1318 rows={len(fin)} codes={fin['code'].nunique()} "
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
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1)
    n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1318 fin_codes_matched={matched}/{fin['code'].nunique()} maskA_cells={n0} "
          f"eps_pos_cells={n1} kept={n1/n0:.4f} signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} "
          f"signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1318 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} "
          f"weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")

    # fast weekly log (1274 method), asserted vs engine once below
    _dt = pd.to_datetime(dates)
    _labels = pd.Series(np.zeros(len(dates)), index=_dt).resample('W-FRI').last().index
    _lab_of = _dt + pd.to_timedelta((4 - _dt.dayofweek) % 7, unit='D')
    _end_idx = np.array([int(np.where(_lab_of == lab)[0][-1])
                         if (_lab_of == lab).any() else -1 for lab in _labels])
    def weekly_logs(eqs):
        lv = np.log(np.maximum(eqs[:, np.maximum(_end_idx, 0)], 1e-12))
        lv[:, _end_idx < 0] = np.nan
        return [pd.Series(np.diff(lv[k]), index=_labels[1:]).dropna()
                for k in range(len(eqs))]
    def weekly_ts(eqs, other=None):
        logs = weekly_logs(eqs); ts = []
        for k in range(len(eqs)):
            if other is None:
                v = logs[k].values
            else:
                df = pd.concat([logs[k], other[k] if isinstance(other, list) else other],
                               axis=1, join='inner').dropna()
                v = (df.iloc[:, 0] - df.iloc[:, 1]).values
            ts.append(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))
        return ts
    _chk = weekly_logs(ew[None, :])[0]
    assert len(_chk) == len(ew_w) and np.max(np.abs(_chk.values - ew_w.values)) < 1e-12
    print(f"CHECK1318 fast_weekly_log_vs_helper981 maxdiff={np.max(np.abs(_chk.values-ew_w.values)):.2e} nweeks={len(ew_w)}")

    def factors(eqs, keys):
        rets = eqs[:, 1:] / eqs[:, :-1] - 1; out = {}
        for k in sorted(set(keys)):
            m = np.array([x == k for x in keys])
            out[k] = np.prod(1 + rets[:, m], axis=1)
        return out

    exp_term = {0.0025: dict(cold=None, epscold=2.3912, panic=2.4369, two=2.5198),
                0.005: dict(cold=1.9978, epscold=1.9868, panic=2.2082, two=2.1780),
                0.01: dict(cold=None, epscold=1.3652, panic=1.8118, two=1.6293)}
    store = {}; panic_trades_by_cost = {}
    for cost in eng.COSTS:
        curves = {}; ntrs = {}
        for leg, mask in (("cold", mask_orig), ("epscold", mask_eps), ("panic", mask_orig)):
            p.maskA = mask
            seeds = [0] if leg == "panic" else range(30)
            eqs, nt = [], []
            for sd in seeds:
                if leg == "panic":
                    eq, tr, _pd = eng.run_panic(p, a, b, cost, sd); panic_trades_by_cost[cost]=tr
                else:
                    eq, tr = eng.run_cold(p, a, b, cost, sd)
                eqs.append(eq); nt.append(len(tr))
            curves[leg] = np.array(eqs); ntrs[leg] = nt
        p.maskA = mask_orig
        two, turns = [], []
        for sd in range(30):
            lr = np.array([curves["epscold"][sd][1:]/curves["epscold"][sd][:-1]-1,
                           curves["panic"][0][1:]/curves["panic"][0][:-1]-1])
            eq, tn = combine_k(lr, dates, cost)
            two.append(eq); turns += tn
        curves["two"] = np.array(two)
        store[cost] = (curves, ntrs)
        print(f"REBAL1318 cost={cost:.3%} turn_mean={np.mean(turns):.4f} n_rebal_per_seed={len(turns)//30}")
        for name in ("two", "cold", "epscold", "panic"):
            eqs = curves[name]
            rets = eqs[:, 1:] / eqs[:, :-1] - 1
            tm, t10, t90 = q(eqs[:, -1]); dm, d10, d90 = q([eng.mdd(e) for e in eqs])
            seg = {s: [np.prod(1 + rets[k, m]) for k in range(len(eqs))]
                   for s, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
            yrs = factors(eqs, [d[:4] for d in ret_dates])
            eqs30 = np.repeat(eqs, 30, axis=0) if len(eqs) == 1 else eqs
            t_self = weekly_ts(eqs30); t_ew = weekly_ts(eqs30, ew_w)
            medc = np.median(eqs30, axis=0); r = medc[1:] / medc[:-1] - 1
            roll = {f"{y0}-{y0+1}": float(np.prod(1 + r[(ret_yrs >= y0) & (ret_yrs <= y0 + 1)]))
                    for y0 in range(2021, 2025)}
            exp = exp_term[cost][name]
            if exp is not None:
                assert abs(tm - exp) < 5e-5, (name, cost, tm, exp)
            nt = ntrs.get(name, [])
            print(f"CURVE1318 {name} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"min={eqs[:, -1].min():.4f} max={eqs[:, -1].max():.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                  f"seg21-23={med(seg['21-23']):.4f} seg21-23_p10={np.percentile(seg['21-23'],10):.4f} seg21-23_p90={np.percentile(seg['21-23'],90):.4f} "
                  f"seg24-26={med(seg['24-26']):.4f} seg24-26_p10={np.percentile(seg['24-26'],10):.4f} seg24-26_p90={np.percentile(seg['24-26'],90):.4f} "
                  + " ".join(f"yr{y}={med(yrs[str(y)]):.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={med(t_self):.2f} vsEW_t_med={med(t_ew):.2f} "
                  + (f"ntr_med={np.median(nt):.1f} ntr_seed0={nt[0]} ntr_min={min(nt)} ntr_max={max(nt)} " if nt else "ntr=na(combo) ")
                  + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items())
                  + (f" anchor_expected={exp:.4f} diff={tm-exp:+.4f}" if exp is not None else ""))
    curves, ntrs = store[0.005]
    # 2026 (to 12-11) anchors 1215/1203
    y26 = {nm: med(factors(curves[nm], [d[:4] for d in ret_dates])["2026"])
           for nm in ("two", "epscold", "panic", "cold")}
    print(f"ANCHOR1318 cold_term={med(curves['cold'][:, -1]):.4f} exp1.9978 "
          f"epscold_term={med(curves['epscold'][:, -1]):.4f} exp1.9868 "
          f"two_term={med(curves['two'][:, -1]):.4f} exp2.1780 "
          f"yr2026_to12-11 two={y26['two']:.4f} exp1.0506 epscold={y26['epscold']:.4f} exp1.1661 "
          f"panic={y26['panic']:.4f} exp0.9284 cold={y26['cold']:.4f}")
    assert abs(y26['two'] - 1.0506) < 5e-5 and abs(y26['epscold'] - 1.1661) < 5e-5 \
        and abs(y26['panic'] - 0.9284) < 5e-5

    # random two-leg control 0.5% (1203 verbatim pools)
    p.maskA = mask_orig
    rcold = np.array([eng.run_cold(p, a, b, 0.005, sd, rand=True)[0] for sd in range(30)])
    rpanic = np.array([eng.run_panic(p, a, b, 0.005, sd, rand=True)[0] for sd in range(30)])
    req = np.array([combine_k(np.array([rcold[sd][1:]/rcold[sd][:-1]-1,
                                         rpanic[sd][1:]/rpanic[sd][:-1]-1]),
                               dates, 0.005)[0] for sd in range(30)])
    assert abs(med(req[:, -1]) - 1.1660) < 5e-5
    rrets = req[:, 1:] / req[:, :-1] - 1
    rseg = {s: med([np.prod(1 + rrets[k, m]) for k in range(30)])
            for s, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
    ry = factors(req, [d[:4] for d in ret_dates])
    print(f"RAND1318 rand-two-leg cost=0.500% term_med={med(req[:, -1]):.4f} "
          f"p10={np.percentile(req[:, -1],10):.4f} p90={np.percentile(req[:, -1],90):.4f} "
          f"mdd_med={med([eng.mdd(e) for e in req]):.4f} seg21-23={rseg['21-23']:.4f} seg24-26={rseg['24-26']:.4f} "
          f"yr2026={med(ry['2026']):.4f} weekly_t_self_med={med(weekly_ts(req)):.2f} "
          f"vsEW_t_med={med(weekly_ts(req, ew_w)):.2f} anchor1203=1.1660")

    # ---- last-12 monthly comparison, 0.5% ----
    months = ["2025-12"] + [f"2026-{m:02d}" for m in range(1, 13)]
    mf = {nm: factors(curves[nm], ret_months) for nm in ("two", "cold", "epscold", "panic")}
    ew_m = factors(ew[None, :], ret_months)
    base_i = max(i for i, d in enumerate(dates) if d < "2025-12-01")
    print(f"LAST12BASE1318 base_date={dates[base_i]} two_nav_med={med(curves['two'][:, base_i]):.4f} "
          f"cold_nav_med={med(curves['cold'][:, base_i]):.4f} epscold_nav_med={med(curves['epscold'][:, base_i]):.4f} "
          f"panic_nav={curves['panic'][0, base_i]:.4f} ew_nav={ew[base_i]:.4f}")
    print("MONTH1318 cols: month ndays gate_open panic_entry_days two_med two_p10 two_p90 "
          "cold_med cold_p10 cold_p90 epscold_med panic ew diff_two_minus_cold_med diff_p10 diff_p90 "
          "seeds_two_gt_cold cum_two_med cum_two_p10 cum_two_p90 cum_cold_med cum_cold_p10 cum_cold_p90 "
          "cum_epscold_med cum_panic cum_ew cumdiff_med cumdiff_p10 cumdiff_p90 seeds_cum_two_gt_cold")
    for mo in months:
        idx = [t for t, x in enumerate(ret_months) if x == mo]
        tdays = [a + i for i, d in enumerate(dates) if d[:7] == mo]
        gate = sum(1 for t in tdays if t > a and p.above[t-1])
        pan = sum(1 for t in tdays if t > a and p.nDN[t-1] >= 50)
        end_i = idx[-1] + 1
        cum = {nm: curves[nm][:, end_i] / curves[nm][:, base_i]
               for nm in ("two", "cold", "epscold", "panic")}
        diff = mf["two"][mo] - mf["cold"][mo]
        cdiff = cum["two"] - cum["cold"]
        t_, t1, t9 = q(mf["two"][mo]); c_, c1, c9 = q(mf["cold"][mo])
        d_, d1, d9 = q(diff)
        ct, ct1, ct9 = q(cum["two"]); cc, cc1, cc9 = q(cum["cold"]); cd, cd1, cd9 = q(cdiff)
        print(f"MONTH1318 {mo} ndays={len(idx)} gate_open={gate} panic_entry_days={pan} "
              f"two_med={t_:.4f} two_p10={t1:.4f} two_p90={t9:.4f} "
              f"cold_med={c_:.4f} cold_p10={c1:.4f} cold_p90={c9:.4f} "
              f"epscold_med={med(mf['epscold'][mo]):.4f} panic={mf['panic'][mo][0]:.4f} ew={ew_m[mo][0]:.4f} "
              f"diff_med={d_:+.4f} diff_p10={d1:+.4f} diff_p90={d9:+.4f} "
              f"seeds_two_gt_cold={int((diff > 0).sum())}/30 "
              f"cum_two_med={ct:.4f} cum_two_p10={ct1:.4f} cum_two_p90={ct9:.4f} "
              f"cum_cold_med={cc:.4f} cum_cold_p10={cc1:.4f} cum_cold_p90={cc9:.4f} "
              f"cum_epscold_med={med(cum['epscold']):.4f} cum_panic={cum['panic'][0]:.4f} "
              f"cum_ew={ew[end_i]/ew[base_i]:.4f} "
              f"cumdiff_med={cd:+.4f} cumdiff_p10={cd1:+.4f} cumdiff_p90={cd9:+.4f} "
              f"seeds_cum_two_gt_cold={int((cdiff > 0).sum())}/30")
    for label, endmo in (("full12_2025-12..2026-11", "2026-11"),
                         ("incl_partial_..2026-12-11", "2026-12")):
        mos = [m for m in months if m <= endmo]
        end_i = [t for t, x in enumerate(ret_months) if x == endmo][-1] + 1
        cum = {nm: curves[nm][:, end_i] / curves[nm][:, base_i]
               for nm in ("two", "cold", "epscold", "panic")}
        cdiff = cum["two"] - cum["cold"]
        ratio = cum["two"] / cum["cold"]
        print(f"SUM1318 {label} cum_two_med={med(cum['two']):.4f} cum_two_p10={np.percentile(cum['two'],10):.4f} "
              f"cum_two_p90={np.percentile(cum['two'],90):.4f} cum_cold_med={med(cum['cold']):.4f} "
              f"cum_cold_p10={np.percentile(cum['cold'],10):.4f} cum_cold_p90={np.percentile(cum['cold'],90):.4f} "
              f"cum_epscold_med={med(cum['epscold']):.4f} cum_panic={cum['panic'][0]:.4f} "
              f"cum_ew={ew[end_i]/ew[base_i]:.4f} cumdiff_med={med(cdiff):+.4f} "
              f"cumdiff_p10={np.percentile(cdiff,10):+.4f} cumdiff_p90={np.percentile(cdiff,90):+.4f} "
              f"cumratio_med={med(ratio):.4f} cum_two_p90_minus_p10={np.percentile(cum['two'],90)-np.percentile(cum['two'],10):.4f} "
              f"cum_cold_p90_minus_p10={np.percentile(cum['cold'],90)-np.percentile(cum['cold'],10):.4f} "
              f"seeds_cum_two_gt_cold={int((cdiff > 0).sum())}/30 "
              f"pos_months_two_med={sum(1 for m in mos if med(mf['two'][m]) > 1)}/{len(mos)} "
              f"pos_months_cold_med={sum(1 for m in mos if med(mf['cold'][m]) > 1)}/{len(mos)} "
              f"pos_months_ew={sum(1 for m in mos if ew_m[m][0] > 1)}/{len(mos)} "
              f"months_two_med_gt_cold_med={sum(1 for m in mos if med(mf['two'][m]) > med(mf['cold'][m]))}/{len(mos)} "
              f"worst_month_two_med={min(mos, key=lambda m: med(mf['two'][m]))}={min(med(mf['two'][m]) for m in mos):.4f} "
              f"worst_month_cold_med={min(mos, key=lambda m: med(mf['cold'][m]))}={min(med(mf['cold'][m]) for m in mos):.4f} "
              f"best_month_two_med={max(mos, key=lambda m: med(mf['two'][m]))}={max(med(mf['two'][m]) for m in mos):.4f} "
              f"best_month_cold_med={max(mos, key=lambda m: med(mf['cold'][m]))}={max(med(mf['cold'][m]) for m in mos):.4f}")
        if endmo == "2026-11":
            assert abs(med(cum['cold']) - 0.9986) < 5e-5, med(cum['cold'])
            print(f"ANCHOR1318 cold_cum12_med={med(cum['cold']):.4f} exp1262=0.9986 diff={med(cum['cold'])-0.9986:+.4f}")
    # last12 drawdown segments (rebased, per-seed MDD + median-curve peak/trough)
    for label, endmo in (("full12", "2026-11"), ("incl_partial", "2026-12")):
        end_i = [t for t, x in enumerate(ret_months) if x == endmo][-1] + 1
        for nm in ("two", "cold", "epscold", "panic"):
            reb = curves[nm][:, base_i:end_i+1] / curves[nm][:, base_i][:, None]
            mdds = [eng.mdd(e) for e in reb]
            medc = np.median(reb, axis=0)
            pk = np.maximum.accumulate(medc); dd = medc / pk - 1
            tr = int(np.argmin(dd)); pki = int(np.argmax(medc[:tr+1])) if tr > 0 else 0
            print(f"DD1318 {label} {nm} mdd_med={med(mdds):.4f} mdd_p10={np.percentile(mdds,10):.4f} "
                  f"mdd_p90={np.percentile(mdds,90):.4f} medcurve_mdd={dd[tr]:.4f} "
                  f"medcurve_peak={dates[base_i+pki]}={medc[pki]:.4f} medcurve_trough={dates[base_i+tr]}={medc[tr]:.4f} "
                  f"medcurve_end={medc[-1]:.4f} medcurve_min={medc.min():.4f}@{dates[base_i+int(np.argmin(medc))]} "
                  f"medcurve_max={medc.max():.4f}@{dates[base_i+int(np.argmax(medc))]}")
        reb_ew = ew[base_i:end_i+1] / ew[base_i]
        pk = np.maximum.accumulate(reb_ew); dd = reb_ew / pk - 1
        tr = int(np.argmin(dd)); pki = int(np.argmax(reb_ew[:tr+1])) if tr > 0 else 0
        print(f"DD1318 {label} ew mdd={dd[tr]:.4f} peak={dates[base_i+pki]}={reb_ew[pki]:.4f} "
              f"trough={dates[base_i+tr]}={reb_ew[tr]:.4f} end={reb_ew[-1]:.4f}")
        # paired last12 mdd diff two vs cold
        def reb_of(nm):
            return curves[nm][:, base_i:end_i+1] / curves[nm][:, base_i][:, None]
        ddiff = np.array([eng.mdd(e) for e in reb_of("two")]) - \
                np.array([eng.mdd(e) for e in reb_of("cold")])
        print(f"DDPAIR1318 {label} two_minus_cold_mdd_med={med(ddiff):+.4f} "
              f"p10={np.percentile(ddiff,10):+.4f} p90={np.percentile(ddiff,90):+.4f} "
              f"seeds_two_shallower={int((ddiff > 0).sum())}/30")

    # ---- 1318 decomposition, 0.5%, full12 2025-12..2026-11 ----
    mos12 = months[:12]
    assert mos12[0] == "2025-12" and mos12[-1] == "2026-11" and len(mos12) == 12
    # sleeve log attribution, tracking combine_k weights exactly
    attr = {k: {mo: np.zeros(30) for mo in mos12} for k in ("eps", "panic", "rebal")}
    max_recon = 0.0; zero_r_offset_days = 0
    for sd in range(30):
        R = np.array([curves["epscold"][sd][1:]/curves["epscold"][sd][:-1]-1,
                      curves["panic"][0][1:]/curves["panic"][0][:-1]-1]).T
        dmonths = [d[:7] for d in dates]
        w = np.full(2, 0.5); val = 1.0; eq = [1.0]
        for t in range(len(R)):
            mo = ret_months[t]
            if dmonths[t+1] != dmonths[t]:
                target = np.full(2, 0.5)
                turn = float(np.abs(target - w).sum() / 2); w = target
                val *= (1 - turn * 0.005)
                if mo in attr["rebal"]:
                    attr["rebal"][mo][sd] += np.log(1 - turn * 0.005)
            r = float(w @ R[t]); val *= (1 + r); eq.append(val)
            if mo in attr["eps"]:
                if abs(r) > 1e-15:
                    lg = np.log(1 + r)
                    attr["eps"][mo][sd] += lg * (w[0] * R[t, 0] / r)
                    attr["panic"][mo][sd] += lg * (w[1] * R[t, 1] / r)
                elif abs(w[0]*R[t,0]) > 1e-15 or abs(w[1]*R[t,1]) > 1e-15:
                    zero_r_offset_days += 1
            w = w * (1 + R[t]) / (1 + r)
        max_recon = max(max_recon, float(np.max(np.abs(np.array(eq) - curves["two"][sd]))))
    print(f"ATTRCHK1318 combine_recon_maxdiff={max_recon:.2e} zero_r_offset_days={zero_r_offset_days}")
    assert max_recon < 1e-9
    def ld(num, den, mo):
        return np.log(mf[num][mo] / mf[den][mo])
    print("MONTH1318 cols: month two_med cold_med epscold_med panic dtot_med[ln two/cold] "
          "dtot_p10 dtot_p90 dpanic_med[ln two/epscold] dpanic_p10 dpanic_p90 deps_med[ln epscold/cold] "
          "deps_p10 deps_p90 seeds_dtot_pos attr_eps_log_med attr_panic_log_med attr_rebal_log_med "
          "two_log_med[ln two factor]")
    dtot_med, dpan_med, deps_med = {}, {}, {}
    for mo in mos12:
        dt, dp, de = ld("two", "cold", mo), ld("two", "epscold", mo), ld("epscold", "cold", mo)
        assert np.max(np.abs(dt - dp - de)) < 1e-12
        dtot_med[mo], dpan_med[mo], deps_med[mo] = med(dt), med(dp), med(de)
        print(f"MONTH1318 {mo} two_med={med(mf['two'][mo]):.4f} cold_med={med(mf['cold'][mo]):.4f} "
              f"epscold_med={med(mf['epscold'][mo]):.4f} panic={mf['panic'][mo][0]:.4f} "
              f"dtot_med={med(dt):+.4f} dtot_p10={np.percentile(dt,10):+.4f} dtot_p90={np.percentile(dt,90):+.4f} "
              f"dpanic_med={med(dp):+.4f} dpanic_p10={np.percentile(dp,10):+.4f} dpanic_p90={np.percentile(dp,90):+.4f} "
              f"deps_med={med(de):+.4f} deps_p10={np.percentile(de,10):+.4f} deps_p90={np.percentile(de,90):+.4f} "
              f"seeds_dtot_pos={int((dt>0).sum())}/30 seeds_dpanic_pos={int((dp>0).sum())}/30 "
              f"attr_eps_log_med={med(attr['eps'][mo]):+.4f} attr_panic_log_med={med(attr['panic'][mo]):+.4f} "
              f"attr_rebal_log_med={med(attr['rebal'][mo]):+.4f} "
              f"two_log_med={med(np.log(mf['two'][mo])):+.4f}")
    end_nov = [t for t, x in enumerate(ret_months) if x == "2026-11"][-1] + 1
    cum = {nm: curves[nm][:, end_nov] / curves[nm][:, base_i]
           for nm in ("two", "cold", "epscold", "panic")}
    assert abs(med(cum["two"]) - 1.0234) < 5e-5 and abs(med(cum["cold"]) - 0.9986) < 5e-5
    print(f"ANCHOR1318 cum12 two_med={med(cum['two']):.4f} exp1288=1.0234 diff={med(cum['two'])-1.0234:+.4f} "
          f"cold_med={med(cum['cold']):.4f} exp1288=0.9986 diff={med(cum['cold'])-0.9986:+.4f} "
          f"cold_term={med(curves['cold'][:,-1]):.4f} exp1.9978 two_term={med(curves['two'][:,-1]):.4f} exp2.1780")
    def cumline(label, c):
        # c: dict of per-seed cum factors (panic len1)
        dt = np.log(c["two"]/c["cold"]); dp = np.log(c["two"]/c["epscold"]); de = np.log(c["epscold"]/c["cold"])
        diff = c["two"] - c["cold"]; ratio = c["two"]/c["cold"]
        print(f"CUM1318 {label} two_med={med(c['two']):.4f} two_p10={np.percentile(c['two'],10):.4f} two_p90={np.percentile(c['two'],90):.4f} "
              f"cold_med={med(c['cold']):.4f} cold_p10={np.percentile(c['cold'],10):.4f} cold_p90={np.percentile(c['cold'],90):.4f} "
              f"epscold_med={med(c['epscold']):.4f} panic={c['panic'][0]:.4f} "
              f"diff_med={med(diff):+.4f} diff_p10={np.percentile(diff,10):+.4f} diff_p90={np.percentile(diff,90):+.4f} "
              f"ratio_med={med(ratio):.4f} seeds_two_gt_cold={int((diff>0).sum())}/30 "
              f"dtot_log_med={med(dt):+.4f} dtot_log_p10={np.percentile(dt,10):+.4f} dtot_log_p90={np.percentile(dt,90):+.4f} "
              f"dpanic_log_med={med(dp):+.4f} dpanic_log_p10={np.percentile(dp,10):+.4f} dpanic_log_p90={np.percentile(dp,90):+.4f} "
              f"deps_log_med={med(de):+.4f} deps_log_p10={np.percentile(de,10):+.4f} deps_log_p90={np.percentile(de,90):+.4f}")
        return diff
    cumline("full12_2025-12..2026-11", cum)
    exmar = {nm: cum[nm] / mf[nm]["2026-03"] for nm in cum}
    cumline("ex2026-03_11months", exmar)
    # leave-one-month-out
    lomo = {}
    for mo in mos12:
        c = {nm: cum[nm] / mf[nm][mo] for nm in cum}
        diff = c["two"] - c["cold"]; lomo[mo] = med(diff)
        print(f"LOMO1318 ex_{mo} two_med={med(c['two']):.4f} cold_med={med(c['cold']):.4f} "
              f"diff_med={med(diff):+.4f} diff_p10={np.percentile(diff,10):+.4f} diff_p90={np.percentile(diff,90):+.4f} "
              f"ratio_med={med(c['two']/c['cold']):.4f} seeds_two_gt_cold={int((diff>0).sum())}/30 "
              f"dtot_log_med={med(np.log(c['two']/c['cold'])):+.4f}")
    worst_lomo = min(lomo, key=lomo.get); best_lomo = max(lomo, key=lomo.get)
    print(f"LOMOSUM1318 min_diff_ex_month={worst_lomo}={lomo[worst_lomo]:+.4f} "
          f"max_diff_ex_month={best_lomo}={lomo[best_lomo]:+.4f} "
          f"n_lomo_diff_med_neg={sum(1 for v in lomo.values() if v<0)}/12")
    # concentration from monthly medians (medians not additive; labelled as such)
    for nm, d in (("dtot", dtot_med), ("dpanic", dpan_med), ("deps", deps_med)):
        pos = sum(v for v in d.values() if v > 0); neg = sum(v for v in d.values() if v < 0)
        srt = sorted(d.items(), key=lambda kv: -kv[1])
        print(f"CONC1318 {nm} sum_monthly_medians={sum(d.values()):+.4f} gross_pos={pos:+.4f} gross_neg={neg:+.4f} "
              f"n_pos_months={sum(1 for v in d.values() if v>0)}/12 "
              f"top1={srt[0][0]}={srt[0][1]:+.4f} top1_share_gross_pos={srt[0][1]/pos:.4f} "
              f"top3_share_gross_pos={sum(v for _,v in srt[:3])/pos:.4f} "
              f"mar2026-03={d['2026-03']:+.4f} mar_share_gross_pos={d['2026-03']/pos if pos else float('nan'):.4f} "
              f"mar_share_net_sum_medians={d['2026-03']/sum(d.values()):.4f} "
              f"rank_desc=" + ",".join(f"{k}:{v:+.4f}" for k, v in srt))
    # attribution cumulative sums of monthly medians + per-seed totals
    for k in ("eps", "panic", "rebal"):
        tot = sum(attr[k][mo] for mo in mos12)
        print(f"ATTRCUM1318 {k} per_seed_total_log_med={med(tot):+.4f} p10={np.percentile(tot,10):+.4f} "
              f"p90={np.percentile(tot,90):+.4f} sum_monthly_medians={sum(med(attr[k][mo]) for mo in mos12):+.4f}")
    two_log_tot = np.log(cum["two"])
    print(f"ATTRCUM1318 two_total_log_med={med(two_log_tot):+.4f} "
          f"panic_attr_pos_months_med={sum(1 for mo in mos12 if med(attr['panic'][mo])>0)}/12 "
          f"panic_attr_neg_months_med={sum(1 for mo in mos12 if med(attr['panic'][mo])<0)}/12")

    # ---- 1318 panic drag constitution: triggers / gate / trades / concentration ----
    ptr = panic_trades_by_cost[0.005]  # (ent_idx, exit_idx, sym_idx, r, entcap)
    ent_by_day = {}
    for (en,x,i,r,ec) in ptr: ent_by_day.setdefault(en,[]).append((x,i,r))
    print(f"PANICTR1318 total_trades={len(ptr)} entry_days={len(ent_by_day)}")
    # monthly rows
    drag_rows=[]
    tot_trig=tot_trig_gateopen=tot_days=tot_gateopen=0
    for mo in mos12:
        idx=[t for t,x in enumerate(ret_months) if x==mo]  # ret index, entry day dates[idx+1]
        tdays=[a+i for i,d in enumerate(dates) if d[:7]==mo and i>0]  # panel idx of trading days in month (excl window start, not in mos12)
        gate_open=sum(1 for t in tdays if p.above[t-1]); gate_closed=len(tdays)-gate_open
        trig=[t for t in tdays if p.nDN[t-1]>=50]  # entry days t, signal t-1
        trig_gateopen=sum(1 for t in trig if p.above[t-1])
        trig_gateclosed=len(trig)-trig_gateopen
        entries=sum(len(ent_by_day.get(t,[])) for t in trig)
        trig_noentry=sum(1 for t in trig if len(ent_by_day.get(t,[]))==0)
        # trades entered / exited in month (all, incl carried)
        tr_in=[tr for tr in ptr if p.days[tr[0]][:7]==mo]
        tr_out=[tr for tr in ptr if p.days[tr[1]][:7]==mo]
        dp=ld("two","epscold",mo); de=ld("epscold","cold",mo)
        drag_rows.append((mo,med(dp),med(attr['panic'][mo]),mf['panic'][mo][0]))
        tot_trig+=len(trig); tot_trig_gateopen+=trig_gateopen; tot_days+=len(tdays); tot_gateopen+=gate_open
        print(f"PANIC1318 {mo} ndays={len(tdays)} gate_open={gate_open} gate_closed={gate_closed} "
              f"trig_entry_days={len(trig)} trig_gate_open={trig_gateopen} trig_gate_closed={trig_gateclosed} "
              f"trig_entries_filled={entries} trig_days_no_entry={trig_noentry} "
              f"trades_entered={len(tr_in)} trades_exited={len(tr_out)} "
              f"dpanic_med={med(dp):+.4f} dpanic_p10={np.percentile(dp,10):+.4f} dpanic_p90={np.percentile(dp,90):+.4f} "
              f"seeds_dpanic_pos={int((dp>0).sum())}/30 deps_med={med(de):+.4f} "
              f"panic_factor={mf['panic'][mo][0]:.4f} epscold_med={med(mf['epscold'][mo]):.4f} "
              f"two_med={med(mf['two'][mo]):.4f} attr_panic_log_med={med(attr['panic'][mo]):+.4f} "
              f"attr_eps_log_med={med(attr['eps'][mo]):+.4f} ew={ew_m[mo][0]:.4f}")
        lst=[]
        for t in trig:
            filled=ent_by_day.get(t,[])
            syms=",".join(p.syms[i] for (x,i,r) in filled) if filled else "-"
            lst.append(f"sig{p.days[t-1]}(nDN={int(p.nDN[t-1])})->ent{p.days[t]}"
                       f"[gate{'open' if p.above[t-1] else 'closed'},filled={len(filled)}:{syms}]")
        print(f"TRIG1318 {mo} " + (" ".join(lst) if lst else "none"))
        if tr_in:
            print(f"TRADEIN1318 {mo} " + " ".join(
                f"{p.syms[i]} ent{p.days[en]} exit{p.days[x]} r={r:+.4f}" for (en,x,i,r,ec) in tr_in))
        else:
            print(f"TRADEIN1318 {mo} none")
    print(f"GATE1318 last12 ndays={tot_days} gate_open={tot_gateopen} gate_closed={tot_days-tot_gateopen} "
          f"trig_entry_days={tot_trig} trig_gate_open={tot_trig_gateopen} trig_gate_closed={tot_trig-tot_trig_gateopen} "
          f"trig_share_gate_closed={(tot_trig-tot_trig_gateopen)/tot_trig if tot_trig else float('nan'):.4f} "
          f"alldays_share_gate_closed={(tot_days-tot_gateopen)/tot_days:.4f} "
          f"months_gate_all_closed={sum(1 for mo in mos12 if all(not p.above[t-1] for t in [a+i for i,d in enumerate(dates) if d[:7]==mo and i>0]))}/12 "
          f"months_gate_all_open={sum(1 for mo in mos12 if all(p.above[t-1] for t in [a+i for i,d in enumerate(dates) if d[:7]==mo and i>0]))}/12 "
          f"months_no_trig={sum(1 for mo in mos12 if not any(p.nDN[t-1]>=50 for t in [a+i for i,d in enumerate(dates) if d[:7]==mo and i>0]))}/12")
    # drag concentration (monthly medians; medians not additive)
    for label, vals in (("dpanic",[(mo,v) for mo,v,_,_ in drag_rows]),
                        ("attr_panic",[(mo,v) for mo,_,v,_ in drag_rows])):
        pos=sum(v for _,v in vals if v>0); neg=sum(v for _,v in vals if v<0)
        asc=sorted(vals,key=lambda kv:kv[1]); desc=sorted(vals,key=lambda kv:-kv[1])
        print(f"DRAG1318 {label} sum_monthly_medians={sum(v for _,v in vals):+.4f} gross_pos={pos:+.4f} gross_neg={neg:+.4f} "
              f"n_neg_months={sum(1 for _,v in vals if v<0)}/12 n_pos_months={sum(1 for _,v in vals if v>0)}/12 "
              + " ".join(f"worst{k}_share_gross_neg={sum(v for _,v in asc[:k])/neg:.4f}" for k in (1,2,3,4,5))
              + " rank_asc=" + ",".join(f"{k}:{v:+.4f}" for k,v in asc)
              + " rank_desc=" + ",".join(f"{k}:{v:+.4f}" for k,v in desc))
    # cumulative dpanic anchor re-assert
    dp_cum=np.log(cum["two"]/cum["epscold"]); de_cum=np.log(cum["epscold"]/cum["cold"])
    print(f"ANCHOR1318 cum12 dpanic_log_med={med(dp_cum):+.4f} exp1290=-0.1288 diff={med(dp_cum)-(-0.1288):+.4f} "
          f"deps_log_med={med(de_cum):+.4f} exp1290=+0.1833 diff={med(de_cum)-0.1833:+.4f} "
          f"panic_cum={cum['panic'][0]:.4f} epscold_cum_med={med(cum['epscold']):.4f} two_cum_med={med(cum['two']):.4f}")
    assert abs(med(dp_cum)-(-0.1288))<5e-5 and abs(med(de_cum)-0.1833)<5e-5
    # gate-closed vs gate-open month split of dpanic medians (descriptive)
    for label, mos in (("gate_all_closed",[mo for mo in mos12 if all(not p.above[t-1] for t in [a+i for i,d in enumerate(dates) if d[:7]==mo and i>0])]),
                       ("gate_mixed_or_open",[mo for mo in mos12 if not all(not p.above[t-1] for t in [a+i for i,d in enumerate(dates) if d[:7]==mo and i>0])])):
        vals=[dict((m,v) for m,v,_,_ in drag_rows)[mo] for mo in mos]
        print(f"GATESPLIT1318 {label} months={','.join(mos) if mos else '-'} n={len(mos)} "
              f"dpanic_sum_monthly_medians={sum(vals):+.4f}")
    # ---- 1318 full period: triggers by gate, fill rate, contribution ----
    # trigger entry days t in a+1..b-1 (engine t<b); edge check: nDN[a-1],nDN[b-1]<50
    # so a..b-1 / a+1..b definitions give the same set (asserted).
    trig_all = [t for t in range(a+1, b) if p.nDN[t-1] >= 50]
    assert len(trig_all) == sum(1 for t in range(a+1, b+1) if p.nDN[t-1] >= 50) \
        == sum(1 for t in range(a, b) if p.nDN[t-1] >= 50)
    print(f"EDGE1318 nDN_sig_before_window={p.days[a-1]}:{int(p.nDN[a-1])} "
          f"nDN_last_sig={p.days[b-1]}:{int(p.nDN[b-1])} trig_entry_days_full={len(trig_all)} "
          f"first_trig_entry={p.days[trig_all[0]]} last_trig_entry={p.days[trig_all[-1]]} "
          f"panic_trades={len(ptr)} filled_entry_days={len(ent_by_day)}")
    # entry ledger replication of frozen run_panic (981) to capture entries
    # still open at b (exd>b: not in ptr, marked in eq, cost not yet deducted)
    _cap = np.full(3, 1.0/3); _hold = [-1]*3; _ent = [0]*3; _exd = [0]*3; _entcap = [0.0]*3
    all_entries = []; _closed = []; _eq = np.zeros(b-a+1)
    for t in range(a, b+1):
        for j in range(3):
            i = _hold[j]
            if i >= 0 and t >= _exd[j] and ((p.valid[t,i] and p.R[t,i] > -0.095) or t == b):
                r = p.Cf[t,i]/p.Cf[_ent[j],i]-1; _cap[j] *= (1+r-0.005)
                _closed.append((_ent[j], t, i, float(r), float(_entcap[j]))); _hold[j] = -1
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            free = [j for j in range(3) if _hold[j] < 0]
            if free:
                pool = [i for i in eng.panic_picks(p, t-1) if np.isfinite(p.C[t,i])
                        and p.R[t,i] < 0.095 and i not in {h for h in _hold if h >= 0}]
                for j, i in zip(free, pool[:len(free)]):
                    _hold[j] = int(i); _ent[j] = t; _exd[j] = t+10; _entcap[j] = _cap[j]
                    all_entries.append((t, int(i), float(_cap[j])))
        v = _cap.copy()
        for j in range(3):
            if _hold[j] >= 0: v[j] = _cap[j]*p.Cf[t,_hold[j]]/p.Cf[_ent[j],_hold[j]]
        _eq[t-a] = v.sum()
    assert _closed == ptr and np.max(np.abs(_eq - curves['panic'][0])) < 1e-12
    open_pos = [(_ent[j], _hold[j], float(_entcap[j]),
                 float(p.Cf[b,_hold[j]]/p.Cf[_ent[j],_hold[j]]-1))
                for j in range(3) if _hold[j] >= 0]
    ent_all_by_day = {}
    for (t, i, ec) in all_entries: ent_all_by_day.setdefault(t, []).append((i, ec))
    print(f"LEDGER1318 all_entries={len(all_entries)} closed_trades={len(ptr)} "
          f"open_positions={len(open_pos)} filled_entry_days_all={len(ent_all_by_day)} "
          f"eq_recon_maxdiff={np.max(np.abs(_eq-curves['panic'][0])):.2e} "
          + " ".join(f"open:{p.syms[i]} ent{p.days[en]} gate{'open' if p.above[en-1] else 'closed'} "
                     f"entcap={ec:.4f} mark_r={mr:+.4f} mark_contrib={ec*mr:+.4f}"
                     for (en,i,ec,mr) in open_pos))
    # trade-layer exact cap contribution: closed entcap*(r-cost) + open mark
    cap_closed = sum(ec*(r-0.005) for (en,x,i,r,ec) in ptr)
    cap_open = sum(ec*mr for (en,i,ec,mr) in open_pos)
    cap_total = cap_closed + cap_open
    print(f"CAPCHK1318 closed_contrib={cap_closed:+.4f} open_mark_contrib={cap_open:+.4f} "
          f"total={cap_total:+.4f} panic_term_minus1={curves['panic'][0,-1]-1:+.4f} "
          f"diff={cap_total-(curves['panic'][0,-1]-1):+.2e}")
    assert abs(cap_total - (curves['panic'][0,-1]-1)) < 1e-9
    def trig_stats(label, ts):
        filled_days = [t for t in ts if len(ent_all_by_day.get(t, [])) > 0]
        entries = sum(len(ent_all_by_day.get(t, [])) for t in ts)
        dist = {k: sum(1 for t in ts if len(ent_all_by_day.get(t, [])) == k) for k in range(4)}
        trs = [tr for tr in ptr if tr[0] in set(ts)]
        rs = np.array([tr[3] for tr in trs]) if trs else np.array([np.nan])
        contrib_closed = sum(tr[4]*(tr[3]-0.005) for tr in trs)
        contrib_open = sum(ec*mr for (en,i,ec,mr) in open_pos if en in set(ts))
        contrib = contrib_closed + contrib_open
        entcap_sum = sum(tr[4] for tr in trs)
        ndn = np.array([p.nDN[t-1] for t in ts], float) if ts else np.array([np.nan])
        print(f"FULLTRIG1318 {label} trig_days={len(ts)} share_trig={len(ts)/len(trig_all):.4f} "
              f"filled_days={len(filled_days)} fill_day_rate={len(filled_days)/len(ts) if ts else float('nan'):.4f} "
              f"nofill_days={len(ts)-len(filled_days)} entries={entries} "
              f"entries_per_trig={entries/len(ts) if ts else float('nan'):.4f} "
              f"capacity_util_entries_over_3trig={entries/(3*len(ts)) if ts else float('nan'):.4f} "
              f"filled_dist0_1_2_3={dist[0]}/{dist[1]}/{dist[2]}/{dist[3]} "
              f"nDN_mean={ndn.mean():.1f} nDN_med={np.median(ndn):.1f} nDN_max={ndn.max():.0f} "
              f"trades={len(trs)} r_mean={rs.mean():+.4f} r_med={np.median(rs):+.4f} "
              f"win_r_pos={float((rs>0).mean()):.4f} win_r_gt_cost={float((rs>0.005).mean()):.4f} "
              f"cap_contrib_closed={contrib_closed:+.4f} cap_contrib_open_mark={contrib_open:+.4f} "
              f"cap_contrib_total={contrib:+.4f} cap_contrib_share_total={contrib/cap_total:.4f} "
              f"entcap_sum={entcap_sum:.4f} capw_net_r={contrib/entcap_sum if entcap_sum else float('nan'):+.4f}")
        return dict(trig=len(ts), filled=len(filled_days), entries=entries,
                    contrib=contrib, trades=len(trs))
    gate_open_ts = [t for t in trig_all if p.above[t-1]]
    gate_closed_ts = [t for t in trig_all if not p.above[t-1]]
    trig_stats("all", trig_all); trig_stats("gate_open", gate_open_ts)
    trig_stats("gate_closed", gate_closed_ts)
    # all return days gate base rate (ret day panel t=a+1..b, gate above[t-1])
    ret_ts = list(range(a+1, b+1))
    n_gate_closed_days = sum(1 for t in ret_ts if not p.above[t-1])
    print(f"FULLGATE1318 ret_days={len(ret_ts)} gate_open_days={len(ret_ts)-n_gate_closed_days} "
          f"gate_closed_days={n_gate_closed_days} share_gate_closed_days={n_gate_closed_days/len(ret_ts):.4f} "
          f"trig_share_gate_closed={len(gate_closed_ts)/len(trig_all):.4f} "
          f"trig_rate_gate_closed_days={len(gate_closed_ts)/n_gate_closed_days:.4f} "
          f"trig_rate_gate_open_days={len(gate_open_ts)/(len(ret_ts)-n_gate_closed_days):.4f}")
    # yearly + segment + last12-vs-prior trigger/trade composition (entry-day basis)
    def period_stats(label, ts):
        for glab, gts in (("open", [t for t in ts if p.above[t-1]]),
                          ("closed", [t for t in ts if not p.above[t-1]]),
                          ("all", ts)):
            filled = sum(1 for t in gts if len(ent_all_by_day.get(t, [])) > 0)
            entries = sum(len(ent_all_by_day.get(t, [])) for t in gts)
            trs = [tr for tr in ptr if tr[0] in set(gts)]
            contrib = sum(tr[4]*(tr[3]-0.005) for tr in trs) + \
                sum(ec*mr for (en,i,ec,mr) in open_pos if en in set(gts))
            rs = np.array([tr[3] for tr in trs]) if trs else np.array([np.nan])
            print(f"PERIOD1318 {label} gate_{glab} trig={len(gts)} filled_days={filled} "
                  f"fill_day_rate={filled/len(gts) if gts else float('nan'):.4f} entries={entries} "
                  f"capacity_util={entries/(3*len(gts)) if gts else float('nan'):.4f} "
                  f"r_mean={rs.mean():+.4f} win_r_gt_cost={float((rs>0.005).mean()) if trs else float('nan'):.4f} "
                  f"cap_contrib={contrib:+.4f}")
    for y in range(2021, 2027):
        period_stats(f"yr{y}", [t for t in trig_all if p.days[t][:4] == str(y)])
    period_stats("seg2021-23", [t for t in trig_all if p.days[t][:4] <= "2023"])
    period_stats("seg2024-26", [t for t in trig_all if p.days[t][:4] >= "2024"])
    period_stats("last12_2025-12..2026-11",
                 [t for t in trig_all if "2025-12" <= p.days[t][:7] <= "2026-11"])
    period_stats("pre_last12", [t for t in trig_all if p.days[t][:7] < "2025-12"])
    period_stats("dec2026_partial", [t for t in trig_all if p.days[t][:7] == "2026-12"])
    # entry-day batch cap contribution concentration by gate (filled batches incl open)
    batches = []
    for t in sorted(ent_all_by_day):
        trs = [tr for tr in ptr if tr[0] == t]
        contrib = sum(tr[4]*(tr[3]-0.005) for tr in trs) + \
            sum(ec*mr for (en,i,ec,mr) in open_pos if en == t)
        batches.append((t, bool(p.above[t-1]), contrib, len(ent_all_by_day[t])))
    for glab, bs in (("all", batches), ("gate_open", [x for x in batches if x[1]]),
                     ("gate_closed", [x for x in batches if not x[1]])):
        pos = sum(v for _,_,v,_ in bs if v > 0); neg = sum(v for _,_,v,_ in bs if v < 0)
        srt = sorted(bs, key=lambda x: -x[2]); asc = sorted(bs, key=lambda x: x[2])
        print(f"BATCH1318 {glab} n_batches={len(bs)} contrib={sum(v for _,_,v,_ in bs):+.4f} "
              f"gross_pos={pos:+.4f} gross_neg={neg:+.4f} n_pos={sum(1 for _,_,v,_ in bs if v>0)} "
              f"top1={p.days[srt[0][0]]}:{srt[0][2]:+.4f} top1_share_gross_pos={srt[0][2]/pos:.4f} "
              f"top3_share_gross_pos={sum(v for _,_,v,_ in srt[:3])/pos:.4f} "
              f"worst1={p.days[asc[0][0]]}:{asc[0][2]:+.4f} "
              f"worst1_share_gross_neg={asc[0][2]/neg if neg else float('nan'):.4f} "
              f"top5=" + ",".join(f"{p.days[t]}:{v:+.4f}" for t,_,v,_ in srt[:5])
              + " worst5=" + ",".join(f"{p.days[t]}:{v:+.4f}" for t,_,v,_ in asc[:5]))
    # daily log-return decomposition by return-day gate (gate above[panel-1]);
    # sleeve attribution recomputed full period tracking combine_k weights
    gate_ret = np.array([bool(p.above[a+t]) for t in range(len(ret_dates))])  # panel a+1+t, gate a+t
    assert int((~gate_ret).sum()) == n_gate_closed_days
    attr_full = {k: np.zeros((30, len(ret_dates))) for k in ("eps", "panic", "rebal")}
    for sd in range(30):
        R = np.array([curves["epscold"][sd][1:]/curves["epscold"][sd][:-1]-1,
                      curves["panic"][0][1:]/curves["panic"][0][:-1]-1]).T
        dmonths = [d[:7] for d in dates]; w = np.full(2, 0.5)
        for t in range(len(R)):
            if dmonths[t+1] != dmonths[t]:
                target = np.full(2, 0.5)
                turn = float(np.abs(target - w).sum() / 2); w = target
                attr_full["rebal"][sd, t] += np.log(1 - turn * 0.005)
            r = float(w @ R[t])
            if abs(r) > 1e-15:
                lg = np.log(1 + r)
                attr_full["eps"][sd, t] += lg * (w[0] * R[t, 0] / r)
                attr_full["panic"][sd, t] += lg * (w[1] * R[t, 1] / r)
            w = w * (1 + R[t]) / (1 + r)
    def daily_logs(nm):
        eq = curves[nm]
        return np.log(eq[:, 1:] / eq[:, :-1])  # (seeds, nrets); panic 1 seed
    logs = {nm: daily_logs(nm) for nm in ("two", "cold", "epscold", "panic")}
    logs["ew"] = np.log(ew[1:] / ew[:-1])[None, :]
    logs["dpanic"] = logs["two"] - logs["epscold"]
    logs["deps"] = logs["epscold"] - logs["cold"]
    logs["attr_panic"] = attr_full["panic"]; logs["attr_eps"] = attr_full["eps"]
    logs["attr_rebal"] = attr_full["rebal"]
    for nm in ("two", "epscold", "panic", "cold", "ew", "dpanic", "deps",
               "attr_panic", "attr_eps", "attr_rebal"):
        L = logs[nm]
        parts = {}
        for glab, m in (("open", gate_ret), ("closed", ~gate_ret), ("all", np.ones(len(ret_dates), bool))):
            s = L[:, m].sum(axis=1); parts[glab] = s
        print(f"DAILYGATE1318 {nm} ndays_open={int(gate_ret.sum())} ndays_closed={int((~gate_ret).sum())} "
              f"logsum_open_med={med(parts['open']):+.4f} p10={np.percentile(parts['open'],10):+.4f} p90={np.percentile(parts['open'],90):+.4f} "
              f"logsum_closed_med={med(parts['closed']):+.4f} p10={np.percentile(parts['closed'],10):+.4f} p90={np.percentile(parts['closed'],90):+.4f} "
              f"logsum_all_med={med(parts['all']):+.4f} "
              f"closed_share_of_all_med={med(parts['closed'])/med(parts['all']) if abs(med(parts['all']))>1e-9 else float('nan'):.4f} "
              f"per_day_open_med={med(parts['open'])/int(gate_ret.sum()):+.6f} "
              f"per_day_closed_med={med(parts['closed'])/int((~gate_ret).sum()):+.6f}")
    # segment daily-gate dpanic/attr_panic/panic (return-day basis)
    for label, ym in (("seg2021-23", ret_yrs <= 2023), ("seg2024-26", ret_yrs >= 2024),
                      ("last12", np.array(["2025-12" <= m <= "2026-11" for m in ret_months])),
                      ("pre_last12", np.array([m < "2025-12" for m in ret_months]))):
        for nm in ("dpanic", "attr_panic", "panic", "epscold", "two"):
            L = logs[nm]
            so = L[:, ym & gate_ret].sum(axis=1); sc = L[:, ym & ~gate_ret].sum(axis=1)
            print(f"SEGGATE1318 {label} {nm} ndays={int(ym.sum())} ndays_closed={int((ym & ~gate_ret).sum())} "
                  f"logsum_open_med={med(so):+.4f} logsum_closed_med={med(sc):+.4f} "
                  f"logsum_all_med={med(so+sc):+.4f}")
    # full monthly table 2021-01..2026-12 (2021-01 from 01-04, 2026-12 partial)
    mos_all = sorted(set(ret_months))
    mf_all = {nm: factors(curves[nm], ret_months) for nm in ("two", "cold", "epscold", "panic")}
    attr_mo = {mo: np.array([attr_full["panic"][sd, [t for t,x in enumerate(ret_months) if x==mo]].sum()
                             for sd in range(30)]) for mo in mos_all}
    dpan_mo, attrpan_mo = {}, {}
    for mo in mos_all:
        tdays = [a+i for i, d in enumerate(dates) if d[:7] == mo and i > 0]
        gate_open = sum(1 for t in tdays if p.above[t-1])
        trig = [t for t in tdays if t < b and p.nDN[t-1] >= 50]
        trig_open = sum(1 for t in trig if p.above[t-1])
        entries = sum(len(ent_all_by_day.get(t, [])) for t in trig)
        dp = np.log(mf_all["two"][mo] / mf_all["epscold"][mo])
        dpan_mo[mo] = med(dp); attrpan_mo[mo] = med(attr_mo[mo])
        print(f"MONTHFULL1318 {mo} ndays={len(tdays)} gate_open={gate_open} gate_closed={len(tdays)-gate_open} "
              f"trig={len(trig)} trig_open={trig_open} trig_closed={len(trig)-trig_open} entries={entries} "
              f"dpanic_med={med(dp):+.4f} attr_panic_med={med(attr_mo[mo]):+.4f} "
              f"panic_factor={mf_all['panic'][mo][0]:.4f} epscold_med={med(mf_all['epscold'][mo]):.4f} "
              f"two_med={med(mf_all['two'][mo]):.4f} ew={ew_m[mo][0]:.4f}")
    def month_class(mo):
        tdays = [a+i for i, d in enumerate(dates) if d[:7] == mo and i > 0]
        go = sum(1 for t in tdays if p.above[t-1])
        return "all_closed" if go == 0 else ("all_open" if go == len(tdays) else "mixed")
    for cls in ("all_closed", "all_open", "mixed"):
        mos = [mo for mo in mos_all if month_class(mo) == cls]
        trig = [t for t in trig_all if month_class(p.days[t][:7]) == cls]
        print(f"MONTHCLASS1318 {cls} n_months={len(mos)}/{len(mos_all)} months={','.join(mos)} "
              f"dpanic_sum_monthly_medians={sum(dpan_mo[mo] for mo in mos):+.4f} "
              f"attr_panic_sum_monthly_medians={sum(attrpan_mo[mo] for mo in mos):+.4f} "
              f"trig_in_class={len(trig)} trig_gate_closed={sum(1 for t in trig if not p.above[t-1])} "
              f"entries={sum(len(ent_all_by_day.get(t,[])) for t in trig)}")
    for nm, d in (("dpanic", dpan_mo), ("attr_panic", attrpan_mo)):
        pos = sum(v for v in d.values() if v > 0); neg = sum(v for v in d.values() if v < 0)
        asc = sorted(d.items(), key=lambda kv: kv[1]); desc = sorted(d.items(), key=lambda kv: -kv[1])
        print(f"FULLCONC1318 {nm} n_months={len(d)} sum_monthly_medians={sum(d.values()):+.4f} "
              f"gross_pos={pos:+.4f} gross_neg={neg:+.4f} n_pos={sum(1 for v in d.values() if v>0)} "
              f"n_neg={sum(1 for v in d.values() if v<0)} "
              + " ".join(f"top{k}_share_gross_pos={sum(v for _,v in desc[:k])/pos:.4f}" for k in (1,3,5,10))
              + " " + " ".join(f"worst{k}_share_gross_neg={sum(v for _,v in asc[:k])/neg:.4f}" for k in (1,3,5,10))
              + " top10=" + ",".join(f"{k}:{v:+.4f}" for k,v in desc[:10])
              + " worst10=" + ",".join(f"{k}:{v:+.4f}" for k,v in asc[:10]))
    print(f"FULLSUM1318 trig={len(trig_all)} trig_gate_closed={len(gate_closed_ts)} "
          f"trig_gate_open={len(gate_open_ts)} trades={len(ptr)} "
          f"cap_contrib_total={cap_total:+.4f} panic_term={curves['panic'][0,-1]:.4f} "
          f"dpanic_full_log_med={med(logs['dpanic'].sum(axis=1)):+.4f} "
          f"deps_full_log_med={med(logs['deps'].sum(axis=1)):+.4f} "
          f"attr_panic_full_log_med={med(logs['attr_panic'].sum(axis=1)):+.4f}")
    # ---- 1318 mechanism: trigger clustering / arrival slot state / occupancy ----
    # Frozen engine order per day t: exits first (t>=exd=ent+10 and valid and
    # R>-0.095, or t==b), then trigger entry into free slots only. Arrival
    # state below is after same-day exits, before entry. Descriptive only.
    from collections import Counter
    def _st(vals):
        v = np.asarray([x for x in vals if x is not None], float)
        if len(v) == 0:
            return "n=0"
        return (f"n={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} "
                f"p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
                f"min={v.min():.0f} max={v.max():.0f}")
    def _dist(vals):
        c = Counter(vals)
        return "/".join(f"{k}:{c[k]}" for k in sorted(c)) if c else "-"
    def _gapbuckets(gaps):
        g = [x for x in gaps if x is not None]
        b = [("<=1", sum(1 for x in g if x <= 1)), ("2-5", sum(1 for x in g if 2 <= x <= 5)),
             ("6-9", sum(1 for x in g if 6 <= x <= 9)), ("10", sum(1 for x in g if x == 10)),
             ("11-20", sum(1 for x in g if 11 <= x <= 20)), (">20", sum(1 for x in g if x > 20))]
        return " ".join(f"{k}={v}({v/len(g):.4f})" if g else f"{k}=0" for k, v in b)
    _cap2 = np.full(3, 1.0/3); _hold2 = [-1]*3; _ent2 = [0]*3; _exd2 = [0]*3; _ec2 = [0.0]*3
    _closed2 = []; trig_state = {}; eod_occ = {}; defer_checks = []
    for t in range(a, b+1):
        exits_today = []
        for j in range(3):
            i = _hold2[j]
            if i >= 0 and t >= _exd2[j]:
                if (p.valid[t, i] and p.R[t, i] > -0.095) or t == b:
                    r = p.Cf[t, i]/p.Cf[_ent2[j], i]-1; _cap2[j] *= (1+r-0.005)
                    _closed2.append((_ent2[j], t, i, float(r), float(_ec2[j])))
                    exits_today.append((_ent2[j], t, i)); _hold2[j] = -1
                else:
                    defer_checks.append((t, _ent2[j], i, bool(p.valid[t, i]), float(p.R[t, i])))
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            free = [j for j in range(3) if _hold2[j] < 0]
            pool = [i for i in eng.panic_picks(p, t-1) if np.isfinite(p.C[t, i])
                    and p.R[t, i] < 0.095 and i not in {h for h in _hold2 if h >= 0}]
            blocking = [(_ent2[j], _exd2[j], _hold2[j]) for j in range(3) if _hold2[j] >= 0]
            pick = pool[:len(free)]
            trig_state[t] = dict(occ=3-len(free), free=len(free), exits_today=len(exits_today),
                                 blocking=blocking, pool=len(pool), filled=len(pick),
                                 gate_open=bool(p.above[t-1]), nDN=int(p.nDN[t-1]))
            for j, i in zip(free, pick):
                _hold2[j] = int(i); _ent2[j] = t; _exd2[j] = t+10; _ec2[j] = _cap2[j]
        eod_occ[t] = sum(1 for h in _hold2 if h >= 0)
    assert _closed2 == ptr, "1318 ledger replication != frozen panic trades"
    assert set(trig_state) == set(trig_all)
    for t in trig_all:
        assert trig_state[t]["filled"] == len(ent_all_by_day.get(t, [])), t
    exit_of = {(en, i): x for (en, x, i, r, ec) in ptr}
    filled_days_sorted = sorted(ent_all_by_day)
    prev_trig = {t: (trig_all[k-1] if k > 0 else None) for k, t in enumerate(trig_all)}
    def prev_filled(t):
        cand = [x for x in filled_days_sorted if x < t]
        return cand[-1] if cand else None
    for t in trig_all:
        st = trig_state[t]
        st["gap_prev_trig"] = t - prev_trig[t] if prev_trig[t] is not None else None
        pf = prev_filled(t)
        st["gap_prev_filled"] = t - pf if pf is not None else None
        st["blocking_ages"] = [t - en for (en, exd, i) in st["blocking"]]
        st["blocking_nominal_rem"] = [exd - t for (en, exd, i) in st["blocking"]]
        waits = [exit_of[(en, i)] - t for (en, exd, i) in st["blocking"] if (en, i) in exit_of]
        st["wait_first_free"] = min(waits) if waits else None
        st["wait_all_free"] = max(waits) if len(waits) == len(st["blocking"]) and waits else None
    print("MECH1318 def: trigger entry day t (nDN[t-1]>=50), gate=p.above[t-1]; exits processed "
          "before entry same day (exd=ent+10, defer if invalid or R<=-0.095); occ=occupied slots "
          "after same-day exits before entry; filled=entries that day (0-3); gaps in trading days; "
          "episode=chain of successive triggers with gap<=10 (one nominal holding cycle, boundary "
          "labelled not searched); gate spell=run of return days with same p.above[t-1]")
    for label, ts in (("all", trig_all), ("gate_open", gate_open_ts), ("gate_closed", gate_closed_ts)):
        occ = [trig_state[t]["occ"] for t in ts]
        filled = [t for t in ts if trig_state[t]["filled"] > 0]
        nofill = [t for t in ts if trig_state[t]["filled"] == 0]
        occ_lt3 = [t for t in ts if trig_state[t]["occ"] < 3]
        occ3 = [t for t in ts if trig_state[t]["occ"] == 3]
        print(f"ARRIVE1318 {label} trig={len(ts)} filled_days={len(filled)} "
              f"fill_day_rate={len(filled)/len(ts):.4f} nofill={len(nofill)} "
              f"occ_dist0_1_2_3={sum(1 for x in occ if x==0)}/{sum(1 for x in occ if x==1)}/"
              f"{sum(1 for x in occ if x==2)}/{sum(1 for x in occ if x==3)} "
              f"occ3_share={len(occ3)/len(ts):.4f} fill_rate_given_occ_lt3="
              f"{sum(1 for t in occ_lt3 if trig_state[t]['filled']>0)}/{len(occ_lt3)}="
              f"{(sum(1 for t in occ_lt3 if trig_state[t]['filled']>0)/len(occ_lt3) if occ_lt3 else float('nan')):.4f} "
              f"fill_rate_given_occ3={sum(1 for t in occ3 if trig_state[t]['filled']>0)}/{len(occ3)} "
              f"entries={sum(trig_state[t]['filled'] for t in ts)} "
              f"partial_fill_days={sum(1 for t in ts if 0<trig_state[t]['filled']<3)} "
              f"exits_today_gt0_trig={sum(1 for t in ts if trig_state[t]['exits_today']>0)} "
              f"pool_min={min(trig_state[t]['pool'] for t in ts)} "
              f"nofill_pool_min={min([trig_state[t]['pool'] for t in nofill], default=-1)}")
        print(f"GAP1318 {label} gap_prev_trig {_st([trig_state[t]['gap_prev_trig'] for t in ts])} "
              f"buckets {_gapbuckets([trig_state[t]['gap_prev_trig'] for t in ts])}")
        print(f"GAP1318 {label} gap_prev_filled {_st([trig_state[t]['gap_prev_filled'] for t in ts])} "
              f"buckets {_gapbuckets([trig_state[t]['gap_prev_filled'] for t in ts])} "
              f"no_prev_filled={sum(1 for t in ts if trig_state[t]['gap_prev_filled'] is None)}")
        for flab, fts in (("filled", filled), ("nofill", nofill)):
            if not fts:
                continue
            print(f"GAPFILL1318 {label} {flab} n={len(fts)} share={len(fts)/len(ts):.4f} "
                  f"gap_prev_trig {_st([trig_state[t]['gap_prev_trig'] for t in fts])} "
                  f"gap_prev_filled {_st([trig_state[t]['gap_prev_filled'] for t in fts])} "
                  f"occ_dist={_dist([trig_state[t]['occ'] for t in fts])} "
                  f"nDN_mean={np.mean([trig_state[t]['nDN'] for t in fts]):.1f} "
                  f"nDN_med={np.median([trig_state[t]['nDN'] for t in fts]):.1f}")
    # fill rate by gap since previous filled batch (mechanistic buckets)
    for label, ts in (("all", trig_all), ("gate_closed", gate_closed_ts), ("gate_open", gate_open_ts)):
        rows = []
        for blab, lo, hi in (("none", None, None), ("1-5", 1, 5), ("6-9", 6, 9),
                             ("10", 10, 10), ("11-20", 11, 20), (">20", 21, 10**9)):
            if lo is None:
                sub = [t for t in ts if trig_state[t]["gap_prev_filled"] is None]
            else:
                sub = [t for t in ts if trig_state[t]["gap_prev_filled"] is not None
                       and lo <= trig_state[t]["gap_prev_filled"] <= hi]
            if sub:
                rows.append(f"{blab}:n={len(sub)},filled={sum(1 for t in sub if trig_state[t]['filled']>0)},"
                            f"rate={sum(1 for t in sub if trig_state[t]['filled']>0)/len(sub):.4f},"
                            f"occ3={sum(1 for t in sub if trig_state[t]['occ']==3)}")
        print(f"GAPBAND1318 {label} by_gap_prev_filled " + " ".join(rows))
    # nofill blocking composition
    for label, ts in (("all", trig_all), ("gate_closed", gate_closed_ts), ("gate_open", gate_open_ts)):
        nf = [t for t in ts if trig_state[t]["filled"] == 0]
        if not nf:
            print(f"WAIT1318 {label} nofill=0")
            continue
        ages = [x for t in nf for x in trig_state[t]["blocking_ages"]]
        rems = [x for t in nf for x in trig_state[t]["blocking_nominal_rem"]]
        block_entry_days = [len(set(en for en, exd, i in trig_state[t]["blocking"])) for t in nf]
        block_gate = [bool(p.above[en-1]) for t in nf for (en, exd, i) in trig_state[t]["blocking"]]
        print(f"WAIT1318 {label} nofill={len(nf)} wait_first_free {_st([trig_state[t]['wait_first_free'] for t in nf])} "
              f"wait_dist={_dist([trig_state[t]['wait_first_free'] for t in nf])} "
              f"wait_all_free {_st([trig_state[t]['wait_all_free'] for t in nf])} "
              f"blocking_age {_st(ages)} blocking_nominal_rem {_st(rems)} "
              f"blocking_entry_days_dist={_dist(block_entry_days)} "
              f"blocking_holdings_gate_open={sum(block_gate)}/{len(block_gate)} "
              f"nofill_with_deferred_blocking_rem_le0={sum(1 for t in nf if min(trig_state[t]['blocking_nominal_rem'])<=0)} "
              f"nofill_list=" + ",".join(f"{p.days[t]}(age{min(trig_state[t]['blocking_ages'])}-"
                                         f"{max(trig_state[t]['blocking_ages'])},wait{trig_state[t]['wait_first_free']})"
                                         for t in nf))
    # episodes: successive trigger gap<=10 chain
    episodes = [[trig_all[0]]]
    for t in trig_all[1:]:
        if t - episodes[-1][-1] <= 10:
            episodes[-1].append(t)
        else:
            episodes.append([t])
    ep_pos = {}
    for ep in episodes:
        for k, t in enumerate(ep):
            ep_pos[t] = k
    multi = [ep for ep in episodes if len(ep) >= 2]
    print(f"EPISODE1318 gap_le10 n_episodes={len(episodes)} size_dist={_dist([len(ep) for ep in episodes])} "
          f"multi_episodes={len(multi)} trig_in_multi={sum(len(ep) for ep in multi)}/{len(trig_all)}="
          f"{sum(len(ep) for ep in multi)/len(trig_all):.4f} "
          f"gate_closed_trig_in_multi={sum(1 for ep in multi for t in ep if not trig_state[t]['gate_open'])}/"
          f"{len(gate_closed_ts)} gate_open_trig_in_multi="
          f"{sum(1 for ep in multi for t in ep if trig_state[t]['gate_open'])}/{len(gate_open_ts)} "
          f"episode_span_trading_days {_st([ep[-1]-ep[0] for ep in episodes])} "
          f"filled_days_per_episode_dist={_dist([sum(1 for t in ep if trig_state[t]['filled']>0) for ep in episodes])}")
    for label, ts in (("all", trig_all), ("gate_closed", gate_closed_ts), ("gate_open", gate_open_ts)):
        first = [t for t in ts if ep_pos[t] == 0]; later = [t for t in ts if ep_pos[t] >= 1]
        print(f"EPISODE1318 {label} first_in_episode n={len(first)} "
              f"filled={sum(1 for t in first if trig_state[t]['filled']>0)} "
              f"rate={(sum(1 for t in first if trig_state[t]['filled']>0)/len(first) if first else float('nan')):.4f} "
              f"later_in_episode n={len(later)} filled={sum(1 for t in later if trig_state[t]['filled']>0)} "
              f"rate={(sum(1 for t in later if trig_state[t]['filled']>0)/len(later) if later else float('nan')):.4f} "
              f"pos_dist={_dist([ep_pos[t] for t in ts])}")
    for ep in sorted(episodes, key=lambda e: (-len(e), e[0]))[:8]:
        print(f"EPISODE1318 big {p.days[ep[0]]}..{p.days[ep[-1]]} n_trig={len(ep)} "
              f"gate_closed={sum(1 for t in ep if not trig_state[t]['gate_open'])} "
              f"filled_days={sum(1 for t in ep if trig_state[t]['filled']>0)} "
              f"entries={sum(trig_state[t]['filled'] for t in ep)} "
              f"trig=" + ",".join(f"{p.days[t]}[{'open' if trig_state[t]['gate_open'] else 'closed'},"
                                  f"occ{trig_state[t]['occ']},fill{trig_state[t]['filled']}]" for t in ep))
    # gate spells on return days
    ret_ts_all = list(range(a+1, b+1))
    spells = [[ret_ts_all[0]]]
    for t in ret_ts_all[1:]:
        if bool(p.above[t-1]) == bool(p.above[spells[-1][-1]-1]):
            spells[-1].append(t)
        else:
            spells.append([t])
    for glab, gopen in (("gate_open", True), ("gate_closed", False)):
        sp = [s for s in spells if bool(p.above[s[0]-1]) == gopen]
        sp_trig = [[t for t in s if t in trig_state] for s in sp]
        with_trig = [x for x in sp_trig if x]
        first_trig = [x[0] for x in with_trig]
        later_trig = [t for x in with_trig for t in x[1:]]
        print(f"SPELL1318 {glab} n_spells={len(sp)} spell_len {_st([len(s) for s in sp])} "
              f"spells_with_trig={len(with_trig)} trig_per_spell_with_trig_dist={_dist([len(x) for x in with_trig])} "
              f"trig_total={sum(len(x) for x in sp_trig)} "
              f"first_trig_in_spell n={len(first_trig)} filled={sum(1 for t in first_trig if trig_state[t]['filled']>0)} "
              f"rate={(sum(1 for t in first_trig if trig_state[t]['filled']>0)/len(first_trig) if first_trig else float('nan')):.4f} "
              f"later_trig_in_spell n={len(later_trig)} filled={sum(1 for t in later_trig if trig_state[t]['filled']>0)} "
              f"rate={(sum(1 for t in later_trig if trig_state[t]['filled']>0)/len(later_trig) if later_trig else float('nan')):.4f} "
              f"max_spell={max(sp, key=len)[0] and p.days[max(sp, key=len)[0]]}..{p.days[max(sp, key=len)[-1]]}"
              f"({len(max(sp, key=len))}d,trig{len([t for t in max(sp, key=len) if t in trig_state])})")
    # slot occupancy duration: closed trades, batches, deferrals
    for label, trs in (("all", ptr),
                       ("gate_open_entry", [tr for tr in ptr if p.above[tr[0]-1]]),
                       ("gate_closed_entry", [tr for tr in ptr if not p.above[tr[0]-1]])):
        durs = [x - en for (en, x, i, r, ec) in trs]
        print(f"SLOTDUR1318 {label} closed_trades={len(trs)} duration_exit_minus_entry {_st(durs)} "
              f"dist={_dist(durs)} gt10={sum(1 for d in durs if d>10)} "
              f"gt10_share={(sum(1 for d in durs if d>10)/len(durs) if durs else float('nan')):.4f} "
              f"extra_days_beyond10={sum(d-10 for d in durs if d>10)} slot_days={sum(durs)}")
    print(f"SLOTDUR1318 open_censored n={len(open_pos)} "
          + " ".join(f"{p.syms[i]} ent{p.days[en]} age_at_b={b-en}" for (en, i, ec, mr) in open_pos))
    batch_rows = []
    for t in filled_days_sorted:
        trs = [tr for tr in ptr if tr[0] == t]
        n_open = sum(1 for (en, i, ec, mr) in open_pos if en == t)
        if trs:
            batch_rows.append((t, len(ent_all_by_day[t]), min(x-t for (en, x, i, r, ec) in trs),
                               max(x-t for (en, x, i, r, ec) in trs), n_open))
    closed_batches = [r for r in batch_rows if r[4] == 0]
    print(f"BATCHDUR1318 filled_batches={len(filled_days_sorted)} closed_batches={len(closed_batches)} "
          f"entries_per_batch_dist={_dist([len(ent_all_by_day[t]) for t in filled_days_sorted])} "
          f"first_exit_dur {_st([r[2] for r in closed_batches])} dist={_dist([r[2] for r in closed_batches])} "
          f"last_exit_dur {_st([r[3] for r in closed_batches])} dist={_dist([r[3] for r in closed_batches])} "
          f"batches_last_exit_gt10={sum(1 for r in closed_batches if r[3]>10)}")
    partial = [t for t in filled_days_sorted if len(ent_all_by_day[t]) < 3]
    print(f"PARTIAL1318 n={len(partial)} " + (" ".join(
        f"{p.days[t]}[gate{'open' if trig_state[t]['gate_open'] else 'closed'},occ{trig_state[t]['occ']},"
        f"exits_today{trig_state[t]['exits_today']},filled{trig_state[t]['filled']},"
        f"blocking_ages{trig_state[t]['blocking_ages']}]" for t in partial) if partial else "none"))
    defer_trades = sorted(set((en, i) for (t, en, i, valid, R) in defer_checks))
    first_defer = {}
    for (t, en, i, valid, R) in defer_checks:
        first_defer.setdefault((en, i), (t, valid, R))
    print(f"DEFER1318 defer_check_days={len(defer_checks)} trades_deferred={len(defer_trades)} "
          f"first_defer_reason invalid={sum(1 for v in first_defer.values() if not v[1])} "
          f"valid_R_le_-0.095={sum(1 for v in first_defer.values() if v[1] and v[2]<=-0.095)} "
          f"defer_days_per_trade_dist={_dist([sum(1 for d in defer_checks if (d[1],d[2])==k) for k in defer_trades])} "
          f"list=" + ",".join(f"{p.syms[i]} ent{p.days[en]} exit{p.days[exit_of[(en,i)]]} dur{exit_of[(en,i)]-en}"
                              for (en, i) in defer_trades))
    # end-of-day occupancy + idle stretches + between-batch idle
    occ_days = [eod_occ[t] for t in range(a, b+1)]
    print(f"OCC1318 eod_days={len(occ_days)} occ_dist0_1_2_3="
          f"{sum(1 for x in occ_days if x==0)}/{sum(1 for x in occ_days if x==1)}/"
          f"{sum(1 for x in occ_days if x==2)}/{sum(1 for x in occ_days if x==3)} "
          f"occupied_slot_days={sum(occ_days)} capacity_slot_days={3*len(occ_days)} "
          f"occupancy_rate={sum(occ_days)/(3*len(occ_days)):.4f} mean_occ={np.mean(occ_days):.4f}")
    for glab, gopen in (("gate_open", True), ("gate_closed", False)):
        ts = [t for t in ret_ts_all if bool(p.above[t-1]) == gopen]
        vals = [eod_occ[t] for t in ts]
        print(f"OCC1318 {glab} ret_days={len(ts)} mean_eod_occ={np.mean(vals):.4f} "
              f"share_occ3={sum(1 for x in vals if x==3)/len(vals):.4f} "
              f"share_occ0={sum(1 for x in vals if x==0)/len(vals):.4f} "
              f"occ_dist={_dist(vals)}")
    idle_stretches = []
    run = []
    for t in range(a, b+1):
        if eod_occ[t] == 0:
            run.append(t)
        elif run:
            idle_stretches.append(run); run = []
    if run:
        idle_stretches.append(run)
    print(f"IDLE1318 all_idle_eod_stretches={len(idle_stretches)} "
          f"len {_st([len(s) for s in idle_stretches])} "
          f"top5=" + ",".join(f"{p.days[s[0]]}..{p.days[s[-1]]}({len(s)}d)"
                               for s in sorted(idle_stretches, key=lambda s: -len(s))[:5]))
    between = []
    for prev_t, next_t in zip(filled_days_sorted[:-1], filled_days_sorted[1:]):
        prev_exits = [x for (en, x, i, r, ec) in ptr if en == prev_t]
        if prev_exits:
            between.append((prev_t, next_t, next_t - prev_t, max(prev_exits), next_t - max(prev_exits)))
    print(f"BETWEEN1318 successive_filled_batches n={len(between)} entry_gap {_st([x[2] for x in between])} "
          f"next_entry_minus_prev_last_exit {_st([x[4] for x in between])} "
          f"dist_neg0_pos={sum(1 for x in between if x[4]<0)}/{sum(1 for x in between if x[4]==0)}/"
          f"{sum(1 for x in between if x[4]>0)} "
          f"refill_on_prev_last_exit_day={sum(1 for x in between if x[4]==0)}")
    # yearly / segment mechanism
    for label, ts in [(f"yr{y}", [t for t in trig_all if p.days[t][:4] == str(y)]) for y in range(2021, 2027)] + \
                     [("seg2021-23", [t for t in trig_all if p.days[t][:4] <= "2023"]),
                      ("seg2024-26", [t for t in trig_all if p.days[t][:4] >= "2024"])]:
        gc = [t for t in ts if not trig_state[t]["gate_open"]]
        print(f"YEARMECH1318 {label} trig={len(ts)} gate_closed_trig={len(gc)} "
              f"filled={sum(1 for t in ts if trig_state[t]['filled']>0)} "
              f"fill_rate={(sum(1 for t in ts if trig_state[t]['filled']>0)/len(ts) if ts else float('nan')):.4f} "
              f"gate_closed_filled={sum(1 for t in gc if trig_state[t]['filled']>0)} "
              f"gate_closed_fill_rate={(sum(1 for t in gc if trig_state[t]['filled']>0)/len(gc) if gc else float('nan')):.4f} "
              f"occ3_arrivals={sum(1 for t in ts if trig_state[t]['occ']==3)} "
              f"gate_closed_occ3={sum(1 for t in gc if trig_state[t]['occ']==3)} "
              f"gap_prev_trig_med={(np.median([trig_state[t]['gap_prev_trig'] for t in ts if trig_state[t]['gap_prev_trig'] is not None]) if any(trig_state[t]['gap_prev_trig'] is not None for t in ts) else float('nan')):.4f} "
              f"gap_prev_filled_med={(np.median([trig_state[t]['gap_prev_filled'] for t in ts if trig_state[t]['gap_prev_filled'] is not None]) if any(trig_state[t]['gap_prev_filled'] is not None for t in ts) else float('nan')):.4f}")
    _gc_fill = sum(1 for t in gate_closed_ts if trig_state[t]["filled"] > 0)
    _go_fill = sum(1 for t in gate_open_ts if trig_state[t]["filled"] > 0)
    assert (_gc_fill, len(gate_closed_ts), _go_fill, len(gate_open_ts)) == (32, 67, 10, 12)
    print(f"MECHSUM1318 gate_closed fill={_gc_fill}/{len(gate_closed_ts)}={_gc_fill/len(gate_closed_ts):.4f} "
          f"gate_open fill={_go_fill}/{len(gate_open_ts)}={_go_fill/len(gate_open_ts):.4f} "
          f"gate_closed_occ3={sum(1 for t in gate_closed_ts if trig_state[t]['occ']==3)}/{len(gate_closed_ts)} "
          f"gate_open_occ3={sum(1 for t in gate_open_ts if trig_state[t]['occ']==3)}/{len(gate_open_ts)} "
          f"nofill_all_occ3={sum(1 for t in trig_all if trig_state[t]['filled']==0 and trig_state[t]['occ']==3)}/"
          f"{sum(1 for t in trig_all if trig_state[t]['filled']==0)} "
          f"filled_all_occ_lt3={sum(1 for t in trig_all if trig_state[t]['filled']>0 and trig_state[t]['occ']<3)}/"
          f"{sum(1 for t in trig_all if trig_state[t]['filled']>0)}")
    # ---- 1318 counterfactual: occupancy fixed at exactly frozen 10 days ----
    # Greedy lockout on the actual trigger entry days only. First trigger
    # fills; a later trigger fills iff t - prev_cf_fill >= 10 (exit before
    # entry on day+10, as frozen engine); each cf fill occupies all 3 slots
    # for exactly 10 trading days. No other holding period is evaluated.
    cf_filled = {}; gap_prev_cf = {}; _last_cf = None
    for t in trig_all:
        gap_prev_cf[t] = (t - _last_cf) if _last_cf is not None else None
        cf_filled[t] = (_last_cf is None) or (t - _last_cf >= 10)
        if cf_filled[t]:
            _last_cf = t
    cf_days = [t for t in trig_all if cf_filled[t]]
    act_filled = {t: trig_state[t]["filled"] > 0 for t in trig_all}
    for t in trig_all:
        if cf_filled[t] and gap_prev_cf[t] is not None:
            assert gap_prev_cf[t] >= 10
        if not cf_filled[t]:
            assert gap_prev_cf[t] is not None and 1 <= gap_prev_cf[t] <= 9
        gpt = trig_state[t]["gap_prev_trig"]
        if gpt is not None and gpt >= 10:
            assert cf_filled[t]  # marginal gap>=10 is sufficient
    print("CFDEF1318 cf10: actual 79 trigger entry days, first fills, later fills iff "
          "gap_since_prev_cf_fill>=10 trading days, each cf fill=3 entries occupying 3 slots "
          "exactly 10d (exit before entry day+10); skipped triggers do not reset clock; "
          "frozen 10 only, no holding-period scan, descriptive counterfactual not a rule change")
    def _cfline(tag, label, ts):
        cf = sum(1 for t in ts if cf_filled[t]); ac = sum(1 for t in ts if act_filled[t])
        ae = sum(trig_state[t]["filled"] for t in ts)
        print(f"{tag} {label} trig={len(ts)} cf_filled_days={cf} cf_fill_rate={cf/len(ts) if ts else float('nan'):.4f} "
              f"actual_filled_days={ac} actual_fill_rate={ac/len(ts) if ts else float('nan'):.4f} "
              f"cf_minus_actual_days={cf-ac:+d} cf_entries={3*cf} actual_entries={ae} "
              f"cf_capacity_util={3*cf/(3*len(ts)) if ts else float('nan'):.4f} "
              f"actual_capacity_util={ae/(3*len(ts)) if ts else float('nan'):.4f}")
    _cfline("CF1318", "all", trig_all)
    _cfline("CF1318", "gate_open", gate_open_ts)
    _cfline("CF1318", "gate_closed", gate_closed_ts)
    for y in range(2021, 2027):
        _cfline("CFYEAR1318", f"yr{y}", [t for t in trig_all if p.days[t][:4] == str(y)])
        _cfline("CFYEAR1318", f"yr{y}_gate_closed",
                [t for t in gate_closed_ts if p.days[t][:4] == str(y)])
    _cfline("CFYEAR1318", "seg2021-23", [t for t in trig_all if p.days[t][:4] <= "2023"])
    _cfline("CFYEAR1318", "seg2024-26", [t for t in trig_all if p.days[t][:4] >= "2024"])
    _cfline("CFYEAR1318", "seg2021-23_gate_closed",
            [t for t in gate_closed_ts if p.days[t][:4] <= "2023"])
    _cfline("CFYEAR1318", "seg2024-26_gate_closed",
            [t for t in gate_closed_ts if p.days[t][:4] >= "2024"])
    _both = [t for t in trig_all if cf_filled[t] and act_filled[t]]
    _cf_only = [t for t in trig_all if cf_filled[t] and not act_filled[t]]
    _act_only = [t for t in trig_all if act_filled[t] and not cf_filled[t]]
    _neither = [t for t in trig_all if not cf_filled[t] and not act_filled[t]]
    def _tdesc(t):
        return (f"{p.days[t]}[gate{'open' if trig_state[t]['gate_open'] else 'closed'},"
                f"occ{trig_state[t]['occ']},actual_fill{trig_state[t]['filled']},"
                f"gap_prev_cf{gap_prev_cf[t]},gap_prev_trig{trig_state[t]['gap_prev_trig']}]")
    print(f"CFOVERLAP1318 both={len(_both)} cf_only={len(_cf_only)} actual_only={len(_act_only)} "
          f"neither={len(_neither)} agree={len(_both)+len(_neither)}/{len(trig_all)}="
          f"{(len(_both)+len(_neither))/len(trig_all):.4f} "
          f"cf_only_list=" + (",".join(_tdesc(t) for t in _cf_only) or "-") +
          " actual_only_list=" + (",".join(_tdesc(t) for t in _act_only) or "-"))
    # mechanical mapping 1: state = gap since previous cf fill (step function)
    for blab, lo, hi in (("none_first", None, None), ("1-5", 1, 5), ("6-9", 6, 9),
                         ("10", 10, 10), ("11-20", 11, 20), (">20", 21, 10**9)):
        sub = [t for t in trig_all if (gap_prev_cf[t] is None) == (lo is None)
               and (lo is None or lo <= gap_prev_cf[t] <= hi)]
        if sub:
            print(f"CFSTATE1318 gap_prev_cf={blab} n={len(sub)} share={len(sub)/len(trig_all):.4f} "
                  f"cf_filled={sum(1 for t in sub if cf_filled[t])} "
                  f"cf_rate={sum(1 for t in sub if cf_filled[t])/len(sub):.4f} "
                  f"actual_filled={sum(1 for t in sub if act_filled[t])} "
                  f"actual_rate={sum(1 for t in sub if act_filled[t])/len(sub):.4f} "
                  f"actual_occ3={sum(1 for t in sub if trig_state[t]['occ']==3)} "
                  f"gate_closed_n={sum(1 for t in sub if not trig_state[t]['gate_open'])}")
    # mechanical mapping 2: marginal gap since previous trigger (not state)
    for label, ts in (("all", trig_all), ("gate_closed", gate_closed_ts),
                      ("gate_open", gate_open_ts)):
        rows = []
        for blab, lo, hi in (("first", None, None), ("<=1", 0, 1), ("2-5", 2, 5),
                             ("6-9", 6, 9), ("10", 10, 10), ("11-20", 11, 20),
                             (">20", 21, 10**9)):
            sub = [t for t in ts if (trig_state[t]["gap_prev_trig"] is None) == (lo is None)
                   and (lo is None or lo <= trig_state[t]["gap_prev_trig"] <= hi)]
            if sub:
                rows.append(f"{blab}:n={len(sub)},cf={sum(1 for t in sub if cf_filled[t])},"
                            f"cf_rate={sum(1 for t in sub if cf_filled[t])/len(sub):.4f},"
                            f"actual={sum(1 for t in sub if act_filled[t])},"
                            f"actual_rate={sum(1 for t in sub if act_filled[t])/len(sub):.4f}")
        print(f"CFGAPMAP1318 {label} by_gap_prev_trig " + " ".join(rows))
    # naive marginal-only mapping: fill iff first or gap_prev_trig>=10
    for label, ts in (("all", trig_all), ("gate_closed", gate_closed_ts),
                      ("gate_open", gate_open_ts)):
        pred = {t: (trig_state[t]["gap_prev_trig"] is None
                    or trig_state[t]["gap_prev_trig"] >= 10) for t in ts}
        for ref_lab, ref in (("cf", cf_filled), ("actual", act_filled)):
            tp = sum(1 for t in ts if pred[t] and ref[t])
            fp = sum(1 for t in ts if pred[t] and not ref[t])
            fn = sum(1 for t in ts if not pred[t] and ref[t])
            tn = sum(1 for t in ts if not pred[t] and not ref[t])
            print(f"CFNAIVE1318 {label} pred_first_or_gap_prev_trig_ge10 vs_{ref_lab} "
                  f"pred_filled={tp+fp} pred_rate={(tp+fp)/len(ts):.4f} tp={tp} fp={fp} fn={fn} tn={tn} "
                  f"agree={tp+tn}/{len(ts)}={(tp+tn)/len(ts):.4f}")
    # decomposition: where cf fills come from in marginal-gap terms
    for label, ts in (("all", trig_all), ("gate_closed", gate_closed_ts),
                      ("gate_open", gate_open_ts)):
        gaps = [trig_state[t]["gap_prev_trig"] for t in ts
                if trig_state[t]["gap_prev_trig"] is not None]
        cf_ts = [t for t in ts if cf_filled[t]]
        print(f"CFDECOMP1318 {label} trig={len(ts)} gaps_n={len(gaps)} "
              f"gap_le9={sum(1 for g in gaps if g<=9)}({sum(1 for g in gaps if g<=9)/len(gaps) if gaps else float('nan'):.4f}) "
              f"gap_eq10={sum(1 for g in gaps if g==10)} gap_ge11={sum(1 for g in gaps if g>=11)} "
              f"gap_ge10={sum(1 for g in gaps if g>=10)} "
              f"cf_fills={len(cf_ts)} cf_fill_first={sum(1 for t in cf_ts if trig_state[t]['gap_prev_trig'] is None)} "
              f"cf_fill_gap_prev_trig_ge10={sum(1 for t in cf_ts if (trig_state[t]['gap_prev_trig'] or 0)>=10)} "
              f"cf_fill_gap_prev_trig_le9_rescued={sum(1 for t in cf_ts if trig_state[t]['gap_prev_trig'] is not None and trig_state[t]['gap_prev_trig']<=9)} "
              f"cf_skips={len(ts)-len(cf_ts)} "
              f"cf_skip_gap_prev_trig_le9={sum(1 for t in ts if not cf_filled[t] and (trig_state[t]['gap_prev_trig'] or 99)<=9)} "
              f"actual_fills={sum(1 for t in ts if act_filled[t])}")
    # cycles: each cf fill opens a cycle until next cf fill (last censored)
    cycles = []
    for k, t0 in enumerate(cf_days):
        t1 = cf_days[k+1] if k+1 < len(cf_days) else None
        members = [t for t in trig_all if t >= t0 and (t1 is None or t < t1)]
        cycles.append((t0, t1, members))
    assert sum(len(m) for _, _, m in cycles) == len(trig_all)
    _done = [(t0, t1, m) for t0, t1, m in cycles if t1 is not None]
    _skip_age = [gap_prev_cf[t] for t in trig_all if not cf_filled[t]]
    print(f"CFCYCLE1318 cf_cycles={len(cycles)} trig_per_cycle_dist={_dist([len(m) for _,_,m in cycles])} "
          f"skipped_per_cycle_dist={_dist([len(m)-1 for _,_,m in cycles])} "
          f"completed_cycles={len(_done)} cf_fill_gap {_st([t1-t0 for t0,t1,_ in _done])} "
          f"overshoot_gap_minus10 {_st([t1-t0-10 for t0,t1,_ in _done])} "
          f"overshoot0_refill_at_expiry={sum(1 for t0,t1,_ in _done if t1-t0==10)}/{len(_done)} "
          f"skipped_age_gap_prev_cf {_st(_skip_age)} skipped_age_dist={_dist(_skip_age)} "
          f"skipped_wait_to_expiry_dist={_dist([10-x for x in _skip_age])} "
          f"last_cycle_start={p.days[cf_days[-1]]} last_cycle_trig={len(cycles[-1][2])} censored_at_window_end")
    # occupancy accounting: cf eod occ = 3 iff a cf fill in previous 10 days
    cf_eod = []
    for t in range(a, b+1):
        prev = [x for x in cf_days if x <= t]
        cf_eod.append(3 if prev and t - prev[-1] < 10 else 0)
    act_eod = [eod_occ[t] for t in range(a, b+1)]
    print(f"CFOCC1318 eod_days={len(cf_eod)} cf_occ3_days={sum(1 for x in cf_eod if x==3)} "
          f"cf_occ0_days={sum(1 for x in cf_eod if x==0)} cf_slot_days={sum(cf_eod)} "
          f"cf_occupancy_rate={sum(cf_eod)/(3*len(cf_eod)):.4f} "
          f"actual_slot_days={sum(act_eod)} actual_occupancy_rate={sum(act_eod)/(3*len(act_eod)):.4f} "
          f"cf_minus_actual_slot_days={sum(cf_eod)-sum(act_eod):+d} "
          f"actual_occ_dist={_dist(act_eod)} cf_entries={3*len(cf_days)} "
          f"actual_entries={sum(trig_state[t]['filled'] for t in trig_all)}")
    print(f"CFSUM1318 cf_fill_rate={len(cf_days)}/{len(trig_all)}={len(cf_days)/len(trig_all):.4f} "
          f"actual_fill_rate={sum(act_filled.values())}/{len(trig_all)}="
          f"{sum(act_filled.values())/len(trig_all):.4f} "
          f"cf_gate_closed={sum(1 for t in gate_closed_ts if cf_filled[t])}/{len(gate_closed_ts)}="
          f"{sum(1 for t in gate_closed_ts if cf_filled[t])/len(gate_closed_ts):.4f} "
          f"actual_gate_closed={_gc_fill}/{len(gate_closed_ts)}={_gc_fill/len(gate_closed_ts):.4f} "
          f"cf_gate_open={sum(1 for t in gate_open_ts if cf_filled[t])}/{len(gate_open_ts)}="
          f"{sum(1 for t in gate_open_ts if cf_filled[t])/len(gate_open_ts):.4f} "
          f"actual_gate_open={_go_fill}/{len(gate_open_ts)}={_go_fill/len(gate_open_ts):.4f}")

    # ---- 1318 deferral-chain partial-fill composition (descriptive only) ----
    # Definitions (0 new parameters): partial fill = trigger with 0<filled<3
    # (arrival occ 1 or 2); deferred trade = closed panic trade with
    # exit-entry>10 trading days (frozen exd=ent+10, defer if invalid or
    # R<=-0.095); a trigger is deferral-linked if a blocking holding or a
    # same-day exit is a deferred trade. No rule/filter/weight change.
    _partial_ts = [t for t in trig_all if 0 < trig_state[t]["filled"] < 3]
    _deferred = {(en, i): x for (en, x, i, r, ec) in ptr if x - en > 10}
    _exits_by_day = {}
    for (en, x, i, r, ec) in ptr:
        _exits_by_day.setdefault(x, []).append((en, i, r))
    _entries_by_day = {t: [i for (i, ec) in v] for t, v in ent_all_by_day.items()}
    # anchors reproducing 1313 key numbers
    assert len(cf_days) == 41 and sum(act_filled.values()) == 42
    assert (_gc_fill, len(gate_closed_ts), _go_fill, len(gate_open_ts)) == (32, 67, 10, 12)
    assert [p.days[t] for t in _partial_ts] == ["2024-11-19", "2024-11-27"]
    assert len(_deferred) == 3 and sum(x - en - 10 for (en, i), x in _deferred.items()) == 6
    assert [p.days[t] for t in _act_only] == ["2024-11-27"] and len(_cf_only) == 0
    assert all(trig_state[t]["filled"] == trig_state[t]["free"] for t in trig_all)
    assert all(trig_state[t]["occ"] + trig_state[t]["filled"] == 3
               for t in trig_all if trig_state[t]["filled"] > 0)
    assert sum(trig_state[t]["filled"] for t in trig_all) == 123
    print(f"ANCHOR1318 cf_filled=41/79 actual_filled=42/79 gate_closed_actual=32/67 "
          f"gate_open_actual=10/12 partial_days={len(_partial_ts)} deferred_trades={len(_deferred)} "
          f"extra_slot_days_beyond10={sum(x-en-10 for (en,i),x in _deferred.items())} "
          f"actual_only={[p.days[t] for t in _act_only]} entries=123")
    print("CHAINDEF1318 partial_fill=trigger 0<filled<3 (arrival occ1/2, filled=free slots, pool never binding); "
          "deferred_trade=closed trade exit-entry>10 (exd=ent+10, defer if invalid or R<=-0.095); "
          "deferral_linked_trigger=blocking holding or same-day exit is a deferred trade; "
          "descriptive composition only, frozen rule unchanged, no new parameter")
    # full-period fill composition
    for label, ts in (("all", trig_all), ("gate_open", gate_open_ts), ("gate_closed", gate_closed_ts)):
        _fc = {k: [t for t in ts if trig_state[t]["filled"] == k] for k in range(4)}
        print(f"FILLCOMP1318 {label} trig={len(ts)} "
              + " ".join(f"filled{k}={len(_fc[k])}({len(_fc[k])/len(ts) if ts else float('nan'):.4f})" for k in range(4))
              + f" partial_days={len(_fc[1])+len(_fc[2])} partial_entries={sum(trig_state[t]['filled'] for t in _fc[1]+_fc[2])} "
              f"full_fill_days={len(_fc[3])} nofill_days={len(_fc[0])} "
              f"occ_dist0_1_2_3=" + "/".join(str(sum(1 for t in ts if trig_state[t]['occ']==k)) for k in range(4)))
    for y in range(2021, 2027):
        ts = [t for t in trig_all if p.days[t][:4] == str(y)]
        print(f"FILLCOMP1318 yr{y} trig={len(ts)} partial_days={sum(1 for t in ts if 0<trig_state[t]['filled']<3)} "
              f"deferred_trades_entered={sum(1 for (en,i) in _deferred if p.days[en][:4]==str(y))} "
              f"filled_days={sum(1 for t in ts if trig_state[t]['filled']>0)}")
    for label, ts in (("seg2021-23", [t for t in trig_all if p.days[t][:4] <= "2023"]),
                      ("seg2024-26", [t for t in trig_all if p.days[t][:4] >= "2024"])):
        print(f"FILLCOMP1318 {label} trig={len(ts)} partial_days={sum(1 for t in ts if 0<trig_state[t]['filled']<3)} "
              f"deferred_trades_entered={sum(1 for (en,i) in _deferred if (p.days[en][:4]<='2023')==(label=='seg2021-23'))} "
              f"filled_days={sum(1 for t in ts if trig_state[t]['filled']>0)}")
    # deferral-linked classification of every trigger
    def _link(t):
        blk_def = [(en, i) for (en, exd, i) in trig_state[t]["blocking"] if (en, i) in _deferred]
        exit_def = [(en, i) for (en, i, r) in _exits_by_day.get(t, []) if (en, i) in _deferred]
        return blk_def, exit_def
    for label, ts in (("all", trig_all), ("gate_open", gate_open_ts), ("gate_closed", gate_closed_ts)):
        cats = {}
        for t in ts:
            blk_def, exit_def = _link(t)
            kind = ("partial" if 0 < trig_state[t]["filled"] < 3 else
                    "full" if trig_state[t]["filled"] == 3 else "nofill")
            link = ("blocking_deferred" if blk_def else
                    "exit_today_deferred" if exit_def else "no_deferral_link")
            cats.setdefault((kind, link), []).append(t)
        print(f"DEFERLINK1318 {label} trig={len(ts)} " + " ".join(
            f"{k}_{l}={len(cats.get((k,l),[]))}" for k in ("full","partial","nofill")
            for l in ("blocking_deferred","exit_today_deferred","no_deferral_link"))
            + " linked_list=" + (",".join(
                f"{p.days[t]}[fill{trig_state[t]['filled']},occ{trig_state[t]['occ']}]"
                for t in ts if _link(t)[0] or _link(t)[1]) or "-"))
    # each partial fill in detail, incl. origin of the free slot(s)
    for t in _partial_ts:
        blk = []
        for (en, exd, i) in trig_state[t]["blocking"]:
            x = exit_of.get((en, i))
            blk.append(f"{p.syms[i]}:ent{p.days[en]},exd{p.days[exd]},exit{p.days[x] if x else 'open'},"
                       f"age{t-en},dur{x-en if x else 'na'},deferred={int((en,i) in _deferred)}")
        prev_exits = [(x, en, i) for (en, x, i, r, ec) in ptr if x <= t]
        prev_exits.sort()
        last_exit = prev_exits[-1] if prev_exits else None
        print(f"PARTIALDET1318 {p.days[t]} gate{'open' if trig_state[t]['gate_open'] else 'closed'} "
              f"nDN_prev={trig_state[t]['nDN']} occ={trig_state[t]['occ']} free={trig_state[t]['free']} "
              f"filled={trig_state[t]['filled']} exits_today={trig_state[t]['exits_today']} pool={trig_state[t]['pool']} "
              f"gap_prev_trig={trig_state[t]['gap_prev_trig']} gap_prev_filled={trig_state[t]['gap_prev_filled']} "
              f"gap_prev_cf={gap_prev_cf[t]} cf_filled={int(cf_filled[t])} "
              f"entries=" + ",".join(p.syms[i] for i in _entries_by_day.get(t, []))
              + " blocking=" + ";".join(blk)
              + (f" last_exit_before_or_on={p.days[last_exit[0]]}:{p.syms[last_exit[2]]}"
                 f"(ent{p.days[last_exit[1]]},dur{last_exit[0]-last_exit[1]},"
                 f"deferred={int((last_exit[1],last_exit[2]) in _deferred)},days_ago{t-last_exit[0]})"
                 if last_exit else " last_exit_before_or_on=none"))
    # deferred trades grouped by entry batch + what the next triggers did
    _def_batches = sorted(set(en for (en, i) in _deferred))
    for en in _def_batches:
        batch = [(x, i, r) for (e2, x, i, r, ec) in ptr if e2 == en]
        defs = [(x, i) for (e2, i), x in _deferred.items() if e2 == en]
        exd = en + 10
        trig_nominal = [t for t in trig_all if exd <= t <= max(x for x, i in defs)]
        trig_after = [t for t in trig_all if t > max(x for x, i in defs)]
        checks = [(t, i, valid, R) for (t, e2, i, valid, R) in defer_checks if e2 == en]
        print(f"DEFERBATCH1318 ent{p.days[en]} gate{'open' if p.above[en-1] else 'closed'} "
              f"batch_entries={len(_entries_by_day.get(en,[]))} deferred={len(defs)}/{len(batch)} "
              f"nominal_exd={p.days[exd]} deferred_list=" + ",".join(
                  f"{p.syms[i]}:exit{p.days[x]},dur{x-en},extra{x-en-10}" for x, i in sorted(defs))
              + f" defer_check_days={len(checks)} checks=" + ",".join(
                  f"{p.days[t]}:{p.syms[i]},valid{int(valid)},R{R:+.4f}" for t, i, valid, R in checks)
              + f" trig_nominal_exd_to_last_deferred_exit={len(trig_nominal)}:"
              + (",".join(f"{p.days[t]}[occ{trig_state[t]['occ']},fill{trig_state[t]['filled']}]"
                          for t in trig_nominal) or "-")
              + (f" first_trig_after_last_deferred_exit={p.days[trig_after[0]]}"
                 f"[occ{trig_state[trig_after[0]]['occ']},fill{trig_state[trig_after[0]]['filled']},"
                 f"gap_from_last_exit{trig_after[0]-max(x for x,i in defs)}]" if trig_after else " first_trig_after=none"))
    print(f"DEFERSUM1318 deferred_trades={len(_deferred)}/120 closed "
          f"deferred_batches={len(_def_batches)}/{len(filled_days_sorted)} filled_batches "
          f"extra_slot_days={sum(x-en-10 for (en,i),x in _deferred.items())} "
          f"partial_days={len(_partial_ts)}/42 filled_days={len(_partial_ts)/42:.4f} "
          f"partial_entries={sum(trig_state[t]['filled'] for t in _partial_ts)}/123 "
          f"partial_share_trig={len(_partial_ts)}/{len(trig_all)}={len(_partial_ts)/len(trig_all):.4f}")
    # eod partial-occupancy stretches (occ 1 or 2)
    _stretches = []; _run = []
    for t in range(a, b+1):
        if eod_occ[t] in (1, 2):
            _run.append(t)
        elif _run:
            _stretches.append(_run); _run = []
    if _run:
        _stretches.append(_run)
    print(f"OCCPARTIAL1318 eod_occ1_days={sum(1 for t in range(a,b+1) if eod_occ[t]==1)} "
          f"eod_occ2_days={sum(1 for t in range(a,b+1) if eod_occ[t]==2)} "
          f"stretches={len(_stretches)} list=" + ",".join(
              f"{p.days[s[0]]}..{p.days[s[-1]]}({len(s)}d,occ{''.join(str(eod_occ[t]) for t in s)})"
              for s in _stretches))
    # 2024-11 chain: day-by-day from 2024-11-04 batch to exit of 2024-11-27 entry
    _t1104 = p.di["2024-11-04"]; _t1127 = p.di["2024-11-27"]
    _chain_end = max(exit_of[(en, i)] for (en, i) in exit_of if en == _t1127)
    print(f"CHAIN1318 window={p.days[_t1104]}..{p.days[_chain_end]} "
          f"trig_in_window=" + ",".join(
              f"{p.days[t]}[gate{'open' if trig_state[t]['gate_open'] else 'closed'},occ{trig_state[t]['occ']},"
              f"fill{trig_state[t]['filled']},cf{int(cf_filled[t])},gap_prev_cf{gap_prev_cf[t]}]"
              for t in trig_all if _t1104 <= t <= _chain_end))
    for en in sorted(set([_t1104] + [t for t in _partial_ts])):
        for (e2, x, i, r, ec) in sorted([tr for tr in ptr if tr[0] == en], key=lambda tr: p.syms[tr[2]]):
            chk = [(t, valid, R) for (t, e3, i3, valid, R) in defer_checks if e3 == en and i3 == i]
            print(f"CHAINTRADE1318 ent{p.days[en]} {p.syms[i]} gate{'open' if p.above[en-1] else 'closed'} "
                  f"exd{p.days[en+10]} exit{p.days[x]} dur{x-en} r={r:+.4f} entcap={ec:.4f} "
                  f"defer_checks=" + (",".join(f"{p.days[t]}:valid{int(valid)},R{R:+.4f}" for t, valid, R in chk) or "none"))
    for t in range(_t1104, _chain_end + 1):
        print(f"CHAINDAY1318 {p.days[t]} gate{'open' if p.above[t-1] else 'closed'} nDN_prev={int(p.nDN[t-1])} "
              f"trig={int(t in trig_state)}"
              + (f" occ{trig_state[t]['occ']} fill{trig_state[t]['filled']} cf{int(cf_filled[t])}" if t in trig_state else "")
              + " exits=" + (",".join(f"{p.syms[i]}(ent{p.days[en]},dur{t-en})"
                                       for en, i, r in _exits_by_day.get(t, [])) or "-")
              + " entries=" + (",".join(p.syms[i] for i in _entries_by_day.get(t, [])) or "-")
              + f" eod_occ={eod_occ[t]}")
    print(f"CHAINSUM1318 cf_vs_actual_nov2024 cf_fills="
          + ",".join(p.days[t] for t in trig_all if cf_filled[t] and p.days[t][:7] == "2024-11")
          + " actual_fills=" + ",".join(
              f"{p.days[t]}x{trig_state[t]['filled']}" for t in trig_all
              if trig_state[t]['filled'] > 0 and p.days[t][:7] == "2024-11")
          + f" nov_entries_actual={sum(trig_state[t]['filled'] for t in trig_all if p.days[t][:7]=='2024-11')} "
          f"nov_entries_cf={3*sum(1 for t in trig_all if cf_filled[t] and p.days[t][:7]=='2024-11')}")
    print("TRIALS1318 trials=1; descriptive deferral-chain partial-fill composition (2024-11-27 chain detail, full-period partial/deferral-linked trigger counts), 1313 body retained verbatim for anchors/P2, "
          "0 new parameters, 0 search, no filter/weight/rule change, no single-leg upgrade, "
          "1216 conclusion unchanged; legs frozen 62/1132/981, rebalance 1137/1203, panel 942 ext; "
          "hist ~15000 param-set selection bias not removed")
    print("NOTE1318 partial/deferred definitions are descriptive labels on the frozen ledger (no rule change, no returns attributed to partial vs full fills); cf10 is a descriptive counterfactual on actual trigger timing only (no returns computed for cf fills, no holding-period scan, not a proposed rule); historical replay on extended panel, not true paper tracking and not true OOS "
          "(two-leg paper tracking in progress per 1216, true OOS unverified); monthly/cum medians "
          "not additive; entry-day gate (trade layer) vs return-day gate (daily log layer) are different bases, do not mix; panic deterministic (one path shared by all seeds); 2026-12 partial to 12-11, "
          "2026-12-09..11 isST placeholder False/amount missing unverified; fin PIT pubDate<=t-1 "
          "same-day intraday timing unverified; delisted final-crash completeness unverified; "
          "dividend adjustment unverified; slippage beyond fixed cost unverified; rebalance tau*c "
          "combined convention unverified; two sleeves / 8+3 slots conflict single-stock decision, "
          "research only. Paper only, no orders.")
    print("DONE1318")

if __name__ == "__main__":
    main()
