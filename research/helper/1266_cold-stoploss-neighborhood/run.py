#!/usr/bin/env python3
"""1266 cold-pool (maskA v2, no eps) stop-loss neighbourhood -6/-8/-10% vs no-stop anchor.
Frozen: main board 3446 incl delisted, PIT isST excluded, price>=3, listed>=120d,
bad60==0, r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2 (maskA, 62), gate t-1
(main EW>MA20), entry t close, 8 slots hold 10d close sell, sealed limit-up excluded /
limit-down+suspension exit deferred, random pick, no eps filter. Engine: helper981
Panel + run_cold copied below with stop logic added; asserted stop=None seed0 eq
bit-identical to original run_cold. Panel helper942 ext to 2026-12-11
(2026-12-09..11 isST placeholder False, amount/turnover NaN, unverified).
Stop execution (T+1 executable, fixed here): entry day = day 0; from day ent+2 on,
on each traded day t<ent+10, if close Cf[t]/Cf[ent]-1 <= -line, mark triggered and
sell at close of t+1 (earliest stop exit ent+3); if that day is sealed limit-down or
suspended, defer daily exactly like engine scheduled exit; freed slot may re-enter
same day after exit under normal gate/candidate rules. Same-day trigger-and-sell
close convention NOT used (not executable: trigger known only at that close).
30 paired seeds, costs 0.25/0.5/1%, main 0.5%. Neighbourhood only: plateau/cliff,
best cell not selected, frozen rule unchanged. trials=4 cells. Offline, paper only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
COSTS = [0.0025, 0.005, 0.01]
CELLS = [("none", None), ("sl6", 0.06), ("sl8", 0.08), ("sl10", 0.10)]
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
_spec = importlib.util.spec_from_file_location(
    "helper981", os.path.expanduser('~/workspace/helper981/run.py'))
h981 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(h981)
Panel, run_cold_orig, weekly_log, mdd, stats = (
    h981.Panel, h981.run_cold, h981.weekly_log, h981.mdd, h981.stats)

def run_cold_sl(p, a, b, cost, seed, stop=None):
    """run_cold copied from helper981 + stop logic (stop=None -> original)."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
    entcap = [0.0] * K; trig = [-1] * K  # trigger day, -1 = not triggered
    eq = np.zeros(b - a + 1); trades = []
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            eff = exd[j] if trig[j] < 0 else min(exd[j], trig[j] + 1)
            if i >= 0 and t >= eff and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]),
                               int(trig[j]), int(exd[j])))
                hold[j] = -1; trig[j] = -1
        if stop is not None:  # trigger check at close t, sell t+1 close
            for j in range(K):
                i = hold[j]
                if (i >= 0 and trig[j] < 0 and ent[j] + 2 <= t < exd[j]
                        and p.traded[t, i]
                        and p.Cf[t, i] / p.Cf[ent[j], i] - 1 <= -stop):
                    trig[j] = t
        if t < b and p.above[t - 1]:
            cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]
            held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]; trig[j] = -1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum()
    return eq, trades

def period_med(eqs, ret_yrs, mask):
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    return np.prod(1 + rets[:, mask], axis=1)

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} maskA_per_day_mean={p.maskA[a:b+1].sum(1).mean():.4f} "
          f"gate_open_frac={p.above[a:b+1].mean():.4f}")
    print("CONV1266 cold maskA v2 no-eps 8slot hold10 lag1 close gate t-1; stop: check traded close "
          "from ent+2 to ent+9, Cf[t]/Cf[ent]-1<=-line -> sell t+1 close, dnS/suspension defer like engine, "
          "freed slot re-enters same day; same-day trigger-sell not used (not executable); 30 paired seeds")
    # assertion: no-stop copy == original engine, seed0, all costs, eq bit-identical
    for cost in COSTS:
        eq_new, tr_new = run_cold_sl(p, a, b, cost, 0, stop=None)
        eq_old, tr_old = run_cold_orig(p, a, b, cost, 0)
        assert np.array_equal(eq_new, eq_old), cost
        assert [(x[0], x[1], x[2], x[3]) for x in tr_new] == [(x[0], x[1], x[2], x[3]) for x in tr_old]
        print(f"ASSERT1266 seed0 cost={cost:.3%} eq_bit_identical_to_981run_cold maxdiff={np.max(np.abs(eq_new-eq_old)):.1e} ntr={len(tr_new)}")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = weekly_log(ew, dates)
    ew_seg = [float(np.prod(1 + (ew[1:] / ew[:-1] - 1)[m]))
              for m in (ret_yrs <= 2023, ret_yrs >= 2024)]
    ew_yr = [float(np.prod(1 + (ew[1:] / ew[:-1] - 1)[ret_yrs == y])) for y in range(2021, 2027)]
    print(f"EW1266 term={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={ew_seg[0]:.4f} seg24-26={ew_seg[1]:.4f} "
          + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), ew_yr))
          + f" weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f} nweeks={len(ew_w)}")
    store = {}  # (cell,cost) -> eqs, trades list per seed
    for name, stop in CELLS:
        for cost in COSTS:
            eqs, trs = [], []
            for sd in range(30):
                eq, tr = run_cold_sl(p, a, b, cost, sd, stop=stop)
                eqs.append(eq); trs.append(tr)
            eqs = np.array(eqs); store[(name, cost)] = (eqs, trs)
            tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
            print(f"CELL1266 {name} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                  f"ntr_med={np.median([len(t) for t in trs]):.1f}")
    anchor = float(np.median(store[("none", 0.005)][0][:, -1]))
    assert abs(anchor - 1.9978) < 5e-5, anchor
    print(f"ANCHOR1266 none cost=0.500% term_med={anchor:.4f} expected~1.9978 ok")
    # main cost detail per cell
    base_eqs = store[("none", 0.005)][0]
    for name, stop in CELLS:
        eqs, trs = store[(name, 0.005)]
        seg1 = period_med(eqs, ret_yrs, ret_yrs <= 2023)
        seg2 = period_med(eqs, ret_yrs, ret_yrs >= 2024)
        yrs = {y: period_med(eqs, ret_yrs, ret_yrs == y) for y in range(2021, 2027)}
        ts, te = [], []
        for k in range(30):
            lw = weekly_log(eqs[k], dates)
            ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
            te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
        roll = {}
        for y0 in range(2021, 2025):
            roll[y0] = period_med(eqs, ret_yrs, (ret_yrs >= y0) & (ret_yrs <= y0 + 1))
        ntr = np.array([len(t) for t in trs], float)
        ntrig = np.array([sum(1 for x in t if x[5] >= 0) for t in trs], float)
        near = np.array([sum(1 for x in t if x[5] >= 0 and x[1] < x[6]) for t in trs], float)
        ndef = np.array([sum(1 for x in t if x[5] >= 0 and x[1] > x[5] + 1) for t in trs], float)
        share = ntrig / np.maximum(ntr, 1)
        trig_r = [x[3] for t in trs for x in t if x[5] >= 0]
        non_r = [x[3] for t in trs for x in t if x[5] < 0]
        hold_trig = [x[1] - x[0] for t in trs for x in t if x[5] >= 0]
        trig_lag = [x[5] - x[0] for t in trs for x in t if x[5] >= 0]
        print(f"MAIN1266 {name} cost=0.500% seg21-23_med={np.median(seg1):.4f} p10={np.percentile(seg1,10):.4f} p90={np.percentile(seg1,90):.4f} "
              f"seg24-26_med={np.median(seg2):.4f} p10={np.percentile(seg2,10):.4f} p90={np.percentile(seg2,90):.4f} "
              + " ".join(f"yr{y}={np.median(yrs[y]):.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
              + " ".join(f"roll{y0}-{y0+1}={np.median(roll[y0]):.4f}" for y0 in range(2021, 2025)))
        print(f"TRADES1266 {name} ntr_med={np.median(ntr):.1f} p10={np.percentile(ntr,10):.1f} p90={np.percentile(ntr,90):.1f} "
              f"trig_med={np.median(ntrig):.1f} trig_share_med={np.median(share):.4f} "
              f"early_exit_med={np.median(near):.1f} deferred_past_trig1_med={np.median(ndef):.1f} "
              f"trig_gross_med={np.median(trig_r) if trig_r else float('nan'):.4f} trig_gross_mean={np.mean(trig_r) if trig_r else float('nan'):.4f} "
              f"nontrig_gross_med={np.median(non_r):.4f} nontrig_gross_mean={np.mean(non_r):.4f} "
              f"trig_hold_days_med={np.median(hold_trig) if hold_trig else float('nan'):.1f} trig_lag_med={np.median(trig_lag) if trig_lag else float('nan'):.1f} "
              f"all_gross_mean={np.mean([x[3] for t in trs for x in t]):.4f} win_rate={np.mean([x[3]>0.005 for t in trs for x in t]):.4f}")
        if name != "none":
            ratio = eqs[:, -1] / base_eqs[:, -1]
            logd = np.log(ratio)
            mdd_d = np.array([mdd(e) for e in eqs]) - np.array([mdd(e) for e in base_eqs])
            seg1_r = seg1 / period_med(base_eqs, ret_yrs, ret_yrs <= 2023)
            seg2_r = seg2 / period_med(base_eqs, ret_yrs, ret_yrs >= 2024)
            print(f"PAIRED1266 {name}_vs_none cost=0.500% term_ratio_med={np.median(ratio):.4f} p10={np.percentile(ratio,10):.4f} "
                  f"p90={np.percentile(ratio,90):.4f} logdiff_med={np.median(logd):.4f} logdiff_mean={np.mean(logd):.4f} "
                  f"seeds_above_none={int((ratio>1).sum())}/30 mdd_diff_med={np.median(mdd_d):.4f} "
                  f"seeds_shallower_mdd={int((mdd_d>0).sum())}/30 seg21-23_ratio_med={np.median(seg1_r):.4f} "
                  f"seg24-26_ratio_med={np.median(seg2_r):.4f}")
            for cost in COSTS:
                e2 = store[(name, cost)][0]; b2 = store[("none", cost)][0]
                r2 = e2[:, -1] / b2[:, -1]
                print(f"PAIREDTIER1266 {name}_vs_none cost={cost:.3%} term_ratio_med={np.median(r2):.4f} "
                      f"p10={np.percentile(r2,10):.4f} p90={np.percentile(r2,90):.4f} seeds_above={int((r2>1).sum())}/30")
    # adjacent-cell neighbourhood steps at 0.5% (median terminal)
    meds = {name: float(np.median(store[(name, 0.005)][0][:, -1])) for name, _ in CELLS}
    print("NEIGH1266 term_med_05 " + " ".join(f"{k}={v:.4f}" for k, v in meds.items())
          + f" step_none_to_sl10={meds['sl10']/meds['none']:.4f} sl10_to_sl8={meds['sl8']/meds['sl10']:.4f} "
          f"sl8_to_sl6={meds['sl6']/meds['sl8']:.4f} spread_max_min={max(meds.values())/min(meds.values()):.4f}")
    print("TRIALS1266 trials=4 cells (none/-6/-8/-10%); neighbourhood plateau/cliff only, best cell not selected, "
          "frozen rule unchanged; historical ~15000 param-set selection bias not removed")
    print("NOTE1266 2026-12-09..11 isST placeholder False/amount NaN unverified (942); delisted final-crash "
          "completeness, dividend adjustment, slippage beyond fixed cost unverified; stop sell at t+1 close "
          "assumes close fill (auction/liquidity unverified); paired seeds share market path, seed dispersion "
          "is pick randomness only, not sampling error; pseudo-OOS (rule selected knowing 2021-2026). Paper only, no orders.")
    print("DONE1266")

if __name__ == "__main__":
    main()
