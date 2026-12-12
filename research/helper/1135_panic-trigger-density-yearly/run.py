#!/usr/bin/env python3
"""1135 panic trigger density vs yearly factor: descriptive only, NO filter.
Frozen panic engine ~/workspace/helper981/run.py run_panic, panel
~/workspace/helper942 ext, window 2021-01-04..2026-12-11 (12-09..11 isST
placeholder False, amount/turnover NaN, unverified). Rule frozen (1117):
trigger nDN[t-1]>=50, picks lowest qr(r20)+qr(vr) at t-1 among
main&valid&nonST(PIT)&Cf>=3, 3 slots, entry close t skipping R[t]>=0.095
same-day substitution, hold 10d exit close deferred if untraded/limit-down,
roundtrip cost once at exit (1+r-cost), open-at-end MTM no exit cost.
Yearly = 1117 restart folds (base=prior year last trading day, 2021 base
2021-01-04, empty slots, identical rule); trigger_days = len(panic_days)
returned by restart run (trigger date t-1, entry t inside fold, t<fold end);
density = trigger_days / return_days_in_year; trades = completed trades in
restart fold (open-at-year-end MTM in factor, not in trades count).
Also calendar trigger count (nDN>=50 dated in year, window-clipped) and
continuous-curve yearly slice as secondary descriptive columns.
Correlations Pearson/Spearman (scipy two-sided p) over n=6 years
2021-2026 and n=5 folds 2022-2026: trigger/density/trades vs restart
factor (0.5%), log factor, excess vs EW; leave-one-year-out Pearson range.
n=5-6 => descriptive only, no significance claim, NO density filter/threshold
is proposed or tested. trials=0 (no new rule/parameter/search; hist ~15000
param sets selection bias unchanged). Deterministic single path p10=p90=term.
Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
import pandas as pd
from scipy import stats as st

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, p): return float(np.percentile(np.asarray(v, float), p))

def weekly_t(eq, dates, ew_w=None):
    lw = eng.weekly_log(np.asarray(eq, float), dates)
    v = lw.values
    t_self = float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v)))) if len(v) > 2 and v.std(ddof=1) > 0 else float('nan')
    t_ew = float('nan')
    if ew_w is not None:
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        if len(d) > 2 and d.std(ddof=1) > 0:
            t_ew = float(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    return t_self, t_ew, len(v)

def corr_line(tag, x, y, years):
    x = np.asarray(x, float); y = np.asarray(y, float)
    r, pr = st.pearsonr(x, y)
    rho, ps = st.spearmanr(x, y)
    print(f"CORR1135 {tag} years={years[0]}-{years[-1]} n={len(x)} "
          f"pearson_r={r:+.4f} p={pr:.4f} spearman_rho={rho:+.4f} p={ps:.4f} "
          f"(descriptive, n small, not significant unless p<0.05; no filter)")
    return r, rho

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} ret_days={len(ret_dates)} main={int(p.main.sum())} N={p.N}")
    print("CONV1135 panic frozen via 981 run_panic (1117 convention): trigger nDN[t-1]>=50, picks lowest qr(r20)+qr(vr) at t-1 (main&valid&nonST(PIT)&Cf>=3), 3 slots, entry close t skipping R[t]>=0.095 same-day substitution, exit close t+10 deferred if untraded/limit-down-close, cost once at exit (1+r-cost), open-at-end MTM no exit cost; yearly=1117 restart folds (base prior year-end, empty slots), trigger_days=len(panic_days) in restart run, density=trigger_days/ret_days_year, trades=completed in fold; panel=942 ext (12-09..11 isST placeholder False unverified); descriptive only, NO density filter/threshold proposed or tested, trials=0")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    ew_yr = {y: float(np.prod(1 + p.mret[a + 1:b + 1][ret_yrs == y])) for y in range(2021, 2027)}
    print(f"EW1135 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} " +
          " ".join(f"yr{y}={ew_yr[y]:.4f}" for y in range(2021, 2027)))

    full = {}
    for cost in eng.COSTS:
        eq, tr, pdays = eng.run_panic(p, a, b, cost, 0)
        full[cost] = (eq, tr, pdays)
        print(f"PANIC1135 cost={cost:.3%} term={eq[-1]:.4f} p10={eq[-1]:.4f} p90={eq[-1]:.4f} "
              f"mdd={eng.mdd(eq):.4f} ntr_completed={len(tr)} panic_trigger_days={len(pdays)} nseeds=1(deterministic)")
        eng.summarize(f"panic cost={cost:.3%}", eq[None, :], dates, ret_yrs, ew_w)
    assert abs(full[0.005][0][-1] - 2.2082) < 5e-5, full[0.005][0][-1]
    print("ASSERT1135 panic term 0.5% = 2.2082 matches 1117 anchor (4dp)")
    eq05, tr05, pdays05 = full[0.005]
    rets05 = eq05[1:] / eq05[:-1] - 1

    # random control full period 0.5%, 30 seeds (same trigger/slots/hold)
    reqs, rntr = [], []
    for sd in range(30):
        eq, tr, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True)
        reqs.append(eq); rntr.append(len(tr))
    reqs = np.array(reqs)
    tm, t10, t90 = eng.stats(reqs[:, -1])
    print(f"RAND1135 cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={med([eng.mdd(e) for e in reqs]):.4f} ntr_med={med(rntr):.1f} ntr_seed0={rntr[0]} "
          "pool=main&valid&nonST&Cf>=3&R[t]<0.095 same trigger/slots/hold")
    eng.summarize("rand cost=0.500%", reqs, dates, ret_yrs, ew_w)
    ts_self, t_ew, nw = weekly_t(eq05, dates, ew_w)
    lp = eng.weekly_log(eq05, dates); d_pr = []
    for sd in range(30):
        lr = eng.weekly_log(reqs[sd], dates)
        df = pd.concat([lp, lr], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        d_pr.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    print(f"DIFFT1135 weekly_log_t panic_self={ts_self:.2f} panic_vs_EW={t_ew:.2f} "
          f"panic_vs_rand_med={med(d_pr):.2f} panic_vs_rand_p10={pct(d_pr,10):.2f} panic_vs_rand_p90={pct(d_pr,90):.2f} nweeks={nw}")

    # ---- yearly restart folds: trigger density / trades / factor ----
    yr_idx = {}
    for y in range(2021, 2027):
        idx = [t for t in range(a, b + 1) if int(p.days[t][:4]) == y]
        yr_idx[y] = (idx[0], idx[-1])
    rows = []
    chained = {c: 1.0 for c in eng.COSTS}
    for y in range(2021, 2027):
        y0, y1 = yr_idx[y]
        base = y0 - 1 if y > 2021 else a
        ydates = p.days[base:y1 + 1]
        nret = int((ret_yrs == y).sum())
        cal_trig = int(sum(1 for t in range(a, b + 1)
                           if int(p.days[t][:4]) == y and p.nDN[t] >= 50))
        cfac = float(np.prod(1 + rets05[ret_yrs == y]))
        ew_y = np.concatenate([[1.0], np.cumprod(1 + p.mret[base + 1:y1 + 1])])
        ew_wy = eng.weekly_log(ew_y, ydates)
        facs, trig, ntr = {}, None, None
        for cost in eng.COSTS:
            eq, tr, pdays = eng.run_panic(p, base, y1, cost, 0)
            facs[cost] = float(eq[-1] / eq[0])
            if cost == 0.005:
                trig, ntr = len(pdays), len(tr)
                ts_, te_, nw_ = weekly_t(eq, ydates, ew_wy)
                mdd_y = eng.mdd(eq / eq[0])
            if y >= 2022:
                chained[cost] *= facs[cost]
        rfacs, rntrs = [], []
        for sd in range(30):
            eq, tr, _ = eng.run_panic(p, base, y1, 0.005, sd, rand=True)
            rfacs.append(eq[-1] / eq[0]); rntrs.append(len(tr))
        row = dict(year=y, base=p.days[base], end=p.days[y1], nret=nret,
                   trig=trig, cal_trig=cal_trig, density=trig / nret,
                   ntr=ntr, fac025=facs[0.0025], fac05=facs[0.005],
                   fac10=facs[0.01], cont05=cfac, ew=ew_yr[y],
                   rand_med=med(rfacs), rand_ntr_med=med(rntrs),
                   t_self=ts_, t_ew=te_, nweeks=nw_, mdd=mdd_y)
        rows.append(row)
        print(f"YEAR1135 year={y} base={row['base']} end={row['end']} ret_days={nret} "
              f"trigger_days_restart={trig} trigger_days_calendar={cal_trig} "
              f"density_per_ret_day={trig/nret:.4f} density_per_100d={100*trig/nret:.2f} "
              f"trades_completed={ntr} trades_per_trigger={ntr/trig if trig else float('nan'):.4f} "
              f"restart_fac_025={facs[0.0025]:.4f} restart_fac_05={facs[0.005]:.4f} restart_fac_10={facs[0.01]:.4f} "
              f"log_fac_05={np.log(facs[0.005]):+.4f} cont_fac_05={cfac:.4f} ew_fac={ew_yr[y]:.4f} "
              f"fac_minus_ew={facs[0.005]-ew_yr[y]:+.4f} rand_fac_med_05={med(rfacs):.4f} "
              f"weekly_t_self={ts_:.2f} weekly_t_vsEW={te_:.2f} nweeks={nw_} mdd={mdd_y:.4f}")
    # anchors vs 1117
    r2026 = rows[-1]
    assert r2026['trig'] == 27 and r2026['ntr'] == 36, r2026
    assert abs(r2026['fac05'] - 0.9139) < 5e-5, r2026
    assert [r['trig'] for r in rows] == [12, 12, 2, 19, 7, 27], [r['trig'] for r in rows]
    assert [r['ntr'] for r in rows] == [18, 21, 3, 24, 12, 36], [r['ntr'] for r in rows]
    print("ASSERT1135 yearly trigger_days 12/12/2/19/7/27, trades 18/21/3/24/12/36, "
          "2026 restart_fac_05=0.9139 all match 1117 YEAR1117 rows")
    for cost in eng.COSTS:
        print(f"CHAIN1135 cost={cost:.3%} pseudoOOS_2022-2026_chained_restart={chained[cost]:.4f}")
    cont22 = float(np.prod(1 + rets05[ret_yrs >= 2022]))
    ew22 = float(np.prod(1 + p.mret[a + 1:b + 1][ret_yrs >= 2022]))
    print(f"CHAIN1135 continuous_2022-2026_fac={cont22:.4f} ew_2022-2026_fac={ew22:.4f} "
          "(1117 pseudo-OOS convention; params selected on full sample, not true OOS)")

    # sorted-by-trigger descriptive listing (no threshold/grouping rule)
    for r in sorted(rows, key=lambda z: z['trig']):
        print(f"SORT1135 year={r['year']} trigger_days={r['trig']} density_per_100d={100*r['density']:.2f} "
              f"trades={r['ntr']} restart_fac_05={r['fac05']:.4f} ew_fac={r['ew']:.4f} rand_med={r['rand_med']:.4f}")

    # ---- correlations (descriptive, n=6 and n=5) ----
    for tag, sel in (("all6", rows), ("folds2022-2026", rows[1:])):
        yrs = [r['year'] for r in sel]
        trig = [r['trig'] for r in sel]; dens = [r['density'] for r in sel]
        ntr = [r['ntr'] for r in sel]; fac = [r['fac05'] for r in sel]
        corr_line(f"{tag} trigger_days_vs_restart_fac05", trig, fac, yrs)
        corr_line(f"{tag} density_vs_restart_fac05", dens, fac, yrs)
        corr_line(f"{tag} trades_vs_restart_fac05", ntr, fac, yrs)
        corr_line(f"{tag} trigger_days_vs_log_fac05", trig, np.log(fac), yrs)
        corr_line(f"{tag} trigger_days_vs_fac_minus_ew", trig,
                  [r['fac05'] - r['ew'] for r in sel], yrs)
        corr_line(f"{tag} trigger_days_vs_ew_fac", trig, [r['ew'] for r in sel], yrs)
        corr_line(f"{tag} trigger_days_vs_cont_fac05", trig,
                  [r['cont05'] for r in sel], yrs)
        corr_line(f"{tag} trigger_days_vs_trades", trig, ntr, yrs)
    # leave-one-year-out Pearson trigger vs fac, n=6 -> 5
    loo = []
    for i, r in enumerate(rows):
        sel = [z for j, z in enumerate(rows) if j != i]
        rr, pp = st.pearsonr([z['trig'] for z in sel], [z['fac05'] for z in sel])
        loo.append(rr)
        print(f"LOO1135 drop_year={r['year']} n=5 pearson_trigger_vs_fac05={rr:+.4f} p={pp:.4f}")
    print(f"LOO1135 pearson_range=[{min(loo):+.4f},{max(loo):+.4f}] "
          f"drop2026={loo[-1]:+.4f} drop2023={loo[2]:+.4f} (fragility check, descriptive)")

    print("TRIALS1135 trials=0; descriptive yearly density/factor tabulation of frozen panic only, "
          "0 new rules, 0 density filter/threshold, 0 parameters, 0 search; engine 981, panel 942 ext, convention 1117")
    print("NOTE1135 n=6 years (n=5 folds) correlations are descriptive only and cannot support a density filter; "
          "2026 incomplete to 2026-12-11 (228 ret days, density denominator smaller), 12-09..11 isST placeholder "
          "False/amount NaN unverified (942); restart factor includes open-at-year-end MTM without exit cost and "
          "trades count excludes open positions; trigger_days counts fold entries t<fold-end (trigger date t-1), "
          "calendar count printed alongside; yearly factor confounded by market year (EW factor) and slot saturation "
          "(3 slots, clustered triggers add no trades); params selected knowing full sample (hist ~15000), pseudo-OOS "
          "not true OOS, true OOS from 2026-12-12 freeze no data yet; deterministic single path p10=p90=term not CI; "
          "weekly t autocorrelated (10d overlapping holds), overstated; dividend/slippage/close-fill unverified. "
          "Paper only, no orders.")
    print("DONE1135")

if __name__ == "__main__":
    main()
