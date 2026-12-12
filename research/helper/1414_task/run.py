#!/usr/bin/env python3
"""1414 unified-caliber summary of all main lines, paper only, no orders.
Three legs recomputed here with helper981 engine (cold_A 8slot hold10 lag1 /
W4 open[0.96,0.97] next-close / panic LD>=50 3slot hold10), panel helper942
*_v3_ext.npz, window 2021-01-04..2026-12-11, 30 seeds, costs 0.25/0.5/1%.
R1 (pool split) and R2 (announcement narrow) numbers are CITED verbatim from
already-delivered 1393_task/output.txt and 1398_task/output.txt (parsed below,
not recomputed). EW = main-board equal weight gross (no turnover cost).
0 new parameters. Offline."""
import math, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
import numpy as np
from run import Panel, mdd, stats, weekly_log, run_cold, w4_events, run_w4, run_panic

p = Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
          os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = p.days[a:b+1]; yrs = np.array([int(x[:4]) for x in dates[1:]])
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
ew_r = ew[1:]/ew[:-1]-1; ew_w = weekly_log(ew, dates)
print(f"ITEM1414 WINDOW {dates[0]}..{dates[-1]} ndays={len(dates)} seeds=30 costs=0.25/0.5/1%")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ew_r[yrs<=2023]):.4f} "
      f"seg24-26={np.prod(1+ew_r[yrs>=2024]):.4f} " +
      " ".join(f"yr{y}={np.prod(1+ew_r[yrs==y]):.4f}" for y in range(2021, 2027)))

def seg_yr(eq):
    r = eq[1:]/eq[:-1]-1
    return (np.prod(1+r[yrs<=2023]), np.prod(1+r[yrs>=2024]),
            [np.prod(1+r[yrs==y]) for y in range(2021, 2027)])

def wt(eq):
    w = weekly_log(eq, dates); d = (w - ew_w).dropna(); w = w.dropna()
    t = lambda v: float(v.mean()/(v.std(ddof=1)/math.sqrt(len(v)))) if len(v) > 2 and v.std(ddof=1) > 0 else float("nan")
    return t(w), t(d), len(w)

by = w4_events(p, a, b)
w4_sig = sum(len(v) for v in by.values())
for name in ["cold", "w4", "panic"]:
    for cost in [0.0025, 0.005, 0.01]:
        terms, mdds, segs, yrl, tsl, tvs, ntr = [], [], [], [], [], [], []
        for s in range(30):
            if name == "cold": eq, tr = run_cold(p, a, b, cost, s)
            elif name == "w4": eq, tr = run_w4(p, a, b, cost, s, by)
            else: eq, tr, pdays = run_panic(p, a, b, cost, s)
            terms.append(eq[-1]); mdds.append(mdd(eq)); ntr.append(len(tr))
            sg1, sg2, yl = seg_yr(eq); segs.append((sg1, sg2)); yrl.append(yl)
            t1, t2, nw = wt(eq); tsl.append(t1); tvs.append(t2)
        tm, tp10, tp90 = stats(terms)
        print(f"LEG1414 {name} cost={cost*100:.3f}% term_med={tm:.4f} p10={tp10:.4f} p90={tp90:.4f} "
              f"mdd_med={np.median(mdds):.4f} seg21-23={np.median([x[0] for x in segs]):.4f} "
              f"seg24-26={np.median([x[1] for x in segs]):.4f} " +
              " ".join(f"yr{y}={np.median([x[y-2021] for x in yrl]):.4f}" for y in range(2021, 2027)) +
              f" weekly_t_self_med={np.median(tsl):.2f} vsEW_t_med={np.median(tvs):.2f} "
              f"weeks={nw} ntr_med={np.median(ntr):.1f}")
print(f"SAMPLE1414 w4_signals={w4_sig} w4_entry_days={len(by)} panic_days={len(pdays)} "
      f"panic_first={pdays[0]} panic_last={pdays[-1]}")
# Cited (not recomputed): R1 from 1393, R2 from 1398 delivered outputs
base = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0717-1213/stage")
for tag, fn, keys in [("CITE1393_R1", f"{base}/1393_task/output.txt", ["FUNNEL1393 events", "R1_1393"]),
                      ("CITE1398_R2", f"{base}/1398_task/output.txt", ["FUNNEL1398 both", "EVENT1398 both", "BASKET1398 both"])]:
    print(f"--- {tag} source={fn} (cited verbatim, not recomputed) ---")
    for line in open(fn):
        if any(line.startswith(k) for k in keys):
            print(line.rstrip())
print("TRIALS1414 0 new parameters; frozen legs; R1/R2 cited from 1393/1398; not OOS")
print("NOTE1414 2026-12-09..11 isST placeholder/amount NaN unverified; delisted final-crash, "
      "dividend adjustment, fill/slippage beyond fixed cost unverified; EW gross no turnover cost. Paper only.")
print("DONE1414")
