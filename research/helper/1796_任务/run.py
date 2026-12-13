"""1796 gate-buffer dependence (description only, gate NOT tuned).

Frozen 1787/1765 rule (mask: elig r20 pct>0.6 & 20d amt pct<=0.2 &
off60 pct<=0.2; gate=EW level>MA20 at t-1 for entry day t; empty slot
draws 1 from mask[t-1], seeds 0-29; buy t close, sealed-limit-up
substitute via pend, hold 10d, sell close, limit-down/suspension defer).
1792 found no-gate counterfactual 2026 slice (POST path, flat0.5%)
0.7140 vs gate 0.9520. This item asks how much of the result depends on
the gate, year by year, in three descriptive layers (no threshold scan,
no gate change, 0 parameter search):
 (A) Path dependence: continuous 2021-01-04..2026-11-30 gate vs no-gate
     (same seeds), terminal/yearly slices (flat 0.25/0.5/1% + lot
     1w/10w real-fee/slip0.1%), paired per-seed log difference; plus
     POST 2025-26 anchor reproduction (gate 2026 slice 0.9520, no-gate
     0.7140, 2025 slices 1.4419/1.8054) -- mismatch stops the script.
 (B) Accounting dependence: 1792 exact identity per year on the gate
     path, log(strategy/EW)=sel+cash_gate+cash_cand+cash_other+resid.
 (C) Mis-open / mis-close cost, ex post only (oracle labels, NOT
     achievable): (C1) no-gate trades split by gate state at entry
     (above[ent-1]): gate-closed entries are trades the gate blocks --
     net-profitable ones = mis-close opportunity cost, net-losing =
     correct-close loss avoided; gate-open entries net-losing =
     mis-open cost. Net = log(1+gross-0.005) flat0.5% approx, excess =
     gross log - EW log over (ent,ex]. Slot occupancy differs between
     paths, so C1 is not the causal increment of blocking one trade.
     (C2) signal-day mask basket (mask[t-1]&traded[t]&elig[t], sealed
     limit-up at t excluded): equal-weight mean stock log return
     t->t+10 minus EW log, split gate open/closed; mis-open day =
     open & basket excess<0, mis-close day = closed & excess>0.
     10d windows overlap; per-day means/shares only, sums not annualised.
Pseudo-OOS: parameters saw data thru 2026-11; true OOS from 2026-12-14
paper tracking, unverified. 30 seeds share mask/gate path, pooled
trades are not independent. Engine head exec'd from 1765_task verbatim.
"""
import os
_src = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1707-1213/1765_task/run.py")).read()
exec(compile(_src.split("# ---------- anchors + full-universe")[0], "1765_head", "exec"))
from scipy import stats as stats_

mret_f, above_f, elig_f, mask_f = half_setup(None)
logEW = np.log1p(mret_f); logP = np.log(P)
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
    print(f"SEG1796 {name} window={dts[0]}..{dts[-1]} ndays={len(dts)} nweeks={len(GROUPS)} "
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
    print(f"SLICE1796 {label} {d_from}..{d_to} med={med:.4f} p10={p10:.4f} p90={p90:.4f}{extra}")
    return med

# ---------- funnel ----------
print("FUNNEL1796 trials=0_param_search cells=POST_anchor2+FULL_gate(3flat+2lot)+FULL_nogate(3flat+2lot) seeds=0-29")
for y in range(2021, 2027):
    ts = [t for t in range(1, len(days)) if days[t][:4] == str(y)
          and "2021-01-04" <= days[t] <= "2026-11-30"]
    gate = np.array([above_f[t-1] for t in ts])
    cand = np.array([bool(above_f[t-1] and (mask_f[t-1] & traded[t] & elig_f[t]).any()) for t in ts])
    cand_ng = np.array([bool((mask_f[t-1] & traded[t] & elig_f[t]).any()) for t in ts])
    print(f"FUNNEL1796 {y} ndays={len(ts)} gate_open={gate.mean():.4f} cand_gate={cand.mean():.4f} "
          f"cand_nogate={cand_ng.mean():.4f} ew={np.exp(logEW[ts].sum()):.4f}")

# ---------- POST anchor ----------
set_window("2025-01-01", "2026-11-30"); post_dts = list(dts)
cur_g, sts_g, _ = run_cell(cold_cands(mask_f, elig_f, above_f), "flat", 0.005)
cur_n, sts_n, _ = run_cell(cold_cands(mask_f, elig_f, above_all), "flat", 0.005)
g25 = slice_line("POST_gate_flat0.005", cur_g, None, "2025-12-31", cur_n)
g26 = slice_line("POST_gate_flat0.005", cur_g, "2025-12-31", "2026-11-30", cur_n)
n25 = float(np.median(slice_ratio(cur_n, None, "2025-12-31")))
n26 = float(np.median(slice_ratio(cur_n, "2025-12-31", "2026-11-30")))
ok = abs(g25-1.4419) < 5e-5 and abs(g26-0.9520) < 5e-5 and abs(n25-1.8054) < 5e-5 and abs(n26-0.7140) < 5e-5
print(f"ANCHOR1796 gate2025={g25:.4f} gate2026={g26:.4f} nogate2025={n25:.4f} nogate2026={n26:.4f} match={ok}")
if not ok:
    print("STOP anchor mismatch"); raise SystemExit(1)

# ---------- FULL continuous path ----------
set_window("2021-01-04", "2026-11-30")
cands_g = cold_cands(mask_f, elig_f, above_f)
cands_n = cold_cands(mask_f, elig_f, above_all)
print(f"FUNNEL1796 FULL ndays={len(dts)} cand_days_gate={sum(c is not None for c in cands_g)} "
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

# two segments + yearly slices, gate vs nogate paired (flat0.5 and lot10000)
for key in ("flat0.005", "lot10000"):
    cg, cn = cells[f"gate_{key}"][0], cells[f"nogate_{key}"][0]
    slice_line(f"FULL_gate_{key}", cg, None, "2023-12-31", cn)
    slice_line(f"FULL_gate_{key}", cg, "2023-12-31", "2026-11-30", cn)
    prev = None
    for y in range(2021, 2027):
        slice_line(f"FULL_gate_{key}_Y{y}", cg, prev, f"{y}-12-31" if y < 2026 else "2026-11-30", cn)
        prev = f"{y}-12-31"

# ---------- (B) yearly identity on gate path, flat0.5 ----------
def decompose_year(label, curves, sts, cands, d_from, d_to):
    idx = [i for i, x in enumerate(dts) if (d_from is None or x > d_from) and x <= d_to]
    rows = []
    for k in range(len(curves)):
        st = sts[k]; tot = sel = cg = cc = co = 0.0
        n_held = n_cg = n_cc = n_co = 0
        for i in idx:
            t = s0+i; prev = curves[k, i-1] if i > 0 else 1.0
            tot += np.log(curves[k, i]/prev)
            if st["day_overnight"][i]:
                sym = st["day_ov_sym"][i]
                sel += (logP[t, sym]-logP[t-1, sym])-logEW[t]; n_held += 1
            elif t-2 >= 0 and not above_f[t-2]:
                cg += -logEW[t]; n_cg += 1
            elif cands[t-1] is None:
                cc += -logEW[t]; n_cc += 1
            else:
                co += -logEW[t]; n_co += 1
        ew = float(logEW[[s0+i for i in idx]].sum())
        rows.append(dict(tot=tot, ew=ew, excess=tot-ew, sel=sel, cg=cg, cc=cc, co=co,
                         resid=tot-ew-sel-cg-cc-co, n_held=n_held, n_cg=n_cg, n_cc=n_cc, n_co=n_co,
                         entries=sum(1 for d in st["entry_dates"]
                                     if (d_from is None or d > d_from) and d <= d_to)))
    def m(key): return float(np.median([r[key] for r in rows]))
    print(f"DECOMP1796 {label} ndays={len(idx)} tot_med={m('tot'):.4f} ew_log={rows[0]['ew']:.4f} "
          f"excess_med={m('excess'):.4f} sel_med={m('sel'):.4f} sel_mean={np.mean([r['sel'] for r in rows]):.4f} "
          f"cash_gate_med={m('cg'):.4f} cash_cand_med={m('cc'):.4f} cash_other_med={m('co'):.4f} "
          f"resid_med={m('resid'):.4f} days held={m('n_held'):.0f} cash_gate={m('n_cg'):.0f} "
          f"cash_cand={m('n_cc'):.0f} cash_other={m('n_co'):.0f} entries_med={m('entries'):.0f}")
    return rows

cur, sts = cells["gate_flat0.005"]
prev = None
for y in range(2021, 2027):
    decompose_year(f"Y{y}", cur, sts, cands_g, prev, f"{y}-12-31" if y < 2026 else "2026-11-30")
    prev = f"{y}-12-31"
decompose_year("FULL", cur, sts, cands_g, None, "2026-11-30")

# ---------- (C1) no-gate trades split by gate state at entry ----------
def trade_rows(sts_):
    rows = []
    for k, st in enumerate(sts_):
        for tr in st["trades"]:
            if tr["ex"] < 0: continue
            g = float(np.exp(logP[tr["ex"], tr["sym"]]-logP[tr["ent"], tr["sym"]])-1)
            rows.append(dict(seed=k, ent=tr["ent"], ex=tr["ex"], year=int(days[tr["ent"]][:4]),
                             gate_open=bool(above_f[tr["ent"]-1]), via_pend=bool(tr.get("via_pend", False)),
                             gross=g, gross_log=np.log1p(g),
                             ew_log=float(logEW[tr["ent"]+1:tr["ex"]+1].sum()),
                             net_log=float(np.log(max(1+g-0.005, 1e-9)))))
    for r in rows: r["excess_log"] = r["gross_log"]-r["ew_log"]
    return rows

def trade_line(label, rows):
    if not rows:
        print(f"TRADE1796 {label} n_pooled=0"); return
    net = np.array([r["net_log"] for r in rows]); exc = np.array([r["excess_log"] for r in rows])
    gr = np.array([r["gross_log"] for r in rows])
    per_seed_sum = [sum(r["net_log"] for r in rows if r["seed"] == k) for k in range(30)]
    per_seed_n = [sum(1 for r in rows if r["seed"] == k) for k in range(30)]
    print(f"TRADE1796 {label} n_pooled={len(rows)} n_per_seed_med={np.median(per_seed_n):.1f} "
          f"gross_log_mean={gr.mean():.4f} med={np.median(gr):.4f} excess_mean={exc.mean():.4f} "
          f"excess_med={np.median(exc):.4f} excess_win={(exc>0).mean():.4f} "
          f"net_mean={net.mean():.4f} net_med={np.median(net):.4f} net_win={(net>0).mean():.4f} "
          f"sum_net_log_per_seed_med={np.median(per_seed_sum):.4f} "
          f"p10={np.percentile(per_seed_sum,10):.4f} p90={np.percentile(per_seed_sum,90):.4f} "
          f"via_pend_share={np.mean([r['via_pend'] for r in rows]):.4f}")

rows_n = trade_rows(cells["nogate_flat0.005"][1])
rows_g = trade_rows(cells["gate_flat0.005"][1])
print(f"TRADE1796 gate_path_entries_classified_closed_share="
      f"{np.mean([not r['gate_open'] for r in rows_g]):.4f} n={len(rows_g)} (pend entries may classify closed)")
for y in list(range(2021, 2027)) + ["ALL"]:
    yr = rows_n if y == "ALL" else [r for r in rows_n if r["year"] == y]
    trade_line(f"nogate_Y{y}_gateopen", [r for r in yr if r["gate_open"]])
    trade_line(f"nogate_Y{y}_gateclosed_blocked", [r for r in yr if not r["gate_open"]])
    # ex-post oracle labels
    trade_line(f"nogate_Y{y}_misopen_open_netlosing", [r for r in yr if r["gate_open"] and r["net_log"] <= 0])
    trade_line(f"nogate_Y{y}_correctopen_open_netwinning", [r for r in yr if r["gate_open"] and r["net_log"] > 0])
    trade_line(f"nogate_Y{y}_misclose_closed_netwinning", [r for r in yr if not r["gate_open"] and r["net_log"] > 0])
    trade_line(f"nogate_Y{y}_correctclose_closed_netlosing", [r for r in yr if not r["gate_open"] and r["net_log"] <= 0])

# ---------- (C2) signal-day mask basket forward excess ----------
baskets = []
for t in range(1, len(days)-10):
    if not ("2021-01-04" <= days[t] <= "2026-11-30"): continue
    idx = np.where(mask_f[t-1] & traded[t] & elig_f[t] & ~luS[t])[0]
    if len(idx) == 0: continue
    fwd = float(np.mean(logP[t+10, idx]-logP[t, idx]))
    ew = float(logEW[t+1:t+11].sum())
    baskets.append(dict(t=t, year=int(days[t][:4]), gate_open=bool(above_f[t-1]),
                        n=len(idx), fwd_log=fwd, ew_log=ew, excess=fwd-ew))
def basket_line(label, rows):
    if not rows:
        print(f"BASKET1796 {label} n_days=0"); return
    exc = np.array([r["excess"] for r in rows]); fwd = np.array([r["fwd_log"] for r in rows])
    ew = np.array([r["ew_log"] for r in rows])
    print(f"BASKET1796 {label} n_days={len(rows)} basket_n_med={np.median([r['n'] for r in rows]):.0f} "
          f"fwd10_log_mean={fwd.mean():.4f} med={np.median(fwd):.4f} ew_fwd10_mean={ew.mean():.4f} "
          f"excess_mean={exc.mean():.4f} excess_med={np.median(exc):.4f} excess_win={(exc>0).mean():.4f}")
for y in list(range(2021, 2027)) + ["ALL"]:
    yr = baskets if y == "ALL" else [r for r in baskets if r["year"] == y]
    basket_line(f"Y{y}_gateopen", [r for r in yr if r["gate_open"]])
    basket_line(f"Y{y}_gateclosed", [r for r in yr if not r["gate_open"]])
    basket_line(f"Y{y}_misopen_open_excessneg", [r for r in yr if r["gate_open"] and r["excess"] < 0])
    basket_line(f"Y{y}_misclose_closed_excesspos", [r for r in yr if not r["gate_open"] and r["excess"] > 0])
    o = [r for r in yr if r["gate_open"]]; c = [r for r in yr if not r["gate_open"]]
    print(f"BASKET1796 Y{y}_shares signal_days={len(yr)} open_share={len(o)/max(len(yr),1):.4f} "
          f"misopen_share_of_open={np.mean([r['excess']<0 for r in o]) if o else float('nan'):.4f} "
          f"misclose_share_of_closed={np.mean([r['excess']>0 for r in c]) if c else float('nan'):.4f}")

print("NOTE1796 description only: gate not tuned, no threshold scan, 0 parameter search; "
      "mis-open/mis-close are ex-post oracle labels, not achievable in real time; no-gate "
      "slot occupancy differs so blocked-trade sums are not causal increments; basket 10d "
      "windows overlap; 30 seeds share mask/gate path, pooled trades not independent; "
      "pseudo-OOS (params saw thru 2026-11), true OOS from 2026-12-14 unverified; "
      "no split-half, no passing verdict (292).")
