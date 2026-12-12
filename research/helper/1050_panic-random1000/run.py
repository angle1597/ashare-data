#!/usr/bin/env python3
"""1050 panic-leg random control: same-structure random 1000 draws (0.5% main tier),
terminal/weekly-t percentile of deterministic panic curve; descriptive only, trials=1.
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen legs,
zero new parameters); cold/W4/combo only for P2 fixed table (1005 format).
Random definition (981 run_panic(rand=True), declared verbatim): SAME trigger
(main-board limit-down count nDN[t-1]>=50), SAME 3 slots, SAME entry at t close
(day after panic day), SAME hold10 close exit (deferred while invalid or R<=-9.5%),
SAME cost tier, SAME window; only the pick changes: deterministic top free-slot count
by score qr(r20)+qr(vr) over U[t-1]=main&valid&~PIT-ST&Cf>=3&finite r20/vr, filtered
finite C[t]&R[t]<9.5%&not held, vs random uniform w/o replacement from pool[t]=
main&valid[t]&~PIT-ST[t]&Cf[t]>=3&R[t]<9.5% excl held. Asymmetries declared: random
pool uses t-day eligibility (det ranking uses t-1), no r20/vr-finiteness requirement,
pool much larger; slot count matched, trade count/exposure NOT forced equal (reported).
Draw counts (timing-measured ~0.054s/draw, declared): 1000 draws EACH tier
0.25%/0.5%/1% (seeds 100000..100999, paired across tiers); panic deterministic 1 run/tier.
Weekly t: W-FRI log-return t=mean/(sd/sqrt(nweeks)) per curve (959), plus vs-EW diff t.
Percentile of deterministic panic value in random dist = 100*mean(rand<=panic);
empirical one-sided p=(1+#(rand>=panic))/(nrand+1). Segment factor=eq ratio over segment.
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
    print(f"RAND1050 {name} nrand={len(rand)} rand_med={np.median(rand):.4f} rand_p10={np.percentile(rand,10):.4f} "
          f"rand_p90={np.percentile(rand,90):.4f} rand_p5={np.percentile(rand,5):.4f} rand_p95={np.percentile(rand,95):.4f} "
          f"rand_p99={np.percentile(rand,99):.4f} rand_mean={np.mean(rand):.4f} rand_min={rand.min():.4f} rand_max={rand.max():.4f} "
          f"panic_det={det:.4f} panic_pctile_in_rand={pr:.2f} emp_p_ge={p:.4f} n_rand_ge_panic={nge}/{len(rand)} "
          f"panic_over_rand_med={det/np.median(rand):.4f}")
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
    print("CONV1050 panic frozen (981/945: nDN[t-1]>=50 trigger, 3 slots, t close entry, hold10 close exit invalid/LD defer, "
          "det pick=top free by qr(r20)+qr(vr) on U[t-1]=main&valid&~PIT-ST&Cf>=3&finite r20/vr, entry filter finite C[t]&R[t]<9.5%); "
          "random control run_panic(rand=True): same trigger/3slots/entry/hold10/exit/cost/window, pool[t]=main&valid[t]&~PIT-ST[t]&Cf[t]>=3&R[t]<9.5% excl held, "
          "uniform w/o replacement for free slots; asymmetries: rand eligibility at t (det rank at t-1), no r20/vr finiteness, pool larger, "
          "trade count/exposure not forced equal (reported); draws 1000 EACH tier 0.25/0.5/1% seeds100000..100999 paired (timing TIMING1050), panic det 1 run/tier; "
          "weekly t W-FRI log rets mean/(sd/sqrt(n)), vsEW=weekly log-diff t (959); pctile=100*mean(rand<=panic_det), emp_p=(1+#rand>=panic)/(n+1); "
          "panel 942 ext, 2026-12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1050 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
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
    # trigger-day pool sizes: det U[t-1] (pre entry-filter) vs rand pool[t]
    trig = [t for t in range(a, b) if t-1 >= 0 and p.nDN[t-1] >= 50]
    det_pool = np.array([int((p.main & p.valid[t-1] & ~p.ISST[t-1] & (p.Cf[t-1] >= 3)
                              & np.isfinite(p.r20[t-1]) & np.isfinite(p.vr[t-1])).sum()) for t in trig])
    rand_pool = np.array([int((p.main & p.valid[t] & ~p.ISST[t] & (p.Cf[t] >= 3) & (p.R[t] < 0.095)).sum()) for t in trig])
    print(f"POOL1050 trigger_entry_days={len(trig)} detU_pool_med={np.median(det_pool):.1f} detU_p10={np.percentile(det_pool,10):.1f} detU_p90={np.percentile(det_pool,90):.1f} "
          f"rand_pool_med={np.median(rand_pool):.1f} rand_p10={np.percentile(rand_pool,10):.1f} rand_p90={np.percentile(rand_pool,90):.1f}")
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
            print(f"LEG1050 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1050 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    panic05 = store[0.005][0]["panic"]
    assert abs(float(panic05[0, -1]) - 2.2082) < 5e-5, panic05[0, -1]
    lw0 = weekly_log(panic05[0], dates).values
    _, ts_chk, te_chk = weekly_t_all(panic05[:1])
    t0 = lw0.mean()/(lw0.std(ddof=1)/np.sqrt(len(lw0)))
    d0 = lw0 - ew_w.values; te0 = d0.mean()/(d0.std(ddof=1)/np.sqrt(len(d0)))
    assert abs(ts_chk[0]-t0) < 1e-9 and abs(te_chk[0]-te0) < 1e-9
    print(f"ASSERT1050 panic_0.5pct_term_det={panic05[0,-1]:.4f} expected=2.2082 weekly_t_vectorized_vs_weekly_log self={ts_chk[0]:.4f}/{t0:.4f} vsEW={te_chk[0]:.4f}/{te0:.4f} nweeks={len(lw0)} "
          f"seg21-23={seg_factors(panic05,'21-23')[0]:.4f} seg24-26={seg_factors(panic05,'24-26')[0]:.4f} ntr={len(store[0.005][2]['panic'][0])}")
    def exposure(trades_list):
        # slot-days occupied (entry..exit-1 per trade, capped at window) / (3*ndays); entry days count
        out = []
        for tr in trades_list:
            sd_ = sum(max(0, min(x, b) - en) for en, x, *_ in tr)
            out.append((len(tr), sd_/(3*(b-a+1)), len({en for en, *_ in tr}),
                        float(np.mean([x-en for en, x, *_ in tr])) if tr else 0.0))
        return np.array(out, float)
    for cost in COSTS:
        n = RAND_N[cost]; panic = store[cost][0]["panic"]; det = float(panic[0, -1])
        t0 = time.time(); reqs = []; rtr = []
        for k in range(n):
            eq, tr, _ = run_panic(p, a, b, cost, RAND_SEED0+k, rand=True)
            reqs.append(eq); rtr.append(tr)
            if k == 0:
                print(f"TIMING1050 cost={cost:.3%} first_random_draw_sec={time.time()-t0:.3f} nrand_planned={n}")
        reqs = np.array(reqs); elapsed = time.time()-t0
        print(f"TIMING1050 cost={cost:.3%} nrand_done={n} random_loop_sec={elapsed:.1f} sec_per_draw={elapsed/n:.3f}")
        dexp = exposure(store[cost][2]["panic"])[0]; rexp = exposure(rtr)
        print(f"NTR1050 cost={cost:.3%} panic_det_ntr={int(dexp[0])} det_slotday_exposure={dexp[1]:.4f} det_entry_days={int(dexp[2])} det_mean_hold_days={dexp[3]:.2f} "
              f"rand_ntr_med={np.median(rexp[:,0]):.1f} rand_ntr_p10={np.percentile(rexp[:,0],10):.1f} rand_ntr_p90={np.percentile(rexp[:,0],90):.1f} rand_ntr_min={int(rexp[:,0].min())} rand_ntr_max={int(rexp[:,0].max())} "
              f"rand_exposure_med={np.median(rexp[:,1]):.4f} rand_exposure_p10={np.percentile(rexp[:,1],10):.4f} rand_exposure_p90={np.percentile(rexp[:,1],90):.4f} "
              f"rand_entry_days_med={np.median(rexp[:,2]):.1f} rand_mean_hold_med={np.median(rexp[:,3]):.2f}")
        _, d_tself, d_tew = weekly_t_all(panic); _, r_tself, r_tew = weekly_t_all(reqs)
        d_mdd = float(mdd(panic[0])); r_mdd = np.array([mdd(e) for e in reqs])
        tag = f"cost{cost:.3%}"
        qline(f"{tag} term", reqs[:, -1], det)
        qline(f"{tag} weekly_t_self", r_tself, float(d_tself[0]))
        qline(f"{tag} weekly_t_vsEW", r_tew, float(d_tew[0]))
        print(f"PANICT1050 {tag} panic_weekly_t_self={d_tself[0]:.4f} panic_weekly_t_vsEW={d_tew[0]:.4f} nweeks={len(ew_w)} panic_mdd={d_mdd:.4f}")
        for nm in ("21-23", "24-26"):
            qline(f"{tag} seg{nm}", seg_factors(reqs, nm), float(seg_factors(panic, nm)[0]))
        qline(f"{tag} mdd", r_mdd, d_mdd)
        if cost == 0.005:
            for y in range(2021, 2027):
                m = ret_yrs == y
                cf = np.prod(1+(panic[:, 1:]/panic[:, :-1]-1)[:, m], axis=1)
                rf = np.prod(1+(reqs[:, 1:]/reqs[:, :-1]-1)[:, m], axis=1)
                qline(f"{tag} yr{y}", rf, float(cf[0]))
            both = int(np.sum((reqs[:, -1] >= det) & (r_tself >= d_tself[0])))
            print(f"JOINT1050 cost=0.500% rand_term_and_tself_both_ge_panic={both}/{n} rand_term_ge={int(np.sum(reqs[:,-1]>=det))}/{n} "
                  f"rand_tself_ge={int(np.sum(r_tself>=d_tself[0]))}/{n} rand_vsEWt_ge={int(np.sum(r_tew>=d_tew[0]))}/{n}")
    print(f"TOTAL1050 wall_sec={time.time()-t_start:.1f}")
    print("TRIALS1050 trials=1; one declared random-control design (same trigger/3slots/hold10/cost, uniform pool[t] picks), 0 new strategy parameters, 0 search; "
          "draw counts 1000 EACH tier 0.25/0.5/1% (0.5% main, side tiers same count, timing declared); panic/cold/W4/combo inherited 981/945/949/955, panel 942 ext; "
          "hist ~15000 param sets selection bias unchanged - random-control significance is NOT a pass-line claim")
    print("NOTE1050 random pool[t] eligibility uses t-day valid/ST/price and no r20/vr finiteness vs det ranking on U[t-1] - pool asymmetry declared, "
          "control matches trigger/slots/hold/cost, not pool definition/trade count/exposure (NTR1050); panic det is a single deterministic curve (no seed noise), "
          "its percentile mixes selection bias (panic rule/score chosen knowing 2021-2026); weekly t uses overlapping 10d holds and long cash stretches -> "
          "weekly log rets autocorrelated/zero-inflated, t overstated vs iid (same for panic and random); "
          "2026-12-09..11 isST placeholder unverified (942); dividend adjustment unverified; slippage beyond fixed cost unverified; delisted final-crash completeness unverified; "
          "pseudo-OOS. Paper only, no orders.")
    print("DONE1050")

if __name__ == "__main__":
    main()
