#!/usr/bin/env python3
"""1327 panic-leg + cold-pool combo: correlation, combined drawdown, capital
occupancy conflict (paper only, no orders).

Frozen legs, zero new parameters, trials=0 new params (descriptive 1 run):
cold maskA 8 slots hold10 lag1 close (gate above[t-1]); panic LD>=50
(nDN[t-1]>=50) 3 slots hold10 entry t close. Sleeves 1/2 each, monthly
rebalance at prior close, intra-month drift, rebalance cost tau*c
(combine_k arithmetic of 1134/1137 via 1153, replicated verbatim for k=2).
30 paired seeds (cold seed s + panic deterministic). Costs 0.25/0.5/1%,
main 0.5%. Window 2021-01-04..2026-12-11. Panel/engine reused from
~/workspace/helper981/run.py (Panel/run_cold/run_panic); data
~/workspace/helper942/*_v3_ext.npz to 2026-12-11 (2026-12-09..11 isST
placeholder False, amount/turnover NaN, unverified - 942).
Anchors asserted 4dp: cold 0.5% term median 1.9978, panic 2.2082 (1314
record); orig two-leg 0.5% 2.2019 (1134/1153 record) checked, reported.
Correlation: daily simple returns of leg equity curves, per cold seed vs
panic, median/p10/p90 across 30 seeds; full / per year / panic-trigger
months (calendar month containing >=1 trigger day nDN>=50) vs other months;
also days panic invested (occupancy>0) vs not. Occupancy from trade lists:
holding interval [entry, exit) end-of-day (entry close bought, exit close
sold); engine force-exits at window end so all trades closed. Overlap =
same symbol held by both legs same day. Combined exposure (slot approx,
ignores MTM/slot-cap drift) = 0.5*cold_occ/8 + 0.5*panic_occ/3.
eps two-leg 2026 disadvantage months etc. are cited only, not re-tested.
Offline: reads local npz only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_panic, mdd, stats, weekly_log = (
    h.Panel, h.run_cold, h.run_panic, h.mdd, h.stats, h.weekly_log)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def combine_k(leg_rets, dates, rebal_cost):
    """1137 combine_k verbatim (k=2): monthly rebalance prior close to 1/k,
    drift intra-month, deduct tau*c, tau=one-way turnover."""
    R = leg_rets.T; k = R.shape[1]
    months = [d[:7] for d in dates]
    w = np.full(k, 1.0/k); val = 1.0; eq = [1.0]; turns = []
    for t in range(len(R)):
        if months[t+1] != months[t]:
            target = np.full(k, 1.0/k)
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            val *= (1 - turn * rebal_cost)
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns

def curve_line(tag, eqs, dates, ret_yrs, ew_w):
    eqs = np.atleast_2d(np.asarray(eqs, float))
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = q(eqs[:, -1]); dm, d10, d90 = q([mdd(e) for e in eqs])
    seg = {nm: q([np.prod(1 + rets[k, m]) for k in range(len(eqs))])
           for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
    yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y])
                               for k in range(len(eqs))])) for y in range(2021, 2027)}
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    print(f"CURVE1327 {tag} nseeds={len(eqs)} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"seg21-23_med={seg['21-23'][0]:.4f} seg21-23_p10={seg['21-23'][1]:.4f} seg21-23_p90={seg['21-23'][2]:.4f} "
          f"seg24-26_med={seg['24-26'][0]:.4f} seg24-26_p10={seg['24-26'][1]:.4f} seg24-26_p90={seg['24-26'][2]:.4f} "
          + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} weekly_t_self_p10={np.percentile(ts,10):.2f} "
            f"weekly_t_self_p90={np.percentile(ts,90):.2f} vsEW_t_med={np.median(te):.2f} "
            f"vsEW_t_p10={np.percentile(te,10):.2f} vsEW_t_p90={np.percentile(te,90):.2f}")
    return dict(term=(tm, t10, t90), mdd=(dm, d10, d90), seg=seg, yrs=yrs,
                t_self=float(np.median(ts)), t_ew=float(np.median(te)))

def occupancy(trades, a, ndays):
    """End-of-day held-symbol sets + slot counts; interval [entry, exit)."""
    sets = [set() for _ in range(ndays)]
    for (en, ex, i, r, cap) in trades:
        for t in range(max(en, a), min(ex, a + ndays)):
            sets[t - a].add(i)
    occ = np.array([len(s) for s in sets], float)
    return sets, occ

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ndays = b - a + 1
    ret_dates = dates[1:]; ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    trig = np.where(p.nDN[a:b] >= 50)[0]          # trigger day idx rel. a; entry next day
    trig_months = sorted({dates[t][:7] for t in trig})
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={ndays} panic_trigger_days={len(trig)} "
          f"panic_trigger_months={len(trig_months)}")
    print("CONV1327 cold maskA 8slot hold10 lag1 close gate above[t-1]; panic nDN[t-1]>=50 "
          "3slot hold10 entry t close; sleeves 1/2 monthly rebalance prior close drift tau*c "
          "(combine_k 1134/1137); 30 paired seeds panic deterministic; corr=daily leg equity "
          "simple rets per seed median/p10/p90; occupancy=[entry,exit) end-of-day from trades; "
          "exposure=0.5*cold_occ/8+0.5*panic_occ/3 slot approx; panel 942 ext to 2026-12-11 "
          "(12-09..11 placeholder unverified); trials=0 new params")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1327 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")

    store = {}
    for cost in (0.0025, 0.005, 0.01):
        cold_eqs, cold_trs = [], []
        for sd in range(30):
            eq, tr = run_cold(p, a, b, cost, sd)
            cold_eqs.append(eq); cold_trs.append(tr)
        panic_eq, panic_tr, panic_days = run_panic(p, a, b, cost, 0)
        cold_eqs = np.array(cold_eqs)
        combo_eqs, turns_all = [], []
        for sd in range(30):
            lr = np.array([cold_eqs[sd][1:]/cold_eqs[sd][:-1]-1,
                           panic_eq[1:]/panic_eq[:-1]-1])
            eq, turns = combine_k(lr, dates, cost)
            combo_eqs.append(eq); turns_all += turns
        combo_eqs = np.array(combo_eqs)
        store[cost] = (cold_eqs, cold_trs, panic_eq, panic_tr, combo_eqs)
        print(f"LEG1327 cost={cost:.3%} cold_ntr_med={np.median([len(t) for t in cold_trs]):.1f} "
              f"panic_ntr={len(panic_tr)} panic_entry_days={len({t[0] for t in panic_tr})} "
              f"rebal_turn_mean={np.mean(turns_all):.4f} rebal_turn_med={np.median(turns_all):.4f} "
              f"n_rebal_per_seed={len(turns_all)//30}")
        curve_line(f"cold cost={cost:.3%}", cold_eqs, dates, ret_yrs, ew_w)
        curve_line(f"panic cost={cost:.3%}", panic_eq[None, :], dates, ret_yrs, ew_w)
        curve_line(f"combo cost={cost:.3%}", combo_eqs, dates, ret_yrs, ew_w)
        # paired weekly t: combo vs each leg
        for nm, leg_eqs in (("cold", cold_eqs), ("panic", np.repeat(panic_eq[None, :], 30, axis=0))):
            ts = []
            for sd in range(30):
                lw = weekly_log(combo_eqs[sd], dates); rw = weekly_log(leg_eqs[sd], dates)
                df = pd.concat([lw, rw], axis=1, join='inner').dropna()
                d = (df.iloc[:, 0] - df.iloc[:, 1]).values
                ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
            print(f"PAIR1327 cost={cost:.3%} combo_vs_{nm}_weekly_t_med={np.median(ts):.2f} "
                  f"p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f}")

    cold_eqs, cold_trs, panic_eq, panic_tr, combo_eqs = store[0.005]
    assert abs(np.median(cold_eqs[:, -1]) - 1.9978) < 5e-5, np.median(cold_eqs[:, -1])
    assert abs(panic_eq[-1] - 2.2082) < 5e-5, panic_eq[-1]
    print(f"ANCHOR1327 cold05_term_med={np.median(cold_eqs[:,-1]):.4f} expected1314=1.9978 "
          f"panic05_term={panic_eq[-1]:.4f} expected1314=2.2082 "
          f"combo05_term_med={np.median(combo_eqs[:,-1]):.4f} expected1134_orig_twoleg=2.2019 "
          f"combo_diff_vs1134={np.median(combo_eqs[:,-1])-2.2019:+.4f}")

    # ---- correlation (0.5% main; full-period also other tiers) ----
    for cost in (0.0025, 0.005, 0.01):
        ce, _, pe, _, _ = store[cost]
        pr = pe[1:]/pe[:-1]-1
        cors = [np.corrcoef(ce[sd][1:]/ce[sd][:-1]-1, pr)[0, 1] for sd in range(30)]
        cm, c10, c90 = q(cors)
        print(f"CORR1327 cost={cost:.3%} full_daily_corr_med={cm:.4f} p10={c10:.4f} p90={c90:.4f} "
              f"cold_daily_vol_med={np.median([np.std(ce[sd][1:]/ce[sd][:-1]-1, ddof=1) for sd in range(30)]):.4f} "
              f"panic_daily_vol={np.std(pr, ddof=1):.4f} combo_daily_vol_med="
              f"{np.median([np.std(store[cost][4][sd][1:]/store[cost][4][sd][:-1]-1, ddof=1) for sd in range(30)]):.4f}")
    pr = panic_eq[1:]/panic_eq[:-1]-1
    cr = cold_eqs[:, 1:]/cold_eqs[:, :-1]-1
    def corr_line(tag, mask):
        cors = [np.corrcoef(cr[sd][mask], pr[mask])[0, 1] for sd in range(30)]
        cm, c10, c90 = q(cors)
        print(f"CORRSUB1327 {tag} ndays={int(mask.sum())} corr_med={cm:.4f} p10={c10:.4f} p90={c90:.4f} "
              f"cold_vol_med={np.median([np.std(cr[sd][mask], ddof=1) for sd in range(30)]):.4f} "
              f"panic_vol={np.std(pr[mask], ddof=1):.4f} panic_nonzero_days={int((np.abs(pr[mask])>0).sum())}")
    corr_line("full", np.ones(len(pr), bool))
    for y in range(2021, 2027):
        corr_line(f"yr{y}", ret_yrs == y)
    ret_months = np.array([x[:7] for x in ret_dates])
    in_trig_m = np.array([m in set(trig_months) for m in ret_months])
    corr_line("panic_trigger_months", in_trig_m)
    corr_line("non_trigger_months", ~in_trig_m)
    p_sets, p_occ = occupancy(panic_tr, a, ndays)
    assert p_occ.max() <= 3
    corr_line("panic_invested_days", p_occ[1:] > 0)
    corr_line("panic_flat_days", p_occ[1:] == 0)
    # trigger-month list by year (for report citation)
    for y in range(2021, 2027):
        ms = [m for m in trig_months if m.startswith(str(y))]
        print(f"TRIGM1327 yr{y} n_trigger_months={len(ms)} months={','.join(ms)}")

    # ---- occupancy conflict (0.5% trades; picks cost-independent) ----
    entry_days = sorted({t[0] - a for t in panic_tr})
    rows = []
    for sd in range(30):
        c_sets, c_occ = occupancy(cold_trs[sd], a, ndays)
        assert c_occ.max() <= 8
        ovl = np.array([len(c_sets[t] & p_sets[t]) for t in range(ndays)], float)
        both = (c_occ > 0) & (p_occ > 0)
        expo = 0.5 * c_occ / 8 + 0.5 * p_occ / 3
        rows.append(dict(
            c_occ_mean=c_occ.mean(), p_occ_mean=p_occ.mean(),
            ovl_mean=ovl.mean(), ovl_max=ovl.max(),
            ovl_day_share=(ovl > 0).mean(),
            ovl_share_both_days=(ovl[both] > 0).mean() if both.any() else np.nan,
            ovl_per_panic_slot=ovl.sum() / max(p_occ.sum(), 1),
            ovl_per_cold_slot=ovl.sum() / max(c_occ.sum(), 1),
            ovl_per_min_slot=np.array([ovl[t] / min(c_occ[t], p_occ[t])
                                       for t in range(ndays) if both[t]]).mean(),
            both_day_share=both.mean(),
            cold_full_share=(c_occ == 8).mean(), cold_empty_share=(c_occ == 0).mean(),
            panic_full_share=(p_occ == 3).mean(), panic_empty_share=(p_occ == 0).mean(),
            expo_mean=expo.mean(), expo_p10=np.percentile(expo, 10),
            expo_p50=np.percentile(expo, 50), expo_p90=np.percentile(expo, 90),
            expo_max=expo.max(), expo_zero_share=(expo == 0).mean(),
            expo_ge09_share=(expo >= 0.9).mean(), expo_full_share=(expo >= 0.999).mean(),
            slots_mean=(c_occ + p_occ).mean(),
            cold_empty_slot_rate_on_panic_entry=np.mean([(8 - c_occ[t]) / 8 for t in entry_days]),
            cold_occ_on_panic_entry=np.mean([c_occ[t] for t in entry_days]),
            cold_free_ge1_on_panic_entry=np.mean([c_occ[t] < 8 for t in entry_days]),
            cold_empty_slot_rate_on_trigger=np.mean([(8 - c_occ[t]) / 8 for t in trig]),
            cold_occ_on_trigger=np.mean([c_occ[t] for t in trig]),
            ovl_on_panic_entry=np.mean([ovl[t] for t in entry_days]),
        ))
    keys = list(rows[0].keys())
    for k in keys:
        vm, v10, v90 = q([r[k] for r in rows])
        print(f"OCC1327 {k} med={vm:.4f} p10={v10:.4f} p90={v90:.4f}")
    print(f"OCC1327 panic_entry_days={len(entry_days)} trigger_days={len(trig)} "
          f"panic_occ_dist=" + ",".join(f"{int(v)}:{float((p_occ==v).mean()):.4f}" for v in range(4))
          + f" panic_trades={len(panic_tr)} max_single_name_weight_if_overlap={0.5/8+0.5/3:.4f} "
            f"(0.5/8 cold slot + 0.5/3 panic slot, slot approx)")
    # overlap symbol-days pooled top names (descriptive)
    from collections import Counter
    cnt = Counter()
    for sd in range(30):
        c_sets, _ = occupancy(cold_trs[sd], a, ndays)
        for t in range(ndays):
            for i in c_sets[t] & p_sets[t]:
                cnt[p.syms[i]] += 1
    psyms = {t[2] for t in panic_tr}
    ever = [len({t[2] for t in cold_trs[sd]} & psyms) for sd in range(30)]
    pooled_c = set().union(*[{t[2] for t in cold_trs[sd]} for sd in range(30)])
    print(f"OVLEVER1327 panic_distinct_syms={len(psyms)} cold_distinct_syms_pooled30={len(pooled_c)} "
          f"ever_same_sym_diff_time_pooled={len(pooled_c & psyms)} per_seed_med={np.median(ever):.1f} "
          f"per_seed_min={min(ever)} per_seed_max={max(ever)} (same-day overlap above is 0: "
          f"cold needs r20 pct>0.6, panic picks lowest r20+vr score, opposite tails)")
    print(f"OVLSYM1327 distinct_overlap_syms_pooled30seeds={len(cnt)} "
          f"total_overlap_sym_days_pooled={sum(cnt.values())} "
          f"top=" + ",".join(f"{s}:{n}" for s, n in cnt.most_common(10)))
    print("NOTE1327 sleeves are separate capital: overlap does not block either leg's fills in "
          "this accounting, it concentrates single-name weight (slot approx max 0.2292); true "
          "shared-capital fill conflict / lot rounding / slippage beyond fixed cost unverified; "
          "exposure ignores MTM and slot-cap drift; panic flat most days so full-period corr is "
          "diluted by zero-return days (see panic_invested subset); medians across seeds not "
          "additive; legs selected knowing 2021-2026 outcomes (pseudo-OOS, hist ~15000 param "
          "sets, predecessor count unverified); delisted final-crash and dividend adjustment "
          "unverified; 2026-12-09..11 placeholder unverified; eps two-leg 2026 disadvantage "
          "months 2026-01/06/07/10 (1309/1314) cited only, not re-tested here; combo holds "
          "up to 11 names, conflicts single-stock decision, research only. Paper only, no orders.")
    print("TRIALS1327 trials=0 new parameters, 0 search; descriptive combo of frozen legs only")
    print("DONE1327")

if __name__ == "__main__":
    main()
