"""1787 frozen-parameter pseudo-OOS test of the 62 single-stock rule (1765_task engine verbatim).

Freeze point 2025-01: all parameters fixed as in 1765 (mask pct r20>0.6 & amt20 pct<=0.2 &
off60 pct<=0.2 within elig; elig=main-board & point-in-time ~isST & RAW>=3 & hist>=120 &
61d no |r|>25%; gate=EW level>MA20 at t-1; empty slot draws 1 at random from mask[t-1]
(seeds 0-29, rng(seed,t)); buy t close full position, limit-up sealed -> substitute pend
next buyable close; hold 10 trading days, sell close, limit-down/suspension defer;
real-lot cells: 100-share lots at raw price, leftover cash idle, slip 0.1% adverse,
real fee schedule; flat cells: roundtrip cost 0.25/0.5/1%).
Segments: FULL 2021-01-04..2026-11-30 (anchor reproduction, must match 1765 or stop);
PRE fresh-start 2021-01-04..2024-12-31; POST fresh-start first trading day >=2025-01-01
..2026-11-30, empty slot, capital reset to 1 / principal, parameters unchanged.
Also slice ratios of the FULL curves at 2024/2025 year-ends (position carryover) for
reconciliation vs fresh-start. HONEST LABEL: parameters were selected after seeing the
full sample through 2026-11 in predecessor work, so POST is pseudo-OOS, not true OOS;
true OOS starts 2026-12-14 paper tracking. Description only, no passing verdict (292:
no split-half run here, do not claim candidate). Data ends 2026-11-30; 2026 = Jan-Nov.
Engine source: exec of 1765_task/run.py head (everything before its anchors section),
so selection/accounting code is byte-identical; only s0/e0/dts/GROUPS window globals
are reassigned per segment (features are trailing point-in-time on the full panel)."""
import os
_src = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1707-1213/1765_task/run.py")).read()
_head = _src.split("# ---------- anchors + full-universe")[0]
exec(compile(_head, "1765_head", "exec"))

# features / candidates on full panel (point-in-time trailing, window-independent)
mret_f, above_f, elig_f, mask_f = half_setup(None)
print(f"FUNNEL_POOL FULL elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} gate_days={int(above_f[s0:e0].sum())}/{e0-s0}")

def set_window(d0, d1):
    global s0, e0, dts, GROUPS
    s0 = min(i for i, x in enumerate(days) if x >= d0)
    e0 = max(i for i, x in enumerate(days) if x <= d1)
    dts = days[s0:e0+1]
    GROUPS = wk_groups()
    return s0, e0

def stats(name, curves, sts):
    fin = curves[:, -1]
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    eqw = np.cumprod(1+mret_f[s0:e0+1])
    we = weekly_from(eqw[None, :])[0]; w = weekly_from(curves)
    t0 = [stats_.ttest_1samp(w[k], 0).statistic for k in range(len(curves))]
    te = [stats_.ttest_rel(w[k], we).statistic for k in range(len(curves))]
    ew_ext = np.concatenate([[1.0], eqw])
    out = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
               p90=float(np.percentile(fin, 90)), mn=float(fin.min()), mx=float(fin.max()),
               fb1=float((fin < 1).mean()), fg2=float((fin >= 2).mean()),
               mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
               t0=float(np.median(t0)), te_med=float(np.median(te)),
               te_p10=float(np.percentile(te, 10)),
               ew_term=float(eqw[-1]),
               ew_mdd=float((ew_ext/np.maximum.accumulate(ew_ext)-1).min()),
               trades_med=float(np.median([x['ntr'] for x in sts])),
               entries_med=float(np.median([x['entries'] for x in sts])),
               att_med=float(np.median([x['att'] for x in sts])),
               hold_med=float(np.median([x['hold_days'] for x in sts])),
               nwk=len(GROUPS))
    print(f"SEG1787 {name} window={dts[0]}..{dts[-1]} ndays={len(dts)} nweeks={out['nwk']} "
          f"med={out['med']:.4f} p10={out['p10']:.4f} p90={out['p90']:.4f} min={out['mn']:.4f} "
          f"max={out['mx']:.4f} frac_below1={out['fb1']:.4f} frac_ge2={out['fg2']:.4f} "
          f"mdd_med={out['mdd_med']:.4f} mdd_worst={out['mdd_worst']:.4f} "
          f"trades_med={out['trades_med']:.0f} entries_med={out['entries_med']:.0f} "
          f"att_med={out['att_med']:.0f} hold_days_med={out['hold_med']:.0f} "
          f"wk_t_vs0_med={out['t0']:.3f} wk_t_vsEQW_med={out['te_med']:.3f} "
          f"wk_t_vsEQW_p10={out['te_p10']:.3f} eqw_term={out['ew_term']:.4f} eqw_mdd={out['ew_mdd']:.4f}")
    return out

from scipy import stats as stats_

def run_segment(label, d0, d1):
    set_window(d0, d1)
    cands_f = cold_cands(mask_f, elig_f, above_f)
    cands_r = cold_cands(elig_f, elig_f, above_f)
    gate_days = int(above_f[s0:e0].sum())
    print(f"FUNNEL1787 {label} window={dts[0]}..{dts[-1]} ndays={len(dts)} "
          f"elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} "
          f"mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} "
          f"mask_nonempty_days={int((mask_f[s0:e0].sum(1)>0).sum())} "
          f"gate_open_days={gate_days}/{e0-s0} cand_days={sum(1 for c in cands_f if c is not None)}")
    res, curves_by = {}, {}
    for cost in (0.0025, 0.005, 0.01):
        cur, sts, _ = run_cell(cands_f, "flat", cost)
        res[f"flat{cost}"] = stats(f"{label}_flat{cost}", cur, sts)
        curves_by[f"flat{cost}"] = cur
    for prin in (10000.0, 100000.0):
        cur, sts, fees = run_cell(cands_f, "real_lot", (prin, 0.001))
        res[f"lot{int(prin)}"] = stats(f"{label}_slip01_lot_{int(prin)}", cur, sts)
        fee_report(f"{label}_slip01_lot_{int(prin)}", fees)
        curves_by[f"lot{int(prin)}"] = cur
        rcur, rsts, _ = run_cell(cands_r, "real_lot", (prin, 0.001))
        r = stats(f"{label}_rand_slip01_lot_{int(prin)}", rcur, rsts)
        res[f"rand{int(prin)}"] = r
        print(f"RAND_INCR1787 {label} principal={int(prin)} "
              f"incr={res[f'lot{int(prin)}']['med']-r['med']:.4f} "
              f"ratio={res[f'lot{int(prin)}']['med']/r['med']:.4f} "
              f"strat_med={res[f'lot{int(prin)}']['med']:.4f} rand_med={r['med']:.4f}")
    return res, curves_by, list(dts)

# ---- FULL anchor first: must reproduce 1765 exactly or stop ----
full_res, full_curves, full_dts = run_segment("FULL", "2021-01-04", "2026-11-30")
anchor_ok = (abs(full_res["flat0.0025"]["med"]-2.9899) < 0.00005
             and abs(full_res["flat0.005"]["med"]-2.3442) < 0.00005
             and abs(full_res["flat0.01"]["med"]-1.4380) < 0.00005
             and abs(full_res["lot10000"]["med"]-2.4260) < 0.00005
             and abs(full_res["lot100000"]["med"]-2.7549) < 0.00005)
print(f"ANCHOR1787 full_flat_med={full_res['flat0.0025']['med']:.4f}/"
      f"{full_res['flat0.005']['med']:.4f}/{full_res['flat0.01']['med']:.4f} "
      f"must=2.9899/2.3442/1.4380 lot_med={full_res['lot10000']['med']:.4f}/"
      f"{full_res['lot100000']['med']:.4f} must=2.4260/2.7549 match={anchor_ok}")
if not anchor_ok:
    print("STOP anchor mismatch; segments NOT read"); raise SystemExit(1)

# ---- slice ratios of FULL curves (carryover) at year ends ----
def slice_ratio(cur, dts_, d_from, d_to):
    i1 = max(i for i, x in enumerate(dts_) if x <= d_to)
    if d_from is None:
        base = np.ones(len(cur))
    else:
        i0 = max(i for i, x in enumerate(dts_) if x <= d_from)
        base = cur[:, i0]
    r = cur[:, i1]/base
    return float(np.median(r)), float(np.percentile(r, 10)), float(np.percentile(r, 90))
for key in ("flat0.005", "lot10000", "lot100000"):
    cur = full_curves[key]
    for lab, df, dt in [("2021-24", None, "2024-12-31"), ("2025-26slice", "2024-12-31", "2026-11-30"),
                        ("2025", "2024-12-31", "2025-12-31"), ("2026JanNov", "2025-12-31", "2026-11-30")]:
        m, p10, p90 = slice_ratio(cur, full_dts, df, dt)
        print(f"SLICE1787 {key} {lab} med={m:.4f} p10={p10:.4f} p90={p90:.4f}")

# ---- PRE and POST fresh-start, frozen parameters ----
pre_res, pre_curves, pre_dts = run_segment("PRE2021-24", "2021-01-04", "2024-12-31")
for key in ("lot10000", "lot100000"):
    cur = pre_curves[key]; prev = None; parts = []
    for y in (2021, 2022, 2023, 2024):
        m, p10, p90 = slice_ratio(cur, pre_dts, prev, f"{y}-12-31")
        parts.append(f"{y}={m:.4f}"); prev = f"{y}-12-31"
    print(f"PREYEAR1787 {key} " + " ".join(parts))
post_res, post_curves, post_dts = run_segment("POST2025-26", "2025-01-01", "2026-11-30")
for key in ("flat0.005", "lot10000", "lot100000"):
    cur = post_curves[key]
    for lab, df, dt in [("2025", None, "2025-12-31"), ("2026JanNov", "2025-12-31", "2026-11-30")]:
        m, p10, p90 = slice_ratio(cur, post_dts, df, dt)
        print(f"POSTYEAR1787 {key} {lab} med={m:.4f} p10={p10:.4f} p90={p90:.4f}")
# EW yearly slices post
set_window("2025-01-01", "2026-11-30")
eqw = np.cumprod(1+mret_f[s0:e0+1])
i25 = max(i for i, x in enumerate(dts) if x <= "2025-12-31")
print(f"POSTYEAR1787 eqw 2025={eqw[i25]:.4f} 2026JanNov={eqw[-1]/eqw[i25]:.4f} term={eqw[-1]:.4f}")
print("NOTE1787 pseudo-OOS: parameters selected after seeing full sample thru 2026-11 "
      "(predecessor search), freezing at 2025-01 does not create true OOS; true OOS from "
      "2026-12-14 paper tracking, unverified. POST fresh-start resets capital/empty slot "
      "at first 2025 trading day; slice ratios carry the FULL position/cash path instead, "
      "the two differ by construction. 30 seeds share the same mask/gate path, not "
      "independent observations. Description only, no split-half, no passing verdict (292).")
