"""1837 parameter-neighborhood heatmap of frozen 62 single-stock cold rule.

Center (frozen): mask = elig & pct(r20)>0.6 & pct(amt20)<=0.2 &
pct(off60)<=0.2; gate = EW level > MA20, entry day t uses above[t-1];
empty slot draws 1 at random from mask[t-1], seeds 0-29; buy t close,
sealed limit-up -> pend substitute, hold 10d sell close, limit-down /
suspension defer. Anchor: center flat0.5% terminal median must = 2.3442
(1801 gate row) or script stops before any neighborhood cell is read.

Perturbation design (fixed before running, descriptive robustness only,
NO new-parameter selection, NO passing verdict, 292 split-half not done):
each of 5 key params at -20%/-10%/0/+10%/+20% (multiplicative), one at a
time, others at center:
  r20_thr  0.6 -> 0.48/0.54/0.60/0.66/0.72   (pct > thr)
  amt_thr  0.2 -> 0.16/0.18/0.20/0.22/0.24   (pct <= thr)
  off_thr  0.2 -> 0.16/0.18/0.20/0.22/0.24   (pct <= thr)
  gate_ma   20 -> 16/18/20/22/24             (EW level > MAw)
  hold_d    10 -> 8/9/10/11/12               (trading days)
= 21 unique single-param cells (center counted once).
Plus two predeclared 3x3 cross tables at -20%/0/+20%:
  amt_thr x off_thr, and gate_ma x hold_d
(5 cells of each already in single-param set; 4 new corners each)
= 29 unique parameter sets total, each 30 seeds, flat 0.5% roundtrip.
Center additionally: flat 0.25%/1%, real-lot 1w/10w slip0.1% (P2 table),
and one random-elig control cell (same gate/hold, mask=elig) flat0.5%.
Those 5 are accounting/control variants, not parameter trials.
Trial count for multiple-testing honesty: 29 parameter sets evaluated;
the best neighbor cell, if quoted, is max over 29 correlated cells and
must NOT be read as a selected parameter.

Plateau-vs-spike reading (predeclared): let nb = 20 non-center
single-param cells' terminal medians, ctr = center median.
  plateau : median(nb) >= 0.85*ctr and min(nb) >= 1.0
  spike   : ctr is the unique max of the 21 and median(nb) < 0.70*ctr
  else    : uneven slope / partial plateau (describe per parameter).
Center share = fraction of the 21 (and 29) cells with median <= ctr,
plus ctr / neighborhood-median ratio.
Pseudo-OOS: params were chosen having seen thru 2026-11; true OOS from
2026-12-14 paper collection, unverified. Data ends 2026-11-30.
Engine head exec'd verbatim from 1765_task/run.py.
"""
import os, itertools
_src = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1707-1213/1765_task/run.py")).read()
exec(compile(_src.split("# ---------- anchors + full-universe")[0], "1765_head", "exec"))

CENTER = dict(r20=0.6, amt=0.2, off=0.2, ma=20, hold=10)
LEVELS = {  # param -> list of (label, value) at -20/-10/0/+10/+20%
    "r20":  [("-20%", 0.48), ("-10%", 0.54), ("0", 0.60), ("+10%", 0.66), ("+20%", 0.72)],
    "amt":  [("-20%", 0.16), ("-10%", 0.18), ("0", 0.20), ("+10%", 0.22), ("+20%", 0.24)],
    "off":  [("-20%", 0.16), ("-10%", 0.18), ("0", 0.20), ("+10%", 0.22), ("+20%", 0.24)],
    "ma":   [("-20%", 16), ("-10%", 18), ("0", 20), ("+10%", 22), ("+20%", 24)],
    "hold": [("-20%", 8), ("-10%", 9), ("0", 10), ("+10%", 11), ("+20%", 12)],
}
PARAM_CN = {"r20": "r20分位阈", "amt": "均额分位阈", "off": "off60分位阈",
            "ma": "gate_MA", "hold": "持仓日"}

# ---------- shared pct / gate machinery (1765 half_setup decomposed) ----------
mret_f, above_f, elig_f, mask_f = half_setup(None)
P_r20 = pct_within(r20, elig_f)
P_amt = pct_within(amt_raw, elig_f)
P_off = pct_within(off60, elig_f)
lvl = np.cumprod(1 + mret_f)

def above_for(w):
    ma = pd.Series(lvl).rolling(w).mean().values
    return lvl > ma

def mask_for(p):
    return elig_f & (P_r20 > p["r20"]) & (P_amt <= p["amt"]) & (P_off <= p["off"])

def cell_curves(p, kind="flat", param=0.005):
    mask = mask_for(p); above = above_for(p["ma"])
    cands = cold_cands(mask, elig_f, above)
    curves, sts = [], []
    for k in range(30):
        eq, st, _ = run_one(k, cands, kind, param, Hd=p["hold"])
        curves.append(eq); sts.append(st)
    return np.array(curves), sts, mask, above, cands

def cell_line(tag, p, curves, sts, mask, above, cands):
    fin = curves[:, -1]
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    mdd = (ext / np.maximum.accumulate(ext, 1) - 1).min(1)
    print(f"CELL1837 {tag} r20={p['r20']} amt={p['amt']} off={p['off']} ma={p['ma']} hold={p['hold']} "
          f"med={np.median(fin):.4f} min={fin.min():.4f} p10={np.percentile(fin,10):.4f} "
          f"p90={np.percentile(fin,90):.4f} max={fin.max():.4f} "
          f"frac_below1={(fin<1).mean():.4f} frac_ge2={(fin>=2).mean():.4f} "
          f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
          f"entries_med={np.median([x['entries'] for x in sts]):.0f} "
          f"entries_pooled={sum(x['entries'] for x in sts)} "
          f"hold_days_med={np.median([x['hold_days'] for x in sts]):.0f} "
          f"cand_days={sum(c is not None for c in cands)} "
          f"gate_open_days={int(above[s0:e0].sum())}/{e0-s0} "
          f"mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} "
          f"elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f}")
    return float(np.median(fin)), float(fin.min())

print("FUNNEL1837 trials_param_sets=29 (21 single-param unique incl center + 8 cross corners) "
      "seeds=0-29 flat_cost=0.005 center_extra=flat0.0025/flat0.01/lot1w/lot10w control=rand_elig_flat0.005")

# ---------- anchor: center must reproduce 2.3442 ----------
assert np.array_equal(mask_for(CENTER), mask_f), "center mask != 1765 mask_f"
assert np.array_equal(above_for(20), above_f), "center above != 1765 above_f"
print("ANCHOR1837_PRE center_mask_eq_1765=True center_above_eq_1765=True")
cur_c, sts_c, mask_c, above_c, cands_c = cell_curves(CENTER)
med_c, min_c = cell_line("center", CENTER, cur_c, sts_c, mask_c, above_c, cands_c)
ok = abs(med_c - 2.3442) < 0.00005
print(f"ANCHOR1837 center_flat0.005 med={med_c:.4f} must=2.3442 match={ok}")
if not ok:
    print("STOP anchor mismatch; neighborhood NOT read"); raise SystemExit(1)

# ---------- center P2 accounting variants + random control ----------
for cost in (0.0025, 0.01):
    cur, sts, *_ = cell_curves(CENTER, "flat", cost)
    report(f"CENTER_flat{cost}", cur, mret_f, sts)
o_c = report("CENTER_flat0.005", cur_c, mret_f, sts_c)
for prin in (10000.0, 100000.0):
    cur, sts, *_ = cell_curves(CENTER, "real_lot", (prin, 0.001))
    o = report(f"CENTER_lot{int(prin)}", cur, mret_f, sts)
    _, _, fees = [], [], []
    for k in range(30):
        _, _, f = run_one(k, cands_c, "real_lot", (prin, 0.001), Hd=10)
        fees += f
    fee_report(f"CENTER_lot{int(prin)}", fees)
cands_r = cold_cands(elig_f, elig_f, above_f)
cur_r, sts_r = [], []
for k in range(30):
    eq, st, _ = run_one(k, cands_r, "flat", 0.005, Hd=10)
    cur_r.append(eq); sts_r.append(st)
cur_r = np.array(cur_r)
o_r = report("CONTROL_rand_elig_gate_flat0.005", cur_r, mret_f, sts_r)
ld = np.log(cur_c[:, -1] / cur_r[:, -1])
print(f"CONTROL1837 center_vs_rand paired_logdiff_med={np.median(ld):.4f} "
      f"p10={np.percentile(ld,10):.4f} p90={np.percentile(ld,90):.4f} "
      f"share_center_better={(ld>0).mean():.4f} center_med={med_c:.4f} rand_med={o_r['med']:.4f}")

# ---------- single-param neighborhood ----------
results = {}   # key tuple -> (med, min)
def key_of(p):
    return (p["r20"], p["amt"], p["off"], p["ma"], p["hold"])
results[key_of(CENTER)] = (med_c, min_c)
single = {}    # param -> list of (label, value, med, min)
for param, levels in LEVELS.items():
    rows = []
    for label, val in levels:
        p = dict(CENTER); p[param] = val
        if key_of(p) in results:
            med, mn = results[key_of(p)]
            print(f"CELL1837 {param}{label} (center, reused) med={med:.4f} min={mn:.4f}")
        else:
            cur, sts, mask, above, cands = cell_curves(p)
            med, mn = cell_line(f"{param}{label}", p, cur, sts, mask, above, cands)
            results[key_of(p)] = (med, mn)
        rows.append((label, val, med, mn))
    single[param] = rows
    meds = [r[2] for r in rows]
    print(f"ROW1837 param={param} ({PARAM_CN[param]}) meds=" +
          ",".join(f"{r[0]}:{r[2]:.4f}/min{r[3]:.4f}" for r in rows) +
          f" row_med={np.median(meds):.4f} row_min={min(meds):.4f} row_max={max(meds):.4f} "
          f"center_is_row_max={med_c >= max(meds)} center_rank_in_row="
          f"{1 + sum(1 for m in meds if m > med_c)}/5 "
          f"worst_seed_in_row={min(r[3] for r in rows):.4f}")

# ---------- two 3x3 cross tables (-20/0/+20) ----------
cross_defs = [("amt_x_off", "amt", "off"), ("ma_x_hold", "ma", "hold")]
for cname, pa, pb in cross_defs:
    la = [LEVELS[pa][i] for i in (0, 2, 4)]
    lb = [LEVELS[pb][i] for i in (0, 2, 4)]
    grid = {}
    for (lab_a, va), (lab_b, vb) in itertools.product(la, lb):
        p = dict(CENTER); p[pa] = va; p[pb] = vb
        if key_of(p) in results:
            med, mn = results[key_of(p)]; reused = True
        else:
            cur, sts, mask, above, cands = cell_curves(p)
            med, mn = cell_line(f"{cname}_{pa}{lab_a}_{pb}{lab_b}", p, cur, sts, mask, above, cands)
            results[key_of(p)] = (med, mn); reused = False
        grid[(lab_a, lab_b)] = (med, mn)
        print(f"CROSS1837 {cname} {pa}={lab_a}({va}) {pb}={lab_b}({vb}) "
              f"med={med:.4f} min={mn:.4f} reused_from_single={reused}")
    meds = [v[0] for v in grid.values()]
    print(f"CROSSSUM1837 {cname} cells=9 med_of_meds={np.median(meds):.4f} "
          f"min_cell_med={min(meds):.4f} max_cell_med={max(meds):.4f} "
          f"worst_seed={min(v[1] for v in grid.values()):.4f} "
          f"center_share_le={np.mean([m <= med_c for m in meds]):.4f}")

# ---------- neighborhood summary / plateau-vs-spike ----------
assert len(results) == 29, f"unique param sets {len(results)} != 29"
single_keys = [key_of({**CENTER, **{param: val}}) for param, levels in LEVELS.items()
               for _, val in levels]
single_keys = list(dict.fromkeys(single_keys))
assert len(single_keys) == 21
for name, keys in [("single21", single_keys), ("all29", list(results))]:
    meds = np.array([results[k][0] for k in keys])
    mins = np.array([results[k][1] for k in keys])
    nb = np.array([results[k][0] for k in keys if k != key_of(CENTER)])
    print(f"NBHD1837 {name} n_cells={len(keys)} center_med={med_c:.4f} "
          f"nbhd_med_of_meds={np.median(meds):.4f} nbhd_mean_of_meds={meds.mean():.4f} "
          f"worst_cell_med={meds.min():.4f} best_cell_med={meds.max():.4f} "
          f"worst_seed_overall={mins.min():.4f} "
          f"noncenter_med={np.median(nb):.4f} noncenter_min={nb.min():.4f} "
          f"noncenter_max={nb.max():.4f} "
          f"center_share_le={np.mean(meds <= med_c):.4f} "
          f"center_rank_desc={1 + int((meds > med_c).sum())}/{len(keys)} "
          f"center_over_nbhd_med={med_c/np.median(meds):.4f} "
          f"noncenter_med_over_center={np.median(nb)/med_c:.4f} "
          f"frac_cells_med_ge2={np.mean(meds >= 2):.4f} "
          f"frac_cells_med_ge1.5={np.mean(meds >= 1.5):.4f} "
          f"frac_cells_med_lt1={np.mean(meds < 1):.4f} "
          f"frac_noncenter_within_20pct_of_center={np.mean((nb >= 0.8*med_c) & (nb <= 1.2*med_c)):.4f}")
nb21 = np.array([results[k][0] for k in single_keys if k != key_of(CENTER)])
plateau = np.median(nb21) >= 0.85 * med_c and nb21.min() >= 1.0
spike = med_c > nb21.max() and np.median(nb21) < 0.70 * med_c
verdict = "plateau" if plateau else ("spike" if spike else "uneven_slope_partial_plateau")
print(f"VERDICT1837 {verdict} plateau_cond(med_nb>={0.85*med_c:.4f} and min_nb>=1.0)="
      f"({np.median(nb21):.4f},{nb21.min():.4f}) spike_cond(center_unique_max and med_nb<{0.70*med_c:.4f})="
      f"({med_c > nb21.max()},{np.median(nb21):.4f})")
print("NOTE1837 description only: 29 correlated parameter sets, best neighbor is max-over-29 "
      "not a selected parameter; no new param chosen, no threshold rescue scan, no split-half, "
      "no passing verdict (292). 30 seeds share mask/gate path per cell, cells share data path; "
      "flat 0.5% only for neighborhood (center lot/slip in P2 rows).")
