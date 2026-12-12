#!/usr/bin/env python3
"""1052 W4-leg random control: same-structure random 1000 draws (0.5% main tier),
terminal/weekly-t percentile of W4 30-seed median; descriptive only, trials=1.
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen legs,
zero new parameters); cold/panic/combo only for P2 fixed table (1005/1050 format).
Random definition (981 run_w4(rand=True), declared verbatim): SAME signal days
(by[t] non-empty: >=1 stock with prior-day limit-up, no LU t-2, main, valid[t-1],
PIT non-ST[t-1], Cf[t-1]>=3, rp60[t-1]<=0.5, open ratio in [0.96,0.97]), SAME single
ticket (one pick, no new entry while holding / on exit day), SAME entry at t open,
SAME exit next close (deferred while C invalid or R<=-9.5%), SAME 1wan 100-share lot
fraction f, SAME cost tier, SAME window; only the pick changes: deterministic uniform
among that day's W4 signals lst=by[t] (seed-dependent, 30 seeds, median reported) vs
random uniform from pool=main&valid[t-1]&~PIT-ST[t-1]&Cf[t-1]>=3&finite O[t]>0.
Asymmetries declared: random pool has NO prior-LU / no-LU-t-2 / rp60<=0.5 / open-band
[0.96,0.97] requirement (pool ~thousands vs det lst ~1-2/day); eligibility at t-1
same as det signal day, entry open t same; trade count/exposure NOT forced equal
(deferred exits shift which signal days are taken; reported). W4 is NOT deterministic:
headline value = median of 30 det seeds; its percentile in 1000 single random draws
mixes seed-pick noise (median shrinks it) with random-draw noise - per-seed
percentiles (SEEDPCT1052) reported alongside, like 1032 cold.
Draw counts: 1000 draws EACH tier 0.25%/0.5%/1% (seeds 100000..100999, paired).
Weekly t: W-FRI log-return t=mean/(sd/sqrt(nweeks)) per curve (959), plus vs-EW diff t.
Percentile = 100*mean(rand<=w4_med); empirical one-sided p=(1+#(rand>=w4_med))/(n+1).
Panel 942 ext to 2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN,
unverified). Window 2021-01-04..2026-12-11. Offline, local npz only. Paper only."""
import os, hashlib, warnings, importlib.util, time
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
RAND_N = {0.0025: 1000, 0.005: 1000, 0.01: 1000}
RAND_SEED0 = 100000
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def pct_rank(rand, x):
    rand = np.asarray(rand, float)
    return 100.0*float(np.mean(rand <= x)), float((1+np.sum(rand >= x))/(len(rand)+1)), int(np.sum(rand >= x))

def qline(name, rand, det):
    rand = np.asarray(rand, float); pr, p, nge = pct_rank(rand, det)
    print(f"RAND1052 {name} nrand={len(rand)} rand_med={np.median(rand):.4f} rand_p10={np.percentile(rand,10):.4f} "
          f"rand_p90={np.percentile(rand,90):.4f} rand_p5={np.percentile(rand,5):.4f} rand_p95={np.percentile(rand,95):.4f} "
          f"rand_p99={np.percentile(rand,99):.4f} rand_mean={np.mean(rand):.4f} rand_min={rand.min():.4f} rand_max={rand.max():.4f} "
          f"w4_med={det:.4f} w4med_pctile_in_rand={pr:.2f} emp_p_ge={p:.4f} n_rand_ge_w4med={nge}/{len(rand)} "
          f"w4med_over_rand_med={det/np.median(rand):.4f}")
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
    print("CONV1052 W4 frozen (981/945: prior LU & no LU t-2, main, valid[t-1], PIT non-ST[t-1], Cf[t-1]>=3, rp60[t-1]<=0.5, "
          "open ratio[0.96,0.97], single ticket, t open buy, next-close sell LD/invalid defer, 1wan lot f); "
          "det pick=uniform among by[t] signals, 30 seeds median headline; "
          "random control run_w4(rand=True): same signal days/single-ticket/entry-open/exit/lot/cost/window, "
          "pool=main&valid[t-1]&~PIT-ST[t-1]&Cf[t-1]>=3&finite O[t]>0 uniform 1 pick; "
          "asymmetries: rand pool NO prior-LU/no-LU-t-2/rp60/open-band requirement, pool thousands vs det ~1-2/day, "
          "trade count/exposure not forced equal (deferred exits shift taken signal days, reported); "
          "draws 1000 EACH tier 0.25/0.5/1% seeds100000..100999 paired (timing TIMING1052); "
          "weekly t W-FRI log rets mean/(sd/sqrt(n)), vsEW=weekly log-diff t (959); "
          "pctile=100*mean(rand<=w4_30seed_med), emp_p=(1+#rand>=w4med)/(n+1), per-seed pctiles SEEDPCT1052; "
          "panel 942 ext, 2026-12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1052 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    wk_raw = pd.Series(np.arange(len(dates), dtype=float), index=pd.to_datetime(dates)).resample('W-FRI').last().values
    wk_pairs = [(int(wk_raw[i-1]), int(wk_raw[i])) for i in range(1, len(wk_raw))
                if np.isfinite(wk_raw[i]) and np.isfinite(wk_raw[i-1])]
    wk_prev = np.array([q[0] for q in wk_pairs]); wk_cur = np.array([q[1] for q in wk_pairs])
    def weekly_t_all(eqs):
        le = np.log(np.maximum(eqs, 1e-12))
        lw = le[:, wk_cur] - le[:, wk_prev]
        t_self = lw.mean(1)/(lw.std(1, ddof=1)/np.sqrt(lw.shape[1]))
        diff = lw - ew_w.values[None, :]
        t_ew = diff.mean(1)/(diff.std(1, ddof=1)/np.sqrt(diff.shape[1]))
        return lw, t_self, t_ew
    i23 = max(i for i, d in enumerate(ret_dates) if d <= "2023-12-31") + 1
    seg_idx = {"21-23": (0, i23), "24-26": (i23, len(dates)-1)}
    def seg_factors(eqs, nm):
        s, e = seg_idx[nm]; return eqs[:, e]/eqs[:, s]
    # pool sizes on signal days: det lst vs rand pool
    det_n = np.array([len(by[t]) for t in sorted(by)], float)
    rand_n = np.array([int((p.main & p.valid[t-1] & ~p.ISST[t-1] & (p.Cf[t-1] >= 3)
                            & np.isfinite(p.O[t]) & (p.O[t] > 0)).sum()) for t in sorted(by)], float)
    print(f"POOL1052 signal_days={len(by)} det_lst_med={np.median(det_n):.1f} det_lst_p10={np.percentile(det_n,10):.1f} det_lst_p90={np.percentile(det_n,90):.1f} det_lst_max={int(det_n.max())} "
          f"rand_pool_med={np.median(rand_n):.1f} rand_p10={np.percentile(rand_n,10):.1f} rand_p90={np.percentile(rand_n,90):.1f}")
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
            print(f"LEG1052 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1052 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    w405 = store[0.005][0]["w4"]
    assert abs(float(np.median(w405[:, -1])) - 3.4146) < 5e-5, np.median(w405[:, -1])
    lw0 = weekly_log(w405[0], dates).values
    _, ts_chk, te_chk = weekly_t_all(w405[:1])
    t0 = lw0.mean()/(lw0.std(ddof=1)/np.sqrt(len(lw0)))
    d0 = lw0 - ew_w.values; te0 = d0.mean()/(d0.std(ddof=1)/np.sqrt(len(d0)))
    assert abs(ts_chk[0]-t0) < 1e-9 and abs(te_chk[0]-te0) < 1e-9
    print(f"ASSERT1052 w4_0.5pct_term_med30={np.median(w405[:,-1]):.4f} expected1050=3.4146 weekly_t_vectorized_vs_weekly_log_seed0 self={ts_chk[0]:.4f}/{t0:.4f} vsEW={te_chk[0]:.4f}/{te0:.4f} nweeks={len(lw0)} "
          f"seg21-23_med={np.median(seg_factors(w405,'21-23')):.4f} seg24-26_med={np.median(seg_factors(w405,'24-26')):.4f} ntr_seed0={len(store[0.005][2]['w4'][0])}")
    def exposure(trades_list):
        # trades: (en,x,i,r,capb,f,px); invested days=sum(x-en capped), mean hold, mean f, gross mean/med
        out = []
        for tr in trades_list:
            inv = sum(max(0, min(x, b) - en) for en, x, *_ in tr)
            out.append((len(tr), inv/(b-a+1),
                        float(np.mean([x-en for en, x, *_ in tr])) if tr else 0.0,
                        float(np.mean([t[5] for t in tr])) if tr else 0.0,
                        float(np.mean([t[3] for t in tr])) if tr else 0.0,
                        float(np.median([t[3] for t in tr])) if tr else 0.0))
        return np.array(out, float)
    def trade_chars(trades_list):
        # pooled over all trades in list: open ratio, prior-LU share, rp60<=0.5 share, band share
        ops, lu, rp = [], [], []
        for tr in trades_list:
            for en, x, i, r, capb, f, px in tr:
                ops.append(px/p.Cf[en-1, i]); lu.append(bool(p.LU[en-1, i]))
                rp.append(bool(np.isfinite(p.rp60[en-1, i]) and p.rp60[en-1, i] <= 0.5))
        ops = np.array(ops); lu = np.array(lu); rp = np.array(rp)
        return ops, lu, rp
    for cost in COSTS:
        n = RAND_N[cost]; w4 = store[cost][0]["w4"]; det_med = float(np.median(w4[:, -1]))
        t0 = time.time(); reqs = []; rtr = []
        for k in range(n):
            eq, tr = run_w4(p, a, b, cost, RAND_SEED0+k, by, rand=True)
            reqs.append(eq); rtr.append(tr)
            if k == 0:
                print(f"TIMING1052 cost={cost:.3%} first_random_draw_sec={time.time()-t0:.3f} nrand_planned={n}")
        reqs = np.array(reqs); elapsed = time.time()-t0
        print(f"TIMING1052 cost={cost:.3%} nrand_done={n} random_loop_sec={elapsed:.1f} sec_per_draw={elapsed/n:.3f}")
        dexp = exposure(store[cost][2]["w4"]); rexp = exposure(rtr)
        print(f"NTR1052 cost={cost:.3%} w4_ntr_med={np.median(dexp[:,0]):.1f} w4_ntr_min={int(dexp[:,0].min())} w4_ntr_max={int(dexp[:,0].max())} "
              f"w4_invested_frac_med={np.median(dexp[:,1]):.4f} w4_mean_hold_med={np.median(dexp[:,2]):.2f} w4_mean_f_med={np.median(dexp[:,3]):.4f} "
              f"w4_gross_mean_med={np.median(dexp[:,4]):.4f} w4_gross_med_med={np.median(dexp[:,5]):.4f} "
              f"rand_ntr_med={np.median(rexp[:,0]):.1f} rand_ntr_p10={np.percentile(rexp[:,0],10):.1f} rand_ntr_p90={np.percentile(rexp[:,0],90):.1f} rand_ntr_min={int(rexp[:,0].min())} rand_ntr_max={int(rexp[:,0].max())} "
              f"rand_invested_frac_med={np.median(rexp[:,1]):.4f} rand_invested_p10={np.percentile(rexp[:,1],10):.4f} rand_invested_p90={np.percentile(rexp[:,1],90):.4f} "
              f"rand_mean_hold_med={np.median(rexp[:,2]):.2f} rand_mean_f_med={np.median(rexp[:,3]):.4f} "
              f"rand_gross_mean_med={np.median(rexp[:,4]):.4f} rand_gross_med_med={np.median(rexp[:,5]):.4f}")
        if cost == 0.005:
            for nm, tl in (("w4_det30", store[cost][2]["w4"]), ("rand1000", rtr)):
                ops, lu, rp = trade_chars(tl)
                print(f"CHAR1052 {nm} ntrades_pooled={len(ops)} open_ratio_med={np.median(ops):.4f} open_p10={np.percentile(ops,10):.4f} open_p90={np.percentile(ops,90):.4f} "
                      f"band_0.96_0.97_share={np.mean((ops>=0.96)&(ops<=0.97)):.4f} priorLU_share={np.mean(lu):.4f} rp60_le0.5_share={np.mean(rp):.4f}")
        _, d_tself, d_tew = weekly_t_all(w4); _, r_tself, r_tew = weekly_t_all(reqs)
        d_mdd = np.array([mdd(e) for e in w4]); r_mdd = np.array([mdd(e) for e in reqs])
        tag = f"cost{cost:.3%}"
        qline(f"{tag} term", reqs[:, -1], det_med)
        seed_pct = np.array([pct_rank(reqs[:, -1], v)[0] for v in w4[:, -1]])
        print(f"SEEDPCT1052 {tag} w4_30seeds_term_pctile_in_rand med={np.median(seed_pct):.2f} p10={np.percentile(seed_pct,10):.2f} p90={np.percentile(seed_pct,90):.2f} "
              f"min={seed_pct.min():.2f} max={seed_pct.max():.2f} w4_term_p10={np.percentile(w4[:,-1],10):.4f} w4_term_p90={np.percentile(w4[:,-1],90):.4f}")
        qline(f"{tag} weekly_t_self", r_tself, float(np.median(d_tself)))
        seed_pct_t = np.array([pct_rank(r_tself, v)[0] for v in d_tself])
        print(f"SEEDPCT1052 {tag} w4_30seeds_weekly_t_self_pctile_in_rand med={np.median(seed_pct_t):.2f} p10={np.percentile(seed_pct_t,10):.2f} p90={np.percentile(seed_pct_t,90):.2f} "
              f"min={seed_pct_t.min():.2f} max={seed_pct_t.max():.2f}")
        qline(f"{tag} weekly_t_vsEW", r_tew, float(np.median(d_tew)))
        print(f"W4T1052 {tag} w4_weekly_t_self_med={np.median(d_tself):.4f} p10={np.percentile(d_tself,10):.4f} p90={np.percentile(d_tself,90):.4f} "
              f"w4_weekly_t_vsEW_med={np.median(d_tew):.4f} p10={np.percentile(d_tew,10):.4f} p90={np.percentile(d_tew,90):.4f} nweeks={len(ew_w)} w4_mdd_med={np.median(d_mdd):.4f}")
        for nm in ("21-23", "24-26"):
            qline(f"{tag} seg{nm}", seg_factors(reqs, nm), float(np.median(seg_factors(w4, nm))))
        qline(f"{tag} mdd", r_mdd, float(np.median(d_mdd)))
        if cost == 0.005:
            for y in range(2021, 2027):
                m = ret_yrs == y
                cf = np.prod(1+(w4[:, 1:]/w4[:, :-1]-1)[:, m], axis=1)
                rf = np.prod(1+(reqs[:, 1:]/reqs[:, :-1]-1)[:, m], axis=1)
                qline(f"{tag} yr{y}", rf, float(np.median(cf)))
            both = int(np.sum((reqs[:, -1] >= det_med) & (r_tself >= np.median(d_tself))))
            print(f"JOINT1052 cost=0.500% rand_term_and_tself_both_ge_w4med={both}/{n} rand_term_ge={int(np.sum(reqs[:,-1]>=det_med))}/{n} "
                  f"rand_tself_ge={int(np.sum(r_tself>=np.median(d_tself)))}/{n} rand_vsEWt_ge={int(np.sum(r_tew>=np.median(d_tew)))}/{n}")
    print(f"TOTAL1052 wall_sec={time.time()-t_start:.1f}")
    print("TRIALS1052 trials=1; one declared random-control design (same signal days/single-ticket/open-entry/next-close/cost, uniform pool picks), "
          "0 new strategy parameters, 0 search; draw counts 1000 EACH tier 0.25/0.5/1% (0.5% main, side tiers same count, timing declared); "
          "W4/cold/panic/combo inherited 981/945/949/955, panel 942 ext; hist ~15000 param sets selection bias unchanged - "
          "random-control significance is NOT a pass-line claim")
    print("NOTE1052 random pool has NO prior-LU/no-LU-t-2/rp60/open-band requirement vs det signals - pool asymmetry declared (POOL1052/CHAR1052), "
          "control matches signal days/single-ticket/entry/exit/lot/cost, not pool definition/trade count/exposure (NTR1052); "
          "W4 headline is median of 30 det seeds (seed-pick noise only), its percentile vs 1000 single random curves mixes both noise layers, "
          "SEEDPCT1052 shows per-seed spread; weekly t uses 1-day holds + long cash stretches -> weekly log rets zero-inflated, "
          "t overstated vs iid (same for W4 and random); 2026-12-09..11 isST placeholder unverified (942); "
          "dividend adjustment unverified; slippage beyond fixed cost unverified; delisted final-crash completeness unverified; "
          "W4 auction-band fill unverified; pseudo-OOS. Paper only, no orders.")
    print("DONE1052")

if __name__ == "__main__":
    main()
