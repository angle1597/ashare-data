#!/usr/bin/env python3
"""1164: 2024-04 entry-day decomposition of 1159 April same-day FE
(-0.0700, W=95.0835, 5 both-side dates + 1 one-side date).
Per entry day: rn/kn, harmonic w=1/(1/rn+1/kn), w share in April and in
full-2024, daily mean diff (removed-kept), contribution to April FE
(w*dmean/W_apr) and to full-2024 FE (w*dmean/W_2024), tail/pair/ew,
leave-one-day-out April FE. Judge single-day monopoly vs whole month,
descriptive only, trials=1, no filter/threshold scan.
Reuses 1159/1155/1149/1144 caliber verbatim: helper981 Panel, PIT epsTTM
(latest pubDate<=t-1, kept=maskA&eps>0, removed=maskA&~kept), gate
above[t-1], traded[t]&~luS[t], entry t close, fwd10=P[t+10]/P[t]-1 gross,
entry year 2024 (full for anchors, April for decomposition).
P2 leg numbers copied from 1159/1155. Offline."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def daily_tab(sub):
    rows, one = [], []
    for date, g in sub.groupby('date'):
        r, k = g[g.grp == 'removed'], g[g.grp == 'kept']
        if len(r) == 0 or len(k) == 0:
            one.append((date, len(r), len(k),
                        float(r.fwd.mean()) if len(r) else np.nan,
                        float(k.fwd.mean()) if len(k) else np.nan,
                        float(g.ew.iloc[0]))); continue
        rv, kv = r.fwd.values[:, None], k.fwd.values[None, :]
        pair = float(((rv < kv).sum() + 0.5 * (rv == kv).sum()) / (len(r) * len(k)))
        rows.append(dict(date=date, ew=float(g.ew.iloc[0]), rn=len(r), kn=len(k),
                         rt=int(r.is_tail.sum()), kt=int(k.is_tail.sum()),
                         rmean=r.fwd.mean(), kmean=k.fwd.mean(),
                         rmed=r.fwd.median(), kmed=k.fwd.median(),
                         rp10=np.percentile(r.fwd, 10), kp10=np.percentile(k.fwd, 10),
                         pair=pair))
    return pd.DataFrame(rows), one

def fe_of(tab):
    w = 1.0 / (1.0 / tab.rn + 1.0 / tab.kn)
    d = tab.rmean - tab.kmean
    return float(w.sum()), float((w * d).sum() / w.sum())

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1164 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    print(f"WINDOW1164 {p.days[a]}..{p.days[b]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1164 descriptive only; 2024 gate-open executable candidates, kept=maskA&PIT_epsTTM>0 "
          "removed=maskA&~kept; tail=fwd10<=-0.20 gross; April entry-day decomposition of 1159 April "
          "dateFE -0.0700 (W=95.0835, 5 both-side dates) into per-day harmonic weights/contributions, "
          "leave-one-day-out; trials=1, no filter, no scan")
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
    print(f"FIN1164 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    mask_orig = p.maskA.copy()
    mask_new = mask_orig & np.isfinite(eps) & (eps > 0)
    lvl = np.cumprod(1 + p.mret)
    cells = []
    for t in range(a, b):
        if int(p.days[t][:4]) != 2024 or not p.above[t-1] or t + 10 > b:
            continue
        ew = lvl[t+10] / lvl[t] - 1
        for grp, m in (("kept", mask_new), ("removed", mask_orig & ~mask_new)):
            idx = np.where(m[t-1] & p.traded[t] & ~p.luS[t])[0]
            for i in idx:
                cells.append(dict(t=t, date=p.days[t], month=p.days[t][:7], grp=grp, i=int(i), sym=p.syms[i],
                                  fwd=float(p.P[t+10, i] / p.P[t, i] - 1), ew=float(ew)))
    df = pd.DataFrame(cells)
    df['is_tail'] = df['fwd'] <= -0.20
    # anchors from 1159
    apr = df[df.month == '2024-04']
    ar, ak = apr[apr.grp == 'removed'], apr[apr.grp == 'kept']
    assert (len(ar), int(ar.is_tail.sum()), len(ak), int(ak.is_tail.sum())) == (160, 61, 242, 7)
    print(f"ANCHOR1164 april removed_n={len(ar)} removed_tail_n={int(ar.is_tail.sum())} "
          f"kept_n={len(ak)} kept_tail_n={int(ak.is_tail.sum())} matches_1159_APRIL")
    tab_all, one_all = daily_tab(df)
    W_all, fe_all = fe_of(tab_all)
    assert len(tab_all) == 73 and abs(fe_all - (-0.0185)) < 5.1e-5 and abs(W_all - 377.3109) < 5.1e-5, (len(tab_all), fe_all, W_all)
    print(f"ANCHOR1164 Y2024 both_side_dates={len(tab_all)} W={W_all:.4f} dateFE={fe_all:.4f} "
          f"one_side_dates={len(one_all)} matches_1159_SAMEDAY_Y2024")
    tab, one = daily_tab(apr)
    W_apr, fe_apr = fe_of(tab)
    assert len(tab) == 5 and abs(fe_apr - (-0.0700)) < 5.1e-5 and abs(W_apr - 95.0835) < 5.1e-5, (len(tab), fe_apr, W_apr)
    dmean_all = tab.rmean - tab.kmean
    assert abs(dmean_all.min() - (-0.0792)) < 5.1e-5 and abs(dmean_all.max() - (-0.0629)) < 5.1e-5
    print(f"ANCHOR1164 APRIL both_side_dates={len(tab)} W={W_apr:.4f} dateFE={fe_apr:.4f} "
          f"daily_mean_diff_min={dmean_all.min():.4f} max={dmean_all.max():.4f} "
          f"one_side_dates={len(one)} matches_1159_SAMEDAY_2024-04")
    # per-day decomposition
    tab = tab.sort_values('date').reset_index(drop=True)
    tab['w'] = 1.0 / (1.0 / tab.rn + 1.0 / tab.kn)
    tab['dmean'] = tab.rmean - tab.kmean
    tab['dmed'] = tab.rmed - tab.kmed
    tab['dtail'] = tab.rt / tab.rn - tab.kt / tab.kn
    tab['w_share_apr'] = tab.w / W_apr
    tab['w_share_2024'] = tab.w / W_all
    tab['contrib_apr'] = tab.w * tab.dmean / W_apr
    tab['contrib_2024'] = tab.w * tab.dmean / W_all
    tab['contrib_share_apr'] = tab.contrib_apr / fe_apr
    for _, r in tab.iterrows():
        loo = tab[tab.date != r.date]
        W_loo, fe_loo = fe_of(loo)
        print(f"DAY1164 {r.date} rn={int(r.rn)} kn={int(r.kn)} rt={int(r.rt)} kt={int(r.kt)} "
              f"ew_fwd10={r.ew:.4f} rmean={r.rmean:.4f} kmean={r.kmean:.4f} dmean={r.dmean:.4f} "
              f"dmed={r.dmed:.4f} rp10={r.rp10:.4f} kp10={r.kp10:.4f} dtail={r.dtail:.4f} pair={r.pair:.4f} "
              f"w={r.w:.4f} w_share_apr={r.w_share_apr:.4f} w_share_2024={r.w_share_2024:.4f} "
              f"contrib_apr={r.contrib_apr:.4f} contrib_share_apr={r.contrib_share_apr:.4f} "
              f"contrib_2024={r.contrib_2024:.4f} loo_W={W_loo:.4f} loo_FE={fe_loo:.4f} loo_minus_aprFE={fe_loo-fe_apr:.4f}")
    for date, rn, kn, rm, km, ew in one:
        print(f"ONESIDE1164 {date} rn={rn} kn={kn} rmean={rm:.4f} kmean={km:.4f} ew_fwd10={ew:.4f} "
              f"w=0.0000 contrib_apr=0.0000 excluded_from_FE")
    # identity checks
    fe_recon = float(tab.contrib_apr.sum())
    contrib2024_apr = float(tab.contrib_2024.sum())
    print(f"DECOMP1164 W_apr={W_apr:.4f} sum_w={tab.w.sum():.4f} FE_apr={fe_apr:.4f} "
          f"FE_recon_sum_contrib_apr={fe_recon:.4f} sum_contrib_2024={contrib2024_apr:.4f} "
          f"april_contrib_2024_1159=-0.0176")
    assert abs(tab.w.sum() - W_apr) < 1e-9 and abs(fe_recon - fe_apr) < 1e-9
    assert abs(contrib2024_apr - (-0.0176)) < 5.1e-5
    # concentration / monopoly diagnostics (descriptive)
    ws = tab.w_share_apr.values; cs = tab.contrib_share_apr.values; ds = tab.dmean.values
    order_w = tab.sort_values('w_share_apr', ascending=False)
    order_c = tab.sort_values('contrib_share_apr', ascending=False)
    loo_fes = []
    for _, r in tab.iterrows():
        _, f = fe_of(tab[tab.date != r.date]); loo_fes.append(f)
    loo_fes = np.array(loo_fes)
    print(f"CONC1164 n_both_days={len(tab)} w_share_max={ws.max():.4f} ({order_w.date.iloc[0]}) "
          f"w_share_top2={np.sort(ws)[-2:].sum():.4f} w_share_min={ws.min():.4f} ({order_w.date.iloc[-1]}) "
          f"HHI_w={float((ws**2).sum()):.4f} eff_days_w={1.0/float((ws**2).sum()):.4f} "
          f"contrib_share_max={cs.max():.4f} ({order_c.date.iloc[0]}) contrib_share_top2={np.sort(cs)[-2:].sum():.4f} "
          f"contrib_share_min={cs.min():.4f} ({order_c.date.iloc[-1]})")
    print(f"CONC1164 dmean_all_negative={int((ds<0).sum())}/{len(ds)} dmean_min={ds.min():.4f} dmean_max={ds.max():.4f} "
          f"dmean_range={ds.max()-ds.min():.4f} dmean_median={np.median(ds):.4f} dmean_datew_mean={ds.mean():.4f} "
          f"pair_min={tab.pair.min():.4f} pair_max={tab.pair.max():.4f} dtail_min={tab.dtail.min():.4f} dtail_max={tab.dtail.max():.4f}")
    print(f"LOO1164 loo_FE_min={loo_fes.min():.4f} loo_FE_max={loo_fes.max():.4f} loo_FE_range={loo_fes.max()-loo_fes.min():.4f} "
          f"apr_FE={fe_apr:.4f} max_abs_loo_shift={np.abs(loo_fes-fe_apr).max():.4f} "
          f"list={','.join(f'{d}:{f:.4f}' for d, f in zip(tab.date, loo_fes))}")
    # cell-count shares for context
    print(f"CELLS1164 april removed_n={len(ar)} kept_n={len(ak)} both_side_removed_n={int(tab.rn.sum())} "
          f"both_side_kept_n={int(tab.kn.sum())} one_side_removed_n={len(ar)-int(tab.rn.sum())} "
          f"one_side_kept_n={len(ak)-int(tab.kn.sum())} "
          f"rn_share_max={tab.rn.max()/tab.rn.sum():.4f} kn_share_max={tab.kn.max()/tab.kn.sum():.4f}")
    print("P2SRC1164 leg terminal/mdd/segments copied verbatim from 1159 report (orig 1155/1149/1144, 30 seeds, "
          "costs 0.25/0.5/1%); this item recomputes only April candidate-layer entry days and asserts 1159 anchors; no engine rerun")
    print("TRIALS1164 trials=1 descriptive only, no threshold/filter scan; April selected on removed-tail outcome in "
          "1149/1155/1159 so April FE magnitude is upward-selected; per-day split only locates it within April, not a filter rule")
    print("NOTE1164 cells overlap (same date many stocks, same stock many dates, 10d windows of adjacent entry days "
          "overlap almost fully), 5 entry days are not 5 independent draws, n not independent, no t/significance; "
          "fwd gross no cost, before held exclusion, no dnS/suspension deferral, differs from engine trades; "
          "EW cancels within date; fin PIT same-day pub timing, delisted final-crash, Cf>=3 raw price unverified; "
          "2026-12-09..11 isST placeholder unverified (outside 2024 window); paper only, no orders.")
    print("DONE1164")

if __name__ == "__main__":
    main()
