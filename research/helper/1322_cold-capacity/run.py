#!/usr/bin/env python3
"""1322 cold-pool capacity: entry participation cap vs AUM (paper only, no orders).
Baseline: helper981 Panel + run_cold verbatim (maskA 8 slots hold10 lag1 close,
gate above[t-1], sealed limit-up unbuyable, limit-down/suspension exit deferral),
panel helper942 ext to 2026-12-11, window 2021-01-04..2026-12-11, 30 seeds,
costs 0.25/0.5/1% (main 0.5%), baseline median must reproduce ~1.9978.
Capacity model PRE-DECLARED (grid declared, not searched): AUM in
[1e6,3e6,1e7,3e7,1e8] yuan, participation cap in {0.5%,1%,2%} of entry-day AMT.
Slot yuan = entcap * AUM (entcap = slot capital in units of initial equity,
so slot drifts with the slot's own compounded capital; AUM = initial AUM).
Fill fraction f = min(1, cap*AMT/slot_yuan); unfilled part stays cash (return 0);
trade return and cost scaled by f: cap *= 1 + f*(r-cost); MTM likewise.
Exit-side participation NOT capped (declared limitation, optimistic).
AMT unit: verified in-script AMT/(C*V) median ~100 on sampled days => V in
hands (100 shares), AMT in yuan. 2026-12-09..11 AMT missing (unverified):
entries with missing/nonpositive AMT get f=1 in main table (counted), plus one
sensitivity cell (AUM=1e8, cap=0.5%, missing->f=0) to bound the effect.
Replica run_cold_cap with f forced 1 asserted identical to engine run_cold.
Offline: reads local npz only."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, mdd, stats, weekly_log = h.Panel, h.run_cold, h.mdd, h.stats, h.weekly_log

COSTS = [0.0025, 0.005, 0.01]
AUMS = [1e6, 3e6, 1e7, 3e7, 1e8]
CAPS = [0.005, 0.01, 0.02]

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def run_cold_cap(p, a, b, cost, seed, aum=None, cap=None, cand=None,
                 missing_f=1.0, rand=False):
    """Replica of h.run_cold with entry fill fraction f. aum=None -> f=1."""
    rng = np.random.default_rng(seed); K = 8
    capv = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K
    exd = [0] * K; entcap = [0.0] * K; entf = [1.0] * K
    eq = np.zeros(b - a + 1); trades = []; entries = []
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1
                capv[j] *= (1 + entf[j] * (r - cost))
                trades.append((ent[j], t, i, float(r), float(entcap[j]),
                               float(entf[j]), float(p.AMT[ent[j], i])))
                hold[j] = -1
        if t < b and p.above[t - 1]:
            if cand is not None:
                cl0 = cand[t]
            else:
                base = p.elig[t - 1] if rand else p.maskA[t - 1]
                cl0 = [int(i) for i in np.where(base & p.traded[t] & ~p.luS[t])[0]]
            free = [j for j in range(K) if hold[j] < 0]
            held = {x for x in hold if x >= 0}
            cl = [i for i in cl0 if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = capv[j]
                    if aum is None:
                        entf[j] = 1.0
                    else:
                        amt = p.AMT[t, i]; slot = entcap[j] * aum
                        entf[j] = float(min(1.0, cap * amt / slot)) if (np.isfinite(amt) and amt > 0 and slot > 0) else float(missing_f)
                    entries.append((t, int(i), float(p.AMT[t, i]), float(entcap[j]), float(entf[j])))
        v = capv.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = capv[j] * (1 - entf[j] + entf[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]])
        eq[t - a] = v.sum()
    return eq, trades, entries

def summarize(name, eqs, dates, ret_yrs, ew_w):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = {}
    for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
        seg[nm] = float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
    yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))]))
           for y in range(2021, 2027)}
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
    roll = {}
    for y0 in range(2021, 2025):
        m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1)
        roll[f"{y0}-{y0+1}"] = float(np.prod(1 + r[m]))
    print(f"CURVE1322 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
          + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
    return tm

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1322 cold maskA 8slot hold10 lag1 close gate above[t-1] sealedLU unbuyable LD-defer; "
          "capacity pre-declared AUM[1e6,3e6,1e7,3e7,1e8]yuan x cap[0.5,1,2]% entry-day AMT, "
          "slot=entcap*AUM(initial), f=min(1,cap*AMT/slot), unfilled cash r=0, ret+cost scaled by f, "
          "exit participation uncapped(optimistic); missing AMT f=1 main + f=0 sensitivity cell; "
          "30 seeds, costs 0.25/0.5/1% main 0.5%")
    # AMT unit verification: AMT/(C*V) ~100 => V hands, AMT yuan
    for day in ["2021-06-30", "2023-06-30", "2025-06-30", "2026-12-08"]:
        t = p.di[day]
        m = np.isfinite(p.C[t]) & np.isfinite(p.AMT[t]) & (p.V[t] > 0)
        ratio = p.AMT[t, m] / (p.C[t, m] * p.V[t, m])
        print(f"UNIT1322 {day} n={int(m.sum())} amt_med_yuan={np.median(p.AMT[t,m]):.0f} "
              f"amt_p10={np.percentile(p.AMT[t,m],10):.0f} ratio_amt_over_CxV med={np.median(ratio):.2f} "
              f"p10={np.percentile(ratio,10):.2f} p90={np.percentile(ratio,90):.2f} V_med={np.median(p.V[t,m]):.0f}")
    for day in p.days[-6:]:
        t = p.di[day]
        print(f"AMTMISS1322 {day} amt_finite={int(np.isfinite(p.AMT[t]).sum())} "
              f"C_finite={int(np.isfinite(p.C[t]).sum())} Vpos={int((p.V[t]>0).sum())}")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1322 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    # precomputed candidate lists (same order as engine np.where)
    cand = {}
    for t in range(a, b):
        cand[t] = [int(i) for i in np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]]
    # replica assert f=1 == engine, all seeds, 0.5%
    maxdiff = 0.0; base_trades = []
    for sd in range(30):
        eq0, tr0 = run_cold(p, a, b, 0.005, sd)
        eq1, tr1, en1 = run_cold_cap(p, a, b, 0.005, sd, aum=None, cand=cand)
        maxdiff = max(maxdiff, float(np.max(np.abs(eq0 - eq1))))
        assert len(tr0) == len(tr1)
        base_trades.append(en1)
    assert maxdiff < 1e-12, maxdiff
    print(f"ASSERT1322 replica_f1_vs_engine maxdiff={maxdiff:.2e} seeds=30 cost=0.500%")
    # baseline three costs (engine) + random control 0.5%
    base_med = {}
    for cost in COSTS:
        eqs = [run_cold(p, a, b, cost, sd)[0] for sd in range(30)]
        base_med[cost] = summarize(f"cold_base cost={cost:.3%}", eqs, dates, ret_yrs, ew_w)
    print(f"BASE1322 cost0.5 term_med={base_med[0.005]:.4f} expected981=1.9978 diff={base_med[0.005]-1.9978:+.4f}")
    assert abs(base_med[0.005] - 1.9978) < 5e-5
    eqs_r = [run_cold(p, a, b, 0.005, sd, rand=True)[0] for sd in range(30)]
    summarize("cold_random_elig cost=0.500%", eqs_r, dates, ret_yrs, ew_w)
    # entry AMT distribution, pooled 30 seeds baseline (picks cost-independent)
    alltr = [tr for trs in base_trades for tr in trs]  # entries incl. open at end: (t,i,amt,entcap,f)
    amts = np.array([tr[2] for tr in alltr]); entcap = np.array([tr[3] for tr in alltr])
    ok = np.isfinite(amts) & (amts > 0)
    print(f"ENTRY1322 pooled_entries={len(alltr)} per_seed_med={np.median([len(x) for x in base_trades]):.0f} "
          f"amt_missing_n={int((~ok).sum())} amt_missing_share={float((~ok).mean()):.4f} "
          f"missing_entry_days={sorted(set(p.days[tr[0]] for tr in alltr if not (np.isfinite(tr[2]) and tr[2]>0)))}")
    A = amts[ok]
    print(f"ENTRYAMT1322 yuan med={np.median(A):.0f} p10={np.percentile(A,10):.0f} p25={np.percentile(A,25):.0f} "
          f"p75={np.percentile(A,75):.0f} p90={np.percentile(A,90):.0f} mean={np.mean(A):.0f} min={A.min():.0f}")
    print(f"ENTCAP1322 med={np.median(entcap):.4f} p10={np.percentile(entcap,10):.4f} p90={np.percentile(entcap,90):.4f} (1/8=0.1250 at start)")
    for y in range(2021, 2027):
        sel = [tr[2] for tr in alltr if p.days[tr[0]][:4] == str(y) and np.isfinite(tr[2]) and tr[2] > 0]
        nall = sum(1 for tr in alltr if p.days[tr[0]][:4] == str(y))
        if sel:
            print(f"ENTRYAMT1322 yr{y} n={nall} n_ok={len(sel)} med_yuan={np.median(sel):.0f} p10={np.percentile(sel,10):.0f} p90={np.percentile(sel,90):.0f}")
    for cap in CAPS:
        print(f"MEDCAP1322 cap={cap:.3%} median_trade_AUM_formula_cap_x_amtmed_x8={cap*np.median(A)*8:.0f} "
              f"p10_trade_AUM={cap*np.percentile(A,10)*8:.0f} p90_trade_AUM={cap*np.percentile(A,90)*8:.0f} "
              f"median_maxAUM_fullfill_actual_entcap={np.median(cap*A/entcap[ok]):.0f}")
    # participation at baseline entcap (descriptive, before f feedback)
    for aum in AUMS:
        part = entcap[ok] * aum / A
        print(f"PART1322 aum={aum:.0f} participation med={np.median(part):.4%} p90={np.percentile(part,90):.4%} "
              + " ".join(f"share_gt_{cap:.1%}={float((part>cap).mean()):.4f}" for cap in CAPS))
    # capacity grid 0.5% cost
    for cap in CAPS:
        for aum in AUMS:
            eqs = []; fs = []
            for sd in range(30):
                eq, trs, ens = run_cold_cap(p, a, b, 0.005, sd, aum=aum, cap=cap, cand=cand)
                eqs.append(eq); fs += [e[4] for e in ens]
            fs = np.array(fs)
            tm = summarize(f"cold_cap cap={cap:.3%} aum={aum:.0f} cost=0.500%", eqs, dates, ret_yrs, ew_w)
            print(f"DECAY1322 cap={cap:.3%} aum={aum:.0f} term_med={tm:.4f} vs_base_ratio={tm/base_med[0.005]:.4f} "
                  f"f_med={np.median(fs):.4f} f_mean={np.mean(fs):.4f} share_f_lt1={float((fs<1-1e-12).mean()):.4f} "
                  f"share_f_lt0.5={float((fs<0.5).mean()):.4f}")
    # missing-AMT sensitivity: worst cell f=0 for missing
    eqs = [run_cold_cap(p, a, b, 0.005, sd, aum=1e8, cap=0.005, cand=cand, missing_f=0.0)[0]
           for sd in range(30)]
    summarize("cold_cap cap=0.500% aum=100000000 missing_f0 cost=0.500%", eqs, dates, ret_yrs, ew_w)
    print("TRIALS1322 trials=1 descriptive capacity grid; AUM 5 x cap 3 =15 cells pre-declared not searched, "
          "no best-cell selection, 0 new strategy parameters; baseline inherited maskA (hist ~15000 param sets selection bias remains)")
    print("NOTE1322 exit participation uncapped and no price-impact beyond fill scaling (optimistic); "
          "slot yuan uses initial AUM x entcap (compounding slot, no external flows/rebalance to fixed AUM); "
          "unfilled cash earns 0 and slot stays occupied full hold10 (no re-pick); AMT is full-day amount, "
          "entry at close so same-day participation is ex-post approximation, intraday/close-auction liquidity unverified; "
          "2026-12-09..11 AMT missing unverified, f=1 main counted + f=0 sensitivity; isST placeholder those days unverified (942); "
          "delisted final-crash, dividends, slippage beyond fixed cost unverified; pseudo-OOS. Paper only, no orders.")
    print("DONE1322")

if __name__ == "__main__":
    main()
