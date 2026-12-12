#!/usr/bin/env python3
"""1048 cold price>=5 neighbourhood-cell control: yearly/segments/random-elig percentile; descriptive, no selection.
price5 = 1027 cell: frozen maskA & (Cf>=5) at candidate layer (Cf[t-1]>=5), percentiles NOT recomputed
on a Cf>=5 elig universe. It was the highest cell in the 1027 6-config neighbourhood scan; this control
does NOT constitute parameter selection and does NOT make price5 a chosen/passed rule.
Baseline base_p3 = frozen maskA (Cf>=3 inside elig). Engine imported verbatim from helper981/run.py:
maskA=elig&(pr20>0.6)&(poff60<=0.2)&(pamt20<=0.2); gate above[t-1] (main EW>MA20), entry t close,
8 slots, hold10 close sell, sealed-LU excluded entry, LD/susp exit deferred.
Random control reuses 1032 exactly: run_cold(rand=True), pool=elig[t-1] (main,traded,listed>=120d,
price>=3,PIT non-ST,bad60==0,finite r20/off60,amt20>0), same gate/8slots/hold10/exit/cost/window,
uniform w/o replacement for free slots excl held. NOTE pool mismatch by design of the reuse:
random elig includes 3<=Cf<5 stocks that price5 excludes, so price5 percentile mixes maskA selection
+ price-floor exclusion; a Cf>=5-matched random pool was NOT run here (unverified).
Draws: 0.5% x1000 seeds100000..100999 (same as 1032, so random dist should replicate 1032),
0.25%/1% x30 seeds100000..100029 paired (coarse, resolution 1/30). Cold variants 30 seeds 0..29/tier.
Weekly t W-FRI log rets mean/(sd/sqrt(n)), vsEW weekly log-diff t (959/1032). Percentile of a
30-seed median in random dist =100*mean(rand<=med); emp one-sided p=(1+#rand>=med)/(n+1).
Panel helper942 ext 2021-01-04..2026-12-11 (2026-12-09..11 isST placeholder False, amount/turnover
missing, unverified). Offline, local npz only. Paper only, no orders."""
import os, hashlib, warnings, importlib.util, time
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, summarize, weekly_log, mdd, stats = h.Panel, h.run_cold, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
RAND_N = {0.0025: 30, 0.005: 1000, 0.01: 30}
RAND_SEED0 = 100000
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def pct_rank(rand, x):
    rand = np.asarray(rand, float)
    return 100.0*float(np.mean(rand <= x)), float((1+np.sum(rand >= x))/(len(rand)+1)), int(np.sum(rand >= x))

def qline(name, rand, med, label="price5"):
    rand = np.asarray(rand, float); pr, p, nge = pct_rank(rand, med)
    print(f"RAND1048 {name} nrand={len(rand)} rand_med={np.median(rand):.4f} rand_p10={np.percentile(rand,10):.4f} "
          f"rand_p90={np.percentile(rand,90):.4f} rand_p5={np.percentile(rand,5):.4f} rand_p95={np.percentile(rand,95):.4f} "
          f"rand_p99={np.percentile(rand,99):.4f} rand_mean={np.mean(rand):.4f} rand_min={rand.min():.4f} rand_max={rand.max():.4f} "
          f"{label}_med={med:.4f} {label}_med_pctile_in_rand={pr:.2f} emp_p_ge={p:.4f} n_rand_ge_{label}med={nge}/{len(rand)} "
          f"{label}_med_over_rand_med={med/np.median(rand):.4f}")
    return pr, p

def main():
    t_start = time.time()
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1048 price5=1027 cell maskA&(Cf>=5) candidate layer Cf[t-1]>=5, percentiles NOT recomputed; "
          "price5 was highest of 1027 6-config neighbourhood scan, this control is descriptive only, NOT parameter selection, NOT a pass claim; "
          "base_p3=frozen maskA; gate above[t-1], entry t close, 8 slots hold10 close sell, sealed-LU excluded, LD/susp deferred; "
          "random=1032 reuse run_cold(rand=True) pool=elig[t-1] price>=3 (includes 3<=Cf<5 excluded by price5: pool mismatch declared, "
          "Cf>=5-matched random NOT run/unverified), same gate/8slots/hold10/cost/window, uniform w/o repl excl held; "
          "draws 0.5%x1000 seeds100000..100999, 0.25%/1%x30 seeds100000..100029; variants 30 seeds0..29/tier; "
          "weekly t W-FRI, pctile=100*mean(rand<=30seed_med), emp_p=(1+#rand>=med)/(n+1); panel942 ext, 2026-12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1048 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    wk_raw = pd.Series(np.arange(len(dates), dtype=float), index=pd.to_datetime(dates)).resample('W-FRI').last().values
    wk_pairs = [(int(wk_raw[i-1]), int(wk_raw[i])) for i in range(1, len(wk_raw))
                if np.isfinite(wk_raw[i]) and np.isfinite(wk_raw[i-1])]
    wk_prev = np.array([q[0] for q in wk_pairs]); wk_cur = np.array([q[1] for q in wk_pairs])
    def weekly_t_all(eqs):
        le = np.log(np.maximum(eqs, 1e-12)); lw = le[:, wk_cur] - le[:, wk_prev]
        t_self = lw.mean(1)/(lw.std(1, ddof=1)/np.sqrt(lw.shape[1]))
        diff = lw - ew_w.values[None, :]
        t_ew = diff.mean(1)/(diff.std(1, ddof=1)/np.sqrt(diff.shape[1]))
        return lw, t_self, t_ew
    i23 = max(i for i, d in enumerate(ret_dates) if d <= "2023-12-31") + 1
    seg_idx = {"21-23": (0, i23), "24-26": (i23, len(dates)-1)}
    def seg_factors(eqs, nm):
        s, e = seg_idx[nm]; return eqs[:, e]/eqs[:, s]
    def yr_factors(eqs, y):
        m = ret_yrs == y
        return np.prod(1+(eqs[:, 1:]/eqs[:, :-1]-1)[:, m], axis=1)
    # funnel
    gate = p.above[a-1:b]
    maskA0 = p.maskA.copy(); mask5 = maskA0 & (p.Cf >= 5)
    print(f"FUNNEL1048 elig_mean_per_day={p.elig[a-1:b].sum(1).mean():.2f} gate_open_days={int(gate.sum())}/{len(gate)}")
    for name, mask in (("base_p3", maskA0), ("price5", mask5), ("elig_randpool", p.elig)):
        cnt = mask[a-1:b].sum(1); cand = mask[a-1:b]
        print(f"FUNNEL1048 {name} cand_stock_days={int(cand.sum())} mean_per_day={cnt.mean():.2f} "
              f"gateopen_mean_per_day={cnt[gate].mean():.2f} gateopen_days_cand_lt8={int(((cnt<8)&gate).sum())}/{int(gate.sum())} "
              f"distinct_stocks_ever_cand={int((cand.sum(0)>0).sum())} share_of_base_cand={cand.sum()/maskA0[a-1:b].sum():.4f}")
    # variants
    store = {}; ntr_store = {}
    for name, mask in (("base_p3", maskA0), ("price5", mask5)):
        p.maskA = mask
        for cost in COSTS:
            eqs = []; ntr = []
            for sd in range(30):
                eq, tr = run_cold(p, a, b, cost, sd); eqs.append(eq); ntr.append(len(tr))
            eqs = np.array(eqs); store[(name, cost)] = eqs; ntr_store[(name, cost)] = ntr
            tm, t10, t90 = stats(eqs[:, -1])
            print(f"LEG1048 {name} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} ntr_seed0={ntr[0]} ntr_med={np.median(ntr):.1f} "
                  f"ntr_min={min(ntr)} ntr_max={max(ntr)} seeds_term_gt1={int((eqs[:,-1]>1).sum())}/30 seeds_term_ge2={int((eqs[:,-1]>=2).sum())}/30")
        summarize(f"{name} cost=0.500%", store[(name, 0.005)], dates, ret_yrs, ew_w)
        _, ts, te = weekly_t_all(store[(name, 0.005)])
        print(f"T1048 {name} cost=0.500% weekly_t_self_med={np.median(ts):.4f} p10={np.percentile(ts,10):.4f} p90={np.percentile(ts,90):.4f} "
              f"weekly_t_vsEW_med={np.median(te):.4f} p10={np.percentile(te,10):.4f} p90={np.percentile(te,90):.4f} nweeks={len(ew_w)}")
    p.maskA = maskA0
    base05 = store[("base_p3", 0.005)]; p5_05 = store[("price5", 0.005)]
    assert abs(float(np.median(base05[:, -1])) - 1.9978) < 5e-5, np.median(base05[:, -1])
    assert abs(float(np.median(p5_05[:, -1])) - 2.0684) < 5e-5, np.median(p5_05[:, -1])
    # verify vectorized weekly t vs weekly_log on price5 seed0
    lw0 = weekly_log(p5_05[0], dates).values
    _, ts_chk, te_chk = weekly_t_all(p5_05[:1])
    t0 = lw0.mean()/(lw0.std(ddof=1)/np.sqrt(len(lw0)))
    d0 = lw0 - ew_w.values; te0 = d0.mean()/(d0.std(ddof=1)/np.sqrt(len(d0)))
    assert abs(ts_chk[0]-t0) < 1e-9 and abs(te_chk[0]-te0) < 1e-9
    ratio = p5_05[:, -1]/base05[:, -1]
    print(f"ASSERT1048 base_p3_0.5pct_term_med={np.median(base05[:,-1]):.4f} expected1027_1005=1.9978 "
          f"price5_0.5pct_term_med={np.median(p5_05[:,-1]):.4f} expected1027=2.0684 "
          f"price5_p10={np.percentile(p5_05[:,-1],10):.4f} price5_p90={np.percentile(p5_05[:,-1],90):.4f} "
          f"weekly_t_vec_vs_weekly_log_price5seed0 self={ts_chk[0]:.4f}/{t0:.4f} vsEW={te_chk[0]:.4f}/{te0:.4f} nweeks={len(lw0)} match=1")
    print(f"PAIRED1048 price5_vs_base_p3 cost=0.500% term_ratio_med={np.median(ratio):.4f} ratio_p10={np.percentile(ratio,10):.4f} "
          f"ratio_p90={np.percentile(ratio,90):.4f} seeds_price5_gt_base={int((p5_05[:,-1]>base05[:,-1]).sum())}/30")
    # random control (1032 reuse)
    for cost in COSTS:
        n = RAND_N[cost]
        t0 = time.time(); reqs = []; rntr = []
        for k in range(n):
            eq, tr = run_cold(p, a, b, cost, RAND_SEED0+k, rand=True)
            reqs.append(eq); rntr.append(len(tr))
            if k == 0:
                print(f"TIMING1048 cost={cost:.3%} first_random_draw_sec={time.time()-t0:.3f} nrand_planned={n}")
        reqs = np.array(reqs); elapsed = time.time()-t0
        print(f"TIMING1048 cost={cost:.3%} nrand_done={n} random_loop_sec={elapsed:.1f} sec_per_draw={elapsed/n:.3f}")
        print(f"NTR1048 cost={cost:.3%} price5_ntr_med={np.median(ntr_store[('price5',cost)]):.1f} base_ntr_med={np.median(ntr_store[('base_p3',cost)]):.1f} "
              f"rand_ntr_med={np.median(rntr):.1f} rand_ntr_p10={np.percentile(rntr,10):.1f} rand_ntr_p90={np.percentile(rntr,90):.1f} "
              f"rand_ntr_min={min(rntr)} rand_ntr_max={max(rntr)}")
        p5 = store[("price5", cost)]; base = store[("base_p3", cost)]
        _, c_tself, c_tew = weekly_t_all(p5); _, r_tself, r_tew = weekly_t_all(reqs)
        c_mdd = np.array([mdd(e) for e in p5]); r_mdd = np.array([mdd(e) for e in reqs])
        tag = f"cost{cost:.3%}"
        qline(f"{tag} term", reqs[:, -1], float(np.median(p5[:, -1])))
        qline(f"{tag} term_base_for_ref", reqs[:, -1], float(np.median(base[:, -1])), label="base")
        seed_pct = np.array([100.0*np.mean(reqs[:, -1] <= x) for x in p5[:, -1]])
        print(f"SEEDPCT1048 {tag} price5_30seeds_term_pctile_in_rand med={np.median(seed_pct):.2f} p10={np.percentile(seed_pct,10):.2f} "
              f"p90={np.percentile(seed_pct,90):.2f} min={seed_pct.min():.2f} max={seed_pct.max():.2f} "
              f"price5_term_p10={np.percentile(p5[:,-1],10):.4f} price5_term_p90={np.percentile(p5[:,-1],90):.4f}")
        qline(f"{tag} weekly_t_self", r_tself, float(np.median(c_tself)))
        qline(f"{tag} weekly_t_vsEW", r_tew, float(np.median(c_tew)))
        print(f"COLDT1048 {tag} price5_weekly_t_self_med={np.median(c_tself):.4f} p10={np.percentile(c_tself,10):.4f} p90={np.percentile(c_tself,90):.4f} "
              f"price5_weekly_t_vsEW_med={np.median(c_tew):.4f} p10={np.percentile(c_tew,10):.4f} p90={np.percentile(c_tew,90):.4f} nweeks={len(ew_w)}")
        for nm in ("21-23", "24-26"):
            qline(f"{tag} seg{nm}", seg_factors(reqs, nm), float(np.median(seg_factors(p5, nm))))
        qline(f"{tag} mdd", r_mdd, float(np.median(c_mdd)))
        if cost == 0.005:
            summarize("rand_elig1000 cost=0.500%", reqs, dates, ret_yrs, ew_w)
            for y in range(2021, 2027):
                qline(f"{tag} yr{y}", yr_factors(reqs, y), float(np.median(yr_factors(p5, y))))
                qline(f"{tag} yr{y}_base_for_ref", yr_factors(reqs, y), float(np.median(yr_factors(base, y))), label="base")
            for nm in ("21-23", "24-26"):
                qline(f"{tag} seg{nm}_base_for_ref", seg_factors(reqs, nm), float(np.median(seg_factors(base, nm))), label="base")
            both = int(np.sum((reqs[:, -1] >= np.median(p5[:, -1])) & (r_tself >= np.median(c_tself))))
            print(f"JOINT1048 cost=0.500% rand_term_and_tself_both_ge_price5med={both}/{n} "
                  f"rand_term_ge={int(np.sum(reqs[:,-1]>=np.median(p5[:,-1])))}/{n} "
                  f"rand_tself_ge={int(np.sum(r_tself>=np.median(c_tself)))}/{n} "
                  f"rand_vsEWt_ge={int(np.sum(r_tew>=np.median(c_tew)))}/{n}")
    print(f"TOTAL1048 wall_sec={time.time()-t_start:.1f}")
    print("TRIALS1048 trials=1 declared control design on 1 pre-existing neighbourhood cell (price5 from 1027 6-config scan, highest cell) "
          "+ baseline replication; 0 new strategy parameters searched in this item, 0 selection; cumulative neighbourhood trials incl 1027 = 6 configs, "
          "hist ~15000 param sets selection bias unchanged; random draws 0.5%x1000 + 0.25%/1%x30 declared; engine981, panel942 ext; "
          "random-control percentile is NOT a pass-line claim and does NOT constitute parameter selection")
    print("NOTE1048 random pool elig price>=3 includes 3<=Cf<5 stocks price5 excludes (1032 reuse, pool mismatch) - percentile mixes maskA+price-floor, "
          "Cf>=5-matched random unverified/not run; random fills more slots/trades than price5 (NTR1048, more friction + more exposure, net direction unverified); "
          "price5 median is median of 30 seeds (seed noise), SEEDPCT1048 per-seed spread; weekly t overlapping 10d holds autocorrelated, t overstated vs iid (same both sides); "
          "medians do not multiply (segment/year medians product != terminal median); rolling 24m median-curve pseudo-OOS, true OOS unverified; "
          "2026-12-09..11 isST placeholder unverified (942); dividend adjustment unverified; slippage beyond fixed cost unverified; "
          "delisted final-crash completeness unverified; Dec2026 partial to 12-11. Paper only, no orders.")
    print("DONE1048")

if __name__ == "__main__":
    main()
