#!/usr/bin/env python3
"""1324 cold-pool worst-scenario stress: 2015 / 2018 / 2024-01-02 stampede
segments, max drawdown + recovery time (paper only, no orders).

Frozen rule, 0 new parameters: maskA 8 slots hold10 lag1 close buy, sealed
limit-up unbuyable, limit-down/suspension deferral, gate above[t-1].
30 seeds, costs 0.25/0.5/1% (0.5% main). Baseline full period on 942 v3_ext
panel 2021-01-04..2026-12-11 must reproduce terminal median ~1.9978 at 0.5%.

Segments:
- 2015 crash (2015-06-15..2015-09-30, recovery to 2016-06): attempted on
  local 9y panel cache_full5_9y.npz + bs_aligned_9y.npz. Coverage is checked
  and printed; if 2015 is absent the segment is reported UNAVAILABLE with
  evidence, no numbers invented.
- 2018 full year + recovery to 2019-06-30: same 9y panel, maskA recomputed
  by the same Panel class (same definition). Panel starts 2018-01-02, so
  elig (nhist>=120) / maskA are empty in early 2018 (warm-up gap) and the
  book is empty then: exposure understated vs a true 2018 start, labelled.
  Universe is the same 3446-name v2 list applied back to 2018 (names delisted
  before the list was built may be missing; PIT isST in 9y bs file) --
  differences vs v2 unverified.
- 2024-01-02..2024-02-08 stampede + recovery to 2024-12-31: v3 panel, two
  calibers: (A) continuous full-period curve slice, (B) fresh start at
  2024-01-02 (empty-book ramp bias).

Per segment: terminal factor median/p10/p90, in-segment MDD median/p10/p90
(running peak incl. pre-segment point), recovery = first day equity reaches
the pre-segment high (max equity strictly before segment start; fresh start
target=1.0), reported as trading days from segment start and from in-segment
trough, median over recovered seeds + n_recovered/30 within recovery horizon
(unrecovered = not recovered by horizon), EW (main-board equal weight, panel
mret) same segment factor/MDD/recovery, trades exiting in segment pooled
over 30 seeds (count/30, win = gross-cost>0).
Panel/engine reused verbatim from ~/workspace/helper981/run.py.
Offline: reads local npz only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, mdd, stats, weekly_log = h.Panel, h.run_cold, h.mdd, h.stats, h.weekly_log

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def f3(v): return f"{v[0]:.4f}/{v[1]:.4f}/{v[2]:.4f}"

def seg_stats(eqs, dates, i0, i1, irec, pre_eq, pre_high, label, cost):
    """eqs (30,T) curve aligned to dates; segment idx i0..i1, recovery search
    i0..irec; pre_eq/pre_high (30,) equity day before segment / max before."""
    fac, mdds, trough_i, rec_from_start, rec_from_trough, rec_date = [], [], [], [], [], []
    for k in range(len(eqs)):
        e = eqs[k]
        fac.append(e[i1] / pre_eq[k])
        seg = np.concatenate([[pre_eq[k]], e[i0:i1 + 1]])
        pk = np.maximum.accumulate(seg)
        dd = seg / pk - 1
        mdds.append(dd.min()); trough_i.append(i0 - 1 + int(np.argmin(dd)))
        lo = max(i0, trough_i[-1] + 1)  # recovery searched after trough only
        hit = np.where(e[lo:irec + 1] >= pre_high[k])[0] if lo <= irec else []
        if len(hit):
            ri = lo + int(hit[0])
            rec_from_start.append(ri - i0); rec_from_trough.append(ri - trough_i[-1])
            rec_date.append(dates[ri])
    nrec = len(rec_from_start)
    rfs = float(np.median(rec_from_start)) if nrec else float('nan')
    rft = float(np.median(rec_from_trough)) if nrec else float('nan')
    rdate = sorted(rec_date)[len(rec_date) // 2] if rec_date else "NA"
    tr_dates = [dates[t] for t in trough_i]
    print(f"SEG1324 {label} cost={cost:.3%} seg={dates[i0]}..{dates[i1]} ndays={i1-i0+1} "
          f"rec_horizon={dates[irec]} term_med/p10/p90={f3(stats(fac))} "
          f"mdd_med/p10/p90={f3(stats(mdds))} trough_date_med={sorted(tr_dates)[len(tr_dates)//2]} "
          f"pre_high_over_pre_eq_med={np.median(pre_high/pre_eq):.4f} "
          f"recovered={nrec}/30 rec_days_from_start_med={rfs:.1f} rec_days_from_trough_med={rft:.1f} "
          f"rec_date_med={rdate}")
    return fac, mdds, nrec, rfs, rft

def ew_seg(p, i0, i1, irec, dates, label):
    """EW curve normalized 1.0 at day before i0; pre-high from curve start a0=0
    is not meaningful, so target = pre-segment level 1.0 (labelled)."""
    lvl = np.cumprod(1 + p.mret)  # lvl[t]/lvl[t-1] = 1+mret[t]
    e = lvl / lvl[i0 - 1]
    seg = np.concatenate([[1.0], e[i0:i1 + 1]])
    dd = seg / np.maximum.accumulate(seg) - 1
    ti = i0 - 1 + int(np.argmin(dd))
    lo = max(i0, ti + 1)
    hit = np.where(e[lo:irec + 1] >= 1.0)[0] if lo <= irec else []
    rec = f"rec_days_from_start={lo+int(hit[0])-i0} rec_days_from_trough={lo+int(hit[0])-ti} rec_date={dates[lo+int(hit[0])]}" if len(hit) else "recovered=0 rec=NA"
    print(f"EWSEG1324 {label} seg={dates[i0]}..{dates[i1]} term={e[i1]:.4f} mdd={dd.min():.4f} "
          f"trough={dates[ti]} rec_horizon={dates[irec]} {rec} (target=pre-seg level)")

def trade_stats(trs, i0, i1, cost, label):
    sel = [r for t in trs for (en, x, i, r, c) in t if i0 <= x <= i1]
    win = float(np.mean([r - cost > 0 for r in sel])) if sel else float('nan')
    print(f"TRADES1324 {label} cost={cost:.3%} n_per_seed={len(sel)/30:.1f} pooled={len(sel)} winrate={win:.4f}")

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1324 frozen cold maskA 8slot hold10 lag1 close, gate above[t-1], sealed-LU "
          "unbuyable, LD deferral; 0 new params; segments 2015(if data)/2018/2024-01-02 stampede; "
          "mdd in-segment running peak incl pre-seg point; recovery target=pre-seg high "
          "(max eq before seg start, fresh=1.0), days from seg start and from trough, "
          "median over recovered seeds; EW target=pre-seg level")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1324 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")

    store = {}
    for cost in (0.0025, 0.005, 0.01):
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = run_cold(p, a, b, cost, sd)
            eqs.append(eq); trs.append(tr)
        eqs = np.array(eqs); store[cost] = (eqs, trs)
        tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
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
        print(f"FULL1324 cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} "
              f"seg24-26={seg['24-26']:.4f} " + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027)) +
              f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
              f"ntr_med={np.median(ntr):.1f} winrate_pooled={np.mean(wins):.4f} ntr_pooled={len(wins)}")
    base = float(np.median(store[0.005][0][:, -1]))
    print(f"BASELINE1324 cost=0.500% term_med={base:.4f} expected~1.9978 diff={base-1.9978:+.4f}")

    # ---- 2024-01-02 stampede, v3 panel, calibers A (slice) + B (fresh) ----
    s0, s1, srec = p.di["2024-01-02"], p.di["2024-02-08"], p.di["2024-12-31"]
    for cost in (0.0025, 0.005, 0.01):
        eqs, trs = store[cost]  # aligned to a..b; convert idx
        pre_eq = eqs[:, s0 - 1 - a]; pre_high = eqs[:, :s0 - a].max(axis=1)
        seg_stats(eqs, dates, s0 - a, s1 - a, srec - a, pre_eq, pre_high,
                  "2024stampede_A_slice", cost)
        if cost == 0.005:
            trade_stats([[ (en, x, i, r, c) for (en, x, i, r, c) in t] for t in trs],
                        s0, s1, cost, "2024stampede_A_slice(exit-in-seg)")
            # extended recovery check to panel end (extra, beyond horizon)
            seg_stats(eqs, dates, s0 - a, s1 - a, b - a, pre_eq, pre_high,
                      "2024stampede_A_slice_extrec_to2026-12-11", cost)
    ew_seg(p, s0, s1, srec, p.days, "2024stampede")
    for cost in (0.0025, 0.005, 0.01):
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = run_cold(p, s0, srec, cost, sd)
            eqs.append(eq); trs.append(tr)
        eqs = np.array(eqs); fdates = p.days[s0:srec + 1]
        seg_stats(eqs, fdates, 0, s1 - s0, srec - s0, np.ones(30), np.ones(30),
                  "2024stampede_B_fresh", cost)
        if cost == 0.005:
            trade_stats(trs, s0, s1, cost, "2024stampede_B_fresh(exit-in-seg)")
            print(f"FRESH2024 end2024_term_med/p10/p90={f3(stats(eqs[:, -1]))} "
                  f"mdd_to2024-12-31_med={stats([mdd(e) for e in eqs])[0]:.4f}")

    # ---- 9y panel: coverage check, 2015 availability, 2018 segment ----
    c9 = os.path.expanduser('~/workspace/18w-work/data/cache_full5_9y.npz')
    b9 = os.path.expanduser('~/workspace/18w-work/bs_aligned_9y.npz')
    d9 = np.load(c9, allow_pickle=False); days9 = [str(x)[:10] for x in d9["days"]]
    print(f"PANEL9Y files={c9} + {b9} days={days9[0]}..{days9[-1]} T={len(days9)} "
          f"N={len(d9['syms'])} has2015={any(x.startswith('2015') for x in days9)} "
          f"has2018={any(x.startswith('2018') for x in days9)}")
    if not any(x.startswith('2015') for x in days9):
        print("SEG2015 UNAVAILABLE local 9y panel starts 2018-01-02, no 2015-06-15..2015-09-30 "
              "data on disk; 2015 numbers NOT computed (unverified, not invented)")
    q = Panel(c9, b9)
    for f in q.files:
        print(f"MANIFEST9Y {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    elig_n = q.elig.sum(axis=1); mask_n = q.maskA.sum(axis=1)
    first_elig = q.days[int(np.argmax(elig_n > 0))] if (elig_n > 0).any() else "NA"
    first_mask = q.days[int(np.argmax(mask_n > 0))] if (mask_n > 0).any() else "NA"
    for yr in ("2018", "2019"):
        idx = [t for t, x in enumerate(q.days) if x.startswith(yr)]
        print(f"COVER9Y {yr} ndays={len(idx)} elig_med={np.median(elig_n[idx]):.0f} "
              f"elig_min={elig_n[idx].min()} maskA_med={np.median(mask_n[idx]):.0f} "
              f"maskA_zero_days={int((mask_n[idx] == 0).sum())} gate_above_frac={q.above[idx].mean():.4f} "
              f"isST_med={np.median(q.ISST[idx].sum(axis=1)):.0f}")
    print(f"COVER9Y first_elig_day={first_elig} first_maskA_day={first_mask} "
          f"panel_start={q.days[0]} (warm-up: nhist>=120 + r20/off60 history absent before panel start)")
    # overlap sanity: 9y vs v3 EW 2021-2026 (universe/ST口径差异量级, descriptive)
    o0, o1 = q.di["2021-01-04"], q.di["2026-12-08"]
    ew9 = float(np.prod(1 + q.mret[o0 + 1:o1 + 1]))
    ew3 = float(np.prod(1 + p.mret[a + 1:p.di["2026-12-08"] + 1]))
    print(f"OVERLAP9Y EW 2021-01-04..2026-12-08 9y={ew9:.4f} v3={ew3:.4f} ratio={ew9/ew3:.4f} "
          f"(same 3446 syms; price/ST口径差异未核实)")
    t0 = q.di["2018-01-02"]
    t1 = max(t for t, x in enumerate(q.days) if x <= "2018-12-31")
    trec = max(t for t, x in enumerate(q.days) if x <= "2019-06-30")
    for cost in (0.0025, 0.005, 0.01):
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = run_cold(q, t0, trec, cost, sd)
            eqs.append(eq); trs.append(tr)
        eqs = np.array(eqs); qdates = q.days[t0:trec + 1]
        seg_stats(eqs, qdates, 0, t1 - t0, trec - t0, np.ones(30), np.ones(30),
                  "2018_fresh(panel-start,warmup-gap)", cost)
        if cost == 0.005:
            trade_stats(trs, t0, t1, cost, "2018(exit-in-seg)")
            print(f"FRESH2018 rec_end_term_med/p10/p90={f3(stats(eqs[:, -1]))} "
                  f"mdd_to_rec_end_med={stats([mdd(e) for e in eqs])[0]:.4f} "
                  f"eq_at_2018end_med={np.median(eqs[:, t1 - t0]):.4f}")
    ew_seg(q, t0 + 1, t1, trec, q.days, "2018")
    print("TRIALS1324 trials=0 new parameters, 0 search; frozen rule, descriptive stress segments only; "
          "historical selection ~15000 param sets (predecessor count, unverified here) still applies to rule choice")
    print("NOTE1324 2015 segment unavailable: local 9y panel covers 2018-01-02..2026-12-08 only, "
          "2015 crash NOT tested (unverified); 2018 book empty until elig/maskA warm-up completes "
          "(see COVER9Y), exposure understated, universe=3446 v2 list applied back (2018-only delisted "
          "names may be missing, survivorship unverified), 9y PIT isST vs v2 unverified; 2024 slice "
          "pre-high includes full 2021-2023 curve; fresh calibers have empty-book ramp bias; "
          "2026-12-09..11 isST placeholder False/amount NaN unverified; delisted final-crash "
          "completeness unverified; dividend adjustment unverified; slippage beyond fixed cost "
          "unverified; 8-slot book conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1324")

if __name__ == "__main__":
    main()
