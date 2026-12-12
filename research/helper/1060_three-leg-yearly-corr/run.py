#!/usr/bin/env python3
"""1060 three-leg yearly correlation: per-year correlation matrices of leg daily
returns + combo volatility comparison; descriptive only, trials=1, zero new params.
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen legs:
cold_A 8 slots hold10 lag1 close gate t-1; W4 open [0.96,0.97] next-close single
ticket; panic LD>=50 3 slots hold10 t+1 close; sleeve 1/3 monthly rebalance at prior
close, intra-month drift, rebalance cost tau*c, 949 net convention).
Seed convention (declared): PRIMARY = per-seed paired curves, cold seed s + W4 seed s
+ panic deterministic, s=0..29; every yearly statistic computed per seed first, then
median/p10/p90 across 30 seeds (panic leg identical in all 30, so pair dispersion
comes only from cold/W4 seed draw). SECONDARY check = median-curve convention
(pointwise median equity across seeds per leg, panic deterministic) correlation/vol,
reported alongside, never mixed with per-seed numbers.
Returns: daily simple returns eq[t]/eq[t-1]-1 dated dates[1:], grouped by calendar
year of return date (2021 starts 2021-01-05; 2026 ends 2026-12-11 partial).
Correlation: Pearson on all return days in year (zero-return cash days included,
primary) + Spearman (rank) check + Pearson restricted to both-active days
(|r|>1e-12 both legs, reported with n; cash-day asynchrony attenuates all-days corr).
Volatility: ann. vol = std(ddof=1)*sqrt(252) of daily simple returns per year;
combo = actual monthly-rebalance net curve; avg_leg_vol = per-seed mean of 3 leg
vols; diversification ratio = avg_leg_vol/combo_vol; implied_vol = sqrt(w'Sigma w)
*sqrt(252), w=1/3, Sigma = per-seed yearly leg covariance (== vol of daily-rebalanced
1/3 mean return, asserted); EW = main-board equal-weight reference vol/corr.
Main cost 0.5%; 0.25%/1% tiers only for P2 fixed table + yearly corr/vol tier check.
Panel 942 ext to 2026-12-11 (2026-12-09..11 isST placeholder False, amount/turnover
NaN, unverified). Window 2021-01-04..2026-12-11. Offline, local npz only. Paper only."""
import os, hashlib, warnings, importlib.util, time
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
LEGS = ("cold", "w4", "panic")
PAIRS = ((0, 1, "cold_w4"), (0, 2, "cold_panic"), (1, 2, "w4_panic"))
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def rets_of(eqs): return eqs[:, 1:] / eqs[:, :-1] - 1
def pearson(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    if len(x) < 20 or x.std(ddof=1) == 0 or y.std(ddof=1) == 0: return float('nan')
    return float(np.corrcoef(x, y)[0, 1])
def spearman(x, y):
    rx = pd.Series(x).rank().values; ry = pd.Series(y).rank().values
    return pearson(rx, ry)
def annvol(r):
    r = np.asarray(r, float)
    return float(r.std(ddof=1) * np.sqrt(252)) if len(r) >= 20 else float('nan')
def q(v):
    v = np.array([x for x in v if np.isfinite(x)], float)
    return (float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90)),
            float(v.min()), float(v.max())) if len(v) else (float('nan'),) * 5

def year_block(tag, leg_rets, combo_rets, ew_ret, mask, label, med_rets=None):
    """leg_rets: list of 3 arrays (30,T-1) panic repeated; combo_rets (30,T-1)."""
    idx = np.where(mask)[0]
    L = [leg_rets[i][:, idx] for i in range(3)]; C = combo_rets[:, idx]; E = ew_ret[idx]
    print(f"YEAR1060 {tag} {label} ndays={len(idx)}")
    # per-seed correlations
    for i, j, nm in PAIRS:
        pc = [pearson(L[i][s], L[j][s]) for s in range(30)]
        sc = [spearman(L[i][s], L[j][s]) for s in range(30)]
        ba_n, ba_c = [], []
        for s in range(30):
            m = (np.abs(L[i][s]) > 1e-12) & (np.abs(L[j][s]) > 1e-12)
            ba_n.append(int(m.sum())); ba_c.append(pearson(L[i][s][m], L[j][s][m]))
        pm, p10, p90, pmn, pmx = q(pc); sm, s10, s90, _, _ = q(sc)
        bm, b10, b90, _, _ = q(ba_c); nm_med = float(np.median(ba_n))
        # median-curve corr
        ri = med_rets[i][idx]; rj = med_rets[j][idx]
        print(f"CORR1060 {tag} {label} {nm} pearson_med={pm:.4f} p10={p10:.4f} p90={p90:.4f} min={pmn:.4f} max={pmx:.4f} "
              f"spearman_med={sm:.4f} sp_p10={s10:.4f} sp_p90={s90:.4f} both_active_n_med={nm_med:.1f} "
              f"both_active_pearson_med={bm:.4f} ba_p10={b10:.4f} ba_p90={b90:.4f} median_curve_pearson={pearson(ri, rj):.4f}")
    # PSD check per seed + median matrix of medians
    min_eig = 1.0
    for s in range(30):
        M = np.corrcoef(np.vstack([L[0][s], L[1][s], L[2][s]]))
        min_eig = min(min_eig, float(np.linalg.eigvalsh(M).min()))
    print(f"PSD1060 {tag} {label} per_seed_corr_matrix_min_eigenvalue_min_over_seeds={min_eig:.6f}")
    # activity + vols
    act = []
    for i, leg in enumerate(LEGS):
        nact = [int((np.abs(L[i][s]) > 1e-12).sum()) for s in range(30)]
        act.append(float(np.median(nact)))
        vm, v10, v90, _, _ = q([annvol(L[i][s]) for s in range(30)])
        ec = q([pearson(L[i][s], E) for s in range(30)])
        print(f"VOL1060 {tag} {label} {leg} annvol_med={vm:.4f} p10={v10:.4f} p90={v90:.4f} active_days_med={act[-1]:.1f} "
              f"active_frac_med={act[-1]/len(idx):.4f} corr_vs_EW_med={ec[0]:.4f} ew_p10={ec[1]:.4f} ew_p90={ec[2]:.4f}")
    leg_vols = np.array([[annvol(L[i][s]) for i in range(3)] for s in range(30)])  # (30,3)
    avg_vol = leg_vols.mean(1); combo_vol = np.array([annvol(C[s]) for s in range(30)])
    impl, dreb = [], []
    for s in range(30):
        R = np.vstack([L[0][s], L[1][s], L[2][s]])
        cov = np.cov(R, ddof=1); w = np.array([1/3, 1/3, 1/3])
        impl.append(float(np.sqrt(w @ cov @ w) * np.sqrt(252)))
        dreb.append(annvol(R.mean(0)))
    impl = np.array(impl); dreb = np.array(dreb)
    assert np.max(np.abs(impl - dreb)) < 1e-10, (label, np.max(np.abs(impl - dreb)))
    dr = avg_vol / combo_vol; ratio_impl = impl / avg_vol
    cm, c10, c90, _, _ = q(combo_vol); am, a10, a90, _, _ = q(avg_vol)
    im, i10, i90, _, _ = q(impl); dm, d10, d90, dmn, dmx = q(dr); rm, _, _, _, _ = q(ratio_impl)
    cew = q([pearson(C[s], E) for s in range(30)])
    print(f"COMBOVOL1060 {tag} {label} combo_annvol_med={cm:.4f} p10={c10:.4f} p90={c90:.4f} avg_leg_vol_med={am:.4f} p10={a10:.4f} p90={a90:.4f} "
          f"implied_1over3_vol_med={im:.4f} p10={i10:.4f} p90={i90:.4f} diversification_ratio_avg_over_combo_med={dm:.4f} p10={d10:.4f} p90={d90:.4f} min={dmn:.4f} max={dmx:.4f} "
          f"implied_over_avg_med={rm:.4f} combo_over_avg_med={float(np.median(combo_vol/avg_vol)):.4f} EW_annvol={annvol(E):.4f} combo_corr_vs_EW_med={cew[0]:.4f}")
    return dict(label=label, ndays=len(idx))

def main():
    t0 = time.time()
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} ret_days={len(ret_dates)} ret_first={ret_dates[0]} ret_last={ret_dates[-1]} "
          f"w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1060 primary=per-seed paired (cold s + W4 s + panic deterministic, s=0..29), yearly stat per seed then median/p10/p90 across seeds; "
          "secondary=median-curve corr check only; daily simple returns dated dates[1:] grouped by return-date year; Pearson all-days (cash zero days in) + Spearman + both-active Pearson; "
          "annvol=std(ddof=1)*sqrt(252); combo=monthly-rebalance net tau*c (949); implied=sqrt(w'Sigma w)*sqrt252 w=1/3 == daily-rebal 1/3 vol (asserted); "
          "main cost 0.5%, tiers 0.25/1% P2+tier check; panel 942 ext, 2026-12-09..11 isST placeholder unverified; descriptive trials=1")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    ew_ret = ew[1:] / ew[:-1] - 1
    print(f"EW1060 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} annvol_full={annvol(ew_ret):.4f}")
    store = {}
    for cost in COSTS:
        legs = {}; ntr0 = {}
        for leg in LEGS:
            seeds = range(30) if leg in ("cold", "w4") else [0]; eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = run_panic(p, a, b, cost, sd)
                eqs.append(eq)
                if sd == 0: ntr0[leg] = len(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = stats(legs[leg][:, -1])
            print(f"LEG1060 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost)
            eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net)
        print(f"COMBO1060 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in LEGS: summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    # anchors vs 981/1050 P2 (0.5%)
    legs, eqs_net = store[0.005]
    exp = {"combo": (np.median(eqs_net[:, -1]), 2.6656), "cold": (np.median(legs["cold"][:, -1]), 1.9978),
           "w4": (np.median(legs["w4"][:, -1]), 3.4146), "panic": (legs["panic"][0, -1], 2.2082)}
    for k, (got, e) in exp.items(): assert abs(got - e) < 5e-5, (k, got, e)
    print("ASSERT1060 term_med_0.5pct " + " ".join(f"{k}={v[0]:.4f}/exp{v[1]:.4f}" for k, v in exp.items()) + " match 981/1050 P2 4dp")
    # main analysis 0.5%
    leg_rets = [rets_of(legs["cold"]), rets_of(legs["w4"]), np.repeat(rets_of(legs["panic"]), 30, axis=0)]
    combo_rets = rets_of(eqs_net)
    med_rets = []
    for leg in LEGS:
        med_eq = np.median(legs[leg], axis=0)  # pointwise median equity (panic: single curve)
        med_rets.append(med_eq[1:] / med_eq[:-1] - 1)
    for y in range(2021, 2027):
        year_block("cost=0.500%", leg_rets, combo_rets, ew_ret, ret_yrs == y, f"yr{y}", med_rets)
    year_block("cost=0.500%", leg_rets, combo_rets, ew_ret, ret_yrs <= 2023, "seg21-23", med_rets)
    year_block("cost=0.500%", leg_rets, combo_rets, ew_ret, ret_yrs >= 2024, "seg24-26", med_rets)
    year_block("cost=0.500%", leg_rets, combo_rets, ew_ret, np.ones(len(ret_yrs), bool), "full21-26", med_rets)
    # tier check: yearly corr medians + combo vol at 0.25/1% (compact)
    for cost in (0.0025, 0.01):
        lg, en = store[cost]
        lr_ = [rets_of(lg["cold"]), rets_of(lg["w4"]), np.repeat(rets_of(lg["panic"]), 30, axis=0)]
        cr_ = rets_of(en)
        for y in list(range(2021, 2027)) + ["full"]:
            mask = (ret_yrs == y) if y != "full" else np.ones(len(ret_yrs), bool)
            idx = np.where(mask)[0]
            parts = []
            for i, j, nm in PAIRS:
                parts.append(f"{nm}={np.median([pearson(lr_[i][s, idx], lr_[j][s, idx]) for s in range(30)]):.4f}")
            cv = np.median([annvol(cr_[s, idx]) for s in range(30)])
            av = np.median([np.mean([annvol(lr_[i][s, idx]) for i in range(3)]) for s in range(30)])
            print(f"TIER1060 cost={cost:.3%} {'yr'+str(y) if y!='full' else 'full21-26'} " + " ".join(parts) +
                  f" combo_annvol_med={cv:.4f} avg_leg_vol_med={av:.4f} div_ratio_med={float(np.median([np.mean([annvol(lr_[i][s,idx]) for i in range(3)])/annvol(cr_[s,idx]) for s in range(30)])):.4f}")
    print(f"TOTAL1060 wall_sec={time.time()-t0:.1f}")
    print("TRIALS1060 trials=1; descriptive yearly correlation + combo vol only, 0 new parameters, 0 search, no weighting/filter derived; legs/rebalance inherited 945/949/955 via 981, panel 942 ext")
    print("NOTE1060 corr includes cash zero-return days (legs often flat: cold gate/W4 single-ticket/panic sparse), both-active corr + active frac reported to show attenuation; "
          "per-seed median corr != corr of median curves (both reported, primary per-seed); panic deterministic so pair dispersion understates true draw uncertainty; "
          "2026 partial to 2026-12-11, 2026-12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); "
          "delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; "
          "combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1060")

if __name__ == "__main__":
    main()
