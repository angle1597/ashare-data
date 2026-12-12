#!/usr/bin/env python3
"""1033 W4 parameter-neighborhood heatmaps; descriptive only, no selection.
Engine imported from ~/workspace/helper981/run.py (Panel/run_w4/w4_events/
summarize/weekly_log/stats/mdd; 945/949/955 frozen lineage). Panel 942 ext
2021-01-04..2026-12-11 (2026-12-09..11 isST placeholder False, amount/
turnover NaN, unverified). 30 seeds, costs 0.25/0.5/1% roundtrip.

Frozen W4 baseline: prev-day limit-up, no limit-up t-2, main board, PIT
non-ST at en-1, price>=3, rp60(en-1)<=0.5, open/prev-close in [0.96,0.97]
buy at open en, sell close en+1 (limit-down/no-price defer), single ticket,
seed pick among same-day signals, 1wan 100-share lot fraction f (f=0
unbuyable but occupies ticket), entry blocked while holding and on exit day.

Neighborhood (declared grid, trials=15 unique combos):
 Heatmap A: exit en+1/en+2/en+3  x  rp60<=0.4/0.5/0.6, band fixed [0.96,0.97]
 Heatmap B: exit en+1/en+2/en+3  x  band [0.95,0.97]/[0.96,0.97]/[0.96,0.98],
            rp60 fixed <=0.5
Overlap column (rp60=0.5, band=[0.96,0.97], 3 exits) shared -> 9+9-3=15.
Holding minus direction NOT computed: selling at en close same day as en
open buy violates T+1 (not executable); en+1 is the earliest executable
exit, so only +1/+2 extra days are shown. This is a declared truncation,
not evidence about shorter holds.
Only change vs frozen engine: w4_events_param below copies w4_events with
(hold, rp_cap, band_lo, band_hi) parameters; exit x starts at en+hold then
same limit-down/no-price defer loop. run_w4 itself is imported unchanged
(single-ticket, 1wan lot, defer via event exit day, exit-day entry block).
Baseline cell (en+1, rp60<=0.5, [0.96,0.97]) asserted event-identical to
frozen w4_events and 0.5% terminal median == 3.4146 (helper1005 W4 leg).
Highest neighborhood cell must not be claimed as passing/new main line:
grid is post-hoc descriptive, selection bias applies. Paper only, no orders.
Offline, local npz only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_w4, w4_events = h.Panel, h.run_w4, h.w4_events
summarize, weekly_log, mdd, stats = h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
HOLDS = [1, 2, 3]                      # exit = en+hold close
RPS = [0.4, 0.5, 0.6]
BANDS = [(0.95, 0.97), (0.96, 0.97), (0.96, 0.98)]

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def w4_events_param(p, a, b, hold, rp_cap, lo, hi):
    # Copy of helper981 w4_events with 3 parameters exposed (see docstring);
    # all other filters/defer logic byte-equivalent in behavior.
    by = {}
    for en in range(max(a, 2), b):
        cnd = np.where(p.LU[en-1] & ~p.LU[en-2] & p.main & p.valid[en-1] & ~p.ISST[en-1]
                       & (p.Cf[en-1] >= 3) & np.isfinite(p.rp60[en-1])
                       & (p.rp60[en-1] <= rp_cap))[0]
        lst = []
        for i in cnd:
            if not np.isfinite(p.O[en, i]) or p.O[en, i] <= 0: continue
            op = p.O[en, i] / p.Cf[en-1, i]
            if not (lo <= op <= hi): continue
            x = en + hold
            while x < p.T and (not np.isfinite(p.C[x, i]) or (p.valid[x, i] and p.R[x, i] <= -0.095)): x += 1
            if x >= p.T: continue
            lst.append((int(i), float(op), x))
        if lst: by[en] = lst
    return by

def seg_factors(eqs, ret_yrs):
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    out = []
    for m in (ret_yrs <= 2023, ret_yrs >= 2024):
        out.append(float(np.median(np.prod(1 + rets[:, m], axis=1))))
    return out

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1033 descriptive neighborhood only, trials=15 unique combos "
          "(heatA exit{en+1,en+2,en+3}xrp60{0.4,0.5,0.6} band=[0.96,0.97] fixed; "
          "heatB exit x band{[0.95,0.97],[0.96,0.97],[0.96,0.98]} rp60<=0.5 fixed; "
          "overlap 3 cells shared); minus-hold not computed (en-close sell same day "
          "as en-open buy violates T+1, not executable); 30 seeds paired across cells "
          "(same seed pick rule, pool changes cascade), costs 0.25/0.5/1% sensitivity; "
          "segments=median per-seed curve factor 2021-23/2024-26 (981 summarize口径)")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1033 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} yr2026={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")

    combos = []
    for hold in HOLDS:
        for rp in RPS: combos.append((hold, rp, 0.96, 0.97))
    for hold in HOLDS:
        for lo, hi in BANDS:
            if (lo, hi) != (0.96, 0.97): combos.append((hold, 0.5, lo, hi))
    assert len(combos) == 15 and len(set(combos)) == 15

    frozen_by = w4_events(p, a, b)
    base_by = w4_events_param(p, a, b, 1, 0.5, 0.96, 0.97)
    assert base_by == frozen_by, "baseline events differ from frozen w4_events"
    print(f"ASSERT1033 baseline events identical to frozen w4_events: "
          f"signals={sum(len(v) for v in frozen_by.values())} signal_days={len(frozen_by)}")

    cells = {}
    for hold, rp, lo, hi in combos:
        by = base_by if (hold, rp, lo, hi) == (1, 0.5, 0.96, 0.97) else w4_events_param(p, a, b, hold, rp, lo, hi)
        nsig = sum(len(v) for v in by.values()); ndays_sig = len(by)
        per_cost = {}
        for cost in COSTS:
            eqs, ntrs = [], []
            for sd in range(30):
                eq, tr = run_w4(p, a, b, cost, sd, by)
                eqs.append(eq); ntrs.append(len(tr))
            eqs = np.array(eqs)
            tm, t10, t90 = stats(eqs[:, -1])
            dm = stats([mdd(e) for e in eqs])[0]
            s1, s2 = seg_factors(eqs, ret_yrs)
            per_cost[cost] = dict(tm=tm, t10=t10, t90=t90, dm=dm, s1=s1, s2=s2,
                                  ntr_med=float(np.median(ntrs)), ntr0=ntrs[0], eqs=eqs)
            print(f"CELL1033 hold=en+{hold} rp60<={rp:.1f} band=[{lo:.2f},{hi:.2f}] cost={cost:.3%} "
                  f"signals={nsig} signal_days={ndays_sig} ntr_med={np.median(ntrs):.1f} ntr_seed0={ntrs[0]} "
                  f"term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} seg21-23={s1:.4f} seg24-26={s2:.4f}")
        cells[(hold, rp, lo, hi)] = dict(nsig=nsig, ndays=ndays_sig, per_cost=per_cost)

    base = cells[(1, 0.5, 0.96, 0.97)]["per_cost"][0.005]
    print(f"BASECHECK1033 baseline 0.5% term_med={base['tm']:.4f} expected=3.4146 diff={base['tm']-3.4146:+.4f} "
          f"p10={base['t10']:.4f} p90={base['t90']:.4f} (helper1005 W4 leg 3.4146/2.6376/4.2434)")
    assert abs(base['tm'] - 3.4146) < 5e-5, base['tm']
    summarize("w4-baseline cost=0.500%", cells[(1, 0.5, 0.96, 0.97)]["per_cost"][0.005]["eqs"], dates, ret_yrs, ew_w)

    def heat(name, col_labels, getter):
        print(f"HEAT1033 {name} rows=exit, cols={col_labels}, cell=0.5% term_med(p10,p90) signals seg21-23/seg24-26")
        for hold in HOLDS:
            row = []
            for key in getter(hold):
                c = cells[key]; m = c["per_cost"][0.005]
                row.append(f"{m['tm']:.4f}({m['t10']:.4f},{m['t90']:.4f}) sig={c['nsig']} seg={m['s1']:.4f}/{m['s2']:.4f}")
            print(f"HEAT1033 {name} en+{hold}: " + " | ".join(row))
    heat("A_rp60", "rp60<=0.4/0.5/0.6 band=[0.96,0.97]",
         lambda hold: [(hold, rp, 0.96, 0.97) for rp in RPS])
    heat("B_band", "band=[0.95,0.97]/[0.96,0.97]/[0.96,0.98] rp60<=0.5",
         lambda hold: [(hold, 0.5, lo, hi) for lo, hi in BANDS])

    all05 = [(cells[k]["per_cost"][0.005]["tm"], k) for k in combos]
    hi_tm, hi_k = max(all05); lo_tm, lo_k = min(all05)
    print(f"RANGE1033 0.5% term_med over 15 cells min={lo_tm:.4f} at hold=en+{lo_k[0]} rp60<={lo_k[1]:.1f} band=[{lo_k[2]:.2f},{lo_k[3]:.2f}] "
          f"max={hi_tm:.4f} at hold=en+{hi_k[0]} rp60<={hi_k[1]:.1f} band=[{hi_k[2]:.2f},{hi_k[3]:.2f}] "
          f"baseline=3.4146 (descriptive range only, max cell is NOT a selection/pass claim)")
    print("TRIALS1033 trials=15 unique parameter combos (2 heatmaps 3x3 sharing 3 overlap cells) "
          "x3 cost tiers (sensitivity, not search) x30 seeds; descriptive neighborhood, no parameter "
          "selection, no pass claim for any cell; historical ~15000 param sets selection bias not removed")
    print("NOTE1033 Dec2026 partial to 2026-12-11; 2026-12-09..11 isST placeholder False/amount NaN unverified (942); "
          "delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost "
          "unverified; W4 auction-band fill unverified; longer holds block more entry days (single ticket), so hold "
          "effect mixes exit timing with fewer trades; wider rp/band pools change seed picks (cascade), paired-seed "
          "not same-ticket comparison; true OOS unverified. Paper only, no orders.")
    print("DONE1033")

if __name__ == "__main__":
    main()
