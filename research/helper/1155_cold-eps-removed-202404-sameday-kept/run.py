#!/usr/bin/env python3
"""1155: 2024-04 cluster days, eps-removed vs kept cold candidates, SAME-DAY
distribution comparison. Descriptive only, trials=1, no filter/threshold scan.
Reuses 1149/1144 caliber verbatim: helper981 Panel, PIT epsTTM (latest
pubDate<=t-1, kept=maskA&eps>0, removed=maskA&~kept), gate above[t-1],
traded[t]&~luS[t], entry t close, fwd10=P[t+10]/P[t]-1 gross, entry year 2024.
Scopes (predefined, descriptive): CLUSTER = 2024-04 entry dates with removed
tail (fwd10<=-20%)>0 (the 1149 cluster days; selected on removed outcome,
noted); APRIL = all 2024-04 entry dates; Y2024 = all 2024 entry dates
(reference). Same-day: per-date removed-kept diffs, date-weighted mean of
daily diffs, date fixed-effect (harmonic-weighted) mean diff, pooled
quantiles/tail rates, same-day pairwise P(removed<kept). EW cancels within
a date, so mean diff = excess diff. P2 leg numbers copied from 1149/1144.
Offline."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def dist(v):
    v = np.asarray(v, float)
    if len(v) == 0: return "n=0"
    q = np.percentile(v, [10, 25, 75, 90])
    return (f"n={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} sd={v.std(ddof=1) if len(v)>1 else 0:.4f} "
            f"p10={q[0]:.4f} p25={q[1]:.4f} p75={q[2]:.4f} p90={q[3]:.4f} min={v.min():.4f} max={v.max():.4f} "
            f"tail_le_m20_n={int((v<=-0.20).sum())} tail_rate={(v<=-0.20).mean():.4f}")

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1155 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    print(f"WINDOW1155 {p.days[a]}..{p.days[b]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1155 descriptive only; 2024 gate-open executable candidates, kept=maskA&PIT_epsTTM>0 "
          "removed=maskA&~kept; tail=fwd10<=-0.20 gross; scopes CLUSTER(2024-04 dates with removed tail>0)/"
          "APRIL(all 2024-04)/Y2024(all 2024 ref); same-day diffs; trials=1, no filter, no scan")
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
    print(f"FIN1155 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    mask_orig = p.maskA.copy()
    mask_new = mask_orig & np.isfinite(eps) & (eps > 0)
    lvl = np.cumprod(1 + p.mret)
    cells = []
    for t in range(a, b):
        if int(p.days[t][:4]) != 2024 or not p.above[t-1] or t + 10 > b:
            continue
        ew = lvl[t+10]/lvl[t] - 1
        for grp, m in (("kept", mask_new), ("removed", mask_orig & ~mask_new)):
            idx = np.where(m[t-1] & p.traded[t] & ~p.luS[t])[0]
            for i in idx:
                cells.append(dict(t=t, date=p.days[t], grp=grp, i=int(i), sym=p.syms[i],
                                  fwd=float(p.P[t+10, i]/p.P[t, i] - 1), ew=float(ew)))
    df = pd.DataFrame(cells)
    df['excess'] = df['fwd'] - df['ew']
    df['is_tail'] = df['fwd'] <= -0.20
    ANCH = {"kept": (950, -0.0095, -0.0111, -0.1435, 0.0074),
            "removed": (703, -0.0282, -0.0190, -0.2048, 0.1081)}
    for grp, anch in ANCH.items():
        v = df.loc[df.grp == grp, 'fwd'].values
        got = (len(v), v.mean(), np.median(v), np.percentile(v, 10), (v <= -0.20).mean())
        assert got[0] == anch[0] and all(abs(g-x) < 5.1e-5 for g, x in zip(got[1:], anch[1:])), (grp, got, anch)
        print(f"ANCHOR1155 grp={grp} n={got[0]} mean={got[1]:.4f} med={got[2]:.4f} p10={got[3]:.4f} "
              f"le_m20_share={got[4]:.4f} le_m20_n={int((v<=-0.20).sum())} matches_1149_1144_DIST2024")
    # April anchors from 1149 MONTH1149
    apr = df[df.date.str[:7] == '2024-04']
    ar, ak = apr[apr.grp=='removed'], apr[apr.grp=='kept']
    assert (len(ar), int(ar.is_tail.sum()), len(ak), int(ak.is_tail.sum())) == (160, 61, 242, 7)
    print(f"ANCHOR1155 april removed_n={len(ar)} removed_tail_n={int(ar.is_tail.sum())} "
          f"kept_n={len(ak)} kept_tail_n={int(ak.is_tail.sum())} matches_1149_MONTH2024-04")
    cluster_dates = sorted(ar[ar.is_tail].date.unique())
    print(f"CLUSTER1155 dates={','.join(cluster_dates)} n_dates={len(cluster_dates)} "
          f"note=selected_on_removed_tail_outcome_descriptive")
    scopes = {"CLUSTER": df[df.date.isin(cluster_dates)],
              "APRIL": apr,
              "Y2024": df}
    for name, sub in scopes.items():
        r, k = sub[sub.grp=='removed'], sub[sub.grp=='kept']
        print(f"POOL1155 {name} dates={sub.date.nunique()} ew_cellw_removed={r.ew.mean():.4f} ew_cellw_kept={k.ew.mean():.4f}")
        print(f"POOL1155 {name} removed fwd[{dist(r.fwd)}] excess_mean={r.excess.mean():.4f} excess_med={r.excess.median():.4f}")
        print(f"POOL1155 {name} kept    fwd[{dist(k.fwd)}] excess_mean={k.excess.mean():.4f} excess_med={k.excess.median():.4f}")
        qr = np.percentile(r.fwd, [10,25,50,75,90]); qk = np.percentile(k.fwd, [10,25,50,75,90])
        print(f"POOL1155 {name} diff_removed_minus_kept mean={r.fwd.mean()-k.fwd.mean():.4f} "
              f"p10={qr[0]-qk[0]:.4f} p25={qr[1]-qk[1]:.4f} med={qr[2]-qk[2]:.4f} p75={qr[3]-qk[3]:.4f} p90={qr[4]-qk[4]:.4f} "
              f"sd_ratio={r.fwd.std(ddof=1)/k.fwd.std(ddof=1):.4f} iqr_removed={qr[3]-qr[1]:.4f} iqr_kept={qk[3]-qk[1]:.4f} "
              f"tail_rate_diff={r.is_tail.mean()-k.is_tail.mean():.4f} "
              f"tail_rate_ratio={r.is_tail.mean()/k.is_tail.mean() if k.is_tail.mean()>0 else float('nan'):.4f}")
    # per-date same-day diffs
    for name, sub in scopes.items():
        rows = []
        for date, g in sub.groupby('date'):
            r, k = g[g.grp=='removed'], g[g.grp=='kept']
            if len(r) == 0 or len(k) == 0:
                print(f"DATE1155 {name} {date} ew={g.ew.iloc[0]:.4f} removed_n={len(r)} kept_n={len(k)} one_side_only")
                continue
            # same-day pairwise P(removed < kept), ties half
            rv, kv = r.fwd.values[:, None], k.fwd.values[None, :]
            pair = float(((rv < kv).sum() + 0.5*(rv == kv).sum()) / rv.size / kv.shape[1]) if False else \
                   float(((rv < kv).sum() + 0.5*(rv == kv).sum()) / (len(r)*len(k)))
            rows.append(dict(date=date, ew=float(g.ew.iloc[0]), rn=len(r), kn=len(k),
                             rt=int(r.is_tail.sum()), kt=int(k.is_tail.sum()),
                             rmean=r.fwd.mean(), kmean=k.fwd.mean(),
                             rmed=r.fwd.median(), kmed=k.fwd.median(),
                             rp10=np.percentile(r.fwd,10), kp10=np.percentile(k.fwd,10),
                             rsd=r.fwd.std(ddof=1) if len(r)>1 else np.nan,
                             ksd=k.fwd.std(ddof=1) if len(k)>1 else np.nan, pair=pair))
        tab = pd.DataFrame(rows)
        if name in ("CLUSTER", "APRIL"):
            for _, x in tab.iterrows():
                print(f"DATE1155 {name} {x.date} ew={x.ew:.4f} removed_n={int(x.rn)} kept_n={int(x.kn)} "
                      f"removed_tail={int(x.rt)}/{int(x.rn)}={x.rt/x.rn:.4f} kept_tail={int(x.kt)}/{int(x.kn)}={x.kt/x.kn:.4f} "
                      f"tail_diff={x.rt/x.rn-x.kt/x.kn:.4f} removed_mean={x.rmean:.4f} kept_mean={x.kmean:.4f} mean_diff={x.rmean-x.kmean:.4f} "
                      f"removed_med={x.rmed:.4f} kept_med={x.kmed:.4f} med_diff={x.rmed-x.kmed:.4f} "
                      f"removed_p10={x.rp10:.4f} kept_p10={x.kp10:.4f} p10_diff={x.rp10-x.kp10:.4f} "
                      f"removed_sd={x.rsd:.4f} kept_sd={x.ksd:.4f} pair_P_removed_lt_kept={x.pair:.4f}")
        if len(tab):
            dmean = tab.rmean - tab.kmean; dmed = tab.rmed - tab.kmed
            dtail = tab.rt/tab.rn - tab.kt/tab.kn; dp10 = tab.rp10 - tab.kp10
            w = 1.0/(1.0/tab.rn + 1.0/tab.kn)  # date fixed-effect harmonic weights
            fe = float((w*dmean).sum()/w.sum())
            # pooled same-day pairwise across dates in scope
            pair_pool = float((tab.pair*tab.rn*tab.kn).sum()/(tab.rn*tab.kn).sum())
            print(f"SAMEDAY1155 {name} both_side_dates={len(tab)} datew_mean_diff={dmean.mean():.4f} "
                  f"median_daily_mean_diff={dmean.median():.4f} min_daily_mean_diff={dmean.min():.4f} max_daily_mean_diff={dmean.max():.4f} "
                  f"share_dates_removed_mean_lt_kept={(dmean<0).mean():.4f} ({int((dmean<0).sum())}/{len(tab)}) "
                  f"dateFE_mean_diff={fe:.4f} datew_med_diff={dmed.mean():.4f} share_dates_removed_med_lt_kept={(dmed<0).mean():.4f} "
                  f"datew_p10_diff={dp10.mean():.4f} share_dates_removed_p10_lt_kept={(dp10<0).mean():.4f} "
                  f"datew_tail_rate_diff={dtail.mean():.4f} share_dates_removed_tail_gt_kept={(dtail>0).mean():.4f} "
                  f"({int((dtail>0).sum())}/{len(tab)}) datew_pair_P_removed_lt_kept={tab.pair.mean():.4f} "
                  f"pair_pool_sameday={pair_pool:.4f} datew_sd_removed={tab.rsd.mean():.4f} datew_sd_kept={tab.ksd.mean():.4f}")
    print("P2SRC1155 leg terminal/mdd/segments copied verbatim from 1149 report (orig 1144, 30 seeds, costs 0.25/0.5/1%); "
          "this item recomputes only candidate layer and asserts 1149 anchors; no engine rerun")
    print("TRIALS1155 trials=1 descriptive only, no threshold/filter scan; tail cut -20% inherited; "
          "CLUSTER dates selected on removed-tail outcome so cluster tail diff is upward-selected, APRIL/Y2024 given as less-selected references")
    print("NOTE1155 cells overlap (same date many stocks, same stock many dates, 10d windows overlap), n not independent, no t/significance; "
          "fwd gross no cost, before held exclusion, no dnS/suspension deferral, differs from engine trades; "
          "EW cancels within date; fin PIT same-day pub timing, delisted final-crash, Cf>=3 raw price unverified; "
          "2026-12-09..11 isST placeholder unverified (outside 2024-04 window); paper only, no orders.")
    print("DONE1155")

if __name__ == "__main__":
    main()
