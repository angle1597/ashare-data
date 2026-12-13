"""1806 gate positive-month composition (description only, gate NOT tuned).

1801: top-5 positive paired-diff months (median-across-seeds, flat0.5%)
share 44.95% of positive-month sum. This item opens those 5 months one by
one: candidate pool (mask size / tradable candidates / candidate-basket
return), gate state (open days, streaks, flips, EW on open vs closed
days), and equal-weight composition (up/down days, worst/best days,
breadth, within-month drawdown), plus gate/no-gate entries and hold
share. Frozen 1787/1765 rule, POST anchor as in 1796/1801 (mismatch
stops). 0 parameter search, no gate change, no threshold scan, no
passing verdict (292: no split-half). Pseudo-OOS: params saw thru
2026-11; true OOS from 2026-12-14 unverified. Engine head exec'd from
1765_task verbatim. Cross-check: EW monthly log recomputed from local
~/workspace/data-3y daily bars where covered (>=2023-12-12); definition
differs (close/prev_close, volume>0, |r|<=25% filter, prev_close=prior
close unadjusted) vs engine EW (main & traded & |r|<=25% capped Rc mean).
"""
import os, gzip, csv
from collections import defaultdict
_src = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1707-1213/1765_task/run.py")).read()
exec(compile(_src.split("# ---------- anchors + full-universe")[0], "1765_head", "exec"))
from scipy import stats as stats_

mret_f, above_f, elig_f, mask_f = half_setup(None)
logEW = np.log1p(mret_f)
above_all = np.ones_like(above_f)

def set_window(d0, d1):
    global s0, e0, dts, GROUPS
    s0 = min(i for i, x in enumerate(days) if x >= d0)
    e0 = max(i for i, x in enumerate(days) if x <= d1)
    dts = days[s0:e0+1]; GROUPS = wk_groups()
    return s0, e0

def q(a):
    a = np.asarray(a, float)
    return float(np.median(a)), float(np.percentile(a, 10)), float(np.percentile(a, 90))

def seg_stats(name, curves, sts, other=None):
    fin = curves[:, -1]
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    eqw = np.cumprod(1+mret_f[s0:e0+1])
    we = weekly_from(eqw[None, :])[0]; w = weekly_from(curves)
    t0 = [stats_.ttest_1samp(w[k], 0).statistic for k in range(len(curves))]
    te = [stats_.ttest_rel(w[k], we).statistic for k in range(len(curves))]
    extra = ""
    if other is not None:
        wo = weekly_from(other)
        td = [stats_.ttest_rel(w[k], wo[k]).statistic for k in range(len(curves))]
        extra = (f" paired_logdiff_vs_other_med={np.median(np.log(fin/other[:,-1])):.4f}"
                 f" p10={np.percentile(np.log(fin/other[:,-1]),10):.4f}"
                 f" p90={np.percentile(np.log(fin/other[:,-1]),90):.4f}"
                 f" wk_t_vs_other_med={np.median(td):.3f} wk_t_vs_other_p10={np.percentile(td,10):.3f}")
    med, p10, p90 = q(fin)
    print(f"SEG1806 {name} window={dts[0]}..{dts[-1]} ndays={len(dts)} nweeks={len(GROUPS)} "
          f"med={med:.4f} p10={p10:.4f} p90={p90:.4f} min={fin.min():.4f} max={fin.max():.4f} "
          f"frac_below1={(fin<1).mean():.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
          f"entries_med={np.median([x['entries'] for x in sts]):.0f} "
          f"hold_days_med={np.median([x['hold_days'] for x in sts]):.0f} "
          f"wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
          f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} eqw_term={eqw[-1]:.4f}{extra}")
    return med

def slice_ratio(curves, d_from, d_to):
    i1 = max(i for i, x in enumerate(dts) if x <= d_to)
    base = np.ones(len(curves)) if d_from is None else \
        curves[:, max(i for i, x in enumerate(dts) if x <= d_from)]
    return curves[:, i1]/base

def slice_line(label, curves, d_from, d_to, other=None):
    r = slice_ratio(curves, d_from, d_to); med, p10, p90 = q(r)
    extra = ""
    if other is not None:
        ro = slice_ratio(other, d_from, d_to); ld = np.log(r/ro)
        extra = (f" other_med={np.median(ro):.4f} other_p10={np.percentile(ro,10):.4f} "
                 f"other_p90={np.percentile(ro,90):.4f} paired_logdiff_med={np.median(ld):.4f} "
                 f"p10={np.percentile(ld,10):.4f} p90={np.percentile(ld,90):.4f} "
                 f"share_gate_better={(ld>0).mean():.4f}")
    print(f"SLICE1806 {label} {d_from}..{d_to} med={med:.4f} p10={p10:.4f} p90={p90:.4f}{extra}")
    return med

print("FUNNEL1806 trials=0_param_search cells=POST_anchor2+FULL_gate(3flat+2lot)"
      "+FULL_nogate(3flat+2lot)+top5month_composition descriptive seeds=0-29")

# ---------- POST anchor (1796/1801 verbatim values) ----------
set_window("2025-01-01", "2026-11-30")
cur_g, _, _ = run_cell(cold_cands(mask_f, elig_f, above_f), "flat", 0.005)
cur_n, _, _ = run_cell(cold_cands(mask_f, elig_f, above_all), "flat", 0.005)
g25 = slice_line("POST_gate_flat0.005", cur_g, None, "2025-12-31", cur_n)
g26 = slice_line("POST_gate_flat0.005", cur_g, "2025-12-31", "2026-11-30", cur_n)
n25 = float(np.median(slice_ratio(cur_n, None, "2025-12-31")))
n26 = float(np.median(slice_ratio(cur_n, "2025-12-31", "2026-11-30")))
ok = abs(g25-1.4419) < 5e-5 and abs(g26-0.9520) < 5e-5 and abs(n25-1.8054) < 5e-5 and abs(n26-0.7140) < 5e-5
print(f"ANCHOR1806 gate2025={g25:.4f} gate2026={g26:.4f} nogate2025={n25:.4f} nogate2026={n26:.4f} match={ok}")
if not ok:
    print("STOP anchor mismatch"); raise SystemExit(1)

# ---------- FULL continuous path ----------
set_window("2021-01-04", "2026-11-30")
cands_g = cold_cands(mask_f, elig_f, above_f)
cands_n = cold_cands(mask_f, elig_f, above_all)
print(f"FUNNEL1806 FULL ndays={len(dts)} cand_days_gate={sum(c is not None for c in cands_g)} "
      f"cand_days_nogate={sum(c is not None for c in cands_n)}")
cells = {}
for tag, cands in (("gate", cands_g), ("nogate", cands_n)):
    for cost in (0.0025, 0.005, 0.01):
        cur, sts, _ = run_cell(cands, "flat", cost); cells[f"{tag}_flat{cost}"] = (cur, sts)
    for prin in (10000.0, 100000.0):
        cur, sts, fees = run_cell(cands, "real_lot", (prin, 0.001))
        cells[f"{tag}_lot{int(prin)}"] = (cur, sts)
        fee_report(f"{tag}_lot{int(prin)}", fees)
for key in ("gate_flat0.0025", "gate_flat0.005", "gate_flat0.01", "gate_lot10000", "gate_lot100000",
            "nogate_flat0.0025", "nogate_flat0.005", "nogate_flat0.01", "nogate_lot10000", "nogate_lot100000"):
    other = cells[key.replace("gate", "nogate", 1)][0] if key.startswith("gate") else None
    seg_stats(f"FULL_{key}", cells[key][0], cells[key][1], other)
for key in ("flat0.005", "lot10000"):
    cg_, cn_ = cells[f"gate_{key}"][0], cells[f"nogate_{key}"][0]
    slice_line(f"FULL_gate_{key}", cg_, None, "2023-12-31", cn_)
    slice_line(f"FULL_gate_{key}", cg_, "2023-12-31", "2026-11-30", cn_)
    prev = None
    for y in range(2021, 2027):
        slice_line(f"FULL_gate_{key}_Y{y}", cg_, prev, f"{y}-12-31" if y < 2026 else "2026-11-30", cn_)
        prev = f"{y}-12-31"

# ---------- paired monthly diff, identify top5 positive months ----------
cg, cn = cells["gate_flat0.005"][0], cells["nogate_flat0.005"][0]
sts_g, sts_n = cells["gate_flat0.005"][1], cells["nogate_flat0.005"][1]
def dlog(cur):
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    return np.log(ext[:, 1:]/ext[:, :-1])
dg, dn = dlog(cg), dlog(cn)
pair = dg - dn
ew_d = logEW[s0:e0+1]
months = sorted(set(x[:7] for x in dts))
midx = {m: [i for i, x in enumerate(dts) if x[:7] == m] for m in months}
pm = np.array([[pair[k, midx[m]].sum() for m in months] for k in range(30)])
med_m = np.median(pm, 0)
pos_sum = float(med_m[med_m > 0].sum())
order = np.argsort(-med_m)
top5 = [months[j] for j in order[:5]]
expected = ["2022-04", "2026-06", "2024-01", "2024-02", "2024-06"]
exp_vals = [0.2517, 0.2235, 0.2190, 0.1493, 0.1468]
print(f"TOP5_1806 months={','.join(top5)} match1801={top5 == expected} "
      f"pos_sum_med={pos_sum:.4f} top5_sum_med={sum(med_m[months.index(m)] for m in top5):.4f} "
      f"top5_share={sum(med_m[months.index(m)] for m in top5)/pos_sum:.4f} "
      f"vals_match1801={all(abs(med_m[months.index(m)]-v) < 5e-5 for m, v in zip(top5, exp_vals))} "
      f"partition_maxerr={np.abs(pm.sum(1)-pair.sum(1)).max():.2e} "
      f"total_paired_med={np.median(pair.sum(1)):.4f}")

def streaks(flags):
    best = {True: 0, False: 0}; cur = 0; prev = None
    for f in flags:
        cur = cur + 1 if f == prev else 1; prev = f
        best[bool(f)] = max(best[bool(f)], cur)
    return best[True], best[False]

agg = defaultdict(float); agg_n = 0
for rank, m in enumerate(top5, 1):
    idx = midx[m]; ts = [s0 + i for i in idx]          # absolute day indices
    j = months.index(m)
    gate_open = np.array([bool(above_f[t-1]) for t in ts])
    ew = ew_d[idx]
    # candidate pool: signal mask[t-1], tradable subset at t
    pool_n, cand_n, elig_n, bask, bask_closed, bask_open, cand_px = [], [], [], [], [], [], []
    for t in ts:
        pool_n.append(int(mask_f[t-1].sum()))
        elig_n.append(int(elig_f[t].sum()))
        cidx = np.where(mask_f[t-1] & traded[t] & elig_f[t])[0]
        cand_n.append(len(cidx))
        if len(cidx):
            r = float(np.log1p(Rc[t, cidx].mean()))
            bask.append(r)
            (bask_open if above_f[t-1] else bask_closed).append(r)
            cand_px.append(float(np.median(RAW[t-1, cidx])))
    cand_days_g = sum(1 for t in ts if cands_g[t] is not None)
    cand_days_n = sum(1 for t in ts if cands_n[t] is not None)
    # EW composition
    cum = np.exp(np.cumsum(ew)); ext = np.hstack([[1.0], cum])
    mdd_m = float((ext/np.maximum.accumulate(ext)-1).min())
    worst = np.sort(ew)[:3]; best = np.sort(ew)[-3:]
    half = len(idx)//2
    breadth = []
    for t in ts:
        mm = main & traded[t] & ~bad[t]
        breadth.append(float((Rc[t, mm] > 0).mean()))
    ent_g = [sum(1 for d in sts_g[k]["entry_dates"] if d[:7] == m) for k in range(30)]
    ent_n = [sum(1 for d in sts_n[k]["entry_dates"] if d[:7] == m) for k in range(30)]
    hold_g = [sts_g[k]["day_overnight"][idx].mean() for k in range(30)]
    hold_n = [sts_n[k]["day_overnight"][idx].mean() for k in range(30)]
    so, sc = streaks(gate_open)
    flips = int((gate_open[1:] != gate_open[:-1]).sum())
    pair_daily_med = np.median(pair[:, idx], 0)
    print(f"MONTH1806 rank={rank} month={m} ndays={len(idx)} {dts[idx[0]]}..{dts[idx[-1]]} "
          f"paired_med={med_m[j]:.4f} paired_mean={pm[:,j].mean():.4f} "
          f"paired_p10={np.percentile(pm[:,j],10):.4f} paired_p90={np.percentile(pm[:,j],90):.4f} "
          f"share_seeds_pos={(pm[:,j]>0).mean():.4f} share_of_pos_sum={med_m[j]/pos_sum:.4f} "
          f"gate_log_med={np.median(dg[:,idx].sum(1)):.4f} nogate_log_med={np.median(dn[:,idx].sum(1)):.4f} "
          f"entries_gate_med={np.median(ent_g):.0f} entries_nogate_med={np.median(ent_n):.0f} "
          f"hold_gate_med={np.median(hold_g):.4f} hold_nogate_med={np.median(hold_n):.4f}")
    print(f"GATE1806 {m} open_days={int(gate_open.sum())}/{len(idx)} open_share={gate_open.mean():.4f} "
          f"flips={flips} longest_open={so} longest_closed={sc} "
          f"first_state={'open' if gate_open[0] else 'closed'} last_state={'open' if gate_open[-1] else 'closed'} "
          f"ew_log_open_days={ew[gate_open].sum():.4f} ew_log_closed_days={ew[~gate_open].sum():.4f} "
          f"ew_mean_open={ew[gate_open].mean() if gate_open.any() else float('nan'):.4f} "
          f"ew_mean_closed={ew[~gate_open].mean() if (~gate_open).any() else float('nan'):.4f} "
          f"pair_daily_med_sum_open={pair_daily_med[gate_open].sum():.4f} "
          f"pair_daily_med_sum_closed={pair_daily_med[~gate_open].sum():.4f}")
    print(f"CAND1806 {m} pool_med={np.median(pool_n):.0f} pool_min={min(pool_n)} pool_max={max(pool_n)} "
          f"cand_med={np.median(cand_n):.0f} cand_min={min(cand_n)} cand_max={max(cand_n)} "
          f"elig_med={np.median(elig_n):.0f} cand_days_gate={cand_days_g} cand_days_nogate={cand_days_n} "
          f"basket_log_sum={sum(bask):.4f} basket_log_open={sum(bask_open):.4f} "
          f"basket_log_closed={sum(bask_closed):.4f} basket_n={len(bask)} "
          f"cand_px_med={np.median(cand_px):.2f}")
    print(f"EW1806 {m} ew_log={ew.sum():.4f} ew_term={np.exp(ew.sum()):.4f} "
          f"up_days={int((ew>0).sum())} down_days={int((ew<0).sum())} "
          f"pos_log_sum={ew[ew>0].sum():.4f} neg_log_sum={ew[ew<0].sum():.4f} "
          f"worst3_sum={worst.sum():.4f} worst3_share_neg={worst.sum()/ew[ew<0].sum() if (ew<0).any() else float('nan'):.4f} "
          f"best3_sum={best.sum():.4f} sd_d={ew.std():.4f} mdd_in_month={mdd_m:.4f} "
          f"ew_log_first_half={ew[:half].sum():.4f} ew_log_second_half={ew[half:].sum():.4f} "
          f"breadth_up_mean={np.mean(breadth):.4f} worst_day={dts[idx[int(np.argmin(ew))]]} {ew.min():.4f} "
          f"best_day={dts[idx[int(np.argmax(ew))]]} {ew.max():.4f}")
    agg["paired"] += med_m[j]; agg["ew"] += ew.sum(); agg["ndays"] += len(idx)
    agg["open"] += gate_open.sum(); agg["ew_neg_months"] += int(ew.sum() < 0)
    agg["basket"] += sum(bask); agg["basket_closed"] += sum(bask_closed)
    agg["hold_g"] += np.median(hold_g) * len(idx); agg["hold_n"] += np.median(hold_n) * len(idx)
    agg_n += 1
print(f"AGG1806 top5 paired_sum_med={agg['paired']:.4f} share_pos_sum={agg['paired']/pos_sum:.4f} "
      f"ndays={int(agg['ndays'])} gate_open_share={agg['open']/agg['ndays']:.4f} "
      f"ew_log_sum={agg['ew']:.4f} ew_neg_months={int(agg['ew_neg_months'])}/5 "
      f"basket_log_sum={agg['basket']:.4f} basket_closed_log_sum={agg['basket_closed']:.4f} "
      f"hold_gate_wavg={agg['hold_g']/agg['ndays']:.4f} hold_nogate_wavg={agg['hold_n']/agg['ndays']:.4f}")

# ---------- data-3y EW cross-check (covered months only) ----------
path = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
by_day = defaultdict(list)
with gzip.open(path, "rt") as f:
    for row in csv.DictReader(f):
        m = row["date"][:7]
        if m not in top5:
            continue
        try:
            c, pc, v = float(row["close"]), float(row["prev_close"]), float(row["volume"] or 0)
        except ValueError:
            continue
        if pc > 0 and v > 0:
            r = c/pc - 1
            if abs(r) <= 0.25:
                by_day[row["date"]].append(r)
for m in top5:
    ds = sorted(d for d in by_day if d[:7] == m)
    if not ds:
        print(f"DATA3Y1806 {m} covered=False ew_log=NA note=outside_2023-12-12..2026-12-11_unverified")
        continue
    logs = [float(np.log1p(np.mean(by_day[d]))) for d in ds]
    eng = float(ew_d[midx[m]].sum())
    print(f"DATA3Y1806 {m} covered=True ndays={len(ds)} ew_log_data3y={sum(logs):.4f} "
          f"ew_log_engine={eng:.4f} diff={sum(logs)-eng:.4f} "
          f"stocks_per_day_med={np.median([len(by_day[d]) for d in ds]):.0f}")

print("NOTE1806 description only: gate not tuned, no threshold scan, 0 parameter search; "
      "top5 = largest median-across-seeds monthly paired log-diff (gate-nogate, flat0.5%) "
      "as in 1801; medians across seeds do not add (gate_log_med-nogate_log_med may differ "
      "from paired_med); basket = equal-weight log1p(mean Rc) of tradable candidates "
      "mask[t-1]&traded[t]&elig[t] each day, not a traded portfolio (no cost, daily "
      "rebalanced); pair_daily_med sums are descriptive median-daily splits, not the "
      "monthly median; 30 seeds share mask/gate path, not independent; pseudo-OOS "
      "(params saw thru 2026-11), true OOS from 2026-12-14 unverified; data-3y EW "
      "definition differs from engine EW (see docstring), 2022-04 outside data-3y range; "
      "no split-half, no passing verdict (292).")
