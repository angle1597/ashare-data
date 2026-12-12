#!/usr/bin/env python3
"""1055 three-leg 2026 decay summary: per-leg 2026 factor/trades/winrate vs
2021-25 yearly mean, descriptive only, cause unverified, trials=1.
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen
legs, zero new parameters); combo only for P2 fixed table (1050 format).
Definitions (declared, no search): yearly factor = prod of daily simple returns
dated in that year on leg equity curve (959 convention), median across 30 seeds
(cold/W4), panic deterministic 1 run; trades counted by ENTRY year (943/950
precedent), per-seed count median/p10/p90; win = net trade return r-cost>0
(r=gross entry-to-exit, W4 unweighted by lot fraction f, f=0 trades still count
as engine trades), per-seed winrate median; mean net r per trade likewise.
2021-25 mean = arithmetic mean of the five yearly values (yearly medians for
cold/W4); 2026 diff = 2026 - that mean, ratio = 2026/mean. 2026 is INCOMPLETE
(to 2026-12-11, Dec partial): factor/trade count not annualised, trades also
shown per 100 return-days; window-end forced exits at 2026-12-11 included
(Dec-2026 entries truncated). Factor (curve MTM, return-date year) and trades
(entry year) use different year attribution across year boundaries - declared.
Panel 942 ext to 2026-12-11 (12-09..11 isST placeholder False, amount/turnover
NaN, unverified). Window 2021-01-04..2026-12-11. Offline, local npz only.
Paper only, no orders."""
import os, hashlib, warnings, importlib.util, time
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
YEARS = list(range(2021, 2027))
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def main():
    t_start = time.time()
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1055 legs frozen 981/945/949/955 zero new params (cold_A 8slot hold10 lag1 gate/W4 open[.96,.97] next-close single-ticket/panic LD>=50 3slot hold10); "
          "yearly factor=prod daily rets dated in year (959), median 30 seeds cold/W4, panic deterministic; trades by ENTRY year, per-seed median; "
          "win=net r-cost>0 (W4 unweighted by lot f), per-seed winrate median; 2021-25 mean=arithmetic mean of 5 yearly values (yearly medians cold/W4); "
          "2026 INCOMPLETE to 2026-12-11 not annualised (trades also per100 return-days), window-end forced exits included, Dec entries truncated; "
          "factor year=return-date vs trades year=entry-date differ across year boundary; descriptive only, cause unverified; panel 942 ext 12-09..11 isST placeholder unverified")
    ndays_y = {y: int((ret_yrs == y).sum()) for y in YEARS}
    print("NDAYS1055 return_days_by_year " + " ".join(f"yr{y}={ndays_y[y]}" for y in YEARS)
          + f" w4_signals_by_entry_year " + " ".join(f"yr{y}={sum(len(v) for en, v in by.items() if int(p.days[en][:4]) == y)}" for y in YEARS)
          + f" panic_trigger_days_by_year " + " ".join(f"yr{y}={int(((p.nDN[a:b]>=50) & (np.array([int(x[:4]) for x in dates[:-1]]) == y)).sum())}" for y in YEARS))
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1055 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} yr2026={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")
    store = {}
    for cost in COSTS:
        legs = {}; legs_tr = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]; eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = run_panic(p, a, b, cost, sd)
                eqs.append(eq); legs_tr.setdefault(leg, []).append(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = stats(legs[leg][:, -1])
            print(f"LEG1055 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1055 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    # assertions vs 981 known values (0.5% yearly factors + terminals)
    exp_fac = {"cold": [0.9793,1.0905,1.0271,1.2014,1.4338,1.0275],
               "w4": [1.5208,1.2967,1.3429,1.1454,1.3436,0.8550],
               "panic": [1.3301,1.1554,1.0280,1.1423,1.3179,0.9284]}
    def leg_yearly(leg, cost):
        legs, _, legs_tr = store[cost]; eqs = legs[leg]
        rets = eqs[:, 1:] / eqs[:, :-1] - 1; out = {}
        for y in YEARS:
            fac = np.prod(1 + rets[:, ret_yrs == y], axis=1)
            ntr, win, meanr, medr = [], [], [], []
            for trs in legs_tr[leg]:
                sel = [tr[3] - cost for tr in trs if int(p.days[tr[0]][:4]) == y]
                ntr.append(len(sel))
                win.append(float(np.mean([r > 0 for r in sel])) if sel else np.nan)
                meanr.append(float(np.mean(sel)) if sel else np.nan)
                medr.append(float(np.median(sel)) if sel else np.nan)
            out[y] = dict(fac=fac, ntr=np.array(ntr, float), win=np.array(win, float),
                          meanr=np.array(meanr, float), medr=np.array(medr, float))
        return out
    maxdiff = 0.0
    for leg in ("cold", "w4", "panic"):
        ly = leg_yearly(leg, 0.005)
        for y, e in zip(YEARS, exp_fac[leg]):
            got = float(np.median(ly[y]["fac"])); maxdiff = max(maxdiff, abs(got - e))
            assert abs(got - e) < 5e-5, (leg, y, got, e)
    print(f"ASSERT1055 yearly_factors_0.5pct_vs981 all3legs_x_6yrs match 4dp maxdiff={maxdiff:.2e} "
          f"terminals cold={np.median(store[0.005][0]['cold'][:,-1]):.4f} w4={np.median(store[0.005][0]['w4'][:,-1]):.4f} panic={store[0.005][0]['panic'][0,-1]:.4f} combo={np.median(store[0.005][1][:,-1]):.4f}")
    for cost in COSTS:
        for leg in ("cold", "w4", "panic"):
            ly = leg_yearly(leg, cost)
            med = {y: {k: float(np.nanmedian(ly[y][k])) for k in ("fac", "ntr", "win", "meanr", "medr")} for y in YEARS}
            for y in YEARS:
                print(f"YEAR1055 {leg} cost={cost:.3%} yr{y} ndays={ndays_y[y]} fac_med={med[y]['fac']:.4f} fac_p10={np.percentile(ly[y]['fac'],10):.4f} fac_p90={np.percentile(ly[y]['fac'],90):.4f} "
                      f"ntr_med={med[y]['ntr']:.1f} ntr_p10={np.percentile(ly[y]['ntr'],10):.1f} ntr_p90={np.percentile(ly[y]['ntr'],90):.1f} ntr_per100d={med[y]['ntr']/ndays_y[y]*100:.2f} "
                      f"win_med={med[y]['win']:.4f} win_p10={np.nanpercentile(ly[y]['win'],10):.4f} win_p90={np.nanpercentile(ly[y]['win'],90):.4f} "
                      f"mean_net_r_med={med[y]['meanr']:.4f} med_net_r_med={med[y]['medr']:.4f}")
            base = {k: float(np.mean([med[y][k] for y in range(2021, 2026)])) for k in ("fac", "ntr", "win", "meanr", "medr")}
            base_rate = float(np.mean([med[y]['ntr']/ndays_y[y]*100 for y in range(2021, 2026)]))
            cur = med[2026]; cur_rate = cur['ntr']/ndays_y[2026]*100
            print(f"DECAY1055 {leg} cost={cost:.3%} fac2026={cur['fac']:.4f} fac_mean21-25={base['fac']:.4f} fac_diff={cur['fac']-base['fac']:.4f} fac_ratio={cur['fac']/base['fac']:.4f} "
                  f"fac21-25_min={min(med[y]['fac'] for y in range(2021,2026)):.4f} fac21-25_max={max(med[y]['fac'] for y in range(2021,2026)):.4f} "
                  f"ntr2026={cur['ntr']:.1f} ntr_mean21-25={base['ntr']:.1f} ntr_diff={cur['ntr']-base['ntr']:.1f} ntr_ratio={cur['ntr']/base['ntr']:.4f} "
                  f"ntr_per100d2026={cur_rate:.2f} ntr_per100d_mean21-25={base_rate:.2f} ntr_per100d_ratio={cur_rate/base_rate:.4f} "
                  f"win2026={cur['win']:.4f} win_mean21-25={base['win']:.4f} win_diff={cur['win']-base['win']:.4f} "
                  f"win21-25_min={min(med[y]['win'] for y in range(2021,2026)):.4f} win21-25_max={max(med[y]['win'] for y in range(2021,2026)):.4f} "
                  f"mean_net_r2026={cur['meanr']:.4f} mean_net_r_mean21-25={base['meanr']:.4f} mean_net_r_diff={cur['meanr']-base['meanr']:.4f} "
                  f"med_net_r2026={cur['medr']:.4f} med_net_r_mean21-25={base['medr']:.4f}")
    print(f"TOTAL1055 wall_sec={time.time()-t_start:.1f}")
    print("TRIALS1055 trials=1; descriptive 2026-vs-2021-25 summary only, 0 new parameters, 0 search; legs/rebalance inherited 981/945/949/955, panel 942 ext; "
          "hist ~15000 param sets selection bias unchanged, no pass-line claim")
    print("NOTE1055 2026 incomplete to 2026-12-11 (Dec partial, return-days in NDAYS1055) - factor/trade-count vs full-year 2021-25 mean understates a full year mechanically, "
          "per100d rate given for trades, factor NOT annualised; cause of any decay unverified, not attributed; medians across seeds then mean across years (cold/W4) are descriptive aggregates, not a single tradable curve; "
          "win=net r-cost>0 unweighted (W4 lot fraction f and slot capital weights ignored, f=0 trades counted); window-end forced exits included, Dec-2026 entries truncated; "
          "2026-12-09..11 isST placeholder unverified (942); dividend adjustment unverified; slippage beyond fixed cost unverified; delisted final-crash completeness unverified; "
          "W4 auction-band fill unverified; pseudo-OOS (legs selected knowing 2021-2026). Paper only, no orders.")
    print("DONE1055")

if __name__ == "__main__":
    main()
