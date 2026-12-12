#!/usr/bin/env python3
"""1032 cold-pool v2 (cold_A) weekly t vs random same-count main-board control, 1000 draws; descriptive, trials=1.
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen legs, zero new parameters):
cold_A 8 slots hold10 lag1 close (gate t-1, maskA t-1); W4/panic/combo only for P2 fixed table.
Random control = run_cold(rand=True): SAME gate (EW>MA20 at t-1), SAME 8 slots, SAME hold10 close exit
(limit-down/suspension defer), SAME sealed-limit-up exclusion on entry day, SAME cost tier, SAME window;
only candidate pool changes maskA[t-1] -> elig[t-1] (main board, traded, listed>=120d, price>=3, PIT non-ST,
bad60==0, finite r20/off60, amt20>0; 981 Panel.elig), uniform without replacement among free-slot count,
excluding currently held. Note fill differs: elig pool >> maskA pool, so random fills slots on more gate days
(trade count reported, not forced equal). Draw counts declared (timing-measured, not silently reduced):
0.5% cost 1000 random draws (seeds 100000..100999), 0.25%/1% 30 draws each (seeds 100000..100029, paired);
cold 30 seeds 0..29 each tier. Weekly t: W-FRI log-return t = mean/(sd/sqrt(nweeks)) per curve (959口径),
plus vs-EW weekly log-diff t. Percentile of cold 30-seed median in random dist = 100*mean(rand<=cold_med);
empirical one-sided p=(1+#(rand>=cold_med))/(nrand+1). Segment factor = eq ratio over segment return days.
Panel 942 ext to 2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN, unverified).
Window 2021-01-04..2026-12-11. Offline, local npz only. Paper only, no orders."""
import os, hashlib, warnings, importlib.util, time
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
RAND_N = {0.0025: 30, 0.005: 1000, 0.01: 30}
RAND_SEED0 = 100000
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def pct_rank(rand, x):
    rand = np.asarray(rand, float)
    return 100.0*float(np.mean(rand <= x)), float((1+np.sum(rand >= x))/(len(rand)+1)), int(np.sum(rand >= x))

def qline(name, rand, cold_med):
    rand = np.asarray(rand, float); pr, p, nge = pct_rank(rand, cold_med)
    print(f"RAND1032 {name} nrand={len(rand)} rand_med={np.median(rand):.4f} rand_p10={np.percentile(rand,10):.4f} "
          f"rand_p90={np.percentile(rand,90):.4f} rand_p5={np.percentile(rand,5):.4f} rand_p95={np.percentile(rand,95):.4f} "
          f"rand_p99={np.percentile(rand,99):.4f} rand_mean={np.mean(rand):.4f} rand_min={rand.min():.4f} rand_max={rand.max():.4f} "
          f"cold_med={cold_med:.4f} cold_med_pctile_in_rand={pr:.2f} emp_p_ge={(p):.4f} n_rand_ge_coldmed={nge}/{len(rand)} "
          f"cold_med_over_rand_med={cold_med/np.median(rand):.4f}")
    return pr, p

def main():
    t_start = time.time()
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1032 cold_A frozen (981/945: maskA t-1, gate EW>MA20 t-1, 8 slots, t close entry, hold10 close exit LD/susp defer, sealed-LU excluded entry day); "
          "random control run_cold(rand=True): same gate/8slots/hold10/exit/cost/window, pool=elig[t-1] (main,traded,listed>=120d,price>=3,PIT non-ST,bad60==0,finite r20/off60,amt20>0), "
          "uniform w/o replacement for free slots excl held; fill rate differs (elig>>maskA, trade counts reported); "
          "draws: 0.5% x1000 seeds100000..100999, 0.25%/1% x30 seeds100000..100029 paired, cold 30 seeds0..29/tier (declared reduction on side tiers, timing in TIMING1032); "
          "weekly t W-FRI log rets mean/(sd/sqrt(n)), vsEW=weekly log-diff t (959); pctile=100*mean(rand<=cold30seed_med), emp_p=(1+#rand>=coldmed)/(n+1); "
          "panel 942 ext, 2026-12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1032 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    # week-end indices (W-FRI last obs) for vectorized weekly log rets; verify vs weekly_log
    wk_raw = pd.Series(np.arange(len(dates), dtype=float), index=pd.to_datetime(dates)).resample('W-FRI').last().values
    wk_pairs = [(int(wk_raw[i-1]), int(wk_raw[i])) for i in range(1, len(wk_raw))
                if np.isfinite(wk_raw[i]) and np.isfinite(wk_raw[i-1])]  # weekly_log: empty weeks NaN, diff/dropna kills gap returns too
    wk_prev = np.array([q[0] for q in wk_pairs]); wk_cur = np.array([q[1] for q in wk_pairs])
    def weekly_t_all(eqs):
        le = np.log(np.maximum(eqs, 1e-12))
        lw = le[:, wk_cur] - le[:, wk_prev]  # (S,nweeks)
        t_self = lw.mean(1)/(lw.std(1, ddof=1)/np.sqrt(lw.shape[1]))
        diff = lw - ew_w.values[None, :]
        t_ew = diff.mean(1)/(diff.std(1, ddof=1)/np.sqrt(diff.shape[1]))
        return lw, t_self, t_ew
    # segment boundary eq indices: seg factor = eq[end]/eq[start-1] over return days in segment
    i23 = max(i for i, d in enumerate(ret_dates) if d <= "2023-12-31") + 1  # eq idx
    seg_idx = {"21-23": (0, i23), "24-26": (i23, len(dates)-1)}
    def seg_factors(eqs, nm):
        s, e = seg_idx[nm]; return eqs[:, e]/eqs[:, s]
    # gate-day candidate pool sizes
    gate = np.array([bool(p.above[t-1]) for t in range(a, b)])
    elig_n = np.array([int((p.elig[t-1] & p.traded[t] & ~p.luS[t]).sum()) for t in range(a, b)])
    mask_n = np.array([int((p.maskA[t-1] & p.traded[t] & ~p.luS[t]).sum()) for t in range(a, b)])
    print(f"POOL1032 gate_days={int(gate.sum())}/{b-a} elig_cand_on_gate_med={np.median(elig_n[gate]):.1f} elig_cand_p10={np.percentile(elig_n[gate],10):.1f} elig_cand_p90={np.percentile(elig_n[gate],90):.1f} "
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
            print(f"LEG1032 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1032 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    cold05 = store[0.005][0]["cold"]
    assert abs(float(np.median(cold05[:, -1])) - 1.9978) < 5e-5, np.median(cold05[:, -1])
    # verify vectorized weekly t vs weekly_log/summarize口径 on cold seed0
    lw0 = weekly_log(cold05[0], dates).values
    _, ts_chk, te_chk = weekly_t_all(cold05[:1])
    t0 = lw0.mean()/(lw0.std(ddof=1)/np.sqrt(len(lw0)))
    d0 = lw0 - ew_w.values; te0 = d0.mean()/(d0.std(ddof=1)/np.sqrt(len(d0)))
    assert abs(ts_chk[0]-t0) < 1e-9 and abs(te_chk[0]-te0) < 1e-9
    print(f"ASSERT1032 cold_0.5pct_term_med={np.median(cold05[:,-1]):.4f} expected1005=1.9978 weekly_t_vectorized_vs_weekly_log_seed0 self={ts_chk[0]:.4f}/{t0:.4f} vsEW={te_chk[0]:.4f}/{te0:.4f} nweeks={len(lw0)} seg21-23_med={np.median(seg_factors(cold05,'21-23')):.4f} seg24-26_med={np.median(seg_factors(cold05,'24-26')):.4f}")
    # ---- random control ----
    for cost in COSTS:
        n = RAND_N[cost]; cold = store[cost][0]["cold"]
        t0 = time.time(); reqs = []; rntr = []
        for k in range(n):
            eq, tr = run_cold(p, a, b, cost, RAND_SEED0+k, rand=True)
            reqs.append(eq); rntr.append(len(tr))
            if k == 0:
                print(f"TIMING1032 cost={cost:.3%} first_random_draw_sec={time.time()-t0:.3f} nrand_planned={n}")
        reqs = np.array(reqs); elapsed = time.time()-t0
        cntr = [len(tr) for tr in store[cost][2]["cold"]]
        print(f"TIMING1032 cost={cost:.3%} nrand_done={n} random_loop_sec={elapsed:.1f} sec_per_draw={elapsed/n:.3f}")
        print(f"NTR1032 cost={cost:.3%} cold_ntr_med={np.median(cntr):.1f} cold_ntr_min={min(cntr)} cold_ntr_max={max(cntr)} "
              f"rand_ntr_med={np.median(rntr):.1f} rand_ntr_p10={np.percentile(rntr,10):.1f} rand_ntr_p90={np.percentile(rntr,90):.1f} rand_ntr_min={min(rntr)} rand_ntr_max={max(rntr)}")
        _, c_tself, c_tew = weekly_t_all(cold); _, r_tself, r_tew = weekly_t_all(reqs)
        c_mdd = np.array([mdd(e) for e in cold]); r_mdd = np.array([mdd(e) for e in reqs])
        tag = f"cost{cost:.3%}"
        qline(f"{tag} term", reqs[:, -1], float(np.median(cold[:, -1])))
        # cold per-seed percentile spread (each of 30 cold seeds vs random dist), main tier detail
        seed_pct = np.array([100.0*np.mean(reqs[:, -1] <= x) for x in cold[:, -1]])
        print(f"SEEDPCT1032 {tag} cold30seeds_term_pctile_in_rand med={np.median(seed_pct):.2f} p10={np.percentile(seed_pct,10):.2f} p90={np.percentile(seed_pct,90):.2f} min={seed_pct.min():.2f} max={seed_pct.max():.2f} cold_term_p10={np.percentile(cold[:,-1],10):.4f} cold_term_p90={np.percentile(cold[:,-1],90):.4f}")
        qline(f"{tag} weekly_t_self", r_tself, float(np.median(c_tself)))
        qline(f"{tag} weekly_t_vsEW", r_tew, float(np.median(c_tew)))
        print(f"COLDT1032 {tag} cold_weekly_t_self_med={np.median(c_tself):.4f} p10={np.percentile(c_tself,10):.4f} p90={np.percentile(c_tself,90):.4f} "
              f"cold_weekly_t_vsEW_med={np.median(c_tew):.4f} p10={np.percentile(c_tew,10):.4f} p90={np.percentile(c_tew,90):.4f} nweeks={len(ew_w)}")
        for nm in ("21-23", "24-26"):
            qline(f"{tag} seg{nm}", seg_factors(reqs, nm), float(np.median(seg_factors(cold, nm))))
        # mdd: higher (less negative) is better; same pctile definition
        qline(f"{tag} mdd", r_mdd, float(np.median(c_mdd)))
        if cost == 0.005:
            # yearly random vs cold (0.5% only, descriptive)
            for y in range(2021, 2027):
                m = ret_yrs == y
                cf = np.prod(1+(cold[:, 1:]/cold[:, :-1]-1)[:, m], axis=1)
                rf = np.prod(1+(reqs[:, 1:]/reqs[:, :-1]-1)[:, m], axis=1)
                qline(f"{tag} yr{y}", rf, float(np.median(cf)))
            # joint: rand term AND weekly t both >= cold medians
            both = int(np.sum((reqs[:, -1] >= np.median(cold[:, -1])) & (r_tself >= np.median(c_tself))))
            print(f"JOINT1032 cost=0.500% rand_term_and_tself_both_ge_coldmed={both}/{n} rand_term_ge={int(np.sum(reqs[:,-1]>=np.median(cold[:,-1])))}/{n} rand_tself_ge={int(np.sum(r_tself>=np.median(c_tself)))}/{n} rand_vsEWt_ge={int(np.sum(r_tew>=np.median(c_tew)))}/{n}")
    print(f"TOTAL1032 wall_sec={time.time()-t_start:.1f}")
    print("TRIALS1032 trials=1; one declared random-control design (elig pool, same gate/8slots/hold10/cost), 0 new strategy parameters, 0 search; "
          "draw counts 0.5%x1000 + 0.25%/1%x30 declared (side tiers coarse, pctile resolution 1/30); cold/W4/panic/combo inherited 981/945/949/955, panel 942 ext; hist ~15000 param sets selection bias unchanged - random-control significance is NOT a pass-line claim")
    print("NOTE1032 random pool elig is broader than maskA so random fills more slots/trades (NTR1032) - control matches gate/slots/hold/cost/count-of-slots, not trade count or exposure; "
          "elig still imposes price>=3/PIT-non-ST/listed>=120d/bad60/liquidity>0, so control is eligible-main-board random, not all-main-board random; "
          "cold median is median of 30 seeds (seed-pick noise only), its percentile vs 1000 random curves mixes both noise layers, SEEDPCT1032 shows per-seed spread; "
          "weekly t uses overlapping 10d holds -> weekly log rets autocorrelated, t overstated vs iid (same for cold and random); "
          "2026-12-09..11 isST placeholder unverified (942); dividend adjustment unverified; slippage beyond fixed cost unverified; delisted final-crash completeness unverified; "
          "pseudo-OOS (cold_A selected knowing 2021-2026). Paper only, no orders.")
    print("DONE1032")

if __name__ == "__main__":
    main()
