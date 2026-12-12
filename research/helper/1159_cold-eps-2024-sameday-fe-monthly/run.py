#!/usr/bin/env python3
"""1159: 2024 monthly decomposition of 1155 same-day fixed-effect diff
(removed-kept = -0.0185 full 2024), April upward-selection magnitude
comparison. Descriptive only, trials=1, no filter/threshold scan.
Reuses 1155/1149/1144 caliber verbatim: helper981 Panel, PIT epsTTM
(latest pubDate<=t-1, kept=maskA&eps>0, removed=maskA&~kept), gate
above[t-1], traded[t]&~luS[t], entry t close, fwd10=P[t+10]/P[t]-1 gross,
entry year 2024. Per entry month (all 12, incl. empty/one-side): pooled
removed/kept dist, per-date same-day diffs aggregated as date-weighted
mean, date fixed-effect (harmonic w=1/(1/rn+1/kn)) mean diff, pooled
same-day pairwise P(removed<kept), tail rates. FE decomposition:
FE_2024 = sum_m (W_m*FE_m)/sum_m W_m, W_m=sum of daily harmonic weights
in month m; also leave-April-out FE and April vs rest. P2 leg numbers
copied from 1155/1149. Offline."""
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

def daily_tab(sub):
    rows, one = [], []
    for date, g in sub.groupby('date'):
        r, k = g[g.grp=='removed'], g[g.grp=='kept']
        if len(r) == 0 or len(k) == 0:
            one.append((date, len(r), len(k))); continue
        rv, kv = r.fwd.values[:, None], k.fwd.values[None, :]
        pair = float(((rv < kv).sum() + 0.5*(rv == kv).sum()) / (len(r)*len(k)))
        rows.append(dict(date=date, ew=float(g.ew.iloc[0]), rn=len(r), kn=len(k),
                         rt=int(r.is_tail.sum()), kt=int(k.is_tail.sum()),
                         rmean=r.fwd.mean(), kmean=k.fwd.mean(),
                         rmed=r.fwd.median(), kmed=k.fwd.median(),
                         rp10=np.percentile(r.fwd,10), kp10=np.percentile(k.fwd,10),
                         pair=pair))
    return pd.DataFrame(rows), one

def sameday_line(tag, tab):
    if len(tab) == 0:
        print(f"SAMEDAY1159 {tag} both_side_dates=0 fe=nan")
        return dict(W=0.0, fe=np.nan, both=0)
    dmean = tab.rmean - tab.kmean; dmed = tab.rmed - tab.kmed
    dtail = tab.rt/tab.rn - tab.kt/tab.kn; dp10 = tab.rp10 - tab.kp10
    w = 1.0/(1.0/tab.rn + 1.0/tab.kn)
    fe = float((w*dmean).sum()/w.sum())
    pair_pool = float((tab.pair*tab.rn*tab.kn).sum()/(tab.rn*tab.kn).sum())
    print(f"SAMEDAY1159 {tag} both_side_dates={len(tab)} W_harmonic={w.sum():.4f} "
          f"dateFE_mean_diff={fe:.4f} datew_mean_diff={dmean.mean():.4f} "
          f"median_daily_mean_diff={dmean.median():.4f} min_daily_mean_diff={dmean.min():.4f} max_daily_mean_diff={dmean.max():.4f} "
          f"share_dates_removed_mean_lt_kept={(dmean<0).mean():.4f} ({int((dmean<0).sum())}/{len(tab)}) "
          f"datew_med_diff={dmed.mean():.4f} datew_p10_diff={dp10.mean():.4f} "
          f"datew_tail_rate_diff={dtail.mean():.4f} share_dates_removed_tail_gt_kept={(dtail>0).mean():.4f} ({int((dtail>0).sum())}/{len(tab)}) "
          f"datew_pair_P_removed_lt_kept={tab.pair.mean():.4f} pair_pool_sameday={pair_pool:.4f}")
    return dict(W=float(w.sum()), fe=fe, both=len(tab), pair_pool=pair_pool,
                datew=float(dmean.mean()))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1159 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    print(f"WINDOW1159 {p.days[a]}..{p.days[b]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1159 descriptive only; 2024 gate-open executable candidates, kept=maskA&PIT_epsTTM>0 "
          "removed=maskA&~kept; tail=fwd10<=-0.20 gross; monthly (entry month) decomposition of "
          "1155 full-2024 dateFE -0.0185; April magnitude vs other months/rest; trials=1, no filter, no scan")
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
    print(f"FIN1159 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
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
                cells.append(dict(t=t, date=p.days[t], month=p.days[t][:7], grp=grp, i=int(i), sym=p.syms[i],
                                  fwd=float(p.P[t+10, i]/p.P[t, i] - 1), ew=float(ew)))
    df = pd.DataFrame(cells)
    df['excess'] = df['fwd'] - df['ew']
    df['is_tail'] = df['fwd'] <= -0.20
    # anchors from 1155
    ANCH = {"kept": (950, -0.0095, -0.0111, -0.1435, 0.0074),
            "removed": (703, -0.0282, -0.0190, -0.2048, 0.1081)}
    for grp, anch in ANCH.items():
        v = df.loc[df.grp == grp, 'fwd'].values
        got = (len(v), v.mean(), np.median(v), np.percentile(v, 10), (v <= -0.20).mean())
        assert got[0] == anch[0] and all(abs(g-x) < 5.1e-5 for g, x in zip(got[1:], anch[1:])), (grp, got, anch)
        print(f"ANCHOR1159 grp={grp} n={got[0]} mean={got[1]:.4f} med={got[2]:.4f} p10={got[3]:.4f} "
              f"le_m20_share={got[4]:.4f} le_m20_n={int((v<=-0.20).sum())} matches_1155_Y2024")
    apr = df[df.month == '2024-04']
    ar, ak = apr[apr.grp=='removed'], apr[apr.grp=='kept']
    assert (len(ar), int(ar.is_tail.sum()), len(ak), int(ak.is_tail.sum())) == (160, 61, 242, 7)
    print(f"ANCHOR1159 april removed_n={len(ar)} removed_tail_n={int(ar.is_tail.sum())} "
          f"kept_n={len(ak)} kept_tail_n={int(ak.is_tail.sum())} matches_1155_APRIL")
    # full 2024 FE anchor -0.0185, both 73
    tab_all, one_all = daily_tab(df)
    res_all = sameday_line("Y2024", tab_all)
    assert res_all['both'] == 73 and abs(res_all['fe'] - (-0.0185)) < 5.1e-5, res_all
    print(f"ANCHOR1159 Y2024 both_side_dates={res_all['both']} dateFE={res_all['fe']:.4f} "
          f"one_side_dates={len(one_all)} matches_1155_SAMEDAY_Y2024")
    r, k = df[df.grp=='removed'], df[df.grp=='kept']
    print(f"POOL1159 Y2024 dates={df.date.nunique()} ew_cellw_removed={r.ew.mean():.4f} ew_cellw_kept={k.ew.mean():.4f}")
    print(f"POOL1159 Y2024 removed fwd[{dist(r.fwd)}] excess_mean={r.excess.mean():.4f} excess_med={r.excess.median():.4f}")
    print(f"POOL1159 Y2024 kept    fwd[{dist(k.fwd)}] excess_mean={k.excess.mean():.4f} excess_med={k.excess.median():.4f}")
    # monthly
    months = [f"2024-{m:02d}" for m in range(1, 13)]
    mres = {}
    for mo in months:
        sub = df[df.month == mo]
        rr, kk = sub[sub.grp=='removed'], sub[sub.grp=='kept']
        print(f"MONTH1159 {mo} entry_dates={sub.date.nunique()} removed_n={len(rr)} kept_n={len(kk)} "
              f"removed_tail_n={int(rr.is_tail.sum()) if len(rr) else 0} kept_tail_n={int(kk.is_tail.sum()) if len(kk) else 0}")
        if len(sub):
            print(f"POOL1159 {mo} ew_cellw_removed={rr.ew.mean() if len(rr) else float('nan'):.4f} ew_cellw_kept={kk.ew.mean() if len(kk) else float('nan'):.4f}")
            print(f"POOL1159 {mo} removed fwd[{dist(rr.fwd)}]" + (f" excess_mean={rr.excess.mean():.4f} excess_med={rr.excess.median():.4f}" if len(rr) else ""))
            print(f"POOL1159 {mo} kept    fwd[{dist(kk.fwd)}]" + (f" excess_mean={kk.excess.mean():.4f} excess_med={kk.excess.median():.4f}" if len(kk) else ""))
            if len(rr) and len(kk):
                qr = np.percentile(rr.fwd, [10,25,50,75,90]); qk = np.percentile(kk.fwd, [10,25,50,75,90])
                print(f"POOL1159 {mo} diff_removed_minus_kept mean={rr.fwd.mean()-kk.fwd.mean():.4f} "
                      f"p10={qr[0]-qk[0]:.4f} p25={qr[1]-qk[1]:.4f} med={qr[2]-qk[2]:.4f} p75={qr[3]-qk[3]:.4f} p90={qr[4]-qk[4]:.4f} "
                      f"tail_rate_diff={rr.is_tail.mean()-kk.is_tail.mean():.4f}")
        tab, one = daily_tab(sub) if len(sub) else (pd.DataFrame(), [])
        print(f"MONTH1159 {mo} one_side_dates={len(one)} one_side_removed_cells={sum(x[1] for x in one)} one_side_kept_cells={sum(x[2] for x in one)}"
              + (f" one_side_list={','.join(f'{d}:r{rn}/k{kn}' for d,rn,kn in one)}" if one else ""))
        mres[mo] = sameday_line(mo, tab)
        mres[mo]['rn'] = len(rr); mres[mo]['kn'] = len(kk)
    # FE decomposition check
    Wtot = sum(v['W'] for v in mres.values())
    fe_recon = sum(v['W']*v['fe'] for v in mres.values() if v['W'] > 0) / Wtot
    print(f"DECOMP1159 W_total={Wtot:.4f} W_all_check={res_all['W']:.4f} FE_recon_from_months={fe_recon:.4f} FE_Y2024={res_all['fe']:.4f}")
    assert abs(Wtot - res_all['W']) < 1e-6 and abs(fe_recon - res_all['fe']) < 1e-9
    for mo in months:
        v = mres[mo]
        if v['W'] > 0:
            print(f"DECOMP1159 {mo} W={v['W']:.4f} W_share={v['W']/Wtot:.4f} FE={v['fe']:.4f} "
                  f"contrib_to_FE={(v['W']*v['fe']/Wtot):.4f} both_side_dates={v['both']} removed_n={v['rn']} kept_n={v['kn']}")
        else:
            print(f"DECOMP1159 {mo} W=0.0000 W_share=0.0000 FE=nan contrib_to_FE=0.0000 both_side_dates=0 removed_n={v['rn']} kept_n={v['kn']}")
    # April vs rest, leave-April-out, other-month summary (descriptive)
    rest = df[df.month != '2024-04']
    tab_rest, one_rest = daily_tab(rest)
    res_rest = sameday_line("REST_EX_APRIL", tab_rest)
    rr, kk = rest[rest.grp=='removed'], rest[rest.grp=='kept']
    print(f"POOL1159 REST_EX_APRIL dates={rest.date.nunique()} removed fwd[{dist(rr.fwd)}] excess_mean={rr.excess.mean():.4f}")
    print(f"POOL1159 REST_EX_APRIL kept    fwd[{dist(kk.fwd)}] excess_mean={kk.excess.mean():.4f}")
    print(f"POOL1159 REST_EX_APRIL diff mean={rr.fwd.mean()-kk.fwd.mean():.4f} tail_rate_diff={rr.is_tail.mean()-kk.is_tail.mean():.4f}")
    apr_fe = mres['2024-04']['fe']
    other_fes = [(mo, mres[mo]['fe'], mres[mo]['W']) for mo in months if mo != '2024-04' and mres[mo]['W'] > 0]
    print(f"APRILCMP1159 april_FE={apr_fe:.4f} rest_FE={res_rest['fe']:.4f} full_FE={res_all['fe']:.4f} "
          f"april_minus_rest={apr_fe-res_rest['fe']:.4f} "
          f"abs_ratio_april_over_rest={abs(apr_fe)/abs(res_rest['fe']) if res_rest['fe']!=0 else float('nan'):.4f} "
          f"abs_ratio_april_over_full={abs(apr_fe)/abs(res_all['fe']):.4f} "
          f"april_W_share={mres['2024-04']['W']/Wtot:.4f} april_contrib={(mres['2024-04']['W']*apr_fe/Wtot):.4f} "
          f"april_contrib_share_of_FE={(mres['2024-04']['W']*apr_fe/Wtot)/res_all['fe']:.4f}")
    if other_fes:
        fes = np.array([x[1] for x in other_fes])
        print(f"APRILCMP1159 other_months_with_FE={len(other_fes)} list={','.join(f'{mo}:{fe:.4f}(W{W:.2f})' for mo,fe,W in other_fes)} "
              f"other_FE_min={fes.min():.4f} other_FE_max={fes.max():.4f} other_FE_median={np.median(fes):.4f} "
              f"n_other_FE_negative={int((fes<0).sum())}/{len(fes)} n_other_absFE_ge_april={int((np.abs(fes)>=abs(apr_fe)).sum())}/{len(fes)}")
    # sign/count summaries across months with FE
    all_fes = [(mo, mres[mo]['fe']) for mo in months if mres[mo]['W'] > 0]
    print(f"MONTHSIGN1159 months_with_FE={len(all_fes)}/12 FE_negative={sum(1 for _,f in all_fes if f<0)} "
          f"FE_positive={sum(1 for _,f in all_fes if f>0)} months_no_both_side={[mo for mo in months if mres[mo]['W']==0]}")
    print("P2SRC1159 leg terminal/mdd/segments copied verbatim from 1155 report (orig 1149/1144, 30 seeds, costs 0.25/0.5/1%); "
          "this item recomputes only candidate layer monthly and asserts 1155 anchors; no engine rerun")
    print("TRIALS1159 trials=1 descriptive only, no threshold/filter scan; April selected on removed-tail outcome in 1149/1155 "
          "so April FE magnitude is upward-selected, monthly/rest given as less-selected references, not a filter rule")
    print("NOTE1159 cells overlap (same date many stocks, same stock many dates, 10d windows overlap, adjacent months share windows), "
          "n not independent, no t/significance; months with few both-side dates/small n FE is noisy descriptive only; "
          "fwd gross no cost, before held exclusion, no dnS/suspension deferral, differs from engine trades; "
          "EW cancels within date; fin PIT same-day pub timing, delisted final-crash, Cf>=3 raw price unverified; "
          "2026-12-09..11 isST placeholder unverified (outside 2024 window); paper only, no orders.")
    print("DONE1159")

if __name__ == "__main__":
    main()
