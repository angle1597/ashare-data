#!/usr/bin/env python3
"""1218: cold kept-group 10-day forward distribution by year, vs removed.
Descriptive only, trials=1, no filter, no rule change, paper only.

Definition identical to 1193/1144: helper981 Panel (942 extended),
signal t-1 maskA, kept = latest published (pubDate<=t-1) epsTTM>0,
removed = epsTTM<=0 or missing, gate above[t-1] (main EW>MA20),
traded[t] & ~luS[t], entry t close, fwd10 = P[t+10]/P[t]-1 gross.
Entry year = year of t, t+10<=2026-12-11.

Predeclared, all reported:
 (1) Anchors asserted: 1193 2024-04 five both-side days dedup-first
     kept n=80 mean=-0.0996 sd=0.1027, removed n=43 mean=-0.1737;
     1144 yearly all-cell kept/removed n and mean (rounding 5e-5).
 (2) Primary all-cells (1144 convention, overlapping, n not independent)
     by entry year 2021-2026 + ALL + segments 2021-23/2024-26, kept and
     removed: n, entry_days, uniq_syms, mean, sd, median, p10, p25,
     p75, p90, frac_pos, frac<=-10%, frac>=+10%, min, max; yearly
     kept-removed mean/median/sd diffs; kept yearly mean/sd against the
     1193 April anchor (mean diff, diff/anchor_sd, sd/anchor_sd,
     yearly mean/sd). Net-mean cost tiers = gross mean minus
     0.25%/0.5%/1% arithmetic only.
 (3) Secondary dedup-first per (entry year, sym, group): same core
     stats yearly + ALL; a sym may appear in both groups / years.
 (4) 2024 decomposition: Apr-5 dedup (anchor), Apr-5 all cells,
     2024 excluding Apr-5 entry dates, 2024 full year, kept/removed.
 (5) Year counts: kept mean>removed mean, kept mean<0, kept sd
     max/min year. No t / significance (cells overlap), no ranking
     of rules. Offline, reads local panel + fin parquet only.
"""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
YEARS = list(range(2021, 2027))
APR5 = ['2024-04-01', '2024-04-02', '2024-04-03', '2024-04-08', '2024-04-10']

def stats(x):
    x = np.asarray(x, float)
    if len(x) == 0:
        return dict(n=0)
    return dict(n=len(x), mean=float(x.mean()),
                sd=float(x.std(ddof=1)) if len(x) > 1 else float('nan'),
                median=float(np.median(x)), p10=float(np.percentile(x, 10)),
                p25=float(np.percentile(x, 25)), p75=float(np.percentile(x, 75)),
                p90=float(np.percentile(x, 90)),
                frac_pos=float((x > 0).mean()),
                frac_le_m10=float((x <= -0.10).mean()),
                frac_ge_p10=float((x >= 0.10).mean()),
                min=float(x.min()), max=float(x.max()))

def fmt(tag, sub):
    s = stats(sub.fwd.values)
    return (f"{tag} n={s['n']} entry_days={sub.date.nunique()} "
            f"uniq_syms={sub.sym.nunique()} mean={s['mean']:.4f} sd={s['sd']:.4f} "
            f"median={s['median']:.4f} p10={s['p10']:.4f} p25={s['p25']:.4f} "
            f"p75={s['p75']:.4f} p90={s['p90']:.4f} frac_pos={s['frac_pos']:.4f} "
            f"frac_le_m10={s['frac_le_m10']:.4f} frac_ge_p10={s['frac_ge_p10']:.4f} "
            f"min={s['min']:.4f} max={s['max']:.4f}"), s

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1218 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    print(f"WINDOW1218 {p.days[a]}..{p.days[b]} ndays={b-a+1} T={p.T} N={p.N} "
          f"main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1218 descriptive yearly kept fwd10 vs removed; 1193/1144 definition verbatim "
          "(maskA[t-1], PIT epsTTM>0 kept else removed, gate above[t-1], traded[t]&~luS[t], "
          "entry t close, fwd10 gross P[t+10]/P[t]-1, entry-year); trials=1, no filter, no t")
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
    print(f"FIN1218 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()}")
    mask_orig = p.maskA.copy()
    mask_new = mask_orig & np.isfinite(eps) & (eps > 0)
    cells = []
    for t in range(a, b - 9):  # t+10<=b
        if not p.above[t - 1]:
            continue
        for grp, m in (("kept", mask_new), ("removed", mask_orig & ~mask_new)):
            idx = np.where(m[t - 1] & p.traded[t] & ~p.luS[t])[0]
            for i in idx:
                cells.append(dict(t=t, date=p.days[t], year=int(p.days[t][:4]),
                                  grp=grp, sym=p.syms[i],
                                  eps_missing=bool(not np.isfinite(eps[t - 1, i])),
                                  fwd=float(p.P[t + 10, i] / p.P[t, i] - 1)))
    df = pd.DataFrame(cells).sort_values(['date', 'grp', 'sym']).reset_index(drop=True)
    print(f"CELLS1218 all_cells={len(df)} kept={int((df.grp=='kept').sum())} "
          f"removed={int((df.grp=='removed').sum())} "
          f"removed_eps_missing={int(df[df.grp=='removed'].eps_missing.sum())} "
          f"entry_days={df.date.nunique()} entry_range={df.date.min()}..{df.date.max()}")
    # --- anchors: 1193 Apr5 dedup + 1144 yearly n/mean ---
    apr = df[df.date.isin(APR5)]
    ded5 = apr.drop_duplicates('sym', keep='first')
    line_k, ak = fmt("ANCHOR1218 apr5_dedup group=kept", ded5[ded5.grp == 'kept'])
    line_r, ar = fmt("ANCHOR1218 apr5_dedup group=removed", ded5[ded5.grp == 'removed'])
    print(line_k); print(line_r)
    assert (len(apr), apr.sym.nunique(), len(ded5)) == (397, 123, 123)
    assert ak['n'] == 80 and abs(ak['mean'] - (-0.0996)) < 5.1e-5 and abs(ak['sd'] - 0.1027) < 5.1e-5
    assert ar['n'] == 43 and abs(ar['mean'] - (-0.1737)) < 5.1e-5
    print("ANCHOR1218_1193 apr5 dedup kept mean=-0.0996 sd=0.1027 removed mean=-0.1737 matches_1193")
    ANCHOR1144 = {2021: ((402, 0.0109), (120, 0.0073)), 2022: ((749, 0.0206), (299, 0.0211)),
                  2023: ((490, 0.0155), (232, 0.0134)), 2024: ((950, -0.0095), (703, -0.0282)),
                  2025: ((616, 0.0299), (535, 0.0193)), 2026: ((367, 0.0203), (297, 0.0120)),
                  0: ((3574, 0.0124), (2186, 0.0020))}
    for y, ((kn, km), (rn, rm)) in ANCHOR1144.items():
        sub = df if y == 0 else df[df.year == y]
        ks, rs = sub[sub.grp == 'kept'], sub[sub.grp == 'removed']
        print(f"ANCHORCHK1218 year={y if y else 'ALL'} kept_n={len(ks)} anchor_kn={kn} "
              f"kept_mean={ks.fwd.mean():.4f} anchor_km={km:.4f} removed_n={len(rs)} "
              f"anchor_rn={rn} removed_mean={rs.fwd.mean():.4f} anchor_rm={rm:.4f}")
        assert len(ks) == kn and len(rs) == rn
        assert abs(ks.fwd.mean() - km) < 5.1e-5 and abs(rs.fwd.mean() - rm) < 5.1e-5
    print("ANCHOR1218_1144 yearly+ALL kept/removed n/mean match 1144 within rounding")
    # --- primary all-cells yearly / ALL / segments ---
    yearly = {}
    scopes = [(str(y), df[df.year == y]) for y in YEARS] + \
             [("ALL", df), ("2021-23", df[df.year <= 2023]), ("2024-26", df[df.year >= 2024])]
    for lab, sub in scopes:
        lk, sk = fmt(f"YEAR1218 scope={lab} group=kept", sub[sub.grp == 'kept'])
        lr, sr = fmt(f"YEAR1218 scope={lab} group=removed", sub[sub.grp == 'removed'])
        print(lk); print(lr)
        print(f"DIFF1218 scope={lab} kept_minus_removed_mean={sk['mean']-sr['mean']:.4f} "
              f"median_diff={sk['median']-sr['median']:.4f} sd_diff={sk['sd']-sr['sd']:.4f} "
              f"kept_sd_over_removed_sd={sk['sd']/sr['sd']:.4f} "
              f"frac_pos_diff={sk['frac_pos']-sr['frac_pos']:.4f} "
              f"frac_le_m10_diff={sk['frac_le_m10']-sr['frac_le_m10']:.4f}")
        print(f"VS1193 scope={lab} kept_mean_minus_apr5_anchor={sk['mean']-ak['mean']:.4f} "
              f"diff_over_anchor_sd={(sk['mean']-ak['mean'])/ak['sd']:.4f} "
              f"kept_sd_over_anchor_sd={sk['sd']/ak['sd']:.4f} "
              f"kept_mean_over_kept_sd={sk['mean']/sk['sd']:.4f} "
              f"anchor_mean_over_anchor_sd={ak['mean']/ak['sd']:.4f}")
        print(f"NETMEAN1218 scope={lab} kept_net_mean_0.25/0.5/1pct="
              f"{sk['mean']-0.0025:.4f}/{sk['mean']-0.005:.4f}/{sk['mean']-0.01:.4f} "
              f"removed_net_mean_0.25/0.5/1pct="
              f"{sr['mean']-0.0025:.4f}/{sr['mean']-0.005:.4f}/{sr['mean']-0.01:.4f}")
        if lab.isdigit():
            yearly[int(lab)] = (sk, sr)
    # --- secondary dedup-first per (year, sym, group) ---
    dedy = df.drop_duplicates(['year', 'sym', 'grp'], keep='first')
    print(f"DEDUP1218 dedup_year_sym_grp_cells={len(dedy)} kept={int((dedy.grp=='kept').sum())} "
          f"removed={int((dedy.grp=='removed').sum())} note=sym_may_appear_both_groups_and_years")
    for lab, sub in [(str(y), dedy[dedy.year == y]) for y in YEARS] + [("ALL", dedy)]:
        lk, sk = fmt(f"DEDUPYEAR1218 scope={lab} group=kept", sub[sub.grp == 'kept'])
        lr, sr = fmt(f"DEDUPYEAR1218 scope={lab} group=removed", sub[sub.grp == 'removed'])
        print(lk); print(lr)
        print(f"DEDUPDIFF1218 scope={lab} kept_minus_removed_mean={sk['mean']-sr['mean']:.4f} "
              f"median_diff={sk['median']-sr['median']:.4f} sd_diff={sk['sd']-sr['sd']:.4f}")
    # --- 2024 decomposition ---
    parts = [("apr5_dedup", ded5), ("apr5_allcells", apr),
             ("2024_ex_apr5_entrydates", df[(df.year == 2024) & (~df.date.isin(APR5))]),
             ("2024_full", df[df.year == 2024])]
    for lab, sub in parts:
        for grp in ("kept", "removed"):
            line, s = fmt(f"DECOMP1218 part={lab} group={grp}", sub[sub.grp == grp])
            print(line)
    for grp in ("kept", "removed"):
        n_apr = int(((apr.grp == grp)).sum())
        n_24 = int(((df.year == 2024) & (df.grp == grp)).sum())
        print(f"DECOMPSHARE1218 group={grp} apr5_allcells_n={n_apr} year2024_n={n_24} "
              f"apr5_share_of_2024_cells={n_apr/n_24:.4f}")
    # --- year counts ---
    kmean_gt = [y for y in YEARS if yearly[y][0]['mean'] > yearly[y][1]['mean']]
    kmean_neg = [y for y in YEARS if yearly[y][0]['mean'] < 0]
    kmed_gt = [y for y in YEARS if yearly[y][0]['median'] > yearly[y][1]['median']]
    sd_years = sorted(YEARS, key=lambda y: yearly[y][0]['sd'])
    print(f"COUNT1218 kept_mean_gt_removed_years={','.join(map(str,kmean_gt))} count={len(kmean_gt)}/6 "
          f"kept_median_gt_removed_years={','.join(map(str,kmed_gt))} count={len(kmed_gt)}/6 "
          f"kept_mean_negative_years={','.join(map(str,kmean_neg)) if kmean_neg else 'none'} "
          f"kept_sd_min_year={sd_years[0]} sd={yearly[sd_years[0]][0]['sd']:.4f} "
          f"kept_sd_max_year={sd_years[-1]} sd={yearly[sd_years[-1]][0]['sd']:.4f} "
          f"kept_mean_min_year={min(YEARS,key=lambda y:yearly[y][0]['mean'])} "
          f"mean={min(yearly[y][0]['mean'] for y in YEARS):.4f} "
          f"kept_mean_max_year={max(YEARS,key=lambda y:yearly[y][0]['mean'])} "
          f"mean={max(yearly[y][0]['mean'] for y in YEARS):.4f}")
    print("P2SRC1218 combination-leg numbers not rerun in this item (see 1144/1193 reports); "
          "P2 table marks them not-applicable/unverified here; all numbers in this report from this output")
    print("TRIALS1218 trials=1 descriptive only; all-cell n overlaps (same sym many days, 10d windows "
          "overlap) and dedup-year still overlaps across syms/days, so no t/significance; "
          "April-2024 anchor was selected on removed-tail outcome in prior items, yearly table "
          "does not remove that selection; no filter/rule/threshold change")
    print("NOTE1218 fwd gross no cost in YEAR lines (NETMEAN arithmetic only); no held-stock exclusion, "
          "no limit-down/suspension deferral, differs from engine trades; fin PIT same-day pub timing, "
          "delisted final-crash, Cf>=3 raw price unverified; 2026 incomplete year to 2026-12-11 with "
          "t+10 truncation, 2026-12-09..11 isST placeholder unverified; paper only, no orders.")
    print("DONE1218")

if __name__ == "__main__":
    main()
