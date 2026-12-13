"""1841 bear-segment monthly drawdown description (no gate tuning, no verdict).

Frozen 62 single-stock cold rule (mask r20 pct>0.6, 20d amt pct<=0.2,
off60 pct<=0.2 within elig; gate=EW level>MA20, entry day t uses above[t-1];
empty slot draws 1 from mask[t-1], seeds 0-29; buy t close, hold 10 trading
days, sell close; limit-up substitute pend, limit-down/suspension defer).
Objects: gate strategy + no-gate counterfactual (same mask, gate always open)
+ main-board equal-weight (EW, no cost). Engine head exec'd verbatim from
1765_task/run.py. Anchors gate flat0.5% med 2.3442 / no-gate 2.0590 (1801);
mismatch stops before bear tables.

Bear segments (ex-post windows given by task, NOT a rule): A=2022-01..2022-12
(all 2022 trading days), B=2024-01..2024-02. Paths are CONTINUOUS from
2021-01-04 (positions/NAV carried into each month/segment; no restart).
Monthly return per seed = NAV(month last day)/NAV(prior month last day)-1,
median/p10/p90 over 30 seeds; EW single path. Intra-month max drawdown per
seed includes prior month-end NAV as the starting peak candidate:
min_t NAV_t / max(prior-month-end, NAV within month up to t) - 1.
Cumulative drawdown path: NAV rebased to segment-start prior close=1 per
seed; month-end DD = rebased NAV / running peak (incl. start 1) - 1, median
over seeds; segment MDD per seed over the whole segment likewise.
gate_open share = mean(above[t-1]) over month trading days.
hold share = mean(day_endhold) per seed (holding after close), median.
Monthly analysis at flat 0.5% roundtrip. 0 parameter search.
Pseudo-OOS: params saw thru 2026-11; true OOS from 2026-12-14 unverified.
"""
import os
_src = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1707-1213/1765_task/run.py")).read()
exec(compile(_src.split("# ---------- anchors + full-universe")[0], "1765_head", "exec"))
from scipy import stats as stats_

mret_f, above_f, elig_f, mask_f = half_setup(None)
above_all = np.ones_like(above_f)
# full window already set by engine head: s0=2021-01-04 .. e0=2026-11-30
assert dts[0] == "2021-01-04" and dts[-1] == "2026-11-30" and len(dts) == 1431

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
    print(f"SEG1841 {name} window={dts[0]}..{dts[-1]} ndays={len(dts)} nweeks={len(GROUPS)} "
          f"med={med:.4f} p10={p10:.4f} p90={p90:.4f} min={fin.min():.4f} max={fin.max():.4f} "
          f"frac_below1={(fin<1).mean():.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
          f"entries_med={np.median([x['entries'] for x in sts]):.0f} "
          f"entries_pooled={sum(x['entries'] for x in sts)} "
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
    print(f"SLICE1841 {label} {d_from}..{d_to} med={med:.4f} p10={p10:.4f} p90={p90:.4f}{extra}")
    return med

print("FUNNEL1841 trials=0_param_search cells=FULL_gate(3flat+2lot)+FULL_nogate(3flat+2lot)"
      "+bear_monthly_descriptive(flat0.005) seeds=0-29 segments=A:2022-01..2022-12 B:2024-01..2024-02")
cands_g = cold_cands(mask_f, elig_f, above_f)
cands_n = cold_cands(mask_f, elig_f, above_all)
print(f"FUNNEL1841 FULL ndays={len(dts)} cand_days_gate={sum(c is not None for c in cands_g)} "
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

g_med = float(np.median(cells["gate_flat0.005"][0][:, -1]))
n_med = float(np.median(cells["nogate_flat0.005"][0][:, -1]))
ok = abs(g_med - 2.3442) < 5e-5 and abs(n_med - 2.0590) < 5e-5
print(f"ANCHOR1841 gate_flat0.005_med={g_med:.4f} must=2.3442 nogate_flat0.005_med={n_med:.4f} "
      f"must=2.0590 match={ok}")
if not ok:
    print("STOP anchor mismatch; bear tables NOT read"); raise SystemExit(1)

# ---------- bear segments monthly ----------
cg, sts_g = cells["gate_flat0.005"]
cn, sts_n = cells["nogate_flat0.005"]
ew_nav = np.cumprod(1 + mret_f[s0:e0+1])          # EW NAV, 1 at day before s0
gate_open_day = np.array([bool(above_f[s0+i-1]) for i in range(len(dts))])
months_all = sorted(set(x[:7] for x in dts))
midx = {m: [i for i, x in enumerate(dts) if x[:7] == m] for m in months_all}
SEGMENTS = {"A2022": [f"2022-{m:02d}" for m in range(1, 13)],
            "B2024JanFeb": ["2024-01", "2024-02"]}

def nav_ext(curves):
    """(30, ndays+1) with 1.0 prepended; ext[:, i+1] = NAV at dts[i]."""
    return np.hstack([np.ones((len(curves), 1)), curves])

ext_g, ext_n = nav_ext(cg), nav_ext(cn)
ext_ew = np.concatenate([[1.0], ew_nav])

def month_stats(ext, idx):
    """per-seed month return and intra-month MDD (prior month-end in peak)."""
    i0, i1 = idx[0], idx[-1]
    base = ext[:, i0]                       # NAV at prior month-end (ext offset)
    seg = ext[:, i0:i1+2] / base[:, None]   # starts at 1.0
    ret = seg[:, -1] - 1
    dd = seg / np.maximum.accumulate(seg, axis=1) - 1
    return ret, dd.min(axis=1)

def hold_share(sts, idx):
    return np.array([sts[k]["day_endhold"][idx].mean() for k in range(len(sts))])

def entries_in_month(sts, mo):
    return np.array([sum(1 for d in sts[k]["entry_dates"] if d[:7] == mo)
                     for k in range(len(sts))], float)

for seg_name, mos in SEGMENTS.items():
    seg_idx = [i for m in mos for i in midx[m]]
    i_start = seg_idx[0]                     # first day index in dts
    print(f"SEGDEF1841 {seg_name} months={mos[0]}..{mos[-1]} ndays={len(seg_idx)} "
          f"first_day={dts[seg_idx[0]]} last_day={dts[seg_idx[-1]]} "
          f"base_day={dts[i_start-1]} gate_open_share={gate_open_day[seg_idx].mean():.4f} "
          f"gate_open_days={int(gate_open_day[seg_idx].sum())}/{len(seg_idx)}")
    # segment-rebased curves incl. start point 1.0
    reb = {}
    for tag, ext in (("gate", ext_g), ("nogate", ext_n)):
        reb[tag] = ext[:, i_start:seg_idx[-1]+2] / ext[:, i_start][:, None]
    reb_ew = ext_ew[i_start:seg_idx[-1]+2] / ext_ew[i_start]
    for tag in ("gate", "nogate"):
        r = reb[tag]
        dd = r / np.maximum.accumulate(r, axis=1) - 1
        mdd = dd.min(axis=1)
        trough_i = dd.argmin(axis=1)         # 0 = base day
        med_curve = np.median(r, axis=0)
        med_dd = med_curve / np.maximum.accumulate(med_curve) - 1
        print(f"SEGSUM1841 {seg_name} {tag} terminal_med={np.median(r[:,-1]):.4f} "
              f"p10={np.percentile(r[:,-1],10):.4f} p90={np.percentile(r[:,-1],90):.4f} "
              f"share_below1={(r[:,-1]<1).mean():.4f} seg_mdd_med={np.median(mdd):.4f} "
              f"seg_mdd_p10={np.percentile(mdd,10):.4f} seg_mdd_worst={mdd.min():.4f} "
              f"hold_share_med={np.median(hold_share(sts_g if tag=='gate' else sts_n, seg_idx)):.4f} "
              f"entries_med={np.median([sum(1 for d in (sts_g if tag=='gate' else sts_n)[k]['entry_dates'] if mos[0] <= d[:7] <= mos[-1]) for k in range(30)]):.0f} "
              f"median_curve_mdd={med_dd.min():.4f} median_curve_trough_day="
              f"{dts[i_start-1] if med_dd.argmin()==0 else dts[seg_idx[med_dd.argmin()-1]]} "
              f"trough_month_mode={max(set(dts[seg_idx[max(t-1,0)]][:7] for t in trough_i), key=lambda m: sum(1 for t in trough_i if dts[seg_idx[max(t-1,0)]][:7]==m))}")
    ew_dd = reb_ew / np.maximum.accumulate(reb_ew) - 1
    print(f"SEGSUM1841 {seg_name} ew terminal={reb_ew[-1]:.4f} seg_mdd={ew_dd.min():.4f} "
          f"trough_day={dts[i_start-1] if ew_dd.argmin()==0 else dts[seg_idx[ew_dd.argmin()-1]]}")
    for tag, sts_ in (("gate", sts_g), ("nogate", sts_n)):
        eds = [d for k in range(30) for d in sts_[k]["entry_dates"] if mos[0] <= d[:7] <= mos[-1]]
        from collections import Counter as _C
        print(f"ENTRYDISP1841 {seg_name} {tag} pooled_entries={len(eds)} "
              f"distinct_entry_dates={len(set(eds))} entry_date_counts={sorted(_C(eds).items())}")
    ld = np.log(reb["gate"][:, -1] / reb["nogate"][:, -1])
    print(f"SEGSUM1841 {seg_name} paired_logdiff_gate_minus_nogate med={np.median(ld):.4f} "
          f"p10={np.percentile(ld,10):.4f} p90={np.percentile(ld,90):.4f} share_gate_better={(ld>0).mean():.4f}")
    # monthly rows
    rows = []
    for mo in mos:
        idx = midx[mo]
        rg, dg_ = month_stats(ext_g, idx)
        rn, dn_ = month_stats(ext_n, idx)
        re_, de_ = month_stats(ext_ew[None, :], idx)
        # month-end cumulative (segment-rebased) level + DD from segment peak
        pos = idx[-1] - i_start + 1          # position in reb arrays
        cum = {}
        for tag in ("gate", "nogate"):
            r = reb[tag][:, :pos+1]
            cum[tag] = (r[:, -1], r[:, -1]/r.max(axis=1) - 1)
        cum_ew = (reb_ew[pos], reb_ew[pos]/reb_ew[:pos+1].max() - 1)
        hg, hn = hold_share(sts_g, idx), hold_share(sts_n, idx)
        eg, en = entries_in_month(sts_g, mo), entries_in_month(sts_n, mo)
        pld = np.log((1+rg)/(1+rn))
        row = dict(mo=mo, nd=len(idx), go=gate_open_day[idx].mean(),
                   rg=rg, rn=rn, re=float(re_[0]), dg=dg_, dn=dn_, de=float(de_[0]),
                   cumg=cum["gate"], cumn=cum["nogate"], cumew=cum_ew,
                   hg=hg, hn=hn, eg=eg, en=en, pld=pld)
        rows.append(row)
        print(f"MONTH1841 {seg_name} {mo} ndays={len(idx)} gate_open={row['go']:.4f} "
              f"ret_gate_med={np.median(rg):.4f} p10={np.percentile(rg,10):.4f} p90={np.percentile(rg,90):.4f} "
              f"ret_nogate_med={np.median(rn):.4f} p10={np.percentile(rn,10):.4f} p90={np.percentile(rn,90):.4f} "
              f"ret_ew={row['re']:.4f} "
              f"mdd_gate_med={np.median(dg_):.4f} p10={np.percentile(dg_,10):.4f} worst={dg_.min():.4f} "
              f"mdd_nogate_med={np.median(dn_):.4f} p10={np.percentile(dn_,10):.4f} worst={dn_.min():.4f} "
              f"mdd_ew={row['de']:.4f} "
              f"cum_gate_med={np.median(cum['gate'][0]):.4f} cumdd_gate_med={np.median(cum['gate'][1]):.4f} "
              f"cum_nogate_med={np.median(cum['nogate'][0]):.4f} cumdd_nogate_med={np.median(cum['nogate'][1]):.4f} "
              f"cum_ew={cum_ew[0]:.4f} cumdd_ew={cum_ew[1]:.4f} "
              f"hold_gate_med={np.median(hg):.4f} hold_nogate_med={np.median(hn):.4f} "
              f"entries_gate_med={np.median(eg):.0f} entries_nogate_med={np.median(en):.0f} "
              f"paired_logdiff_med={np.median(pld):.4f} share_gate_better={(pld>0).mean():.4f} "
              f"share_gate_ret_pos={(rg>0).mean():.4f} share_nogate_ret_pos={(rn>0).mean():.4f}")
    # segment month-count summaries (median series + per-seed)
    med_rg = np.array([np.median(r["rg"]) for r in rows])
    med_rn = np.array([np.median(r["rn"]) for r in rows])
    med_re = np.array([r["re"] for r in rows])
    med_dg = np.array([np.median(r["dg"]) for r in rows])
    med_dn = np.array([np.median(r["dn"]) for r in rows])
    med_de = np.array([r["de"] for r in rows])
    print(f"SEGCOUNT1841 {seg_name} nmonths={len(rows)} "
          f"months_gate_ret_med_pos={int((med_rg>0).sum())} nogate={int((med_rn>0).sum())} ew={int((med_re>0).sum())} "
          f"months_gate_ret_above_nogate_med={int((med_rg>med_rn).sum())} "
          f"months_gate_ret_above_ew_med={int((med_rg>med_re).sum())} "
          f"months_nogate_ret_above_ew_med={int((med_rn>med_re).sum())} "
          f"months_gate_mdd_shallower_nogate_med={int((med_dg>med_dn).sum())} "
          f"months_gate_mdd_shallower_ew_med={int((med_dg>med_de).sum())} "
          f"worst_month_gate={rows[int(med_rg.argmin())]['mo']} ret_med={med_rg.min():.4f} "
          f"worst_month_nogate={rows[int(med_rn.argmin())]['mo']} ret_med={med_rn.min():.4f} "
          f"worst_month_ew={rows[int(med_re.argmin())]['mo']} ret={med_re.min():.4f} "
          f"deepest_mdd_month_gate={rows[int(med_dg.argmin())]['mo']} mdd_med={med_dg.min():.4f} "
          f"deepest_mdd_month_nogate={rows[int(med_dn.argmin())]['mo']} mdd_med={med_dn.min():.4f} "
          f"deepest_mdd_month_ew={rows[int(med_de.argmin())]['mo']} mdd={med_de.min():.4f} "
          f"mean_gate_open={np.mean([r['go'] for r in rows]):.4f}")
    # identity check: product of per-seed monthly gross = segment terminal
    for tag, ext in (("gate", ext_g), ("nogate", ext_n)):
        prod = np.ones(30)
        for mo in mos:
            r_, _ = month_stats(ext, midx[mo]); prod *= (1 + r_)
        print(f"IDENT1841 {seg_name} {tag} month_product_vs_segment_terminal_maxerr="
              f"{np.abs(prod - reb[tag][:, -1]).max():.2e}")

print("NOTE1841 description only: bear windows ex-post given by task; continuous path slices, "
      "no restart, no gate tuning, no threshold scan, no split-half, no passing verdict (292); "
      "30 seeds share mask/gate path, not independent; EW no cost incl ST/low-price (1765 caliber); "
      "monthly flat0.5% only, lot/real-fee monthly path unverified")
