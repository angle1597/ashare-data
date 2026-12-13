"""1792 2026 decay attribution for the 1787 frozen 62 single-stock rule.

Question: 1787 POST (2025-01..2026-11, pseudo-OOS) earned in 2025 and was
negative in 2026 Jan-Nov (lot median slice 0.9787/0.9780 vs EW 0.8438).
Decompose the 2026 segment (and 2025 / PRE2021-24 for contrast) into
  (1) gate-closed cash days: EW return avoided/forgone while in cash
      because gate (EW level>MA20 at t-2 for an entry at t-1 close) was shut;
  (2) candidate-exhaustion cash days: gate open but cands[t-1] empty
      (mask[t-2] empty after elig/traded filters), plus signal-day shares;
  (3) selection excess on overnight-held days: held stock log return
      minus EW log return on the same days;
  (+) other-cash (gate open, candidates exist, still cash: pend/sealed/
      lot-skip) and residual (flat: exit cost drag; lot: fees+slip+lot
      dilution), so the split is an exact accounting identity:
  log(strategy/EW) = sel + cash_gate + cash_cand + cash_other + resid.
Accounting, not causal: gate also shapes which entries happen; two
counterfactual cross-checks (no-gate mask, gate+random-elig) are run on
the same POST window and as 2026 fresh-start. No threshold scan, no
month picking, parameters frozen as 1787/1765. Engine head exec'd from
1765_task/run.py verbatim (selection/accounting byte-identical).
Anchors: POST lot medians 1.3230/1.4202, 2026 slices 0.9787/0.9780,
flat0.5 POST 1.3361 / 2026 slice 0.9520 must match or stop.
Pseudo-OOS: parameters were selected after seeing data thru 2026-11;
true OOS from 2026-12-14 paper tracking, unverified. Description only,
no passing verdict (292: no split-half here). Data ends 2026-11-30.
"""
import os
_src = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1707-1213/1765_task/run.py")).read()
_head = _src.split("# ---------- anchors + full-universe")[0]
exec(compile(_head, "1765_head", "exec"))
from scipy import stats as stats_

mret_f, above_f, elig_f, mask_f = half_setup(None)
logEW = np.log1p(mret_f)          # daily EW log return, absolute t
logP = np.log(P)                  # stock log level (Rc-clipped engine prices)

def set_window(d0, d1):
    global s0, e0, dts, GROUPS
    s0 = min(i for i, x in enumerate(days) if x >= d0)
    e0 = max(i for i, x in enumerate(days) if x <= d1)
    dts = days[s0:e0+1]
    GROUPS = wk_groups()
    return s0, e0

def q(a):
    a = np.asarray(a, float)
    return (float(np.median(a)), float(np.percentile(a, 10)),
            float(np.percentile(a, 90)))

def seg_stats(name, curves, sts):
    fin = curves[:, -1]
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    eqw = np.cumprod(1+mret_f[s0:e0+1])
    we = weekly_from(eqw[None, :])[0]; w = weekly_from(curves)
    t0 = [stats_.ttest_1samp(w[k], 0).statistic for k in range(len(curves))]
    te = [stats_.ttest_rel(w[k], we).statistic for k in range(len(curves))]
    med, p10, p90 = q(fin)
    print(f"SEG1792 {name} window={dts[0]}..{dts[-1]} ndays={len(dts)} "
          f"nweeks={len(GROUPS)} med={med:.4f} p10={p10:.4f} p90={p90:.4f} "
          f"min={fin.min():.4f} max={fin.max():.4f} "
          f"frac_below1={(fin<1).mean():.4f} mdd_med={np.median(mdd):.4f} "
          f"mdd_worst={mdd.min():.4f} "
          f"trades_med={np.median([x['ntr'] for x in sts]):.0f} "
          f"entries_med={np.median([x['entries'] for x in sts]):.0f} "
          f"hold_days_med={np.median([x['hold_days'] for x in sts]):.0f} "
          f"wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
          f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} eqw_term={eqw[-1]:.4f}")
    return med

def slice_med(curves, dts_, d_from, d_to):
    i1 = max(i for i, x in enumerate(dts_) if x <= d_to)
    base = np.ones(len(curves)) if d_from is None else \
        curves[:, max(i for i, x in enumerate(dts_) if x <= d_from)]
    r = curves[:, i1]/base
    med, p10, p90 = q(r)
    # within-segment MDD and weekly t on the slice path
    i0 = 0 if d_from is None else max(i for i, x in enumerate(dts_) if x <= d_from)+1
    seg = curves[:, i0:i1+1]/base[:, None]
    ext = np.hstack([np.ones((len(curves), 1)), seg])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    # weekly t within segment (s0 = current window start, POST at call time)
    sd = dts_[i0:i1+1]
    wk = pd.Series(sd).str[:4] + "-" + pd.Series(pd.to_datetime(sd)).dt.isocalendar().week.astype(str).str.zfill(2)
    groups = list(wk.groupby(wk).indices.values())
    def wkret(ext_):
        return np.array([[ext_[k][g[-1]+1]/ext_[k][g[0]]-1 for g in groups]
                         for k in range(len(ext_))])
    ew_seg = np.cumprod(1+mret_f[s0+i0:s0+i1+1])
    we = wkret(np.hstack([np.ones((1, 1)), ew_seg[None, :]]))[0]
    w = wkret(ext)
    t0 = [stats_.ttest_1samp(w[k], 0).statistic for k in range(len(curves))]
    te = [stats_.ttest_rel(w[k], we).statistic for k in range(len(curves))]
    print(f"SLICE1792 {d_from}..{d_to} med={med:.4f} p10={p10:.4f} p90={p90:.4f} "
          f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} ndays={i1-i0+1} "
          f"nweeks={len(groups)} wk_t_vs0_med={np.median(t0):.3f} "
          f"wk_t_vsEQW_med={np.median(te):.3f} wk_t_vsEQW_p10={np.percentile(te,10):.3f}")
    return med, r

# ---------- funnel by year (entry-opportunity day t: gate=above[t-1],
# signal=mask[t-1] nonempty, cand=gate & any(mask[t-1]&traded[t]&elig[t])) --
print("FUNNEL1792 year ndays gate_open_share mask_nonempty_share cand_share "
      "mask_size_med mask_size_mean elig_med ew_term")
for y in range(2021, 2027):
    ts = [t for t in range(1, len(days)) if days[t][:4] == str(y)
          and "2021-01-04" <= days[t] <= "2026-11-30"]
    gate = np.array([above_f[t-1] for t in ts])
    msz = np.array([mask_f[t-1].sum() for t in ts], float)
    cand = np.array([bool(above_f[t-1] and (mask_f[t-1] & traded[t] & elig_f[t]).any())
                     for t in ts])
    ew = float(np.exp(logEW[ts].sum()))
    print(f"FUNNEL1792 {y} ndays={len(ts)} gate_open={gate.mean():.4f} "
          f"mask_nonempty={(msz>0).mean():.4f} cand={cand.mean():.4f} "
          f"mask_med={np.median(msz):.0f} mask_mean={msz.mean():.2f} "
          f"elig_med={np.median([elig_f[t-1].sum() for t in ts]):.0f} ew={ew:.4f}")

# ---------- exact daily identity decomposition ----------
def decompose(label, curves, sts, cands, d_from, d_to):
    """Segment = return days i (rel. index) with d_from<days<=d_to; d_from=None
    starts at window start (base=1). Classification of return day t=s0+i:
    overnight-held (stock vs EW) or cash, cash split by entry opportunity
    at t-1: gate shut (above[t-2] False) / gate open but cands[t-1] empty
    (candidate exhaustion) / other. Per-seed log points; report median
    (p10/p90) and mean; identity check max|resid gap| printed."""
    idx = [i for i, x in enumerate(dts)
           if (d_from is None or x > d_from) and x <= d_to]
    rows = []
    for k in range(len(curves)):
        st = sts[k]
        tot = sel = cg = cc = co = 0.0
        n_held = n_cg = n_cc = n_co = 0
        held_stock = held_ew = cash_ew = 0.0
        for i in idx:
            t = s0+i
            prev = curves[k, i-1] if i > 0 else 1.0
            tot += np.log(curves[k, i]/prev)
            if st["day_overnight"][i]:
                sym = st["day_ov_sym"][i]
                rs = logP[t, sym]-logP[t-1, sym]
                sel += rs-logEW[t]; held_stock += rs; held_ew += logEW[t]
                n_held += 1
            else:
                cash_ew += logEW[t]
                if t-2 >= 0 and not above_f[t-2]:
                    cg += -logEW[t]; n_cg += 1
                elif cands[t-1] is None:
                    cc += -logEW[t]; n_cc += 1
                else:
                    co += -logEW[t]; n_co += 1
        ew_tot = float(logEW[[s0+i for i in idx]].sum())
        excess = tot-ew_tot
        resid = excess-sel-cg-cc-co
        rows.append(dict(tot=tot, ew=ew_tot, excess=excess, sel=sel, cg=cg,
                         cc=cc, co=co, resid=resid, n_held=n_held, n_cg=n_cg,
                         n_cc=n_cc, n_co=n_co, held_stock=held_stock,
                         held_ew=held_ew, cash_ew=cash_ew,
                         entries=sum(1 for d in st["entry_dates"]
                                     if (d_from is None or d > d_from) and d <= d_to)))
    nd = len(idx)
    def line(key):
        v = np.array([r[key] for r in rows])
        med, p10, p90 = q(v)
        return f"{key}_med={med:.4f} p10={p10:.4f} p90={p90:.4f} mean={v.mean():.4f} per100d_med={med/nd*100:.4f}"
    print(f"DECOMP1792 {label} ndays={nd} " +
          " ".join(line(k) for k in ("tot", "excess", "sel", "cg", "cc", "co", "resid")))
    print(f"DECOMP1792 {label} ew_log={rows[0]['ew']:.4f} ew_term={np.exp(rows[0]['ew']):.4f} "
          f"held_stock_med={np.median([r['held_stock'] for r in rows]):.4f} "
          f"held_ew_med={np.median([r['held_ew'] for r in rows]):.4f} "
          f"cash_ew_med={np.median([r['cash_ew'] for r in rows]):.4f} "
          f"days_med held={np.median([r['n_held'] for r in rows]):.0f} "
          f"cash_gate={np.median([r['n_cg'] for r in rows]):.0f} "
          f"cash_cand={np.median([r['n_cc'] for r in rows]):.0f} "
          f"cash_other={np.median([r['n_co'] for r in rows]):.0f} "
          f"entries_med={np.median([r['entries'] for r in rows]):.0f} "
          f"held_share_med={np.median([r['n_held'] for r in rows])/nd:.4f}")
    # identity is exact by construction of resid; verify components sum
    chk = max(abs(r["excess"]-(r["sel"]+r["cg"]+r["cc"]+r["co"]+r["resid"]))
              for r in rows)
    print(f"DECOMP1792 {label} identity_max_gap={chk:.2e}")
    return rows

def trade_excess(label, sts, d_from, d_to, by="ex"):
    """Pooled per-trade gross log return vs EW over (ent, ex], trades whose
    exit (by='ex') or entry (by='ent') falls in (d_from, d_to]."""
    exs, gross, ews = [], [], []
    for st in sts:
        for tr in st["trades"]:
            if tr["ex"] < 0:
                continue
            key_day = days[tr["ex"]] if by == "ex" else days[tr["ent"]]
            if not ((d_from is None or key_day > d_from) and key_day <= d_to):
                continue
            g = logP[tr["ex"], tr["sym"]]-logP[tr["ent"], tr["sym"]]
            e = float(logEW[tr["ent"]+1:tr["ex"]+1].sum())
            gross.append(g); ews.append(e); exs.append(g-e)
    if not exs:
        print(f"TRADE1792 {label} n=0"); return
    exs, gross, ews = map(np.array, (exs, gross, ews))
    print(f"TRADE1792 {label} by={by} n_pooled={len(exs)} "
          f"gross_log_med={np.median(gross):.4f} mean={gross.mean():.4f} "
          f"ew_log_med={np.median(ews):.4f} excess_log_med={np.median(exs):.4f} "
          f"excess_mean={exs.mean():.4f} excess_win={(exs>0).mean():.4f} "
          f"gross_win={(gross>0).mean():.4f}")

# ---------- POST window: anchors + decomposition ----------
set_window("2025-01-01", "2026-11-30")
cands = cold_cands(mask_f, elig_f, above_f)
print(f"FUNNEL1792 POST ndays={len(dts)} cand_days={sum(1 for c in cands if c is not None)}")
cells = {}
for cost in (0.0025, 0.005, 0.01):
    cur, sts, _ = run_cell(cands, "flat", cost)
    cells[f"flat{cost}"] = (cur, sts)
    seg_stats(f"POST_flat{cost}", cur, sts)
for prin in (10000.0, 100000.0):
    cur, sts, fees = run_cell(cands, "real_lot", (prin, 0.001))
    cells[f"lot{int(prin)}"] = (cur, sts)
    seg_stats(f"POST_slip01_lot_{int(prin)}", cur, sts)
    fee_report(f"POST_slip01_lot_{int(prin)}", fees)

post_dts = list(dts)
anchors = {}
for key in ("flat0.0025", "flat0.005", "flat0.01", "lot10000", "lot100000"):
    cur = cells[key][0]
    print(f"ANCHORSLICE {key} 2025:")
    m25, _ = slice_med(cur, post_dts, None, "2025-12-31")
    print(f"ANCHORSLICE {key} 2026JanNov:")
    m26, _ = slice_med(cur, post_dts, "2025-12-31", "2026-11-30")
    anchors[key] = (float(np.median(cur[:, -1])), m25, m26)
ok = (abs(anchors["lot10000"][0]-1.3230) < 5e-5
      and abs(anchors["lot100000"][0]-1.4202) < 5e-5
      and abs(anchors["lot10000"][2]-0.9787) < 5e-5
      and abs(anchors["lot100000"][2]-0.9780) < 5e-5
      and abs(anchors["flat0.005"][0]-1.3361) < 5e-5
      and abs(anchors["flat0.005"][2]-0.9520) < 5e-5)
print(f"ANCHOR1792 post_lot_med={anchors['lot10000'][0]:.4f}/{anchors['lot100000'][0]:.4f} "
      f"slice2026={anchors['lot10000'][2]:.4f}/{anchors['lot100000'][2]:.4f} "
      f"flat05_post={anchors['flat0.005'][0]:.4f} flat05_2026={anchors['flat0.005'][2]:.4f} match={ok}")
if not ok:
    print("STOP anchor mismatch; decomposition NOT read"); raise SystemExit(1)

for key in ("flat0.005", "lot10000", "lot100000"):
    cur, sts = cells[key]
    decompose(f"POST2025_{key}", cur, sts, cands, None, "2025-12-31")
    decompose(f"POST2026_{key}", cur, sts, cands, "2025-12-31", "2026-11-30")
trade_excess("POST2025", cells["flat0.005"][1], None, "2025-12-31")
trade_excess("POST2026", cells["flat0.005"][1], "2025-12-31", "2026-11-30")
trade_excess("POST2026ent", cells["flat0.005"][1], "2025-12-31", "2026-11-30", by="ent")

# counterfactuals on POST window (flat0.5): no-gate mask; gate+random elig
above_all = np.ones_like(above_f)
cands_nogate = cold_cands(mask_f, elig_f, above_all)
cur, sts, _ = run_cell(cands_nogate, "flat", 0.005)
seg_stats("POST_nogate_flat0.005", cur, sts)
print("CFSLICE nogate 2025:"); slice_med(cur, post_dts, None, "2025-12-31")
print("CFSLICE nogate 2026JanNov:"); slice_med(cur, post_dts, "2025-12-31", "2026-11-30")
cands_rand = cold_cands(elig_f, elig_f, above_f)
cur, sts, _ = run_cell(cands_rand, "flat", 0.005)
seg_stats("POST_gate_randomelig_flat0.005", cur, sts)
print("CFSLICE gate_random 2025:"); slice_med(cur, post_dts, None, "2025-12-31")
print("CFSLICE gate_random 2026JanNov:"); slice_med(cur, post_dts, "2025-12-31", "2026-11-30")

# ---------- PRE window contrast (same identity, pooled 2021-24) ----------
set_window("2021-01-04", "2024-12-31")
cands_pre = cold_cands(mask_f, elig_f, above_f)
cur, sts, _ = run_cell(cands_pre, "flat", 0.005)
seg_stats("PRE_flat0.005", cur, sts)
decompose("PRE2021-24_flat0.005", cur, sts, cands_pre, None, "2024-12-31")
trade_excess("PRE2021-24", sts, None, "2024-12-31")

# ---------- 2026 fresh-start (capital reset, empty slot) ----------
set_window("2026-01-01", "2026-11-30")
cands26 = cold_cands(mask_f, elig_f, above_f)
print(f"FUNNEL1792 Y2026fresh window={dts[0]}..{dts[-1]} ndays={len(dts)} "
      f"cand_days={sum(1 for c in cands26 if c is not None)} "
      f"gate_open={int(above_f[s0:e0].sum())}/{e0-s0}")
for cost in (0.0025, 0.005, 0.01):
    cur, sts, _ = run_cell(cands26, "flat", cost)
    seg_stats(f"Y2026fresh_flat{cost}", cur, sts)
    if cost == 0.005:
        decompose("Y2026fresh_flat0.005", cur, sts, cands26, None, "2026-11-30")
        trade_excess("Y2026fresh", sts, None, "2026-11-30")
for prin in (10000.0, 100000.0):
    cur, sts, fees = run_cell(cands26, "real_lot", (prin, 0.001))
    seg_stats(f"Y2026fresh_slip01_lot_{int(prin)}", cur, sts)
    fee_report(f"Y2026fresh_slip01_lot_{int(prin)}", fees)
cur, sts, _ = run_cell(cold_cands(mask_f, elig_f, above_all), "flat", 0.005)
seg_stats("Y2026fresh_nogate_flat0.005", cur, sts)
cur, sts, _ = run_cell(cold_cands(elig_f, elig_f, above_f), "flat", 0.005)
seg_stats("Y2026fresh_gate_randomelig_flat0.005", cur, sts)

print("NOTE1792 accounting identity, not causal: gate/candidate cash terms value "
      "cash days at -EW log return; gate also determines entry timing, so use "
      "nogate/gate-random counterfactuals as cross-check only. Classification "
      "priority gate-first: a cash day with gate shut counts as gate even if "
      "mask was also empty. 30 seeds share mask/gate path, not independent. "
      "Pseudo-OOS (params saw thru 2026-11); true OOS from 2026-12-14, "
      "unverified. Description only, no split-half, no passing verdict (292).")
