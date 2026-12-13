"""1801 gate cushion concentration (description only, gate NOT tuned).

1796: paired log-diff (gate - no-gate, same seed, flat0.5%, continuous
2021-01-04..2026-11-30) flips sign by year: 2021 -0.6636, 2022 -0.1461,
2023 -0.1233, 2024 +0.4994, 2025 -0.0104, 2026 +0.3226 (medians).
This item decomposes that paired diff exactly (daily log-diff sums) by
month (71) and year (6): positive/negative contribution sums, top-k
shares, HHI/effective-N, leave-top-out nets -- on the median-across-seeds
series and per seed (30) -- and measures yearly beta exposure: per-seed
OLS of daily strategy log return on EW log return (gate vs no-gate),
down/up-day beta and capture, hold/entry exposure. Frozen 1787/1765 rule
and POST anchor as in 1796 (mismatch stops). 0 parameter search, no gate
change, no threshold scan. Pseudo-OOS: params saw thru 2026-11; true OOS
from 2026-12-14 unverified. Engine head exec'd from 1765_task verbatim.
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
    print(f"SEG1801 {name} window={dts[0]}..{dts[-1]} ndays={len(dts)} nweeks={len(GROUPS)} "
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
    print(f"SLICE1801 {label} {d_from}..{d_to} med={med:.4f} p10={p10:.4f} p90={p90:.4f}{extra}")
    return med

# ---------- funnel ----------
print("FUNNEL1801 trials=0_param_search cells=POST_anchor2+FULL_gate(3flat+2lot)+FULL_nogate(3flat+2lot)+concentration/beta descriptive seeds=0-29")
for y in range(2021, 2027):
    ts = [t for t in range(1, len(days)) if days[t][:4] == str(y)
          and "2021-01-04" <= days[t] <= "2026-11-30"]
    gate = np.array([above_f[t-1] for t in ts])
    cand = np.array([bool(above_f[t-1] and (mask_f[t-1] & traded[t] & elig_f[t]).any()) for t in ts])
    cand_ng = np.array([bool((mask_f[t-1] & traded[t] & elig_f[t]).any()) for t in ts])
    print(f"FUNNEL1801 {y} ndays={len(ts)} gate_open={gate.mean():.4f} cand_gate={cand.mean():.4f} "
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
print(f"ANCHOR1801 gate2025={g25:.4f} gate2026={g26:.4f} nogate2025={n25:.4f} nogate2026={n26:.4f} match={ok}")
if not ok:
    print("STOP anchor mismatch"); raise SystemExit(1)

# ---------- FULL continuous path ----------
set_window("2021-01-04", "2026-11-30")
cands_g = cold_cands(mask_f, elig_f, above_f)
cands_n = cold_cands(mask_f, elig_f, above_all)
print(f"FUNNEL1801 FULL ndays={len(dts)} cand_days_gate={sum(c is not None for c in cands_g)} "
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

# ---------- 1801: concentration of paired diff + yearly beta exposure ----------
# Paired daily log-diff (gate - nogate, flat0.5%, same seed). Monthly/yearly
# sums are exact partitions of the total paired log-diff per seed.
cg, cn = cells["gate_flat0.005"][0], cells["nogate_flat0.005"][0]
sts_g2, sts_n2 = cells["gate_flat0.005"][1], cells["nogate_flat0.005"][1]
def dlog(cur):
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    return np.log(ext[:, 1:]/ext[:, :-1])
dg, dn = dlog(cg), dlog(cn)
pair = dg - dn                       # (30, ndays)
ew_d = logEW[s0:e0+1]
months = sorted(set(x[:7] for x in dts))
midx = {m: [i for i, x in enumerate(dts) if x[:7] == m] for m in months}
years = list(range(2021, 2027))
yidx = {y: [i for i, x in enumerate(dts) if int(x[:4]) == y] for y in years}
pm = np.array([[pair[k, midx[m]].sum() for m in months] for k in range(30)])   # seed x month
py = np.array([[pair[k, yidx[y]].sum() for y in years] for k in range(30)])
tot = pair.sum(1)
print(f"IDENT1801 month_partition_maxerr={np.abs(pm.sum(1)-tot).max():.2e} "
      f"year_partition_maxerr={np.abs(py.sum(1)-tot).max():.2e} "
      f"total_paired_med={np.median(tot):.4f} p10={np.percentile(tot,10):.4f} "
      f"p90={np.percentile(tot,90):.4f} share_pos={(tot>0).mean():.4f} nmonths={len(months)}")

def conc(vals):
    """Concentration of one signed series (log points)."""
    v = np.asarray(vals, float); pos = np.sort(v[v > 0])[::-1]; neg = np.sort(-v[v < 0])[::-1]
    ps, ns = pos.sum(), neg.sum()
    def top(a, s, k): return float(a[:k].sum()/s) if s > 0 else float('nan')
    hhi_p = float(((pos/ps)**2).sum()) if ps > 0 else float('nan')
    hhi_n = float(((neg/ns)**2).sum()) if ns > 0 else float('nan')
    return dict(n=len(v), npos=int((v > 0).sum()), nneg=int((v < 0).sum()),
                pos_sum=float(ps), neg_sum=float(-ns), net=float(v.sum()),
                gross=float(ps+ns), pos_share_gross=float(ps/(ps+ns)) if ps+ns > 0 else float('nan'),
                top1_pos=top(pos, ps, 1), top3_pos=top(pos, ps, 3), top5_pos=top(pos, ps, 5),
                top10_pos=top(pos, ps, 10), top1_neg=top(neg, ns, 1), top3_neg=top(neg, ns, 3),
                top5_neg=top(neg, ns, 5), hhi_pos=hhi_p, effn_pos=1/hhi_p if hhi_p > 0 else float('nan'),
                hhi_neg=hhi_n, effn_neg=1/hhi_n if hhi_n > 0 else float('nan'),
                net_ex_top1pos=float(v.sum()-pos[0]) if len(pos) else float(v.sum()),
                net_ex_top3pos=float(v.sum()-pos[:3].sum()),
                net_ex_top5pos=float(v.sum()-pos[:5].sum()),
                net_ex_top1neg=float(v.sum()+neg[0]) if len(neg) else float(v.sum()))

def conc_line(label, c):
    print(f"CONC1801 {label} n={c['n']} npos={c['npos']} nneg={c['nneg']} "
          f"pos_sum={c['pos_sum']:.4f} neg_sum={c['neg_sum']:.4f} net={c['net']:.4f} "
          f"gross={c['gross']:.4f} pos_share_gross={c['pos_share_gross']:.4f} "
          f"top1_pos={c['top1_pos']:.4f} top3_pos={c['top3_pos']:.4f} top5_pos={c['top5_pos']:.4f} "
          f"top10_pos={c['top10_pos']:.4f} top1_neg={c['top1_neg']:.4f} top3_neg={c['top3_neg']:.4f} "
          f"top5_neg={c['top5_neg']:.4f} hhi_pos={c['hhi_pos']:.4f} effn_pos={c['effn_pos']:.2f} "
          f"hhi_neg={c['hhi_neg']:.4f} effn_neg={c['effn_neg']:.2f} "
          f"net_ex_top1pos={c['net_ex_top1pos']:.4f} net_ex_top3pos={c['net_ex_top3pos']:.4f} "
          f"net_ex_top5pos={c['net_ex_top5pos']:.4f} net_ex_top1neg={c['net_ex_top1neg']:.4f}")

# median-across-seeds series (descriptive; medians do not partition the median total)
med_m = np.median(pm, 0); med_y = np.median(py, 0)
conc_line("MONTH_median_series", conc(med_m))
conc_line("YEAR_median_series", conc(med_y))
# per-seed concentration distribution
for lab, mat in (("MONTH", pm), ("YEAR", py)):
    cs = [conc(mat[k]) for k in range(30)]
    for key in ("npos", "pos_sum", "neg_sum", "net", "pos_share_gross", "top1_pos", "top3_pos",
                "top5_pos", "top10_pos", "top1_neg", "top3_neg", "hhi_pos", "effn_pos",
                "net_ex_top1pos", "net_ex_top3pos", "net_ex_top5pos"):
        a = np.array([c[key] for c in cs], float)
        print(f"CONC1801 {lab}_perseed {key} med={np.median(a):.4f} "
              f"p10={np.percentile(a,10):.4f} p90={np.percentile(a,90):.4f}")

# yearly paired table + share of positive-year sum (median series & per-seed)
pos_y_med = med_y[med_y > 0].sum(); neg_y_med = -med_y[med_y < 0].sum()
for j, y in enumerate(years):
    idx = yidx[y]
    print(f"YEAR1801 {y} ndays={len(idx)} paired_med={med_y[j]:.4f} "
          f"p10={np.percentile(py[:,j],10):.4f} p90={np.percentile(py[:,j],90):.4f} "
          f"share_seeds_pos={(py[:,j]>0).mean():.4f} ew_log={ew_d[idx].sum():.4f} "
          f"ew_term={np.exp(ew_d[idx].sum()):.4f} gate_open_share="
          f"{np.mean([above_f[s0+i-1] for i in idx]):.4f} "
          f"share_of_pos_years_med={med_y[j]/pos_y_med if med_y[j]>0 else 0:.4f} "
          f"share_of_neg_years_med={-med_y[j]/neg_y_med if med_y[j]<0 else 0:.4f} "
          f"pos_months_in_year_med={int((med_m[[months.index(m) for m in months if m[:4]==str(y)]]>0).sum())}"
          f"/{sum(1 for m in months if m[:4]==str(y))}")

# monthly table (all months, median series) + top/bottom lists
mrows = []
for j, m in enumerate(months):
    idx = midx[m]
    mrows.append(dict(m=m, med=float(med_m[j]), mean=float(pm[:, j].mean()),
                      share_pos=float((pm[:, j] > 0).mean()), ew=float(ew_d[idx].sum()),
                      gate_open=float(np.mean([above_f[s0+i-1] for i in idx])),
                      hold_g=float(np.median([sts_g2[k]["day_overnight"][idx].mean() for k in range(30)])),
                      hold_n=float(np.median([sts_n2[k]["day_overnight"][idx].mean() for k in range(30)]))))
for r in mrows:
    print(f"MONTH1801 {r['m']} paired_med={r['med']:.4f} paired_mean={r['mean']:.4f} "
          f"share_seeds_pos={r['share_pos']:.4f} ew_log={r['ew']:.4f} gate_open={r['gate_open']:.4f} "
          f"hold_gate_med={r['hold_g']:.4f} hold_nogate_med={r['hold_n']:.4f}")
for lab, rows in (("TOP_POS", sorted(mrows, key=lambda r: -r['med'])[:10]),
                  ("TOP_NEG", sorted(mrows, key=lambda r: r['med'])[:10])):
    for rank, r in enumerate(rows, 1):
        print(f"RANK1801 {lab} rank={rank} month={r['m']} paired_med={r['med']:.4f} "
              f"share_of_pos_sum_med={r['med']/med_m[med_m>0].sum() if r['med']>0 else 0:.4f} "
              f"share_of_neg_sum_med={-r['med']/(-med_m[med_m<0].sum()) if r['med']<0 else 0:.4f} "
              f"ew_log={r['ew']:.4f} gate_open={r['gate_open']:.4f} "
              f"hold_gate={r['hold_g']:.4f} hold_nogate={r['hold_n']:.4f} share_seeds_pos={r['share_pos']:.4f}")
# positive months by calendar year (median series): where the cushion months sit
for y in years:
    ms = [r for r in mrows if r['m'][:4] == str(y)]
    pp = sum(r['med'] for r in ms if r['med'] > 0); nn = sum(r['med'] for r in ms if r['med'] < 0)
    print(f"YEAR1801 {y}_months pos_month_sum_med={pp:.4f} neg_month_sum_med={nn:.4f} "
          f"share_of_all_pos_months={pp/med_m[med_m>0].sum():.4f} "
          f"share_of_all_neg_months={nn/med_m[med_m<0].sum():.4f} "
          f"best_month={max(ms,key=lambda r:r['med'])['m']} {max(r['med'] for r in ms):.4f} "
          f"worst_month={min(ms,key=lambda r:r['med'])['m']} {min(r['med'] for r in ms):.4f}")
# leave-one-year-out (median series, descriptive only)
for j, y in enumerate(years):
    print(f"LOYO1801 ex_{y} net_med_series={med_y.sum()-med_y[j]:.4f} removed={med_y[j]:.4f}")
print(f"LOYO1801 ex_pos_years_2024_2026 net_med_series="
      f"{med_y.sum()-med_y[years.index(2024)]-med_y[years.index(2026)]:.4f}")

# monthly paired vs EW association (median series)
ew_m = np.array([r['ew'] for r in mrows])
sl, ic = np.polyfit(ew_m, med_m, 1)
print(f"ASSOC1801 monthly paired_med~ew_log slope={sl:.4f} intercept={ic:.4f} "
      f"corr={np.corrcoef(ew_m, med_m)[0,1]:.4f} n={len(months)} "
      f"corr_yearly={np.corrcoef([ew_d[yidx[y]].sum() for y in years], med_y)[0,1]:.4f} n_years=6")
for lab, sel in (("ew_neg_months", ew_m < 0), ("ew_pos_months", ew_m > 0)):
    print(f"ASSOC1801 {lab} n={int(sel.sum())} paired_med_mean={med_m[sel].mean():.4f} "
          f"paired_med_sum={med_m[sel].sum():.4f} share_pos_months={(med_m[sel]>0).mean():.4f} "
          f"ew_log_mean={ew_m[sel].mean():.4f}")

# ---------- yearly beta / exposure ----------
def beta_stats(strat_d, idx):
    """Per-seed OLS of daily strat log ret on EW log ret over idx."""
    x = ew_d[idx]; out = []
    for k in range(30):
        yv = strat_d[k, idx]
        b = np.cov(yv, x)[0, 1]/np.var(x)
        a = yv.mean() - b*x.mean()
        resid = yv - (a + b*x)
        def sub_beta(sel):
            if sel.sum() < 10 or np.var(x[sel]) == 0: return np.nan
            return np.cov(yv[sel], x[sel])[0, 1]/np.var(x[sel])
        out.append(dict(beta=b, alpha_d=a, corr=np.corrcoef(yv, x)[0, 1],
                        resid_sd=resid.std(), strat_sd=yv.std(),
                        beta_down=sub_beta(x < 0), beta_up=sub_beta(x > 0),
                        down_capture=float(yv[x < 0].mean()/x[x < 0].mean()) if (x < 0).any() else np.nan,
                        up_capture=float(yv[x > 0].mean()/x[x > 0].mean()) if (x > 0).any() else np.nan))
    return out

for y in years + ["ALL"]:
    idx = list(range(len(dts))) if y == "ALL" else yidx[y]
    bg, bn = beta_stats(dg, idx), beta_stats(dn, idx)
    def med(rows, key): return float(np.nanmedian([r[key] for r in rows]))
    dbeta = np.array([bg[k]['beta']-bn[k]['beta'] for k in range(30)])
    hold_g = np.median([sts_g2[k]["day_overnight"][idx].mean() for k in range(30)])
    hold_n = np.median([sts_n2[k]["day_overnight"][idx].mean() for k in range(30)])
    end_g = np.median([sts_g2[k]["day_endhold"][idx].mean() for k in range(30)])
    end_n = np.median([sts_n2[k]["day_endhold"][idx].mean() for k in range(30)])
    ent_g = np.median([sum(1 for d in sts_g2[k]["entry_dates"] if d[:4] == str(y)) if y != "ALL"
                       else sts_g2[k]["entries"] for k in range(30)])
    ent_n = np.median([sum(1 for d in sts_n2[k]["entry_dates"] if d[:4] == str(y)) if y != "ALL"
                       else sts_n2[k]["entries"] for k in range(30)])
    ewlog = float(ew_d[idx].sum())
    paired_med = float(np.median(tot)) if y == "ALL" else float(med_y[years.index(y)])
    print(f"BETA1801 {y} ndays={len(idx)} ew_log={ewlog:.4f} ew_sd_d={ew_d[idx].std():.4f} "
          f"gate_open={np.mean([above_f[s0+i-1] for i in idx]):.4f} "
          f"beta_gate_med={med(bg,'beta'):.4f} beta_nogate_med={med(bn,'beta'):.4f} "
          f"dbeta_med={np.median(dbeta):.4f} dbeta_p10={np.percentile(dbeta,10):.4f} "
          f"dbeta_p90={np.percentile(dbeta,90):.4f} share_dbeta_neg={(dbeta<0).mean():.4f} "
          f"alpha_d_gate_med={med(bg,'alpha_d'):.5f} alpha_d_nogate_med={med(bn,'alpha_d'):.5f} "
          f"corr_gate_med={med(bg,'corr'):.4f} corr_nogate_med={med(bn,'corr'):.4f} "
          f"beta_down_gate={med(bg,'beta_down'):.4f} beta_down_nogate={med(bn,'beta_down'):.4f} "
          f"beta_up_gate={med(bg,'beta_up'):.4f} beta_up_nogate={med(bn,'beta_up'):.4f} "
          f"downcap_gate={med(bg,'down_capture'):.4f} downcap_nogate={med(bn,'down_capture'):.4f} "
          f"upcap_gate={med(bg,'up_capture'):.4f} upcap_nogate={med(bn,'up_capture'):.4f} "
          f"residsd_gate={med(bg,'resid_sd'):.4f} residsd_nogate={med(bn,'resid_sd'):.4f} "
          f"stratsd_gate={med(bg,'strat_sd'):.4f} stratsd_nogate={med(bn,'strat_sd'):.4f} "
          f"hold_overnight_gate={hold_g:.4f} hold_overnight_nogate={hold_n:.4f} "
          f"endhold_gate={end_g:.4f} endhold_nogate={end_n:.4f} "
          f"entries_gate_med={ent_g:.0f} entries_nogate_med={ent_n:.0f} "
          f"dbeta_x_ewlog_med={np.median(dbeta)*ewlog:.4f} paired_med={paired_med:.4f}")

print("NOTE1801 description only: gate not tuned, no threshold scan, 0 parameter search; "
      "paired diff = gate minus no-gate same-seed daily log returns (flat0.5%), monthly/yearly "
      "sums partition the total exactly per seed; median-across-seeds series is descriptive and "
      "its sums need not equal the median total; beta = per-seed OLS daily strat log ret on EW "
      "log ret (cash days are zeros, single-stock idiosyncratic risk in resid); down/up beta "
      "condition on EW sign (selection, descriptive); 30 seeds share mask/gate path, not "
      "independent; pseudo-OOS (params saw thru 2026-11), true OOS from 2026-12-14 unverified; "
      "no split-half, no passing verdict (292).")
