#!/usr/bin/env python3
"""1133 W4 intraday/overnight decomposition (descriptive only, paper, no orders).

Correction vs task shorthand: current W4 (981/1124 engine) is NOT same-day
open-buy/close-sell. It buys at entry-day open (signal = prior-day limit-up,
open/prev-close in [0.960,0.970]) and sells at NEXT trading day close
(deferred while limit-down/suspended). Exact log decomposition per trade:
  gap_pre       = log(O[en]/Cf[en-1])          NOT held (entry discount, by
                                                construction -4%..-3% simple)
  intra_entry   = log(Cf[en]/O[en])            held, entry-day intraday
  overnight     = sum_{d=en+1..x} log(O[d]/Cf[d-1])   held overnight(s)
  intra_rest    = sum_{d=en+1..x} log(Cf[d]/O[d])     held, exit/deferred-day
                                                intraday
  total_held    = intra_entry+overnight+intra_rest = log(Cf[x]/O[en])
  from_prevclose= gap_pre+total_held = log(Cf[x]/Cf[en-1])
Identity asserted per trade. Engine/selection/seeds/lot-f/costs verbatim
981 via 1124 (W4 leg only); panel 942 ext to 2026-12-11 (12-09..11 isST
placeholder False, unverified). Window 2021-01-04..2026-12-11.
trials=1 descriptive decomposition, 0 searched, 0 new parameters.
Offline, local npz only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, weekly_log, mdd, stats = h.Panel, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
COMP = ["gap_pre_notheld", "intra_entry", "overnight_held", "intra_rest"]

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def components(p, en, i, x):
    gap = np.log(p.O[en, i] / p.Cf[en - 1, i])
    ie = np.log(p.Cf[en, i] / p.O[en, i])
    ov = sum(np.log(p.O[d, i] / p.Cf[d - 1, i]) for d in range(en + 1, x + 1))
    ir = sum(np.log(p.Cf[d, i] / p.O[d, i]) for d in range(en + 1, x + 1))
    return np.array([gap, ie, ov, ir])

def curve_stats(name, eqs, dates, ret_yrs, ew_w):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = {nm: float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
           for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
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
    roll = {f"{y0}-{y0+1}": float(np.prod(1 + r[(ret_yrs >= y0) & (ret_yrs <= y0 + 1)]))
            for y0 in range(2021, 2025)}
    print(f"CURVE1133 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          f"mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
          + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
    return tm

def comp_line(tag, C):
    """C: (n,4) log components. Print sum/mean/median/win per component + totals."""
    tot = C[:, 1:].sum(1); fpc = C.sum(1)
    parts = []
    for j, nm in enumerate(COMP):
        v = C[:, j]
        parts.append(f"{nm}[sumlog={v.sum():.4f} meanlog={v.mean():.4f} medlog={np.median(v):.4f} "
                     f"mean_simple={np.expm1(v).mean():.4f} win={np.mean(v > 0):.4f}]")
    print(f"DECOMP1133 {tag} n={len(C)} " + " ".join(parts)
          + f" total_held[sumlog={tot.sum():.4f} meanlog={tot.mean():.4f} medlog={np.median(tot):.4f} "
            f"mean_simple={np.expm1(tot).mean():.4f} med_simple={np.median(np.expm1(tot)):.4f} win={np.mean(tot > 0):.4f}] "
            f"from_prevclose[sumlog={fpc.sum():.4f} meanlog={fpc.mean():.4f} mean_simple={np.expm1(fpc).mean():.4f} win={np.mean(fpc > 0):.4f}] "
            f"share_of_held_sumlog intra_entry={C[:,1].sum()/tot.sum():.4f} overnight={C[:,2].sum()/tot.sum():.4f} intra_rest={C[:,3].sum()/tot.sum():.4f}")
    return tot

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = h.w4_events(p, a, b)
    sigs = [(en, i, op, x) for en in sorted(by) for (i, op, x) in by[en]]
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={len(sigs)} "
          f"span_days_dist={ {int(s): int(sum(1 for en,i,op,x in sigs if x-en==s)) for s in sorted(set(x-en for en,i,op,x in sigs))} }")
    print("CONV1133 W4 current=buy entry-day open (prev-day limit-up, no LU in prior 2d per 981 LU[en-1]&~LU[en-2], "
          "rp60<=0.5, main-board, PIT non-ST, prev close>=3, open/prevclose in [0.960,0.970]), sell NEXT-day close "
          "(limit-down/suspension deferred), single ticket, 1万 lot fraction f, cap*=1+f*(r-cost); "
          "decomp log-exact gap_pre(not held)/intra_entry/overnight_held/intra_rest; panel942ext 12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1133 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")

    # ---- all-signal event-level decomposition ----
    C = np.array([components(p, en, i, x) for en, i, op, x in sigs])
    tot = C[:, 1:].sum(1)
    ident = np.max(np.abs(tot - np.array([np.log(p.Cf[x, i] / p.O[en, i]) for en, i, op, x in sigs])))
    gap_ok = bool(np.all((C[:, 0] >= np.log(0.96) - 1e-12) & (C[:, 0] <= np.log(0.97) + 1e-12)))
    print(f"IDENT1133 max_abs_log_identity_err={ident:.3e} gap_in_[log0.96,log0.97]={gap_ok} "
          f"open_missing_in_spans={sum(1 for en,i,op,x in sigs for d in range(en,x+1) if not (np.isfinite(p.O[d,i]) and p.O[d,i]>0))}")
    assert ident < 1e-12 and gap_ok
    comp_line("all_signals", C)
    yrs_sig = np.array([int(p.days[en][:4]) for en, i, op, x in sigs])
    for y in range(2021, 2027):
        m = yrs_sig == y
        if m.sum(): comp_line(f"all_signals_yr{y}", C[m])
    for nm, m in (("seg21-23", yrs_sig <= 2023), ("seg24-26", yrs_sig >= 2024)):
        comp_line(f"all_signals_{nm}", C[m])

    # ---- head trades, all signals ----
    r_simple = np.expm1(tot); order = np.argsort(-r_simple)
    pos_sum = r_simple[r_simple > 0].sum(); net_log = tot.sum()
    for k in (1, 5, 10, 20, 30):
        idx = order[:k]
        print(f"HEAD1133 all_signals top{k} share_of_positive_simple_sum={r_simple[idx].sum()/pos_sum:.4f} "
              f"share_of_net_sumlog={tot[idx].sum()/net_log:.4f} sum_simple={r_simple[idx].sum():.4f} "
              f"sumlog_total_held={tot[idx].sum():.4f} comp_sumlog gap_pre={C[idx,0].sum():.4f} intra_entry={C[idx,1].sum():.4f} "
              f"overnight={C[idx,2].sum():.4f} intra_rest={C[idx,3].sum():.4f} "
              f"years={ {int(y): int((yrs_sig[idx]==y).sum()) for y in sorted(set(yrs_sig[idx]))} }")
    print(f"HEAD1133 all_signals positives n={int((r_simple>0).sum())} sum_simple_pos={pos_sum:.4f} "
          f"negatives n={int((r_simple<0).sum())} sum_simple_neg={r_simple[r_simple<0].sum():.4f} "
          f"bottom10_sum_simple={r_simple[order[-10:]].sum():.4f} max_simple={r_simple.max():.4f} min_simple={r_simple.min():.4f}")
    for rank, idx in enumerate(order[:10], 1):
        en, i, op, x = sigs[idx]
        print(f"TOP1133 rank{rank} entry={p.days[en]} exit={p.days[x]} sym={p.syms[i]} r_simple={r_simple[idx]:.4f} "
              f"gap_pre={C[idx,0]:.4f} intra_entry={C[idx,1]:.4f} overnight={C[idx,2]:.4f} intra_rest={C[idx,3]:.4f}")

    # ---- executed curves (30 seeds) + random control, cost tiers ----
    store = {}
    for cost in COSTS:
        eqs, eqs_r, ntr, trades_all = [], [], [], []
        for sd in range(30):
            eq, tr = h.run_w4(p, a, b, cost, sd, by)
            eqs.append(eq); ntr.append(len(tr))
            if cost == 0.005: trades_all.append(tr)
            eqr, _ = h.run_w4(p, a, b, cost, sd, by, rand=True)
            eqs_r.append(eqr)
        store[cost] = (np.array(eqs), np.array(eqs_r), trades_all)
        tm, t10, t90 = stats(np.array(eqs)[:, -1])
        rm, r10, r90 = stats(np.array(eqs_r)[:, -1])
        # paired weekly diff t W4 vs random (same seed)
        dts = []
        for sd in range(30):
            lw = weekly_log(eqs[sd], dates); lr = weekly_log(eqs_r[sd], dates)
            df = pd.concat([lw, lr], axis=1, join='inner').dropna()
            d = (df.iloc[:, 0] - df.iloc[:, 1]).values
            dts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
        print(f"LEG1133 w4 cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} ntr_med={np.median(ntr):.0f} ntr_seed0={ntr[0]} "
              f"random_same_days term_med={rm:.4f} p10={r10:.4f} p90={r90:.4f} vsRandom_weekly_t_med={np.median(dts):.2f}")
        curve_stats(f"w4 cost={cost:.3%}", eqs, dates, ret_yrs, ew_w)
        curve_stats(f"random cost={cost:.3%}", eqs_r, dates, ret_yrs, ew_w)

    # ---- executed-trade decomposition (0.5%, 30 seeds pooled + capital attribution) ----
    eqs, _, trades_all = store[0.005]
    pooled = []
    head_share = {k: [] for k in (1, 5, 10, 20)}
    alloc_comp = []   # per-seed allocated log-terminal by component
    for sd, tr in enumerate(trades_all):
        rows = []
        for (en, x, i, r, capb, f, px) in tr:
            c = components(p, en, i, x); pooled.append(c)
            lf = np.log(1 + f * (r - 0.005)); rows.append((lf, c, f))
        tot_lf = sum(lf for lf, c, f in rows)
        srt = sorted(rows, key=lambda z: -z[0])
        for k in head_share:
            head_share[k].append(sum(lf for lf, c, f in srt[:k]) / tot_lf)
        alloc = np.zeros(4)
        for lf, c, f in rows:
            th = c[1:].sum()
            if abs(th) > 1e-12: alloc[1:] += lf * c[1:] / th
        alloc_comp.append(alloc)
    Cp = np.array(pooled)
    comp_line("executed_pooled_30seeds_cost0.5", Cp)
    yrs_pool = np.array([int(p.days[en][:4]) for tr in trades_all for (en, x, i, r, capb, f, px) in tr])
    for y in range(2021, 2027):
        m = yrs_pool == y
        if m.sum(): comp_line(f"executed_pooled_yr{y}", Cp[m])
    alloc_comp = np.array(alloc_comp); logterm = np.log(eqs[:, -1])
    print(f"ALLOC1133 capital log-terminal med={np.median(logterm):.4f} allocated med intra_entry={np.median(alloc_comp[:,1]):.4f} "
          f"overnight={np.median(alloc_comp[:,2]):.4f} intra_rest={np.median(alloc_comp[:,3]):.4f} "
          f"alloc_sum_med={np.median(alloc_comp[:,1:].sum(1)):.4f} (proportional allocation lf*comp/total_held per trade, descriptive; "
          f"gap_pre not held, allocation 0 by construction)")
    for k in (1, 5, 10, 20):
        v = np.array(head_share[k])
        print(f"HEAD1133 executed top{k} share_of_log_terminal med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}")
    fs = np.array([f for tr in trades_all for (en, x, i, r, capb, f, px) in tr])
    print(f"LOT1133 f mean={fs.mean():.4f} med={np.median(fs):.4f} p10={np.percentile(fs,10):.4f} frac_f_lt0.5={np.mean(fs<0.5):.4f} n_pooled={len(fs)}")

    got = float(np.median(store[0.005][0][:, -1]))
    assert abs(got - 3.4146) < 5e-5, got
    print(f"ASSERT1133 w4 term_med 0.25/0.5/1% = " + "/".join(f"{np.median(store[c][0][:,-1]):.4f}" for c in COSTS)
          + " expected 0.5% = 3.4146 (1124 base W4 leg)")
    print("TRIALS1133 trials=1 descriptive decomposition, 0 searched, 0 new strategy parameters; selection/engine inherited 945/955 via 981, panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE1133 Dec2026 to 2026-12-11, 12-09..11 isST placeholder False unverified; auction fill at [0.960,0.970] open unverified; "
          "adjusted O/Cf dividend treatment unverified; delisted final-crash completeness unverified; slippage beyond fixed cost unverified; "
          "all-signal stats ignore single-ticket sequencing/capital/lot-f (executed pooled + capital allocation given separately); "
          "proportional capital allocation is descriptive accounting, not a tradable segment curve. Paper only, no orders.")
    print("DONE1133")

if __name__ == "__main__":
    main()
