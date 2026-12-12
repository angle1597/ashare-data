#!/usr/bin/env python3
"""1116 cold-pool v2 (cold_A) rolling pseudo-OOS by year.
Frozen engine ~/workspace/helper981/run.py run_cold, panel ~/workspace/
helper942 ext, window 2021-01-04..2026-12-11 (12-09..11 isST placeholder
False, amount/turnover NaN, unverified; 1106 convention).
HONESTY: cold rule parameters were selected knowing the full sample
(hist ~15000 param sets), so this is NOT true out-of-sample parameter
fitting. No parameter is refit here: refitting e.g. mask thresholds /
slot count / hold length on prior years would be a new search, and the
frozen engine exposes no pre-declared single parameter to refit without
searching, so none is invented. Each test year 2022-2026 is run
standalone (restart, empty slots, base = prior year's last trading day,
entry may open at base close on t-1 gate/candidates) with the identical
frozen rule; only data up to each decision day is used by the engine
(gate t-1, candidates t-1). 2021 is the initial year (no prior test
fold), shown for completeness, not OOS. True OOS starts 2026-12-12
(freeze date declared in this item). Secondary: continuous-curve
calendar-year slices (1106 yr convention, positions/capital carry over
year boundaries) for reconciliation. Controls: main-board equal weight
(p.mret) and random control run_cold(rand=True) (elig pool instead of
maskA, same gate/8 slots/hold10), 30 seeds, 0.5%.
Assert: cold 0.5% full term median 1.9978 (also 0.25/1% and continuous
yearly/segment/weekly-t vs 1106). trials=1, zero new parameters.
Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
import pandas as pd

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

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} ret_days={len(ret_dates)}")
    print("CONV1116 cold_A frozen via 981 run_cold: maskA=elig&(r20pct>0.6)&(off60pct<=0.2)&(amt20pct<=0.2), elig=main&traded&nhist>=120&Cf>=3&nonST(PIT)&bad60==0; gate EW>MA20 at t-1; candidates maskA[t-1]&traded[t]&not sealed-limit-up[t]; 8 slots random fill, entry close t, exit close t+10 (defer if untraded/sealed limit-down), roundtrip cost deducted once at exit (1+r-cost), open-at-end marked without exit cost; panel=942 ext (12-09..11 isST placeholder False unverified); pseudo-OOS only: params selected on full sample, NO refit (refit would be new search, no pre-declared single param in frozen engine), rule identical every fold, engine uses only <=t-1 info for entry at t; true OOS from 2026-12-12 freeze; 2021 initial year not a test fold; test folds 2022-2026 restart empty slots base=prior year last trading day; continuous slice secondary")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    ew_yr = {y: float(np.prod(1 + p.mret[a + 1:b + 1][ret_yrs == y])) for y in range(2021, 2027)}
    print(f"EW1116 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} " +
          " ".join(f"yr{y}={ew_yr[y]:.4f}" for y in range(2021, 2027)))

    # ---- full-period cold, 3 costs (P2) + continuous slices ----
    full = {}
    exp_term = {0.0025: 2.4714, 0.005: 1.9978, 0.01: 1.3029}
    exp_yr05 = {2021: 0.9793, 2022: 1.0905, 2023: 1.0271, 2024: 1.2014, 2025: 1.4338, 2026: 1.0275}
    for cost in eng.COSTS:
        eqs, ntr, trades_all = [], [], []
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd)
            eqs.append(eq); ntr.append(len(tr)); trades_all.append(tr)
        eqs = np.array(eqs); full[cost] = (eqs, trades_all)
        tm, t10, t90 = eng.stats(eqs[:, -1])
        assert abs(tm - exp_term[cost]) < 5e-5, (cost, tm)
        dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs])
        print(f"COLD1116 cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_med={med(ntr):.1f} ntr_seed0={ntr[0]} nseeds=30")
        eng.summarize(f"cold cost={cost:.3%}", eqs, dates, ret_yrs, ew_w)
    print("ASSERT1116 cold term_med 0.25/0.5/1% = 2.4714/1.9978/1.3029 matches 1106 P2 (4dp); 0.5% = 1.9978 required anchor")
    eqs05, trades05 = full[0.005]
    rets05 = eqs05[:, 1:] / eqs05[:, :-1] - 1
    for y in range(2021, 2027):
        fac = np.prod(1 + rets05[:, ret_yrs == y], axis=1)
        assert abs(med(fac) - exp_yr05[y]) < 5e-5, (y, med(fac))
    print("ASSERT1116 continuous yearly factors 0.5% 2021-2026 = 0.9793/1.0905/1.0271/1.2014/1.4338/1.0275 matches 1106")

    # ---- random control, 0.5%, full + paired weekly diff ----
    reqs, rntr = [], []
    for sd in range(30):
        eq, tr = eng.run_cold(p, a, b, 0.005, sd, rand=True)
        reqs.append(eq); rntr.append(len(tr))
    reqs = np.array(reqs)
    tm, t10, t90 = eng.stats(reqs[:, -1])
    print(f"RAND1116 cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={med([eng.mdd(e) for e in reqs]):.4f} ntr_med={med(rntr):.1f} ntr_seed0={rntr[0]} pool=elig(not maskA) same gate/slots/hold")
    eng.summarize("rand cost=0.500%", reqs, dates, ret_yrs, ew_w)
    # paired weekly log diff cold vs rand (same seed), and cold vs EW
    d_cr, d_ce = [], []
    for sd in range(30):
        lc = eng.weekly_log(eqs05[sd], dates); lr = eng.weekly_log(reqs[sd], dates)
        df = pd.concat([lc, lr], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        d_cr.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
        _, te, _ = weekly_t(eqs05[sd], dates, ew_w); d_ce.append(te)
    print(f"DIFFT1116 weekly_log_t cold_vs_EW_med={med(d_ce):.2f} cold_vs_rand_paired_med={med(d_cr):.2f} cold_vs_rand_p10={pct(d_cr,10):.2f} cold_vs_rand_p90={pct(d_cr,90):.2f} nweeks={len(ew_w)}")

    # ---- yearly folds: restart (primary) + continuous slice (secondary) ----
    # year boundaries in panel indices
    yr_idx = {}
    for y in range(2021, 2027):
        idx = [t for t in range(a, b + 1) if int(p.days[t][:4]) == y]
        yr_idx[y] = (idx[0], idx[-1])
    print("FOLDDEF1116 test_years=2022-2026 (2021 initial, not OOS); restart base=prior year last trading day, empty slots, identical frozen rule, refit=none; chained pseudo-OOS = per-seed product of restart yearly factors")
    chained = {c: np.ones(30) for c in eng.COSTS}       # 2022-2026
    chained21 = {c: np.ones(30) for c in eng.COSTS}     # 2021-2026
    cont_fac = {}
    for y in range(2021, 2027):
        y0, y1 = yr_idx[y]
        base = y0 - 1 if y > 2021 else a  # 2021 base = window start 2021-01-04
        ydates = p.days[base:y1 + 1]
        nret = int((ret_yrs == y).sum())
        # rule state in test year (descriptive): gate-on entry days, candidate counts at t-1
        gate_days = sum(1 for t in range(y0, y1 + 1) if p.above[t - 1])
        cand = [int(p.maskA[t - 1].sum()) for t in range(y0, y1 + 1)]
        elig_c = [int(p.elig[t - 1].sum()) for t in range(y0, y1 + 1)]
        # prior-period continuous factor (info available before test year; no refit)
        if y > 2021:
            prior_fac = np.prod(1 + rets05[:, ret_yrs < y], axis=1)
            prior_s = f"prior_cont_fac_med={med(prior_fac):.4f} prior_years=2021-{y-1}"
        else:
            prior_s = "prior_cont_fac_med=na prior_years=none(initial)"
        # continuous slice 0.5%
        cfac = np.prod(1 + rets05[:, ret_yrs == y], axis=1); cont_fac[y] = cfac
        # continuous trades by exit year / entry year (0.5%)
        ex_c = [sum(1 for tr in trades05[sd] if int(p.days[tr[1]][:4]) == y) for sd in range(30)]
        en_c = [sum(1 for tr in trades05[sd] if int(p.days[tr[0]][:4]) == y) for sd in range(30)]
        # EW weekly t for the year (continuous dates slice: base..y1)
        ew_y = np.concatenate([[1.0], np.cumprod(1 + p.mret[base + 1:y1 + 1])])
        ew_wy = eng.weekly_log(ew_y, ydates)
        print(f"YEARSTATE1116 year={y} ret_days={nret} base={p.days[base]} end={p.days[y1]} gate_on_days={gate_days} gate_share={gate_days/(y1-y0+1):.4f} maskA_cand_tminus1_mean={np.mean(cand):.1f} maskA_cand_median={med(cand):.1f} elig_mean={np.mean(elig_c):.1f} ew_fac={ew_yr[y]:.4f} {prior_s} refit=none")
        print(f"YEARCONT1116 year={y} cost=0.500% fac_med={med(cfac):.4f} fac_p10={pct(cfac,10):.4f} fac_p90={pct(cfac,90):.4f} trades_exit_med={med(ex_c):.1f} trades_entry_med={med(en_c):.1f} (continuous curve slice, carryover included)")
        for cost in eng.COSTS:
            facs, ntrs, tself, tew, mdds, nweeks = [], [], [], [], [], []
            for sd in range(30):
                eq, tr = eng.run_cold(p, base, y1, cost, sd)
                facs.append(eq[-1] / eq[0]); ntrs.append(len(tr)); mdds.append(eng.mdd(eq / eq[0]))
                ts_, te_, nw_ = weekly_t(eq, ydates, ew_wy)
                tself.append(ts_); tew.append(te_); nweeks.append(nw_)
            facs = np.array(facs)
            chained21[cost] *= facs
            if y >= 2022: chained[cost] *= facs
            print(f"YEAR1116 year={y} cost={cost:.3%} restart_fac_med={med(facs):.4f} fac_p10={pct(facs,10):.4f} fac_p90={pct(facs,90):.4f} fac_min={facs.min():.4f} fac_max={facs.max():.4f} share_seeds_fac_gt1={float((facs>1).mean()):.4f} weekly_t_self_med={med(tself):.2f} weekly_t_self_p10={pct(tself,10):.2f} weekly_t_self_p90={pct(tself,90):.2f} weekly_t_vsEW_med={med(tew):.2f} nweeks={int(med(nweeks))} trades_completed_med={med(ntrs):.1f} trades_seed0={ntrs[0]} mdd_med={med(mdds):.4f} ew_fac={ew_yr[y]:.4f} fac_minus_ew_med={med(facs)-ew_yr[y]:+.4f}")
        # random restart 0.5% same fold
        rfacs, rntrs = [], []
        for sd in range(30):
            eq, tr = eng.run_cold(p, base, y1, 0.005, sd, rand=True)
            rfacs.append(eq[-1] / eq[0]); rntrs.append(len(tr))
        rfacs = np.array(rfacs)
        print(f"YEARRAND1116 year={y} cost=0.500% restart_fac_med={med(rfacs):.4f} fac_p10={pct(rfacs,10):.4f} fac_p90={pct(rfacs,90):.4f} trades_completed_med={med(rntrs):.1f}")
    for cost in eng.COSTS:
        print(f"CHAIN1116 cost={cost:.3%} pseudoOOS_2022-2026_chained_restart_med={med(chained[cost]):.4f} p10={pct(chained[cost],10):.4f} p90={pct(chained[cost],90):.4f} chained_2021-2026_med={med(chained21[cost]):.4f} p10={pct(chained21[cost],10):.4f} p90={pct(chained21[cost],90):.4f}")
    cont22 = np.prod(1 + rets05[:, ret_yrs >= 2022], axis=1)
    ew22 = float(np.prod(1 + p.mret[a + 1:b + 1][ret_yrs >= 2022]))
    print(f"CHAIN1116 continuous_2022-2026_fac_med={med(cont22):.4f} p10={pct(cont22,10):.4f} p90={pct(cont22,90):.4f} ew_2022-2026_fac={ew22:.4f} (compare chained restart 0.5% above; difference = year-boundary carryover/empty-slot restart)")
    # count of positive test years (restart, 0.5%, median factor >1) - filled from YEAR1116 lines in report
    print("ASSERT1116 all anchors passed (cold 3-tier term, continuous yearly 0.5%)")
    print("TRIALS1116 trials=1; yearly pseudo-OOS folds of frozen cold_A only, 0 new parameters, 0 refit, 0 search; engine 981, panel 942 ext, convention 1106")
    print("NOTE1116 pseudo-OOS not true OOS: rule/params selected knowing 2021-2026 (hist ~15000 param sets), yearly folds cannot remove selection bias; true OOS from 2026-12-12 freeze, no data yet; restart folds start empty slots at prior year-end base (entry may open at base close), so chained restart != continuous curve (carryover positions/capital weights dropped each Jan, open-at-year-end marked without exit cost per engine); 2021 initial year base=2021-01-04 window start, not a test fold; 2026 incomplete to 2026-12-11, 12-09..11 isST placeholder False/amount NaN unverified (942); yearly weekly t uses ~52 weeks (2026 fewer), noisy, overlapping 10d holds make weekly returns autocorrelated, t overstated; delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; sealed-limit entry/exit deferral per engine, fill at close unverified. Paper only, no orders.")
    print("DONE1116")

if __name__ == "__main__":
    main()
