#!/usr/bin/env python3
"""1314 eps two-leg disadvantage-month panic-trigger constitution:
1309 four disadvantage months D={2026-01,2026-06,2026-07,2026-10} vs the
other 8 of last-12 full months 2025-12..2026-11 -- panic trigger/entry
days and dates, slot fills and fill rates, panic-sleeve monthly return,
dpanic/deps/dtot constitution. Descriptive only, trials=1, 0 new
parameters, 0 search, frozen rules unchanged, no single-leg upgrade,
1216 unchanged. Paper only, no orders.
Reuses 1309 same-calibre code verbatim for data loading / frozen rules /
anchors (cold 0.5% 1.9978, epscold 1.9868, two 2.1780, panic 2.2082,
cum12 two 1.0234 vs cold 0.9986 diff +0.0461 20/30, ex-Mar -0.0801 2/30,
rescue 5/55 both-in-D 5/6 one-in-D 0/28 none-in-D 0/21, D entry days
3/2/7/2, D dpanic_med -0.0750..-0.0425 deps_med +0.0000..+0.0147);
extension is a logged verbatim replica of 981 run_panic (asserted
eq/trades identical) for trigger/fill/occupancy constitution at 0.5%.
Definitions: signal day s has nDN[s]>=50; entry day t=s+1 trading day at
t close (3 slots, hold10, exit t+10 close, LD/suspension defer); months
grouped by entry day t (1309 panic_entry_days calibre), signal dates
listed alongside; fill_rate_capacity=fills/(3*entry_days),
fill_rate_free=fills/free_slots_on_entry_days; sleeve month return =
panic monthly factor-1 (deterministic); dpanic=ln(two/epscold),
deps=ln(epscold/cold), dtot=dpanic+deps (30 paired seeds, median).
Legs frozen: eps-cold = 1132 maskA & PIT epsTTM>0 (8 slots hold10 lag1
close, gate EW>MA20 t-1, sealed-LU excl / LD-suspension defer, random
pick pool>free); panic = LD>=50 (nDN t-1), 3 slots hold10 t+1 close
(981 run_panic); two-leg = sleeve 1/2 each, monthly rebalance at prior
close, intra-month drift, rebalance cost tau*c (1137/1203 combine_k
verbatim). Cold single = 62 maskA no-eps same engine full weight.
30 paired seeds (cold/epscold seed s, panic deterministic). Costs
0.25/0.5/1%, main 0.5%; constitution only at 0.5%. Panel 942 ext to
2026-12-11 (2026-12-09..11 isST placeholder False, amount NaN,
unverified). Monthly factor = prod of daily simple rets dated in month;
cum12 rebased at 2025-11-28 close.
Historical replay, NOT true paper tracking / true OOS (rules selected
knowing 2021-2026, hist ~15000 param sets). Offline; pyarrow /tmp/pylibs."""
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
        print(f"MANIFEST1309 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(d[:4]) for d in ret_dates])
    ret_months = [d[:7] for d in ret_dates]
    print(f"WINDOW1309 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"panic_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"placeholder_2026-12-09..11_isST_False_amount_missing_unverified")
    print("CONV1309 eps-two=epscold(1132 maskA&PIT_epsTTM>0)+panic sleeve1/2 monthly rebalance "
          "prior close drift tau*c (1137/1203 combine_k); cold-single=62 maskA no-eps full weight; "
          "30 paired seeds panic deterministic; monthly factor=prod daily rets in month; "
          "cum12 rebased 2025-11-28 close; last12=2025-12..2026-11 full + 2026-12 partial separate; "
          "descriptive only, no single-leg upgrade, 1216 unchanged, trials=1")

    # eps PIT panel, 1203/1274 construction (latest pubDate<=day; signal day t-1)
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1309 rows={len(fin)} codes={fin['code'].nunique()} "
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
    print(f"POOL1309 fin_codes_matched={matched}/{fin['code'].nunique()} maskA_cells={n0} "
          f"eps_pos_cells={n1} kept={n1/n0:.4f} signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} "
          f"signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1309 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} "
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
    print(f"CHECK1309 fast_weekly_log_vs_helper981 maxdiff={np.max(np.abs(_chk.values-ew_w.values)):.2e} nweeks={len(ew_w)}")

    def factors(eqs, keys):
        rets = eqs[:, 1:] / eqs[:, :-1] - 1; out = {}
        for k in sorted(set(keys)):
            m = np.array([x == k for x in keys])
            out[k] = np.prod(1 + rets[:, m], axis=1)
        return out

    exp_term = {0.0025: dict(cold=None, epscold=2.3912, panic=2.4369, two=2.5198),
                0.005: dict(cold=1.9978, epscold=1.9868, panic=2.2082, two=2.1780),
                0.01: dict(cold=None, epscold=1.3652, panic=1.8118, two=1.6293)}
    store = {}
    for cost in eng.COSTS:
        curves = {}; ntrs = {}
        for leg, mask in (("cold", mask_orig), ("epscold", mask_eps), ("panic", mask_orig)):
            p.maskA = mask
            seeds = [0] if leg == "panic" else range(30)
            eqs, nt = [], []
            for sd in seeds:
                if leg == "panic":
                    eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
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
        print(f"REBAL1309 cost={cost:.3%} turn_mean={np.mean(turns):.4f} n_rebal_per_seed={len(turns)//30}")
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
            print(f"CURVE1309 {name} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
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
    print(f"ANCHOR1309 cold_term={med(curves['cold'][:, -1]):.4f} exp1.9978 "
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
    print(f"RAND1309 rand-two-leg cost=0.500% term_med={med(req[:, -1]):.4f} "
          f"p10={np.percentile(req[:, -1],10):.4f} p90={np.percentile(req[:, -1],90):.4f} "
          f"mdd_med={med([eng.mdd(e) for e in req]):.4f} seg21-23={rseg['21-23']:.4f} seg24-26={rseg['24-26']:.4f} "
          f"yr2026={med(ry['2026']):.4f} weekly_t_self_med={med(weekly_ts(req)):.2f} "
          f"vsEW_t_med={med(weekly_ts(req, ew_w)):.2f} anchor1203=1.1660")

    # ---- last-12 monthly comparison, 0.5% ----
    months = ["2025-12"] + [f"2026-{m:02d}" for m in range(1, 13)]
    mf = {nm: factors(curves[nm], ret_months) for nm in ("two", "cold", "epscold", "panic")}
    ew_m = factors(ew[None, :], ret_months)
    base_i = max(i for i, d in enumerate(dates) if d < "2025-12-01")
    print(f"LAST12BASE1309 base_date={dates[base_i]} two_nav_med={med(curves['two'][:, base_i]):.4f} "
          f"cold_nav_med={med(curves['cold'][:, base_i]):.4f} epscold_nav_med={med(curves['epscold'][:, base_i]):.4f} "
          f"panic_nav={curves['panic'][0, base_i]:.4f} ew_nav={ew[base_i]:.4f}")
    print("MONTH1309 cols: month ndays gate_open panic_entry_days two_med two_p10 two_p90 "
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
        print(f"MONTH1309 {mo} ndays={len(idx)} gate_open={gate} panic_entry_days={pan} "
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
        print(f"SUM1309 {label} cum_two_med={med(cum['two']):.4f} cum_two_p10={np.percentile(cum['two'],10):.4f} "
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
            print(f"ANCHOR1309 cold_cum12_med={med(cum['cold']):.4f} exp1262=0.9986 diff={med(cum['cold'])-0.9986:+.4f}")
    # last12 drawdown segments (rebased, per-seed MDD + median-curve peak/trough)
    for label, endmo in (("full12", "2026-11"), ("incl_partial", "2026-12")):
        end_i = [t for t, x in enumerate(ret_months) if x == endmo][-1] + 1
        for nm in ("two", "cold", "epscold", "panic"):
            reb = curves[nm][:, base_i:end_i+1] / curves[nm][:, base_i][:, None]
            mdds = [eng.mdd(e) for e in reb]
            medc = np.median(reb, axis=0)
            pk = np.maximum.accumulate(medc); dd = medc / pk - 1
            tr = int(np.argmin(dd)); pki = int(np.argmax(medc[:tr+1])) if tr > 0 else 0
            print(f"DD1309 {label} {nm} mdd_med={med(mdds):.4f} mdd_p10={np.percentile(mdds,10):.4f} "
                  f"mdd_p90={np.percentile(mdds,90):.4f} medcurve_mdd={dd[tr]:.4f} "
                  f"medcurve_peak={dates[base_i+pki]}={medc[pki]:.4f} medcurve_trough={dates[base_i+tr]}={medc[tr]:.4f} "
                  f"medcurve_end={medc[-1]:.4f} medcurve_min={medc.min():.4f}@{dates[base_i+int(np.argmin(medc))]} "
                  f"medcurve_max={medc.max():.4f}@{dates[base_i+int(np.argmax(medc))]}")
        reb_ew = ew[base_i:end_i+1] / ew[base_i]
        pk = np.maximum.accumulate(reb_ew); dd = reb_ew / pk - 1
        tr = int(np.argmin(dd)); pki = int(np.argmax(reb_ew[:tr+1])) if tr > 0 else 0
        print(f"DD1309 {label} ew mdd={dd[tr]:.4f} peak={dates[base_i+pki]}={reb_ew[pki]:.4f} "
              f"trough={dates[base_i+tr]}={reb_ew[tr]:.4f} end={reb_ew[-1]:.4f}")
        # paired last12 mdd diff two vs cold
        def reb_of(nm):
            return curves[nm][:, base_i:end_i+1] / curves[nm][:, base_i][:, None]
        ddiff = np.array([eng.mdd(e) for e in reb_of("two")]) - \
                np.array([eng.mdd(e) for e in reb_of("cold")])
        print(f"DDPAIR1309 {label} two_minus_cold_mdd_med={med(ddiff):+.4f} "
              f"p10={np.percentile(ddiff,10):+.4f} p90={np.percentile(ddiff,90):+.4f} "
              f"seeds_two_shallower={int((ddiff > 0).sum())}/30")

    # ---- 1309 decomposition, 0.5%, full12 2025-12..2026-11 ----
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
    print(f"ATTRCHK1309 combine_recon_maxdiff={max_recon:.2e} zero_r_offset_days={zero_r_offset_days}")
    assert max_recon < 1e-9
    def ld(num, den, mo):
        return np.log(mf[num][mo] / mf[den][mo])
    print("MONTH1309 cols: month two_med cold_med epscold_med panic dtot_med[ln two/cold] "
          "dtot_p10 dtot_p90 dpanic_med[ln two/epscold] dpanic_p10 dpanic_p90 deps_med[ln epscold/cold] "
          "deps_p10 deps_p90 seeds_dtot_pos attr_eps_log_med attr_panic_log_med attr_rebal_log_med "
          "two_log_med[ln two factor]")
    dtot_med, dpan_med, deps_med = {}, {}, {}
    for mo in mos12:
        dt, dp, de = ld("two", "cold", mo), ld("two", "epscold", mo), ld("epscold", "cold", mo)
        assert np.max(np.abs(dt - dp - de)) < 1e-12
        dtot_med[mo], dpan_med[mo], deps_med[mo] = med(dt), med(dp), med(de)
        print(f"MONTH1309 {mo} two_med={med(mf['two'][mo]):.4f} cold_med={med(mf['cold'][mo]):.4f} "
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
    print(f"ANCHOR1309 cum12 two_med={med(cum['two']):.4f} exp1288=1.0234 diff={med(cum['two'])-1.0234:+.4f} "
          f"cold_med={med(cum['cold']):.4f} exp1288=0.9986 diff={med(cum['cold'])-0.9986:+.4f} "
          f"cold_term={med(curves['cold'][:,-1]):.4f} exp1.9978 two_term={med(curves['two'][:,-1]):.4f} exp2.1780")
    def cumline(label, c):
        # c: dict of per-seed cum factors (panic len1)
        dt = np.log(c["two"]/c["cold"]); dp = np.log(c["two"]/c["epscold"]); de = np.log(c["epscold"]/c["cold"])
        diff = c["two"] - c["cold"]; ratio = c["two"]/c["cold"]
        print(f"CUM1309 {label} two_med={med(c['two']):.4f} two_p10={np.percentile(c['two'],10):.4f} two_p90={np.percentile(c['two'],90):.4f} "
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
        print(f"LOMO1309 ex_{mo} two_med={med(c['two']):.4f} cold_med={med(c['cold']):.4f} "
              f"diff_med={med(diff):+.4f} diff_p10={np.percentile(diff,10):+.4f} diff_p90={np.percentile(diff,90):+.4f} "
              f"ratio_med={med(c['two']/c['cold']):.4f} seeds_two_gt_cold={int((diff>0).sum())}/30 "
              f"dtot_log_med={med(np.log(c['two']/c['cold'])):+.4f} "
              f"dtot_log_p10={np.percentile(np.log(c['two']/c['cold']),10):+.4f} "
              f"dtot_log_p90={np.percentile(np.log(c['two']/c['cold']),90):+.4f}")
    worst_lomo = min(lomo, key=lomo.get); best_lomo = max(lomo, key=lomo.get)
    print(f"LOMOSUM1309 min_diff_ex_month={worst_lomo}={lomo[worst_lomo]:+.4f} "
          f"max_diff_ex_month={best_lomo}={lomo[best_lomo]:+.4f} "
          f"n_lomo_diff_med_neg={sum(1 for v in lomo.values() if v<0)}/12")

    # ---- 1309 leave-three-months-out (extension over 1299 leave-two) ----
    # A: ex {2026-03 + any two other months} = C(11,2)=55 cells (subset of B).
    # B: all C(12,3)=220 ex-triple cells; worst/best = min/max seed-median diff.
    # C: non-Mar triples C(11,3)=165 contrast. Unique new cells = 220.
    # Ladder k=1,2,3 (Mar-containing vs non-Mar vs all) judges whether
    # 2026-03 is a necessary condition, and at what removal depth it breaks.
    import itertools
    full_diff = cum["two"] - cum["cold"]; full_log = np.log(cum["two"]/cum["cold"])
    print(f"FULL1309 full12 two_med={med(cum['two']):.4f} cold_med={med(cum['cold']):.4f} "
          f"diff_med={med(full_diff):+.4f} diff_p10={np.percentile(full_diff,10):+.4f} diff_p90={np.percentile(full_diff,90):+.4f} "
          f"logdiff_med={med(full_log):+.4f} logdiff_p10={np.percentile(full_log,10):+.4f} logdiff_p90={np.percentile(full_log,90):+.4f} "
          f"ratio_med={med(cum['two']/cum['cold']):.4f} seeds_two_gt_cold={int((full_diff>0).sum())}/30")
    assert abs(med(full_diff) - 0.0461) < 5e-5
    exmar_c = {nm: cum[nm] / mf[nm]["2026-03"] for nm in cum}
    exmar_diff = exmar_c["two"] - exmar_c["cold"]
    assert abs(med(exmar_diff) - (-0.0801)) < 5e-5, med(exmar_diff)
    print(f"EXMAR1309 ex_2026-03_only two_med={med(exmar_c['two']):.4f} cold_med={med(exmar_c['cold']):.4f} "
          f"diff_med={med(exmar_diff):+.4f} logdiff_med={med(np.log(exmar_c['two']/exmar_c['cold'])):+.4f} "
          f"seeds_two_gt_cold={int((exmar_diff>0).sum())}/30 anchor1294=-0.0801")

    def cell_row(combo):
        c = {}
        for nm in cum:
            v = cum[nm].copy()
            for mo in combo:
                v = v / mf[nm][mo]
            c[nm] = v
        d = c["two"] - c["cold"]; lg = np.log(c["two"]/c["cold"])
        return dict(diff=d, log=lg, diff_med=med(d), log_med=med(lg),
                    diff_p10=float(np.percentile(d, 10)), diff_p90=float(np.percentile(d, 90)),
                    log_p10=float(np.percentile(lg, 10)), log_p90=float(np.percentile(lg, 90)),
                    ratio_med=med(c["two"]/c["cold"]), seeds=int((d > 0).sum()),
                    two_med=med(c["two"]), cold_med=med(c["cold"]))

    # ladder k=1,2,3
    ladder = {}
    for k in (1, 2, 3):
        combos = list(itertools.combinations(mos12, k))
        rows = {cb: cell_row(cb) for cb in combos}
        ladder[k] = (combos, rows)
        for label, keys in (("mar", [c for c in combos if "2026-03" in c]),
                            ("nonmar", [c for c in combos if "2026-03" not in c]),
                            ("all", combos)):
            v = np.array([rows[c]["diff_med"] for c in keys])
            sd = np.array([rows[c]["seeds"] for c in keys], float)
            imin = "+".join(keys[int(np.argmin(v))]); imax = "+".join(keys[int(np.argmax(v))])
            print(f"LADDER1309 k={k} group={label} n={len(keys)} "
                  f"n_diff_med_neg={int((v<0).sum())}/{len(keys)} flip_share={(v<0).mean():.4f} "
                  f"diff_med_min={v.min():+.4f}@{imin} diff_med_median={np.median(v):+.4f} "
                  f"diff_med_mean={v.mean():+.4f} diff_med_max={v.max():+.4f}@{imax} "
                  f"seeds_med={np.median(sd):.1f} seeds_max={int(sd.max())} "
                  f"n_seeds_majority_flip_lt15={int((sd<15).sum())}/{len(keys)}")
    # 1299 anchors on ladder k=2 Mar group
    mar2 = [c for c in ladder[2][0] if "2026-03" in c]
    v2 = np.array([ladder[2][1][c]["diff_med"] for c in mar2])
    assert len(mar2) == 11 and int((v2 < 0).sum()) == 11
    assert abs(v2.min() - (-0.1291)) < 5e-5 and abs(v2.max() - (-0.0275)) < 5e-5
    print(f"ANCHOR1309 mar_pair_k2 n_neg=11/11 diff_med_min={v2.min():+.4f} exp1299=-0.1291 "
          f"diff_med_max={v2.max():+.4f} exp1299=-0.0275")

    triples, prow = ladder[3]
    assert len(triples) == 220
    mar_keys = [k for k in triples if "2026-03" in k]
    nonmar_keys = [k for k in triples if "2026-03" not in k]
    assert len(mar_keys) == 55 and len(nonmar_keys) == 165
    # identity: Mar+X+Y via ex-Mar then divide X,Y == direct triple division
    max_id = 0.0
    for key in mar_keys:
        others = [m for m in key if m != "2026-03"]
        alt = exmar_c["two"] / mf["two"][others[0]] / mf["two"][others[1]] \
            - exmar_c["cold"] / mf["cold"][others[0]] / mf["cold"][others[1]]
        max_id = max(max_id, float(np.max(np.abs(alt - prow[key]["diff"]))))
    print(f"CHECK1309 martriple_identity_maxdiff={max_id:.2e}")
    assert max_id < 1e-12

    def dist_lines(tag, keys):
        for key, fmt in (("diff_med", "+.4f"), ("log_med", "+.4f"), ("ratio_med", ".4f"),
                         ("seeds", ".1f"), ("two_med", ".4f"), ("cold_med", ".4f")):
            v = np.array([prow[k][key] for k in keys], float)
            imin = "+".join(keys[int(np.argmin(v))]); imax = "+".join(keys[int(np.argmax(v))])
            print(f"{tag} {key} n={len(keys)} min={v.min():{fmt}}@{imin} p25={np.percentile(v,25):{fmt}} "
                  f"median={np.median(v):{fmt}} mean={v.mean():{fmt}} p75={np.percentile(v,75):{fmt}} "
                  f"max={v.max():{fmt}}@{imax} range={v.max()-v.min():.4f} sd_across_cells={v.std(ddof=1):.4f}")
        neg = [k for k in keys if prow[k]["diff_med"] < 0]
        neglog = [k for k in keys if prow[k]["log_med"] < 0]
        maj = [k for k in keys if prow[k]["seeds"] < 15]
        nz = [k for k in keys if abs(prow[k]["diff_med"]) < 0.01]
        print(f"{tag}FLIP n_diff_med_neg={len(neg)}/{len(keys)} flip_share={len(neg)/len(keys):.4f} "
              f"n_log_med_neg={len(neglog)}/{len(keys)} "
              f"n_seeds_majority_flip_lt15={len(maj)}/{len(keys)} n_absdiff_med_lt0.01={len(nz)}/{len(keys)}")
        srt = sorted(keys, key=lambda k: prow[k]["diff_med"])
        print(f"{tag}SORT diff_med_asc=" + ",".join(
            f"{'+'.join(k)}:{prow[k]['diff_med']:+.4f}/log{prow[k]['log_med']:+.4f}/seeds{prow[k]['seeds']}" for k in srt))
        return srt

    def seed_lines(tag, keys):
        D = np.array([prow[k]["diff"] for k in keys])
        nneg = (D < 0).sum(axis=0)
        hist = ",".join(f"{k}:{int((nneg==k).sum())}" for k in range(len(keys)+1) if (nneg == k).any())
        print(f"{tag}SEED per_seed_n_cells_neg n_cells={len(keys)} min={int(nneg.min())} "
              f"median={float(np.median(nneg)):.1f} max={int(nneg.max())} mean={nneg.mean():.4f} "
              f"seeds_all_cells_pos={int((nneg==0).sum())}/30 seeds_any_cell_neg={int((nneg>0).sum())}/30 "
              f"seeds_majority_cells_neg={int((nneg>len(keys)/2).sum())}/30 "
              f"full_pos_seeds={int((full_diff>0).sum())}/30 "
              f"full_pos_but_any_cell_neg={int(((full_diff>0)&(nneg>0)).sum())}/30 hist_n_neg={hist}")
        return nneg

    # A: Mar + any two others (55), each row
    for k in mar_keys:
        r = prow[k]; others = [m for m in k if m != "2026-03"]
        print(f"MARTRIPLE1309 ex_2026-03+{others[0]}+{others[1]} two_med={r['two_med']:.4f} cold_med={r['cold_med']:.4f} "
              f"diff_med={r['diff_med']:+.4f} diff_p10={r['diff_p10']:+.4f} diff_p90={r['diff_p90']:+.4f} "
              f"logdiff_med={r['log_med']:+.4f} logdiff_p10={r['log_p10']:+.4f} logdiff_p90={r['log_p90']:+.4f} "
              f"ratio_med={r['ratio_med']:.4f} seeds_two_gt_cold={r['seeds']}/30 "
              f"diff_med_minus_exmar_only={r['diff_med']-med(exmar_diff):+.4f} "
              f"diff_med_minus_full={r['diff_med']-med(full_diff):+.4f}")
    srt_mar = dist_lines("MARTRIPLEDIST1309", mar_keys)
    seed_lines("MARTRIPLE1309", mar_keys)
    # rescue cells: Mar triples that flip back to >=0, and seed-majority >=15
    rescue = [k for k in srt_mar if prow[k]["diff_med"] >= 0]
    rescue_sorted = sorted(rescue, key=lambda k: -prow[k]["diff_med"])
    print(f"RESCUE1309 mar_triples_diff_med_nonneg={len(rescue)}/55 "
          f"mar_triples_seeds_ge15={sum(1 for k in mar_keys if prow[k]['seeds']>=15)}/55 "
          f"rescue_cells_desc=" + (",".join(
              f"{'+'.join(k)}:{prow[k]['diff_med']:+.4f}/log{prow[k]['log_med']:+.4f}/seeds{prow[k]['seeds']}"
              for k in rescue_sorted) if rescue_sorted else "none"))
    # composition of rescue / non-rescue by co-excluded month (descriptive count)
    print("RESCUEMONTH1309 rescue_coexcluded_counts=" + ",".join(
        f"{mo}:{sum(1 for k in rescue if mo in k)}" for mo in mos12 if mo != "2026-03") +
        f" n_rescue={len(rescue)}/55")
    # B: all 220 + C: non-Mar 165
    srt_all = dist_lines("ALL220DIST1309", triples)
    seed_lines("ALL220_1309", triples)
    srt_non = dist_lines("NONMARDIST1309", nonmar_keys)
    seed_lines("NONMAR1309", nonmar_keys)
    for tag, kk in (("worst_triple_all220", srt_all[0]), ("best_triple_all220", srt_all[-1]),
                    ("worst_triple_mar55", srt_mar[0]), ("best_triple_mar55", srt_mar[-1]),
                    ("worst_triple_nonmar165", srt_non[0]), ("best_triple_nonmar165", srt_non[-1])):
        r = prow[kk]
        print(f"WORSTBEST1309 {tag} ex_{'+'.join(kk)} two_med={r['two_med']:.4f} cold_med={r['cold_med']:.4f} "
              f"diff_med={r['diff_med']:+.4f} diff_p10={r['diff_p10']:+.4f} diff_p90={r['diff_p90']:+.4f} "
              f"logdiff_med={r['log_med']:+.4f} logdiff_p10={r['log_p10']:+.4f} logdiff_p90={r['log_p90']:+.4f} "
              f"ratio_med={r['ratio_med']:.4f} seeds_two_gt_cold={r['seeds']}/30")
    print("WORST10_1309 " + ",".join(f"{'+'.join(k)}:{prow[k]['diff_med']:+.4f}/seeds{prow[k]['seeds']}" for k in srt_all[:10]))
    print("BEST10_1309 " + ",".join(f"{'+'.join(k)}:{prow[k]['diff_med']:+.4f}/seeds{prow[k]['seeds']}" for k in srt_all[-10:][::-1]))
    print("MARWORST10_1309 " + ",".join(f"{'+'.join(k)}:{prow[k]['diff_med']:+.4f}/seeds{prow[k]['seeds']}" for k in srt_mar[:10]))
    print("MARBEST10_1309 " + ",".join(f"{'+'.join(k)}:{prow[k]['diff_med']:+.4f}/seeds{prow[k]['seeds']}" for k in srt_mar[-10:][::-1]))
    neg_all = [k for k in triples if prow[k]["diff_med"] < 0]
    print("NEGMONTH1309 neg_triple_month_counts=" + ",".join(
        f"{mo}:{sum(1 for k in neg_all if mo in k)}" for mo in mos12) +
        f" n_neg={len(neg_all)}/220")
    # how many of worst/best 10 contain Mar (descriptive)
    print(f"EXTREME1309 worst10_contain_mar={sum(1 for k in srt_all[:10] if '2026-03' in k)}/10 "
          f"best10_contain_mar={sum(1 for k in srt_all[-10:] if '2026-03' in k)}/10 "
          f"neg_contain_mar={sum(1 for k in neg_all if '2026-03' in k)}/{len(neg_all)}")

    # ---- 1309 rescue-cell composition (extension over 1304) ----
    # Rescue = Mar-triple cells with diff_med>=0 (1304: 5/55). Disadvantage
    # set D = {2026-01,2026-06,2026-07,2026-10} as reported in 1304;
    # verified below to be the 4 most negative monthly dtot_med among the
    # 11 non-Mar months (post-hoc label, not a pre-registered rule).
    D = ["2026-01", "2026-06", "2026-07", "2026-10"]
    nonmar_mos = [m for m in mos12 if m != "2026-03"]
    rank_dtot = sorted(nonmar_mos, key=lambda m: dtot_med[m])
    print("RANK1309 nonmar_months_by_dtot_med_asc=" + ",".join(
        f"{m}:{dtot_med[m]:+.4f}/dpanic{dpan_med[m]:+.4f}/deps{deps_med[m]:+.4f}" for m in rank_dtot))
    assert sorted(rank_dtot[:4]) == sorted(D), rank_dtot[:4]
    assert len(rescue) == 5
    exp_rescue = {("2026-03", "2026-06", "2026-10"), ("2026-03", "2026-07", "2026-10"),
                  ("2026-03", "2026-06", "2026-07"), ("2026-01", "2026-03", "2026-10"),
                  ("2026-01", "2026-03", "2026-06")}
    assert set(rescue) == exp_rescue, rescue
    assert sorted(prow[k]["seeds"] for k in rescue) == [16, 16, 18, 18, 19]
    assert abs(max(prow[k]["diff_med"] for k in rescue) - 0.0330) < 5e-5

    def pair_of(k):
        return tuple(m for m in k if m != "2026-03")
    # partition of the 55 pairs by membership in D: both 6 / one 28 / none 21
    groups = {"both_in_D": [k for k in mar_keys if all(m in D for m in pair_of(k))],
              "one_in_D": [k for k in mar_keys if sum(m in D for m in pair_of(k)) == 1],
              "none_in_D": [k for k in mar_keys if sum(m in D for m in pair_of(k)) == 0]}
    assert [len(groups[g]) for g in ("both_in_D", "one_in_D", "none_in_D")] == [6, 28, 21]
    for g, keys in groups.items():
        v = np.array([prow[k]["diff_med"] for k in keys])
        sd = np.array([prow[k]["seeds"] for k in keys], float)
        print(f"PAIRGROUP1309 {g} n={len(keys)} n_rescue={int((v>=0).sum())}/{len(keys)} "
              f"diff_med_min={v.min():+.4f} diff_med_median={np.median(v):+.4f} diff_med_max={v.max():+.4f} "
              f"seeds_min={int(sd.min())} seeds_median={np.median(sd):.1f} seeds_max={int(sd.max())}")
    # the one both-in-D pair that does not rescue (near miss, rank 6 of 55)
    near = [k for k in groups["both_in_D"] if prow[k]["diff_med"] < 0]
    assert len(near) == 1 and pair_of(near[0]) == ("2026-01", "2026-07")
    # per co-excluded month: 10 cells each
    for mo in nonmar_mos:
        keys = [k for k in mar_keys if mo in k]
        v = np.array([prow[k]["diff_med"] for k in keys])
        sd = np.array([prow[k]["seeds"] for k in keys], float)
        print(f"COMONTH1309 coexcl={mo} in_D={int(mo in D)} n_cells={len(keys)} "
              f"n_rescue={int((v>=0).sum())}/{len(keys)} diff_med_median={np.median(v):+.4f} "
              f"diff_med_max={v.max():+.4f} seeds_median={np.median(sd):.1f} seeds_max={int(sd.max())} "
              f"dtot_med={dtot_med[mo]:+.4f} dpanic_med={dpan_med[mo]:+.4f} deps_med={deps_med[mo]:+.4f}")

    # rescue + near-miss cell detail; log identity per seed:
    # logdiff(cell) = full_log - dtot[Mar] - dtot[x] - dtot[y] exactly.
    dtot_vec = {mo: ld("two", "cold", mo) for mo in mos12}
    dpan_vec = {mo: ld("two", "epscold", mo) for mo in mos12}
    deps_vec = {mo: ld("epscold", "cold", mo) for mo in mos12}
    max_id9 = 0.0
    for k in mar_keys:
        x, y = pair_of(k)
        recon = full_log - dtot_vec["2026-03"] - dtot_vec[x] - dtot_vec[y]
        max_id9 = max(max_id9, float(np.max(np.abs(recon - prow[k]["log"]))))
    print(f"CHECK1309 logdiff_identity_maxdiff={max_id9:.2e}")
    assert max_id9 < 1e-12
    for tag, keys in (("RESCUECELL1309", rescue_sorted), ("NEARMISS1309", near)):
        for k in keys:
            r = prow[k]; x, y = pair_of(k)
            print(f"{tag} ex_2026-03+{x}+{y} diff_med={r['diff_med']:+.4f} diff_p10={r['diff_p10']:+.4f} "
                  f"diff_p90={r['diff_p90']:+.4f} diff_min={r['diff'].min():+.4f} diff_max={r['diff'].max():+.4f} "
                  f"logdiff_med={r['log_med']:+.4f} logdiff_p10={r['log_p10']:+.4f} logdiff_p90={r['log_p90']:+.4f} "
                  f"seeds_two_gt_cold={r['seeds']}/30 two_med={r['two_med']:.4f} cold_med={r['cold_med']:.4f} "
                  f"pair_dtot_med={med(dtot_vec[x]+dtot_vec[y]):+.4f} "
                  f"pair_dpanic_med={med(dpan_vec[x]+dpan_vec[y]):+.4f} "
                  f"pair_deps_med={med(deps_vec[x]+deps_vec[y]):+.4f} "
                  f"rank_in_55_desc={sorted(mar_keys, key=lambda kk: -prow[kk]['diff_med']).index(k)+1}")
    # seed distribution across rescue cells
    DR = np.array([prow[k]["diff"] for k in rescue_sorted])  # 5 x 30
    npos_r = (DR > 0).sum(axis=0)
    hist_r = ",".join(f"{j}:{int((npos_r==j).sum())}" for j in range(6))
    pos_sets = [set(np.where(DR[i] > 0)[0].tolist()) for i in range(5)]
    print(f"RESCUESEED1309 per_seed_n_rescue_cells_pos hist={hist_r} "
          f"seeds_all5_pos={int((npos_r==5).sum())}/30 seeds_ge3_pos={int((npos_r>=3).sum())}/30 "
          f"seeds_any_pos={int((npos_r>0).sum())}/30 seeds_none_pos={int((npos_r==0).sum())}/30 "
          f"intersection_all5={len(set.intersection(*pos_sets))} union={len(set.union(*pos_sets))} "
          f"per_seed_mean_diff_across5_med={med(DR.mean(axis=0)):+.4f} "
          f"per_seed_mean_diff_p10={np.percentile(DR.mean(axis=0),10):+.4f} "
          f"per_seed_mean_diff_p90={np.percentile(DR.mean(axis=0),90):+.4f}")
    print(f"RESCUESEED1309 seeds_pos_in_rescue_but_exmar_neg={int(((npos_r>0)&(exmar_diff<0)).sum())}/30 "
          f"seeds_full_pos_and_any_rescue_pos={int(((full_diff>0)&(npos_r>0)).sum())}/30 "
          f"seeds_full_neg_but_any_rescue_pos={int(((full_diff<0)&(npos_r>0)).sum())}/30 "
          f"full_pos_seeds={int((full_diff>0).sum())}/30 exmar_pos_seeds={int((exmar_diff>0).sum())}/30")
    # cross-cell seed correlation (same seeds driving all rescues?)
    cors = [float(np.corrcoef(DR[i], DR[j])[0, 1]) for i in range(5) for j in range(i+1, 5)]
    cor_full = [float(np.corrcoef(DR[i], full_diff)[0, 1]) for i in range(5)]
    print(f"RESCUECORR1309 pairwise_seed_corr_diff min={min(cors):.4f} median={float(np.median(cors)):.4f} "
          f"max={max(cors):.4f} n_pairs={len(cors)} corr_vs_full_diff=" +
          ",".join(f"{c:.4f}" for c in cor_full))
    # seed distribution across all 55 vs rescue subset
    D55 = np.array([prow[k]["diff"] for k in mar_keys])
    npos55 = (D55 > 0).sum(axis=0)
    print(f"SEED55_1309 per_seed_n_cells_pos_of55 min={int(npos55.min())} median={float(np.median(npos55)):.1f} "
          f"max={int(npos55.max())} mean={npos55.mean():.4f} seeds_any_pos={int((npos55>0).sum())}/30 "
          f"seeds_majority_pos_gt27={int((npos55>27).sum())}/30 "
          f"nonrescue_cells_seeds_max={max(prow[k]['seeds'] for k in mar_keys if k not in rescue)} "
          f"rescue_cells_seeds_min={min(prow[k]['seeds'] for k in rescue)}")
    # same-source check: monthly source decomposition of D vs other months.
    # dpanic = ln(two/epscold) (panic sleeve), deps = ln(epscold/cold).
    for mo in mos12:
        tdays = [a + i for i, d in enumerate(dates) if d[:7] == mo]
        gate = sum(1 for t in tdays if t > a and p.above[t-1])
        pan = sum(1 for t in tdays if t > a and p.nDN[t-1] >= 50)
        print(f"SOURCE1309 {mo} in_D={int(mo in D)} gate_open={gate} panic_entry_days={pan} "
              f"two_med={med(mf['two'][mo]):.4f} cold_med={med(mf['cold'][mo]):.4f} "
              f"epscold_med={med(mf['epscold'][mo]):.4f} panic={mf['panic'][mo][0]:.4f} "
              f"dtot_med={dtot_med[mo]:+.4f} dpanic_med={dpan_med[mo]:+.4f} deps_med={deps_med[mo]:+.4f} "
              f"seeds_dpanic_pos={int((dpan_vec[mo]>0).sum())}/30 seeds_deps_pos={int((deps_vec[mo]>0).sum())}/30 "
              f"seeds_dtot_pos={int((dtot_vec[mo]>0).sum())}/30")
    rank_dpan = sorted(nonmar_mos, key=lambda m: dpan_med[m])
    print("RANK1309 nonmar_months_by_dpanic_med_asc=" + ",".join(
        f"{m}:{dpan_med[m]:+.4f}" for m in rank_dpan))
    d_dpan = [dpan_med[m] for m in D]; d_deps = [deps_med[m] for m in D]
    print(f"SOURCESUM1309 D_months dpanic_med_range={min(d_dpan):+.4f}..{max(d_dpan):+.4f} "
          f"deps_med_range={min(d_deps):+.4f}..{max(d_deps):+.4f} "
          f"all_D_dpanic_neg={int(all(v<0 for v in d_dpan))} all_D_deps_nonneg={int(all(v>=0 for v in d_deps))} "
          f"D_seeds_dpanic_pos_each=" + ",".join(str(int((dpan_vec[m]>0).sum())) for m in D))
    # counterexample: non-D month with panic drag of similar size but eps offset
    sep = "2026-09"
    print(f"COUNTER1309 {sep} dpanic_med={dpan_med[sep]:+.4f} deps_med={deps_med[sep]:+.4f} "
          f"dtot_med={dtot_med[sep]:+.4f} in_D={int(sep in D)} "
          f"note=panic_drag_offset_by_eps_so_not_disadvantage")
    print("VERDICT1309 rescue=5/55 all both_in_D pairs (5/6 of both-in-D, 0/28 one-in-D, 0/21 none-in-D); "
          "D months share panic-sleeve drag (dpanic_med -0.0750..-0.0425, seeds_dpanic_pos 0/30 each, "
          "deps_med>=0) but differ in gate/eps offset; flip is co-exclusion of two same-source "
          "panic-drag months, descriptive only, no single-leg upgrade")


    # ---- 1314 disadvantage-month panic constitution (extension over 1309) ----
    # Logged verbatim replica of 981 run_panic at 0.5% (deterministic):
    # same exits/entries/picks, plus per-entry-day free slots / pool / fills
    # and daily occupancy. Asserted identical eq + trades to engine run.
    p.maskA = mask_orig
    eq_eng, tr_eng, pdays_eng = eng.run_panic(p, a, b, 0.005, 0)
    assert np.max(np.abs(eq_eng - curves["panic"][0])) < 1e-12
    assert len(tr_eng) == 120, len(tr_eng)
    K = 3
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq_log = np.zeros(b-a+1); tr_log = []; entry_log = []; occ = {}
    for t in range(a, b+1):
        exits_today = 0
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i]/p.Cf[ent[j], i] - 1; cap[j] *= (1 + r - 0.005)
                tr_log.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
                exits_today += 1
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            pool = [i for i in eng.panic_picks(p, t-1)
                    if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                    and i not in {h for h in hold if h >= 0}]
            pick = pool[:len(free)]
            occ_before = K - len(free)
            for j, i in zip(free, pick):
                hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
            entry_log.append(dict(t=t, sig=t-1, nDN=int(p.nDN[t-1]),
                                  free=len(free), pool=len(pool), fills=len(pick),
                                  occ_before=occ_before,
                                  occ_after=sum(1 for h in hold if h >= 0),
                                  exits_today=exits_today,
                                  picks=[p.syms[i] for i in pick]))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j]*p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]]
        eq_log[t-a] = v.sum(); occ[t] = sum(1 for h in hold if h >= 0)
    assert np.max(np.abs(eq_log - eq_eng)) < 1e-12
    assert len(tr_log) == len(tr_eng) and all(
        x[0] == y[0] and x[1] == y[1] and x[2] == y[2] and abs(x[3]-y[3]) < 1e-12
        for x, y in zip(tr_log, tr_eng))
    print(f"PANICLOG1314 logged_replica_vs_981 eq_maxdiff={np.max(np.abs(eq_log-eq_eng)):.2e} "
          f"trades={len(tr_log)} exp120 trigger_entry_days_fullwindow={len(entry_log)} "
          f"fills_fullwindow={sum(e['fills'] for e in entry_log)}")

    other8 = [m for m in mos12 if m not in D]
    assert len(other8) == 8
    # 1309 anchors for D constitution
    exp_entry = {"2026-01": 3, "2026-06": 2, "2026-07": 7, "2026-10": 2}
    exp_panic_f = {"2026-01": 0.9696, "2026-06": 0.9009, "2026-07": 0.9170, "2026-10": 0.8229}
    exp_dpan = {"2026-01": -0.0560, "2026-06": -0.0508, "2026-07": -0.0425, "2026-10": -0.0750}
    exp_deps = {"2026-01": 0.0086, "2026-06": 0.0000, "2026-07": 0.0000, "2026-10": 0.0147}
    exp_dtot = {"2026-01": -0.0423, "2026-06": -0.0508, "2026-07": -0.0425, "2026-10": -0.0600}

    month_rows = {}
    for mo in mos12:
        tdays = [a+i for i, d in enumerate(dates) if d[:7] == mo]
        ents = [e for e in entry_log if p.days[e["t"]][:7] == mo]
        sig_in_mo = [t for t in tdays if p.nDN[t] >= 50]
        fills = sum(e["fills"] for e in ents)
        free_tot = sum(e["free"] for e in ents)
        tr_in = [tr for tr in tr_log if p.days[tr[0]][:7] == mo]
        tr_out = [tr for tr in tr_log if p.days[tr[1]][:7] == mo]
        first_t, last_t = tdays[0], tdays[-1]
        carry_in = [tr for tr in tr_log if tr[0] < first_t and tr[1] >= first_t]
        carry_out = [tr for tr in tr_log if tr[0] <= last_t and tr[1] > last_t]
        occ_mo = [occ[t] for t in tdays]
        gate = sum(1 for t in tdays if t > a and p.above[t-1])
        row = dict(mo=mo, in_D=mo in D, ndays=len(tdays), gate=gate,
                   entry_days=len(ents), sig_days_in_mo=len(sig_in_mo),
                   fills=fills, free=free_tot,
                   pool_min=min([e["pool"] for e in ents], default=None),
                   pool_med=float(np.median([e["pool"] for e in ents])) if ents else None,
                   nDN_vals=[e["nDN"] for e in ents],
                   occ_mean=float(np.mean(occ_mo)), occ_max=max(occ_mo),
                   days_full=sum(1 for x in occ_mo if x == 3),
                   days_empty=sum(1 for x in occ_mo if x == 0),
                   carry_in=len(carry_in), carry_out=len(carry_out),
                   tr_in=tr_in, tr_out=tr_out, ents=ents,
                   panic_f=float(mf["panic"][mo][0]),
                   two_med=med(mf["two"][mo]), cold_med=med(mf["cold"][mo]),
                   epscold_med=med(mf["epscold"][mo]), ew=float(ew_m[mo][0]))
        month_rows[mo] = row
        if mo in D:
            assert row["entry_days"] == exp_entry[mo], (mo, row["entry_days"])
            assert abs(row["panic_f"] - exp_panic_f[mo]) < 5e-5
            assert abs(dpan_med[mo] - exp_dpan[mo]) < 5e-5
            assert abs(deps_med[mo] - exp_deps[mo]) < 5e-5
            assert abs(dtot_med[mo] - exp_dtot[mo]) < 5e-5
        def cohort(trs):
            if not trs:
                return "n=0"
            rr = np.array([tr[3] for tr in trs]); net = rr - 0.005
            hold_d = np.array([tr[1]-tr[0] for tr in trs], float)
            return (f"n={len(trs)} gross_mean={rr.mean():+.4f} gross_med={np.median(rr):+.4f} "
                    f"net_mean={net.mean():+.4f} win_net={int((net>0).sum())}/{len(trs)} "
                    f"hold_days_med={np.median(hold_d):.1f} hold_days_max={int(hold_d.max())}")
        print(f"MONTH1314 {mo} in_D={int(mo in D)} ndays={row['ndays']} gate_open={gate} "
              f"entry_days={row['entry_days']} signal_days_dated_in_month={row['sig_days_in_mo']} "
              f"fills={fills} free_slots={free_tot} "
              f"fill_rate_capacity={fills/(3*len(ents)):.4f}" if ents else
              f"MONTH1314 {mo} in_D={int(mo in D)} ndays={row['ndays']} gate_open={gate} "
              f"entry_days=0 signal_days_dated_in_month={row['sig_days_in_mo']} fills=0 free_slots=0 "
              f"fill_rate_capacity=na")
        # second line per month keeps each print single-purpose/readable
        print(f"MONTH1314B {mo} fill_rate_free={(fills/free_tot if free_tot else float('nan')):.4f} "
              f"pool_min={row['pool_min']} pool_med={row['pool_med']} "
              f"nDN_entry_signal={','.join(str(x) for x in row['nDN_vals']) or 'none'} "
              f"nDN_max={(max(row['nDN_vals']) if row['nDN_vals'] else 'na')} "
              f"occ_mean_slots={row['occ_mean']:.4f} occ_max={row['occ_max']} "
              f"days_full3={row['days_full']}/{row['ndays']} days_empty0={row['days_empty']}/{row['ndays']} "
              f"carry_in={row['carry_in']} carry_out={row['carry_out']} "
              f"panic_factor={row['panic_f']:.4f} panic_ret={row['panic_f']-1:+.4f} "
              f"panic_log={np.log(row['panic_f']):+.4f} "
              f"two_med={row['two_med']:.4f} cold_med={row['cold_med']:.4f} "
              f"epscold_med={row['epscold_med']:.4f} ew={row['ew']:.4f} "
              f"dpanic_med={dpan_med[mo]:+.4f} deps_med={deps_med[mo]:+.4f} dtot_med={dtot_med[mo]:+.4f} "
              f"seeds_dpanic_pos={int((dpan_vec[mo]>0).sum())}/30 "
              f"seeds_deps_pos={int((deps_vec[mo]>0).sum())}/30 "
              f"seeds_dtot_pos={int((dtot_vec[mo]>0).sum())}/30 "
              f"attr_panic_log_med={med(attr['panic'][mo]):+.4f} "
              f"attr_eps_log_med={med(attr['eps'][mo]):+.4f} "
              f"attr_rebal_log_med={med(attr['rebal'][mo]):+.4f}")
        print(f"COHORT1314 {mo} entry_cohort[{cohort(tr_in)}] exit_cohort[{cohort(tr_out)}]")
        for e in ents:
            print(f"TRIG1314 {mo} signal={p.days[e['sig']]} nDN={e['nDN']} entry={p.days[e['t']]} "
                  f"free={e['free']} pool={e['pool']} fills={e['fills']} "
                  f"occ_before={e['occ_before']} occ_after={e['occ_after']} "
                  f"exits_same_day_before_entry={e['exits_today']} picks={','.join(e['picks']) or 'none'}")

    def group_line(tag, mos):
        rows = [month_rows[m] for m in mos]
        ed = sum(r["entry_days"] for r in rows); fills = sum(r["fills"] for r in rows)
        free_tot = sum(r["free"] for r in rows)
        nd = sum(r["ndays"] for r in rows)
        panic_prod = float(np.prod([r["panic_f"] for r in rows]))
        # per-seed sums of log constitution across group months, then median
        dpan_sum = sum(dpan_vec[m] for m in mos); deps_sum = sum(deps_vec[m] for m in mos)
        dtot_sum = sum(dtot_vec[m] for m in mos)
        attr_p = sum(attr["panic"][m] for m in mos); attr_e = sum(attr["eps"][m] for m in mos)
        tr_in = [tr for r in rows for tr in r["tr_in"]]
        rr = np.array([tr[3] for tr in tr_in]) if tr_in else np.array([])
        print(f"GROUP1314 {tag} months={','.join(mos)} n_months={len(mos)} trading_days={nd} "
              f"gate_open_days={sum(r['gate'] for r in rows)} "
              f"entry_days_total={ed} entry_days_per_month_mean={ed/len(mos):.4f} "
              f"entry_days_per_month_median={float(np.median([r['entry_days'] for r in rows])):.1f} "
              f"entry_days_range={min(r['entry_days'] for r in rows)}..{max(r['entry_days'] for r in rows)} "
              f"months_zero_entry={sum(1 for r in rows if r['entry_days']==0)}/{len(mos)} "
              f"signal_days_dated_in_months={sum(r['sig_days_in_mo'] for r in rows)} "
              f"entry_day_share_of_trading_days={ed/nd:.4f} "
              f"nDN_mean={(float(np.mean([x for r in rows for x in r['nDN_vals']])) if ed else float('nan')):.4f} "
              f"nDN_max={(max([x for r in rows for x in r['nDN_vals']]) if ed else 'na')}")
        print(f"GROUP1314B {tag} fills_total={fills} fills_per_month_mean={fills/len(mos):.4f} "
              f"fills_per_entry_day={(fills/ed if ed else float('nan')):.4f} "
              f"free_slots_total={free_tot} fill_rate_capacity={fills/(3*ed):.4f} "
              f"fill_rate_free={(fills/free_tot if free_tot else float('nan')):.4f} "
              f"unfilled_free_slots={free_tot-fills} "
              f"entry_days_zero_fill={sum(1 for r in rows for e in r['ents'] if e['fills']==0)}/{ed} "
              f"entry_days_full_occ_after={sum(1 for r in rows for e in r['ents'] if e['occ_after']==3)}/{ed} "
              f"occ_mean_slots_dayweighted={sum(r['occ_mean']*r['ndays'] for r in rows)/nd:.4f} "
              f"days_full3={sum(r['days_full'] for r in rows)}/{nd} "
              f"days_empty0={sum(r['days_empty'] for r in rows)}/{nd} "
              f"carry_in_sum={sum(r['carry_in'] for r in rows)} carry_out_sum={sum(r['carry_out'] for r in rows)}")
        print(f"GROUP1314C {tag} panic_factor_product_noncontig={panic_prod:.4f} "
              f"panic_ret_product={panic_prod-1:+.4f} panic_log_sum={np.log(panic_prod):+.4f} "
              f"panic_month_ret_mean={float(np.mean([r['panic_f']-1 for r in rows])):+.4f} "
              f"panic_month_ret_median={float(np.median([r['panic_f']-1 for r in rows])):+.4f} "
              f"panic_month_factor_range={min(r['panic_f'] for r in rows):.4f}..{max(r['panic_f'] for r in rows):.4f} "
              f"months_panic_neg={sum(1 for r in rows if r['panic_f']<1)}/{len(mos)} "
              f"dpanic_log_sum_med={med(dpan_sum):+.4f} dpanic_log_sum_p10={np.percentile(dpan_sum,10):+.4f} "
              f"dpanic_log_sum_p90={np.percentile(dpan_sum,90):+.4f} seeds_dpanic_sum_pos={int((dpan_sum>0).sum())}/30 "
              f"deps_log_sum_med={med(deps_sum):+.4f} deps_log_sum_p10={np.percentile(deps_sum,10):+.4f} "
              f"deps_log_sum_p90={np.percentile(deps_sum,90):+.4f} seeds_deps_sum_pos={int((deps_sum>0).sum())}/30 "
              f"dtot_log_sum_med={med(dtot_sum):+.4f} dtot_log_sum_p10={np.percentile(dtot_sum,10):+.4f} "
              f"dtot_log_sum_p90={np.percentile(dtot_sum,90):+.4f} seeds_dtot_sum_pos={int((dtot_sum>0).sum())}/30 "
              f"attr_panic_log_sum_med={med(attr_p):+.4f} attr_eps_log_sum_med={med(attr_e):+.4f}")
        print(f"GROUP1314D {tag} dpanic_med_per_month_mean={float(np.mean([dpan_med[m] for m in mos])):+.4f} "
              f"deps_med_per_month_mean={float(np.mean([deps_med[m] for m in mos])):+.4f} "
              f"dtot_med_per_month_mean={float(np.mean([dtot_med[m] for m in mos])):+.4f} "
              f"months_dpanic_med_neg={sum(1 for m in mos if dpan_med[m]<0)}/{len(mos)} "
              f"months_deps_med_neg={sum(1 for m in mos if deps_med[m]<0)}/{len(mos)} "
              f"months_dtot_med_neg={sum(1 for m in mos if dtot_med[m]<0)}/{len(mos)} "
              f"entry_cohort_n={len(tr_in)} "
              f"entry_cohort_gross_mean={(rr.mean() if len(rr) else float('nan')):+.4f} "
              f"entry_cohort_gross_med={(np.median(rr) if len(rr) else float('nan')):+.4f} "
              f"entry_cohort_win_net={int((rr-0.005>0).sum())}/{len(tr_in)}")
        return dict(ed=ed, fills=fills, free=free_tot, panic_prod=panic_prod,
                    dpan_sum_med=med(dpan_sum), deps_sum_med=med(deps_sum),
                    dtot_sum_med=med(dtot_sum))
    gD = group_line("D4_disadvantage", D)
    gO = group_line("other8", other8)
    gA = group_line("all12", mos12)
    assert gD["ed"] == 14 and gO["ed"] == 12 and gA["ed"] == 26
    print(f"CONTRAST1314 D4_minus_other8 entry_days_per_month={gD['ed']/4-gO['ed']/8:+.4f} "
          f"fills_per_month={gD['fills']/4-gO['fills']/8:+.4f} "
          f"fill_rate_capacity_D={gD['fills']/(3*gD['ed']):.4f} other8={gO['fills']/(3*gO['ed']):.4f} "
          f"panic_log_sum_D={np.log(gD['panic_prod']):+.4f} other8={np.log(gO['panic_prod']):+.4f} "
          f"dpanic_log_sum_med_D={gD['dpan_sum_med']:+.4f} other8={gO['dpan_sum_med']:+.4f} "
          f"deps_log_sum_med_D={gD['deps_sum_med']:+.4f} other8={gO['deps_sum_med']:+.4f} "
          f"dtot_log_sum_med_D={gD['dtot_sum_med']:+.4f} other8={gO['dtot_sum_med']:+.4f}")
    # concentration within D / other8 (descriptive shares of group log sums)
    for tag, mos in (("D4", D), ("other8", other8)):
        tot_pan_log = sum(np.log(month_rows[m]["panic_f"]) for m in mos)
        print(f"CONC1314 {tag} panic_log_by_month=" + ",".join(
            f"{m}:{np.log(month_rows[m]['panic_f']):+.4f}" for m in mos) +
            f" total={tot_pan_log:+.4f} dpanic_med_by_month=" + ",".join(
            f"{m}:{dpan_med[m]:+.4f}" for m in mos) +
            " entry_days_by_month=" + ",".join(
            f"{m}:{month_rows[m]['entry_days']}/fills{month_rows[m]['fills']}" for m in mos))
    print("VERDICT1314 descriptive only: D4 vs other8 panic constitution contrast printed above; "
          "no new rule/filter/weight, no single-leg upgrade, 1216 unchanged")

    print("TRIALS1314 trials=1; descriptive disadvantage-month panic constitution (D4 vs other8 of last12, entry-day grouping) only, "
          "0 new parameters, 0 search, no filter/weight/rule change, no single-leg upgrade, "
          "1216 conclusion unchanged; legs frozen 62/1132/981, rebalance 1137/1203, panel 942 ext; "
          "hist ~15000 param-set selection bias not removed")
    print("TRIALS1309-ANCHOR trials=1; descriptive rescue-cell composition (reuses 1304 55 Mar-triple cells, partition both/one/none-in-D 6/28/21, 0 new cells) of two-leg vs cold cum12 diff only, "
          "0 new parameters, 0 search, no filter/weight/rule change, no single-leg upgrade, "
          "1216 conclusion unchanged; legs frozen 62/1132/981, rebalance 1137/1203, panel 942 ext; "
          "hist ~15000 param-set selection bias not removed")
    print("NOTE1314 historical replay on extended panel, not true paper tracking and not true OOS "
          "(two-leg paper tracking in progress per 1216, true OOS unverified); monthly/cum medians "
          "not additive; panic deterministic (one path shared by all seeds); 2026-12 partial to 12-11, "
          "2026-12-09..11 isST placeholder False/amount missing unverified; fin PIT pubDate<=t-1 "
          "same-day intraday timing unverified; delisted final-crash completeness unverified; "
          "dividend adjustment unverified; slippage beyond fixed cost unverified; rebalance tau*c "
          "combined convention unverified; two sleeves / 8+3 slots conflict single-stock decision, "
          "research only. Paper only, no orders.")
    print("DONE1314")

if __name__ == "__main__":
    main()
