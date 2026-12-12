#!/usr/bin/env python3
"""1323 cold-pool rolling 12m-train/3m-test windows (paper only, no orders).

Frozen rule has NO trainable parameters (maskA 8 slots hold10 lag1 close buy,
sealed limit-up unbuyable, limit-down deferral, gate above[t-1]), so the
12-month 'training' window tunes NOTHING: it is a reference slice only
(window return / win rate). Test window = following calendar quarter,
non-overlapping, 2022Q1..2026Q4 (2026Q4 truncated at 2026-12-11, partial).
This is NOT true out-of-sample parameter selection: the rule itself was
chosen knowing the full sample; true OOS starts at the 2026-12-12 freeze.
No threshold is selected in any training window. Trials: 0 new parameters.

Two calibers per test window, 0.5% cost, 30 seeds:
(a) continuous-curve slice: full-period run_cold equity, window return =
    eq[window_end]/eq[day_before_window_start]-1 per seed.
(b) fresh start inside window: run_cold(a=window first day), state reset;
    suffers empty-book ramp-up bias at window start (slots fill over time,
    gate may keep book empty), so (b) is biased low vs (a) mechanically.
Win rate: trades exiting inside window (a) / all trades (b), pooled over
30 seeds, win = gross trade return - 0.5% cost > 0. Trade count = pooled/30.
EW = main-board equal weight (panel mret). Excess = per-seed window return
minus EW window return, median across seeds.
Panel/engine reused verbatim from ~/workspace/helper981/run.py (Panel,
run_cold); data ~/workspace/helper942/cache_full5_v3_ext.npz +
bs_aligned_v3_ext.npz to 2026-12-11 (2026-12-09..11 placeholder, unverified).
Offline: reads local npz only."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, mdd, stats, weekly_log = h.Panel, h.run_cold, h.mdd, h.stats, h.weekly_log

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1323 frozen cold maskA 8slot hold10 lag1 close, gate above[t-1], "
          "sealed-LU unbuyable, LD deferral; NO trainable params: 12m train window "
          "is reference only, zero threshold selection; test=next calendar quarter "
          "non-overlap 2022Q1..2026Q4(partial to 12-11); NOT true OOS (rule chosen "
          "on full sample), true OOS from 2026-12-12 freeze; caliber(a)=continuous "
          "curve slice eq[end]/eq[pre-start]-1, caliber(b)=fresh run_cold state reset "
          "(empty-book ramp bias); win=gross-cost>0 pooled 30 seeds, trades exiting "
          "in window(a)/all(b), count=pooled/30; excess=per-seed minus EW median")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1323 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")

    store = {}
    for cost in (0.0025, 0.005, 0.01):
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = run_cold(p, a, b, cost, sd)
            eqs.append(eq); trs.append(tr)
        eqs = np.array(eqs); store[cost] = (eqs, trs)
        tm, t10, t90 = stats(eqs[:, -1])
        dm, d10, d90 = stats([mdd(e) for e in eqs])
        rets = eqs[:, 1:] / eqs[:, :-1] - 1
        seg = {nm: float(np.median([np.prod(1 + rets[k, m]) for k in range(30)]))
               for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
        yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(30)]))
               for y in range(2021, 2027)}
        ts, te = [], []
        for k in range(30):
            lw = weekly_log(eqs[k], dates)
            ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
            te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
        ntr = np.array([len(t) for t in trs], float)
        wins = [r - cost > 0 for t in trs for (_, _, _, r, _) in t]
        print(f"FULL1323 cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
              f"ntr_med={np.median(ntr):.1f} winrate_pooled={np.mean(wins):.4f} ntr_pooled={len(wins)}")
    print(f"BASELINE1323 cost=0.500% term_med={np.median(store[0.005][0][:,-1]):.4f} expected~1.9978 "
          f"diff={np.median(store[0.005][0][:,-1])-1.9978:+.4f}")

    # random-pool control (elig instead of maskA), 0.5%, paired seeds
    reqs = []
    for sd in range(30):
        eq, _ = run_cold(p, a, b, 0.005, sd, rand=True)
        reqs.append(eq)
    reqs = np.array(reqs)
    tm, t10, t90 = stats(reqs[:, -1])
    td = []
    for k in range(30):
        d = (weekly_log(store[0.005][0][k], dates) - weekly_log(reqs[k], dates)).dropna().values
        td.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    print(f"RAND1323 cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={stats([mdd(e) for e in reqs])[0]:.4f} vsRand_weekly_diff_t_med={np.median(td):.2f} "
          f"vsRand_t_p10={np.percentile(td,10):.2f} vsRand_t_p90={np.percentile(td,90):.2f}")

    eqs, trs = store[0.005]
    def slice_ret(s_g, e_g):
        """per-seed return eq[e]/eq[s-1]-1, global indices; s==a -> base 1.0 eq index0 pre? use eq[s-a] base if s==a handled by caller windows s>a except train 2022Q1."""
        base = eqs[:, s_g - a - 1] if s_g > a else np.ones(30)
        return eqs[:, e_g - a] / base - 1
    def ew_ret(s_g, e_g):
        base = ew[s_g - a - 1] if s_g > a else 1.0
        return ew[e_g - a] / base - 1
    def win_stats(s_g, e_g):
        rs = [r for t in trs for (_, x, _, r, _) in t if s_g <= x <= e_g]
        return len(rs) / 30, (float(np.mean([r - 0.005 > 0 for r in rs])) if rs else float('nan'))

    rows = []
    for y in range(2022, 2027):
        for q in range(1, 5):
            qs = f"{y}-{(q-1)*3+1:02d}-01"
            qe_m = q * 3
            qe = f"{y}-{qe_m:02d}-31"
            s_g = next(i for i in range(a, b + 1) if p.days[i] >= qs)
            e_g = max(i for i in range(a, b + 1) if p.days[i] <= qe)
            tr_s = next(i for i in range(a, b + 1) if p.days[i] >= f"{y-1}-{(q-1)*3+1:02d}-01")
            tr_e = s_g - 1
            # (a) continuous slice
            ra = slice_ret(s_g, e_g); ewr = ew_ret(s_g, e_g)
            n_a, w_a = win_stats(s_g, e_g)
            # train reference (slice)
            rtr = slice_ret(tr_s, tr_e); n_tr, w_tr = win_stats(tr_s, tr_e)
            # (b) fresh start
            rb, trb = [], []
            for sd in range(30):
                eq, tr = run_cold(p, s_g, e_g, 0.005, sd)
                rb.append(eq[-1] - 1); trb.append(tr)
            rb = np.array(rb)
            rs_b = [r for t in trb for (_, _, _, r, _) in t]
            n_b = len(rs_b) / 30
            w_b = float(np.mean([r - 0.005 > 0 for r in rs_b])) if rs_b else float('nan')
            partial = " PARTIAL" if (y, q) == (2026, 4) else ""
            rows.append(dict(yq=f"{y}Q{q}", ra=ra, rb=rb, ewr=ewr))
            print(f"WIN1323 {y}Q{q}{partial} test={p.days[s_g]}..{p.days[e_g]} ndays={e_g-s_g+1} "
                  f"train_ref={p.days[tr_s]}..{p.days[tr_e]} train_ret_med={np.median(rtr):.4f} "
                  f"train_p10={np.percentile(rtr,10):.4f} train_p90={np.percentile(rtr,90):.4f} "
                  f"train_ntr={n_tr:.1f} train_win={w_tr:.4f} | "
                  f"A_ret_med={np.median(ra):.4f} A_p10={np.percentile(ra,10):.4f} A_p90={np.percentile(ra,90):.4f} "
                  f"A_ntr={n_a:.1f} A_win={w_a:.4f} | "
                  f"B_ret_med={np.median(rb):.4f} B_p10={np.percentile(rb,10):.4f} B_p90={np.percentile(rb,90):.4f} "
                  f"B_ntr={n_b:.1f} B_win={w_b:.4f} | "
                  f"EW_ret={ewr:.4f} A_excess_med={np.median(ra-ewr):.4f} B_excess_med={np.median(rb-ewr):.4f}")

    for cal in ("ra", "rb"):
        meds = np.array([np.median(r[cal]) for r in rows])
        exc = np.array([np.median(r[cal] - r["ewr"]) for r in rows])
        wi = int(np.argmin(meds)); bi = int(np.argmax(meds))
        # exclude partial 2026Q4 variant
        meds_x, exc_x = meds[:-1], exc[:-1]
        print(f"SUM1323 caliber={'A_slice' if cal=='ra' else 'B_fresh'} nwin={len(rows)} "
              f"pos={int((meds>0).sum())}/{len(rows)} pos_frac={np.mean(meds>0):.4f} "
              f"win_ret_med={np.median(meds):.4f} win_ret_mean={np.mean(meds):.4f} "
              f"worst={rows[wi]['yq']} {meds[wi]:.4f} best={rows[bi]['yq']} {meds[bi]:.4f} "
              f"excess_pos={int((exc>0).sum())}/{len(rows)} excess_med={np.median(exc):.4f} "
              f"excl_partial_pos={int((meds_x>0).sum())}/{len(meds_x)} excl_partial_med={np.median(meds_x):.4f} "
              f"excl_partial_excess_pos={int((exc_x>0).sum())}/{len(exc_x)}")
    ews = np.array([r["ewr"] for r in rows])
    print(f"SUM1323 EW nwin={len(rows)} pos={int((ews>0).sum())}/{len(rows)} win_ret_med={np.median(ews):.4f} "
          f"worst={rows[int(np.argmin(ews))]['yq']} {ews.min():.4f}")
    print("TRIALS1323 trials=0 new parameters, 0 threshold selection in any train window; "
          "rule inherited frozen, descriptive rolling windows only; historical selection "
          "~15000 param sets (predecessor count, unverified here) still applies to rule choice")
    print("NOTE1323 NOT true OOS: rule selected knowing 2021-2026 outcomes; train windows "
          "tune nothing; true OOS from 2026-12-12 freeze; 2026Q4 partial to 2026-12-11; "
          "2026-12-09..11 isST placeholder False/amount NaN unverified; caliber B has "
          "empty-book ramp-up bias; window medians across seeds not additive/compoundable "
          "to full terminal; delisted final-crash completeness unverified; dividend "
          "adjustment unverified; slippage beyond fixed cost unverified; 8-slot book "
          "conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1323")

if __name__ == "__main__":
    main()
