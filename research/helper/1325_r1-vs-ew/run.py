#!/usr/bin/env python3
"""1325 R1 pool-split vs equal-weight benchmark, same window / same cost tiers
(paper only, no orders).

R1 definition: HELPER_TODO item 9 / item 104 text is vague ("pool = >=6 limit-ups
in prior 40d; buy small only if it keeps rising 1-3d after pooling, exit on
break"). The frozen tradable implementation is the prereg-43 / item-09-report
main cell S9A, reused verbatim in 439/777/850/935 (no new split rule invented):
  Friday close pool S9: main-board, C[t] finite & >=3, non-ST at t (PIT),
    R[t]<9.5%, limit-ups in prior 40d >=6 (ST thr 4.8% / else 9.5%),
    20d return >=0, C[t+10] finite (frozen buyable def, incl. its lookahead);
  split: t+1 limit-up (R>=9.5%, ST>=4.8%) -> buy t+2 open
    (open vs t+1 close in (-9.5%,+9.5%), 100-share lot, 10k single ticket);
  sell en+5 close (missing / limit-down close deferred <=60d, capped at panel end).
  Basket: 30 seeds (0..29), single-ticket rotation, free=ex+1. Entries: Fridays
  t>=250 and t+20<T (frozen), so on the extended panel last pool Friday is
  2026-11-13 and the book is cash thereafter to 2026-12-11.
Controls, same window 2021-01-04..2026-12-11, same roundtrip cost tiers
0.25/0.5/1% for every tradable leg:
  - main-board equal weight (Panel mret: daily-rebalanced, main & traded &
    |R|<=25%, gross index-like; no turnover model exists, so cost cannot be
    charged per rebalance -- reported gross plus a one-roundtrip-cost
    sensitivity term*(1-cost), labelled as such, NOT same-turnover);
  - cold maskA baseline via helper981 run_cold (8 slots hold10 lag1 close,
    gate above[t-1]); 0.5% terminal median must reproduce ~1.9978;
  - same-pool random (S9 pool, no t+1 filter, seeds 1000..1029, same entry/exit);
  - cold random-elig control at 0.5% only (run_cold rand=True).
Weekly t: (i) curve weekly log returns (W-FRI) self t and diff-vs-EW t,
median across 30 seeds; R1 curve is cash-flat 2021-01..2021-10 (no pool yet),
which dilutes its curve t -- so (ii) event-layer weekly t also reported:
per pool-Friday mean net r_entry, and excess vs EW compounded over en..ex
(anchor en-1 close, includes overnight gap vs t+2 open entry; 850 caliber).
Segments/yearly: daily-return grouping of each equity curve, median across seeds.
Panel/engine: ~/workspace/helper981/run.py Panel/run_cold/weekly_log;
data ~/workspace/helper942/*_v3_ext.npz to 2026-12-11
(2026-12-09..11 isST placeholder False / amount NaN, unverified).
Trials: 0 new parameters, 1 frozen rule x 3 costs + controls. Offline, local npz.
"""
import os, hashlib, math, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from datetime import datetime
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, mdd, stats, weekly_log = h.Panel, h.run_cold, h.mdd, h.stats, h.weekly_log

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def tstat(a):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    if len(a) < 2 or a.std(ddof=1) == 0: return len(a), float('nan'), float('nan')
    return len(a), float(a.mean()), float(a.mean() / (a.std(ddof=1) / math.sqrt(len(a))))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1325 R1=S9A frozen (Fri pool LU40>=6 & r20>=0 & nonST & px>=3 & R<9.5%; "
          "t+1 LU split; t+2 open buy lot100 10k; en+5 close sell defer; 30 seeds single-ticket); "
          "EW=Panel mret gross + one-roundtrip sensitivity (no turnover model, not same-turnover); "
          "cold=maskA run_cold; random=same-pool no-t1-filter seeds1000-1029; costs 0.25/0.5/1% "
          "roundtrip all tradable legs; weekly t curve-log (R1 cash-flat pre-2021-10 dilutes) + "
          "event-layer weekly; seg/yearly=daily-ret grouping median seeds")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    ew_rets = ew[1:] / ew[:-1] - 1
    ew_seg = {nm: float(np.prod(1 + ew_rets[m])) for nm, m in
              (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
    ew_yr = {y: float(np.prod(1 + ew_rets[ret_yrs == y])) for y in range(2021, 2027)}
    _, ew_wmu, ew_wt = tstat(ew_w.values)
    print(f"EW1325 term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={ew_seg['21-23']:.4f} "
          f"seg24-26={ew_seg['24-26']:.4f} " + " ".join(f"yr{y}={ew_yr[y]:.4f}" for y in ew_yr)
          + f" weekly_t_self={ew_wt:.2f} weekly_mean_log={ew_wmu:.4f} nweeks={len(ew_w)} "
          + " ".join(f"term_net1rt@{c:.3%}={ew[-1]*(1-c):.4f}" for c in (0.0025, 0.005, 0.01)))

    # ---- R1 S9A candidate build (935 logic on extended panel) ----
    C, O, Cf, R, isST = p.C, p.O, p.Cf, p.R, p.ISST
    T, N = C.shape
    yrs = np.array([int(x[:4]) for x in p.days])
    fri = [t for t, x in enumerate(p.days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4]
    entries = [t for t in fri if t >= 250 and t + 20 < T]
    ent = np.array(entries); W = len(entries)
    print(f"R1ENTRIES W={W} {p.days[entries[0]]}..{p.days[entries[-1]]}")
    lu40 = np.zeros((W, N), dtype=np.int32); ret20 = np.full((W, N), np.nan)
    buyable = np.zeros((W, N), bool)
    for w, f in enumerate(entries):
        thr = np.where(isST[f-40:f], 0.048, 0.095)
        lu40[w] = (R[f-40:f] >= thr).sum(axis=0); ret20[w] = Cf[f] / Cf[f-20] - 1
        buyable[w] = np.isfinite(C[f]) & np.isfinite(C[f+10]) & (C[f] >= 3) & (~isST[f])
    BASE = buyable & (R[ent] < 0.095)
    S9 = BASE & (lu40 >= 6) & np.isfinite(ret20) & (ret20 >= 0)
    t1_lu = R[ent+1] >= np.where(isST[ent+1], 0.048, 0.095)
    ret10 = Cf[ent+10, :] / Cf[ent, :] - 1
    for nm, sel in (('BASE', BASE), ('S9', S9), ('S9-LU', S9 & np.isfinite(C[ent+1]) & t1_lu)):
        print(f"POOL1325 {nm} n={int(sel.sum())} hit10={int((ret10[sel] >= 0.5).sum())} "
              f"(935 v2-panel anchor BASE 687993/1519 S9 7923/97 S9-LU 717/40; ext panel adds "
              f"pool Fridays to {p.days[entries[-1]]}, counts expected >= anchor)")
    jdx = np.arange(N)
    def defer_close(ex):
        ex = ex.copy()
        for _ in range(60):
            bad = (~np.isfinite(C[ex, jdx])) | (R[ex, jdx] <= -0.095)
            if not bad.any(): break
            ex = np.where(bad, np.minimum(ex + 1, T - 1), ex)
        return ex, np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
    def build(pool, t1_filter):
        cand = {}; fun = dict(sig=0, noopen=0, limdown=0, limup=0, lot0=0, exitvoid=0)
        for w, t in enumerate(entries):
            en = t + 2
            sig = np.where(pool[w] & np.isfinite(C[t+1]) & t1_lu[w])[0] if t1_filter \
                else np.where(pool[w])[0]
            fun['sig'] += len(sig); lst = []
            if len(sig):
                o = O[en]; rel = o / C[t+1] - 1
                entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
                ex, ok = defer_close(np.full(N, en + 5, dtype=np.int32)); ok &= entry_ok
                if t1_filter:
                    fun['noopen'] += int(np.sum(~np.isfinite(o[sig])))
                    fun['limdown'] += int(np.sum(np.isfinite(o[sig]) & (rel[sig] <= -0.095)))
                    fun['limup'] += int(np.sum(np.isfinite(o[sig]) & (rel[sig] >= 0.095)))
                    fun['exitvoid'] += int(np.sum(entry_ok[sig] & ~ok[sig]))
                for i in sig:
                    if not ok[i]: continue
                    ep = O[en, i]; sh = int(10_000 // (ep * 100)) * 100
                    if sh <= 0:
                        if t1_filter: fun['lot0'] += 1
                        continue
                    lst.append(dict(en=en, ex=int(ex[i]), i=int(i), f=float(sh * ep / 10_000),
                                    r_entry=float(C[ex[i], i] / ep - 1),
                                    yr=int(yrs[t]), fri=t))
            cand[t] = lst
        return cand, fun
    def run_basket(cand, seed, cost):
        rng = np.random.default_rng(seed); taken = []; free = entries[0]
        for t in entries:
            if t + 2 < free or t + 2 > b: continue
            c = cand.get(t, [])
            if not c: continue
            tr = dict(c[int(rng.integers(len(c)))]); assert tr['ex'] > tr['en']
            taken.append(tr); free = tr['ex'] + 1
        eq = np.ones(b - a + 1); cap = 1.0; ti = 0; cur = None
        for tt in range(a, b + 1):
            while ti < len(taken) and taken[ti]['en'] == tt:
                cur = (taken[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt <= z['ex']:
                    ep = O[z['en'], z['i']]
                    eq[tt-a] = base * (1 - z['f'] + z['f'] * Cf[tt, z['i']] / ep)
                    if tt == z['ex']:
                        cap = base * (1 + z['f'] * (z['r_entry'] - cost)); eq[tt-a] = cap; cur = None
                else:
                    cur = None; eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        return eq, taken
    main_cand, fun = build(S9, True); ctrl_cand, _ = build(S9, False)
    ev = [tr for v in main_cand.values() for tr in v]
    weeks = sorted({tr['fri'] for tr in ev})
    print(f"FUNNEL1325 signals={fun['sig']} buyable_events={len(ev)} indep_weeks={len(weeks)} "
          f"skip noopen={fun['noopen']} limdown={fun['limdown']} limup={fun['limup']} "
          f"lot0={fun['lot0']} exitvoid={fun['exitvoid']} "
          f"skip_rate={(fun['sig']-len(ev))/fun['sig']:.4f} "
          f"entry {p.days[min(t['en'] for t in ev)]}..{p.days[max(t['en'] for t in ev)]} "
          f"hold_ex-en min={min(t['ex']-t['en'] for t in ev)} max={max(t['ex']-t['en'] for t in ev)} "
          f"ctrl_candidates={sum(len(v) for v in ctrl_cand.values())}")

    def summarize(tag, eqs, ntrs, cost):
        eqs = np.array(eqs)
        tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
        rets = eqs[:, 1:] / eqs[:, :-1] - 1
        seg = {nm: float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
               for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
        yr = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))]))
              for y in range(2021, 2027)}
        ts, te = [], []
        for k in range(len(eqs)):
            lw = weekly_log(eqs[k], dates)
            ts.append(tstat(lw.values)[2])
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            te.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
        print(f"{tag} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yr[y]:.4f}" for y in yr)
              + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
                f"vsEW_t_p10={np.percentile(te,10):.2f} vsEW_t_p90={np.percentile(te,90):.2f} "
                f"ntr_med={np.median(ntrs):.1f}")
        return eqs

    for cost in (0.0025, 0.005, 0.01):
        eqs, ntrs = [], []
        for sd in range(30):
            eq, taken = run_basket(main_cand, sd, cost); eqs.append(eq); ntrs.append(len(taken))
        summarize("R1_1325", eqs, ntrs, cost)
        eqs, ntrs = [], []
        for sd in range(30):
            eq, taken = run_basket(ctrl_cand, 1000 + sd, cost); eqs.append(eq); ntrs.append(len(taken))
        summarize("RANDPOOL1325", eqs, ntrs, cost)
        eqs, ntrs, wins = [], [], []
        for sd in range(30):
            eq, tr = run_cold(p, a, b, cost, sd); eqs.append(eq); ntrs.append(len(tr))
            wins += [r - cost > 0 for (_, _, _, r, _) in tr]
        summarize("COLD1325", eqs, ntrs, cost)
        print(f"COLD1325 cost={cost:.3%} winrate_pooled={np.mean(wins):.4f} ntr_pooled={len(wins)}"
              + (f" BASELINE_CHECK term_med={np.median(np.array(eqs)[:,-1]):.4f} expected~1.9978 "
                 f"diff={np.median(np.array(eqs)[:,-1])-1.9978:+.4f}" if cost == 0.005 else ""))
        # event-layer weekly t (R1) + excess vs EW window en..ex
        wk_net, wk_exc, yr_exc = {}, {}, {}
        for t in weeks:
            nets, excs = [], []
            for tr in main_cand[t]:
                ew_win = float(np.prod(1 + p.mret[tr['en']:tr['ex']+1]) - 1)
                nets.append(tr['r_entry'] - cost); excs.append(tr['r_entry'] - cost - ew_win)
                yr_exc.setdefault(tr['yr'], []).append(tr['r_entry'] - cost - ew_win)
            wk_net[t] = np.mean(nets); wk_exc[t] = np.mean(excs)
        n1, mu1, tv1 = tstat(list(wk_net.values())); n2, mu2, tv2 = tstat(list(wk_exc.values()))
        ev_net = [tr['r_entry'] - cost for tr in ev]
        print(f"EVENT1325 cost={cost:.3%} n_events={len(ev)} net_mean={np.mean(ev_net):.4f} "
              f"net_median={np.median(ev_net):.4f} winrate={np.mean(np.array(ev_net)>0):.4f} "
              f"weekly_net n={n1} mean={mu1:.4f} t={tv1:.2f} "
              f"weekly_excess_vsEW n={n2} mean={mu2:.4f} t={tv2:.2f} "
              + " ".join(f"yr{y}_exc_mean={np.mean(yr_exc[y]):.4f}(n={len(yr_exc[y])})"
                         for y in sorted(yr_exc)))
    # cold random-elig control 0.5%
    eqs, ntrs = [], []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd, rand=True); eqs.append(eq); ntrs.append(len(tr))
    summarize("COLDRAND1325", eqs, ntrs, 0.005)
    print("TRIALS1325 trials=0 new parameters; 1 frozen R1 rule x3 costs + EW/cold/"
          "same-pool-random/cold-random controls; historical selection of S9A on same "
          "sample applies (predecessor count unverified here); not OOS, true OOS from "
          "2026-12-12 freeze")
    print("NOTE1325 EW gross has no turnover/cost model (one-roundtrip sensitivity only, "
          "not same-turnover); R1 curve cash-flat before first pool 2021-10-15 and after "
          "last exit, curve weekly t diluted, event weekly t is the sharper read; "
          "buyable def requires C[t+10] finite (frozen lookahead, survivorship tilt); "
          "2026-12-09..11 isST placeholder/amount NaN unverified; delisted final-crash "
          "completeness, dividend adjustment, slippage beyond fixed cost unverified; "
          "R1 single-ticket vs cold 8-slot books not like-for-like sizing. Paper only.")
    print("DONE1325")

if __name__ == "__main__":
    main()
