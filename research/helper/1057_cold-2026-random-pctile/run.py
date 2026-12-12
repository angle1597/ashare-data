#!/usr/bin/env python3
"""1057 cold_A 2026-segment random percentile vs 2021-25 yearly percentiles; descriptive, trials=1.
1032 random-1000 caliber verbatim: engine imported from ~/workspace/helper981/run.py
(945/949/955 frozen legs, zero new parameters); cold_A 8 slots hold10 lag1 close
(gate EW>MA20 at t-1, maskA t-1); W4/panic/combo only for P2 fixed table.
Random control = run_cold(rand=True) at 0.5% cost, 1000 draws seeds 100000..100999:
SAME gate, SAME 8 slots, SAME hold10 close exit (limit-down/suspension defer),
SAME sealed-limit-up exclusion on entry day, SAME window; only candidate pool
changes maskA[t-1] -> elig[t-1] (main board, traded, listed>=120d, price>=3,
PIT non-ST, bad60==0, finite r20/off60, amt20>0; 981 Panel.elig), uniform
without replacement among free-slot count, excluding currently held. Fill differs
(elig pool >> maskA pool), trade counts reported, not forced equal.
Cold = 30 seeds 0..29; yearly factor = product of daily simple returns dated in
that year (2021 from 2021-01-04 close; 2026 to 2026-12-11, December incomplete).
Percentile of cold 30-seed median yearly factor in random dist =
100*mean(rand_year_factor <= cold_med); empirical one-sided
p=(1+#(rand>=cold_med))/(1000+1). Per-seed percentile spread also reported.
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
RAND_N = 1000
RAND_SEED0 = 100000
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def qline(name, rand, cold_med):
    rand = np.asarray(rand, float)
    pr = 100.0*float(np.mean(rand <= cold_med))
    p = float((1+np.sum(rand >= cold_med))/(len(rand)+1))
    nge = int(np.sum(rand >= cold_med))
    print(f"RAND1057 {name} nrand={len(rand)} rand_med={np.median(rand):.4f} rand_p10={np.percentile(rand,10):.4f} "
          f"rand_p90={np.percentile(rand,90):.4f} rand_p5={np.percentile(rand,5):.4f} rand_p95={np.percentile(rand,95):.4f} "
          f"rand_p99={np.percentile(rand,99):.4f} rand_mean={np.mean(rand):.4f} rand_min={rand.min():.4f} rand_max={rand.max():.4f} "
          f"cold_med={cold_med:.4f} cold_med_pctile_in_rand={pr:.2f} emp_p_ge={p:.4f} n_rand_ge_coldmed={nge}/{len(rand)} "
          f"cold_med_over_rand_med={cold_med/np.median(rand):.4f}")
    return pr, p, nge

def year_factors(eqs, ret_yrs, y):
    m = ret_yrs == y
    return np.prod(1+(eqs[:, 1:]/eqs[:, :-1]-1)[:, m], axis=1)

def main():
    t_start = time.time()
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1057 cold_A frozen (981/945: maskA t-1, gate EW>MA20 t-1, 8 slots, t close entry, hold10 close exit LD/susp defer, sealed-LU excluded entry day); "
          "random control 1032 caliber run_cold(rand=True) 0.5% x1000 seeds100000..100999: same gate/8slots/hold10/exit/cost/window, pool=elig[t-1] (main,traded,listed>=120d,price>=3,PIT non-ST,bad60==0,finite r20/off60,amt20>0), "
          "uniform w/o replacement for free slots excl held; fill rate differs (elig>>maskA, trade counts reported); cold 30 seeds0..29; "
          "yearly factor=prod daily simple rets dated in year (2021 from 2021-01-04 close, 2026 to 2026-12-11 Dec incomplete); "
          "pctile=100*mean(rand<=cold30seed_med), emp_p=(1+#rand>=coldmed)/(n+1); weekly t W-FRI log rets (959, P2 only); "
          "panel 942 ext, 2026-12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    ew_yrs = {y: float(year_factors(ew[None, :], ret_yrs, y)[0]) for y in range(2021, 2027)}
    print(f"EW1057 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} " +
          " ".join(f"yr{y}={ew_yrs[y]:.4f}" for y in range(2021, 2027)))
    print("YEARDAYS1057 " + " ".join(f"yr{y}_ret_days={int((ret_yrs==y).sum())}" for y in range(2021, 2027)) +
          f" yr2026_first_ret={[d for d in ret_dates if d[:4]=='2026'][0]} yr2026_last_ret={[d for d in ret_dates if d[:4]=='2026'][-1]}")
    # gate-day candidate pool sizes (1032 POOL口径)
    gate = np.array([bool(p.above[t-1]) for t in range(a, b)])
    elig_n = np.array([int((p.elig[t-1] & p.traded[t] & ~p.luS[t]).sum()) for t in range(a, b)])
    mask_n = np.array([int((p.maskA[t-1] & p.traded[t] & ~p.luS[t]).sum()) for t in range(a, b)])
    print(f"POOL1057 gate_days={int(gate.sum())}/{b-a} elig_cand_on_gate_med={np.median(elig_n[gate]):.1f} elig_cand_p10={np.percentile(elig_n[gate],10):.1f} elig_cand_p90={np.percentile(elig_n[gate],90):.1f} "
          f"maskA_cand_on_gate_med={np.median(mask_n[gate]):.1f} maskA_cand_p10={np.percentile(mask_n[gate],10):.1f} maskA_cand_p90={np.percentile(mask_n[gate],90):.1f} maskA_zero_gate_days={int((mask_n[gate]==0).sum())} elig_zero_gate_days={int((elig_n[gate]==0).sum())}")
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
            print(f"LEG1057 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1057 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    cold = store[0.005][0]["cold"]
    assert abs(float(np.median(cold[:, -1])) - 1.9978) < 5e-5, np.median(cold[:, -1])
    # ---- random control, 0.5% x1000, 1032 caliber ----
    t0 = time.time(); reqs = []; rntr = []
    for k in range(RAND_N):
        eq, tr = run_cold(p, a, b, 0.005, RAND_SEED0+k, rand=True)
        reqs.append(eq); rntr.append(len(tr))
        if k == 0:
            print(f"TIMING1057 cost=0.500% first_random_draw_sec={time.time()-t0:.3f} nrand_planned={RAND_N}")
    reqs = np.array(reqs); elapsed = time.time()-t0
    cntr = [len(tr) for tr in store[0.005][2]["cold"]]
    print(f"TIMING1057 cost=0.500% nrand_done={RAND_N} random_loop_sec={elapsed:.1f} sec_per_draw={elapsed/RAND_N:.3f}")
    print(f"NTR1057 cost=0.500% cold_ntr_med={np.median(cntr):.1f} cold_ntr_min={min(cntr)} cold_ntr_max={max(cntr)} "
          f"rand_ntr_med={np.median(rntr):.1f} rand_ntr_p10={np.percentile(rntr,10):.1f} rand_ntr_p90={np.percentile(rntr,90):.1f} rand_ntr_min={min(rntr)} rand_ntr_max={max(rntr)}")
    # context lines (term / segments / mdd) for reconciliation with 1032
    i23 = max(i for i, d in enumerate(ret_dates) if d <= "2023-12-31") + 1
    qline("cost0.500% term", reqs[:, -1], float(np.median(cold[:, -1])))
    qline("cost0.500% seg21-23", reqs[:, i23]/reqs[:, 0], float(np.median(cold[:, i23]/cold[:, 0])))
    qline("cost0.500% seg24-26", reqs[:, -1]/reqs[:, i23], float(np.median(cold[:, -1]/cold[:, i23])))
    qline("cost0.500% mdd", np.array([mdd(e) for e in reqs]), float(np.median([mdd(e) for e in cold])))
    # ---- main: yearly percentiles 2021..2026 ----
    pctiles = {}
    for y in range(2021, 2027):
        cf = year_factors(cold, ret_yrs, y)
        rf = year_factors(reqs, ret_yrs, y)
        cmed = float(np.median(cf))
        pr, pp, nge = qline(f"cost0.500% yr{y}", rf, cmed)
        pctiles[y] = pr
        seed_pct = np.array([100.0*np.mean(rf <= x) for x in cf])
        print(f"YEAR1057 yr{y} cold30seed_factor_med={cmed:.4f} cold_p10={np.percentile(cf,10):.4f} cold_p90={np.percentile(cf,90):.4f} "
              f"cold_min={cf.min():.4f} cold_max={cf.max():.4f} ew_factor={ew_yrs[y]:.4f} "
              f"cold_seeds_pctile_in_rand med={np.median(seed_pct):.2f} p10={np.percentile(seed_pct,10):.2f} p90={np.percentile(seed_pct,90):.2f} "
              f"min={seed_pct.min():.2f} max={seed_pct.max():.2f} n_cold_seeds_pctile_ge90={int(np.sum(seed_pct>=90))}/30 "
              f"n_cold_seeds_pctile_ge50={int(np.sum(seed_pct>=50))}/30 rand_share_factor_gt1={float(np.mean(rf>1)):.4f} cold_share_factor_gt1={float(np.mean(cf>1)):.4f}")
    # reconciliation asserts vs 1032 output (same seeds/engine/panel, must reproduce)
    exp_pct = {2021: 13.80, 2022: 94.70, 2023: 70.60, 2024: 65.40, 2025: 96.40, 2026: 89.80}
    for y, e in exp_pct.items():
        assert abs(pctiles[y] - e) < 0.005, (y, pctiles[y], e)
    c26 = float(np.median(year_factors(cold, ret_yrs, 2026)))
    r26 = year_factors(reqs, ret_yrs, 2026)
    assert abs(c26 - 1.0275) < 5e-5 and abs(float(np.median(r26)) - 0.8481) < 5e-5
    print(f"ASSERT1057 cold_0.5pct_term_med={np.median(cold[:,-1]):.4f} expected1032=1.9978 "
          f"yr2026_cold_med={c26:.4f} expected1032=1.0275 yr2026_rand_med={np.median(r26):.4f} expected1032=0.8481 "
          f"yr_pctiles_vs1032=" + "/".join(f"{pctiles[y]:.2f}" for y in range(2021, 2027)) +
          " expected1032=13.80/94.70/70.60/65.40/96.40/89.80 all_match")
    hist = [pctiles[y] for y in range(2021, 2026)]
    rank26 = 1 + sum(v > pctiles[2026] for v in hist)
    print(f"SUMMARY1057 pctile_2021-2026=" + "/".join(f"{pctiles[y]:.2f}" for y in range(2021, 2027)) +
          f" pctile2026={pctiles[2026]:.2f} rank2026_among_6yrs={rank26}/6 "
          f"hist2021-25_pctile_med={np.median(hist):.2f} hist_mean={np.mean(hist):.2f} hist_min={min(hist):.2f} hist_max={max(hist):.2f} "
          f"hist_years_pctile_ge90={sum(v>=90 for v in hist)}/5 hist_years_pctile_ge50={sum(v>=50 for v in hist)}/5 "
          f"all6_years_pctile_ge90={sum(v>=90 for v in pctiles.values())}/6 all6_years_pctile_ge50={sum(v>=50 for v in pctiles.values())}/6")
    print(f"TOTAL1057 wall_sec={time.time()-t_start:.1f}")
    print("TRIALS1057 trials=1; one declared descriptive cut (2026 yearly factor percentile vs 2021-25 yearly percentiles) of the 1032 random-1000 design "
          "(elig pool, same gate/8slots/hold10/cost), 0 new strategy parameters, 0 search; cold/W4/panic/combo inherited 981/945/949/955, panel 942 ext; "
          "hist ~15000 param sets selection bias unchanged - random-control percentile is NOT a pass-line claim")
    print("NOTE1057 random pool elig is broader than maskA so random fills more slots/trades (NTR1057) - control matches gate/slots/hold/cost/count-of-slots, not trade count or exposure; "
          "elig still imposes price>=3/PIT-non-ST/listed>=120d/bad60/liquidity>0, so control is eligible-main-board random, not all-main-board random; "
          "cold yearly value is median of 30 seeds (seed-pick noise only), YEAR1057 shows per-seed percentile spread; yearly factors of medians are not multiplicative across years; "
          "2026 is to 2026-12-11 only (December incomplete, 12-09..11 isST placeholder unverified 942); dividend adjustment unverified; slippage beyond fixed cost unverified; "
          "delisted final-crash completeness unverified; pseudo-OOS (cold_A selected knowing 2021-2026). Paper only, no orders.")
    print("DONE1057")

if __name__ == "__main__":
    main()
