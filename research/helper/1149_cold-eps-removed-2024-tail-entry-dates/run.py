#!/usr/bin/env python3
"""1149: 2024 eps-removed cold candidates, <=-20% left-tail entry-date
composition vs contemporaneous main-board equal-weight (EW) forward return.
Descriptive only, trials=1, no new filter/threshold scan, paper only.
Reuses 1144 caliber verbatim: helper981 Panel, 1132 PIT epsTTM construction
(mask_new = maskA & finite eps & eps>0, latest pubDate<=signal day t-1);
candidate = gate above[t-1] & mask[t-1] & traded[t] & ~luS[t], entry t close,
fwd10 = P[t+10]/P[t]-1 gross, t+10<=2026-12-11, entry year 2024.
EW fwd10 for entry date t = lvl[t+10]/lvl[t]-1, lvl=cumprod(1+mret),
mret = main-board traded non-bad daily mean return (Panel definition, same
series behind 1144 EW term 1.3572). Excess = cell fwd - EW fwd (same window).
P2 leg numbers copied verbatim from 1144 report/output (not recomputed here);
candidate-layer anchors asserted against 1144 DIST1144 2024 rows.
Offline. Requires pyarrow (/tmp/pylibs auto)."""
import os, sys, hashlib, warnings, importlib.util
from collections import Counter, defaultdict
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def dist_str(v):
    v = np.asarray(v, float)
    if len(v) == 0: return "n=0"
    q = np.percentile(v, [10, 25, 75, 90])
    return (f"n={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} sd={v.std(ddof=1) if len(v)>1 else 0:.4f} "
            f"p10={q[0]:.4f} p25={q[1]:.4f} p75={q[2]:.4f} p90={q[3]:.4f} min={v.min():.4f} max={v.max():.4f}")

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1149 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    print(f"WINDOW1149 {p.days[a]}..{p.days[b]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1149 descriptive only; 2024 entry-year gate-open executable candidates, kept=maskA&PIT_epsTTM>0 "
          "removed=maskA&~kept; tail=fwd10<=-0.20 gross; EW fwd10 same entry->t+10 window; trials=1, no filter, no scan")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    days_arr = np.array(p.days)
    eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"FIN1149 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    mask_orig = p.maskA.copy()
    mask_new = mask_orig & np.isfinite(eps) & (eps > 0)
    lvl = np.cumprod(1 + p.mret)

    # ---- collect 2024 candidate cells (1144 layer-4 caliber) ----
    cells = []  # dict per cell
    gate_dates_2024 = []
    for t in range(a, b):
        if int(p.days[t][:4]) != 2024 or not p.above[t-1] or t + 10 > b:
            continue
        gate_dates_2024.append(t)
        ew = lvl[t+10]/lvl[t] - 1
        for grp, m in (("kept", mask_new), ("removed", mask_orig & ~mask_new)):
            idx = np.where(m[t-1] & p.traded[t] & ~p.luS[t])[0]
            for i in idx:
                cells.append(dict(t=t, date=p.days[t], grp=grp, i=int(i), sym=p.syms[i],
                                  fwd=float(p.P[t+10, i]/p.P[t, i] - 1), ew=float(ew)))
    df = pd.DataFrame(cells)
    df['excess'] = df['fwd'] - df['ew']
    df['is_tail'] = df['fwd'] <= -0.20

    # anchors vs 1144 DIST1144 2024 (n, mean, med, p10, le_m20 share)
    ANCH = {"kept": (950, -0.0095, -0.0111, -0.1435, 0.0074),
            "removed": (703, -0.0282, -0.0190, -0.2048, 0.1081)}
    for grp, anch in ANCH.items():
        v = df.loc[df.grp == grp, 'fwd'].values
        got = (len(v), v.mean(), np.median(v), np.percentile(v, 10), (v <= -0.20).mean())
        assert got[0] == anch[0] and all(abs(g-x) < 5.1e-5 for g, x in zip(got[1:], anch[1:])), (grp, got, anch)
        print(f"ANCHOR1149 grp={grp} n={got[0]} mean={got[1]:.4f} med={got[2]:.4f} p10={got[3]:.4f} "
              f"le_m20_share={got[4]:.4f} le_m20_n={int((v<=-0.20).sum())} matches_1144_DIST2024")
    print(f"GATE1149 year=2024 gate_open_entry_dates_with_cand_window={len(gate_dates_2024)} "
          f"dates_with_any_cand={df['date'].nunique()} kept_dates={df[df.grp=='kept']['date'].nunique()} "
          f"removed_dates={df[df.grp=='removed']['date'].nunique()}")

    rem = df[df.grp == 'removed']; kept = df[df.grp == 'kept']
    rtail = rem[rem['is_tail']]; ktail = kept[kept['is_tail']]
    rnon = rem[~rem['is_tail']]

    # ---- entry-date clustering of removed tail ----
    def cluster(sub, base, tag):
        c = sub['date'].value_counts()
        shares = (c / len(sub)).values if len(sub) else np.array([])
        hhi = float((shares**2).sum()) if len(sub) else float('nan')
        top = lambda k: float(c.head(k).sum()/len(sub)) if len(sub) else float('nan')
        print(f"CLUSTER1149 {tag} cells={len(sub)} distinct_entry_dates={len(c)} "
              f"base_cells={len(base)} base_distinct_dates={base['date'].nunique()} "
              f"top1_share={top(1):.4f} top3_share={top(3):.4f} top5_share={top(5):.4f} top10_share={top(10):.4f} "
              f"HHI={hhi:.4f} eff_dates={1/hhi if hhi>0 else float('nan'):.2f} "
              f"max_cells_one_date={int(c.max()) if len(c) else 0} dates_with_1cell={int((c==1).sum())} "
              f"dates_ge3cells={int((c>=3).sum())} dates_ge5cells={int((c>=5).sum())}")
        return c
    c_rt = cluster(rtail, rem, "removed_tail_le_m20")
    cluster(rem, rem, "removed_all")
    cluster(ktail, kept, "kept_tail_le_m20")
    cluster(kept, kept, "kept_all")
    # stock clustering (same stock repeated cells)
    for tag, sub in (("removed_tail", rtail), ("removed_all", rem), ("kept_tail", ktail)):
        cs = sub['sym'].value_counts()
        print(f"STOCK1149 {tag} cells={len(sub)} distinct_stocks={len(cs)} max_cells_one_stock={int(cs.max()) if len(cs) else 0} "
              f"stocks_ge2cells={int((cs>=2).sum())} stocks_ge3cells={int((cs>=3).sum())} top_stock_share={cs.head(1).sum()/len(sub) if len(sub) else float('nan'):.4f} "
              f"top5_stock_share={cs.head(5).sum()/len(sub) if len(sub) else float('nan'):.4f}")

    # monthly composition
    df['month'] = df['date'].str[:7]
    for mon, g in df.groupby('month'):
        r, k = g[g.grp=='removed'], g[g.grp=='kept']
        print(f"MONTH1149 {mon} removed_n={len(r)} removed_tail_n={int(r['is_tail'].sum())} "
              f"removed_tail_rate={r['is_tail'].mean() if len(r) else float('nan'):.4f} kept_n={len(k)} kept_tail_n={int(k['is_tail'].sum())} "
              f"kept_tail_rate={k['is_tail'].mean() if len(k) else float('nan'):.4f} "
              f"removed_mean={r.fwd.mean() if len(r) else float('nan'):.4f} kept_mean={k.fwd.mean() if len(k) else float('nan'):.4f} "
              f"ew_fwd_cellw_removed={r.ew.mean() if len(r) else float('nan'):.4f}")

    # ---- EW对照: distributions cell-weighted ----
    for tag, sub in (("removed_tail", rtail), ("removed_nontail", rnon), ("removed_all", rem),
                     ("kept_tail", ktail), ("kept_all", kept)):
        print(f"EW1149 {tag} fwd[{dist_str(sub.fwd)}] ew_fwd[{dist_str(sub.ew)}] excess[{dist_str(sub.excess)}] "
              f"ew_le_m05_share={(sub.ew<=-0.05).mean() if len(sub) else float('nan'):.4f} "
              f"ew_le_m10_share={(sub.ew<=-0.10).mean() if len(sub) else float('nan'):.4f} "
              f"ew_neg_share={(sub.ew<0).mean() if len(sub) else float('nan'):.4f} "
              f"excess_le_m10_share={(sub.excess<=-0.10).mean() if len(sub) else float('nan'):.4f} "
              f"excess_le_m20_share={(sub.excess<=-0.20).mean() if len(sub) else float('nan'):.4f}")
    # date-weighted EW over all 2024 gate entry dates (one obs per date)
    ew_dates = np.array([lvl[t+10]/lvl[t]-1 for t in gate_dates_2024])
    print(f"EW1149 gate_dates_2024_datew ew_fwd[{dist_str(ew_dates)}] "
          f"ew_le_m05_share={(ew_dates<=-0.05).mean():.4f} ew_le_m10_share={(ew_dates<=-0.10).mean():.4f} "
          f"ew_neg_share={(ew_dates<0).mean():.4f}")
    # decomposition of removed-tail mean: EW part vs excess part
    print(f"DECOMP1149 removed_tail mean_fwd={rtail.fwd.mean():.4f} = mean_ew_fwd={rtail.ew.mean():.4f} "
          f"+ mean_excess={rtail.excess.mean():.4f}; ew_share_of_mean={rtail.ew.mean()/rtail.fwd.mean():.4f} "
          f"excess_share_of_mean={rtail.excess.mean()/rtail.fwd.mean():.4f}; "
          f"kept_tail mean_fwd={ktail.fwd.mean() if len(ktail) else float('nan'):.4f} mean_ew={ktail.ew.mean() if len(ktail) else float('nan'):.4f} "
          f"mean_excess={ktail.excess.mean() if len(ktail) else float('nan'):.4f}")

    # tail rate by EW fwd bin (descriptive bins, fixed round numbers)
    bins = [(-9, -0.10), (-0.10, -0.05), (-0.05, 0.0), (0.0, 0.05), (0.05, 9)]
    for lo, hi in bins:
        r = rem[(rem.ew > lo) & (rem.ew <= hi)]; k = kept[(kept.ew > lo) & (kept.ew <= hi)]
        print(f"EWBIN1149 ew_fwd=({lo:.2f},{hi:.2f}] removed_n={len(r)} removed_tail_n={int(r['is_tail'].sum())} "
              f"removed_tail_rate={r['is_tail'].mean() if len(r) else float('nan'):.4f} kept_n={len(k)} kept_tail_n={int(k['is_tail'].sum())} "
              f"kept_tail_rate={k['is_tail'].mean() if len(k) else float('nan'):.4f} "
              f"removed_mean_excess={r.excess.mean() if len(r) else float('nan'):.4f} kept_mean_excess={k.excess.mean() if len(k) else float('nan'):.4f}")

    # ---- per-entry-date table: all dates with removed tail, sorted by tail n desc ----
    rows = []
    for date, g in df.groupby('date'):
        r, k = g[g.grp=='removed'], g[g.grp=='kept']
        rows.append(dict(date=date, ew=float(g.ew.iloc[0]),
                         rn=len(r), rt=int(r['is_tail'].sum()), rmean=r.fwd.mean() if len(r) else np.nan,
                         kn=len(k), kt=int(k['is_tail'].sum()), kmean=k.fwd.mean() if len(k) else np.nan))
    tab = pd.DataFrame(rows).sort_values(['rt', 'rn'], ascending=False)
    print("DATETAB1149 dates_with_removed_tail_sorted (date ew_fwd10 removed_n removed_tail_n removed_tail_rate removed_mean_fwd kept_n kept_tail_n kept_mean_fwd)")
    for _, x in tab[tab.rt > 0].iterrows():
        print(f"DATE1149 {x.date} ew={x.ew:.4f} removed_n={int(x.rn)} removed_tail_n={int(x.rt)} "
              f"removed_tail_rate={x.rt/x.rn if x.rn else float('nan'):.4f} removed_mean={x.rmean:.4f} "
              f"kept_n={int(x.kn)} kept_tail_n={int(x.kt)} kept_mean={x.kmean if np.isfinite(x.kmean) else float('nan'):.4f}")
    # concentration vs proportional-to-removed-cells baseline: expected tail per date
    tab['exp_rt'] = tab['rn'] * (len(rtail)/len(rem))
    print(f"BASE1149 removed_tail_rate_overall={len(rtail)/len(rem):.4f} dates_with_removed_cand={int((tab.rn>0).sum())} "
          f"dates_with_removed_tail={int((tab.rt>0).sum())} share_dates_with_tail={ (tab.rt>0).sum()/max((tab.rn>0).sum(),1):.4f} "
          f"top5_tail_dates_removed_cells_share={tab.head(5).rn.sum()/len(rem):.4f} "
          f"top5_tail_dates_expected_tail_share={tab.head(5).exp_rt.sum()/len(rtail):.4f} "
          f"top10_tail_dates_removed_cells_share={tab.head(10).rn.sum()/len(rem):.4f}")
    # entry-date span of tail
    print(f"SPAN1149 removed_tail_entry_dates {rtail.date.min()}..{rtail.date.max()} "
          f"kept_tail_entry_dates {ktail.date.min() if len(ktail) else 'NA'}..{ktail.date.max() if len(ktail) else 'NA'} "
          f"removed_all_entry_dates {rem.date.min()}..{rem.date.max()}")
    print("P2SRC1149 leg terminal/mdd/segments copied verbatim from 1144 report (30 seeds, costs 0.25/0.5/1%); "
          "this item recomputes only candidate layer and asserts 1144 2024 anchors; no engine rerun")
    print("TRIALS1149 trials=1 descriptive only, no threshold/filter scan; tail cut -20% inherited from 1144 question, EW bins round-number descriptive")
    print("NOTE1149 cells overlap (same date many stocks, same stock many dates, 10d windows overlap), n not independent, no t/significance; "
          "fwd gross no cost, before held exclusion, no dnS/suspension deferral, differs from engine trades; "
          "EW is main-board traded non-bad mean (incl ST/delisted as traded that day, Panel mret), not investable index, dividend/slippage unverified; "
          "2026-12-09..11 isST placeholder unverified (outside 2024 tail window except panel build); fin PIT same-day pub timing, "
          "delisted final-crash, Cf>=3 raw price unverified; paper only, no orders.")
    print("DONE1149")

if __name__ == "__main__":
    main()
