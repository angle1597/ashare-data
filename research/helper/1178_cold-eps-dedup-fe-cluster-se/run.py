#!/usr/bin/env python3
"""1178: cold eps dedup FE cluster-SE magnitude.
1173: dedup FE -0.0739 (W=27.3600), 5 entry days, effective days 2.5149,
significance unverified. This item only estimates the ORDER OF MAGNITUDE of
the standard error of that same FE, clustered by entry day. Predeclared
readings, ALL reported, none selected:
 (1) individual regression fwd ~ day FE + removed, classical / HC1 /
     day-cluster CR0 / CR1 (G/(G-1)*(N-1)/(N-K)) sandwich SEs;
 (2) day-diff aggregate: score psi_g=w_g(d_g-FE)/W, Var=G/(G-1)*sum psi_g^2;
 (3) delete-one-day jackknife of the weighted FE;
 (4) effective-days conversion: sd(d_g)/sqrt(eff_days) (unweighted and
     weight-adjusted variants) -- shown to expose its assumption;
 (5) iid benchmark s/sqrt(W) from pooled within-day residual sd.
t = FE/SE for each, df=G-1=4 reference only. G=5 is far below cluster
asymptotics and 10d forward windows overlap across days, so every SE here
is a magnitude reading, NOT a significance claim. Descriptive, trials=1,
no filter, no scan. Caliber verbatim 1173/1168/1164/1159: helper981 Panel,
PIT epsTTM (latest pubDate<=t-1, kept=maskA&eps>0, removed=maskA&~kept),
gate above[t-1], traded[t]&~luS[t], entry t close, fwd10 gross, 2024-04
five both-side days, dedup = first appearance only. P2 legs copied 1173
(orig 1168). Offline."""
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
    rows = []
    for date, g in sub.groupby('date'):
        r, k = g[g.grp == 'removed'], g[g.grp == 'kept']
        if len(r) == 0 or len(k) == 0: continue
        rows.append(dict(date=date, rn=len(r), kn=len(k),
                         rmean=r.fwd.mean(), kmean=k.fwd.mean(),
                         rsd=r.fwd.std(ddof=1) if len(r) > 1 else np.nan,
                         ksd=k.fwd.std(ddof=1) if len(k) > 1 else np.nan))
    return pd.DataFrame(rows)

def fe_of(tab):
    w = 1.0 / (1.0 / tab.rn + 1.0 / tab.kn); d = tab.rmean - tab.kmean
    return float(w.sum()), float((w * d).sum() / w.sum()), w.values, d.values

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1178 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    print(f"WINDOW1178 {p.days[a]}..{p.days[b]} ndays={b-a+1} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1178 descriptive only; SE magnitude of 1173 dedup FE clustered by entry day; "
          "predeclared readings all reported none selected: indiv classical/HC1/clusterCR0/CR1, "
          "day-diff score, delete-day jackknife, effective-days conversion, iid s/sqrt(W); "
          "trials=1, no filter, no scan, no significance claim")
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
    print(f"FIN1178 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()}")
    mask_orig = p.maskA.copy()
    mask_new = mask_orig & np.isfinite(eps) & (eps > 0)
    cells = []
    for t in range(a, b):
        if int(p.days[t][:4]) != 2024 or not p.above[t-1] or t + 10 > b:
            continue
        for grp, m in (("kept", mask_new), ("removed", mask_orig & ~mask_new)):
            idx = np.where(m[t-1] & p.traded[t] & ~p.luS[t])[0]
            for i in idx:
                cells.append(dict(t=t, date=p.days[t], month=p.days[t][:7], grp=grp, i=int(i),
                                  sym=p.syms[i], fwd=float(p.P[t+10, i] / p.P[t, i] - 1)))
    df = pd.DataFrame(cells)
    apr = df[df.month == '2024-04'].copy()
    tab0 = daily_tab(apr)
    dates5 = sorted(tab0.date.tolist())
    sub = apr[apr.date.isin(dates5)].sort_values(['date', 'sym']).reset_index(drop=True)
    ded = sub.drop_duplicates('sym', keep='first').copy()
    dtab = daily_tab(ded)
    W, fe, w, d = fe_of(dtab)
    share = w / W; hhi = float((share**2).sum()); eff = 1.0 / hhi
    assert dates5 == ['2024-04-01', '2024-04-02', '2024-04-03', '2024-04-08', '2024-04-10']
    assert (len(sub), sub.sym.nunique(), len(ded)) == (397, 123, 123)
    assert abs(fe - (-0.0739)) < 5.1e-5 and abs(W - 27.3600) < 5.1e-5
    assert abs(eff - 2.5149) < 5.1e-5
    print(f"ANCHOR1178 dates={','.join(dates5)} cells={len(sub)} dedup_cells={len(ded)} "
          f"removed={int((ded.grp=='removed').sum())} kept={int((ded.grp=='kept').sum())} "
          f"dedup_FE={fe:.4f} W={W:.4f} max_share={share.max():.4f} share_HHI={hhi:.4f} "
          f"effective_days={eff:.4f} G={len(dtab)} matches_1173")
    for j, (_, r) in enumerate(dtab.iterrows()):
        print(f"DAY1178 {r.date} rn={int(r.rn)} kn={int(r.kn)} rmean={r.rmean:.4f} kmean={r.kmean:.4f} "
              f"d={d[j]:.4f} rsd={r.rsd:.4f} ksd={r.ksd:.4f} w={w[j]:.4f} share={share[j]:.4f} "
              f"psi={w[j]*(d[j]-fe)/W:.4f}")

    # (1) individual regression fwd ~ day FE + removed
    G = len(dates5); N = len(ded)
    day_id = ded.date.map({dt: j for j, dt in enumerate(dates5)}).values
    X = np.zeros((N, G + 1)); X[np.arange(N), day_id] = 1.0
    X[:, G] = (ded.grp == 'removed').values.astype(float)
    y = ded.fwd.values
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ (X.T @ y); e = y - X @ beta
    K = G + 1
    assert abs(beta[G] - fe) < 1e-10, (beta[G], fe)
    s2 = float(e @ e) / (N - K); s = np.sqrt(s2)
    se_class = float(np.sqrt(s2 * XtX_inv[G, G]))
    meat_hc = (X * e[:, None]).T @ (X * e[:, None])
    se_hc0 = float(np.sqrt((XtX_inv @ meat_hc @ XtX_inv)[G, G]))
    se_hc1 = se_hc0 * np.sqrt(N / (N - K))
    meat_cl = np.zeros((K, K)); scores = []
    for g in range(G):
        m = day_id == g; sg = X[m].T @ e[m]; scores.append(sg)
        meat_cl += np.outer(sg, sg)
    se_cr0 = float(np.sqrt((XtX_inv @ meat_cl @ XtX_inv)[G, G]))
    cr1_factor = (G / (G - 1)) * ((N - 1) / (N - K))
    se_cr1 = se_cr0 * np.sqrt(cr1_factor)
    print(f"REG1178 N={N} K={K} G={G} beta_removed={beta[G]:.4f} equals_FE resid_sd_s={s:.4f} "
          f"XtXinv_beta={XtX_inv[G,G]:.6f} 1/W={1/W:.6f}")
    for name, se in [('classical', se_class), ('HC1', se_hc1), ('cluster_day_CR0', se_cr0),
                     ('cluster_day_CR1', se_cr1)]:
        print(f"SE1178 indiv_{name} SE={se:.4f} t={fe/se:.2f} "
              f"CI95_df4=[{fe-2.776*se:.4f},{fe+2.776*se:.4f}] CI95_normal=[{fe-1.96*se:.4f},{fe+1.96*se:.4f}]")
    print(f"CR1FACTOR1178 factor_var={cr1_factor:.4f} factor_se={np.sqrt(cr1_factor):.4f}")
    print("CR2NOTE1178 CR2 not reported: day FE dummy equals cluster indicator, "
          "I-H_gg singular (min eig 0), CR2 undefined without generalized-inverse convention, unverified")
    # (5) iid benchmark s/sqrt(W) (equals classical here by construction)
    se_iid = s / np.sqrt(W)
    print(f"SE1178 iid_s_over_sqrtW s={s:.4f} sqrtW={np.sqrt(W):.4f} SE={se_iid:.4f} t={fe/se_iid:.2f}")

    # (2) day-diff score aggregate
    psi = w * (d - fe) / W
    var_score = (G / (G - 1)) * float((psi**2).sum())
    se_score = np.sqrt(var_score)
    se_score_raw = float(np.sqrt((psi**2).sum()))
    print(f"SE1178 daydiff_score_raw SE={se_score_raw:.4f} t={fe/se_score_raw:.2f} "
          f"daydiff_score_Gadj SE={se_score:.4f} t={fe/se_score:.2f} "
          f"CI95_df4=[{fe-2.776*se_score:.4f},{fe+2.776*se_score:.4f}] sum_psi={psi.sum():.6f}")

    # (3) delete-one-day jackknife of weighted FE
    loos = []
    for g in range(G):
        m = np.ones(G, bool); m[g] = False
        fe_g = float((w[m] * d[m]).sum() / w[m].sum()); loos.append(fe_g)
        print(f"JACK1178 drop={dates5[g]} FE_loo={fe_g:.4f} delta={fe_g-fe:.4f}")
    loos = np.array(loos)
    var_jk = (G - 1) * float(((loos - loos.mean())**2).mean())  # delete-1 jackknife
    se_jk = np.sqrt(var_jk)
    print(f"SE1178 jackknife_delete_day SE={se_jk:.4f} t={fe/se_jk:.2f} "
          f"loo_mean={loos.mean():.4f} loo_min={loos.min():.4f} loo_max={loos.max():.4f} "
          f"CI95_df4=[{fe-2.776*se_jk:.4f},{fe+2.776*se_jk:.4f}]")

    # (4) effective-days conversions
    sd_d = float(d.std(ddof=1)); mean_d = float(d.mean())
    se_eff_unw = sd_d / np.sqrt(eff)
    se_unw_mean = sd_d / np.sqrt(G)
    # weight-adjusted: Var = sigma2 * sum share^2, sigma2 est = sum w(d-FE)^2/(W - sum w^2/W) /mean? 
    # homoskedastic-day variant: sigma2_hat = G/(G-1) * sum share*(d-FE)^2 *? report plainly
    sig2_w = float((share * (d - fe)**2).sum()) * G / (G - 1)
    se_eff_w = np.sqrt(sig2_w * hhi)
    print(f"DAYDIFF1178 d_mean_unweighted={mean_d:.4f} d_sd_ddof1={sd_d:.4f} d_min={d.min():.4f} d_max={d.max():.4f}")
    print(f"SE1178 effdays_unweighted_sd SE={se_eff_unw:.4f} t={fe/se_eff_unw:.2f} "
          f"(sd_d/sqrt(eff={eff:.4f})); unweighted_mean_SE={se_unw_mean:.4f} t_mean={mean_d/se_unw_mean:.2f}")
    print(f"SE1178 effdays_weighted_var SE={se_eff_w:.4f} t={fe/se_eff_w:.2f} sigma2_w={sig2_w:.6f}")
    # expected d dispersion under iid within-day sampling: sd_pred_g = s/sqrt(w_g)
    pred = s / np.sqrt(w)
    print("PRED1178 iid_predicted_sd_of_d_by_day=" + ",".join(f"{x:.4f}" for x in pred) +
          f" observed_abs_dev_from_FE=" + ",".join(f"{abs(x):.4f}" for x in (d - fe)))

    ses = dict(classical=se_class, HC1=se_hc1, CR0=se_cr0, CR1=se_cr1, 
               score=se_score, jackknife=se_jk, eff_unw=se_eff_unw, eff_w=se_eff_w)
    print("SUMMARY1178 " + " ".join(f"{k}_SE={v:.4f}_t={fe/v:.2f}" for k, v in ses.items()))
    print(f"RANGE1178 SE_min={min(ses.values()):.4f} SE_max={max(ses.values()):.4f} "
          f"abs_t_min={abs(fe/max(ses.values())):.2f} abs_t_max={abs(fe/min(ses.values())):.2f} "
          f"df_ref={G-1} tcrit95_df4=2.776")
    print("P2SRC1178 leg numbers copied verbatim from 1173 report (orig 1168/1164); "
          "this item recomputes only dedup FE SE magnitudes and asserts 1173 anchors; no engine rerun")
    print("TRIALS1178 trials=1 descriptive only; G=5 clusters far below cluster asymptotics, "
          "CR/jackknife/score SEs are magnitude readings not significance; 10d fwd windows of the "
          "five entry days overlap and share one deep-fall segment so cross-day independence fails "
          "and true uncertainty is larger, unverified; April selected on removed-tail outcome "
          "(selection bias not in any SE); eff-days conversion assumes homoskedastic day diffs "
          "which w_g spread contradicts")
    print("NOTE1178 fwd gross no cost, before held exclusion, no dnS/suspension deferral; "
          "fin PIT same-day pub timing, delisted final-crash, Cf>=3 raw price unverified; "
          "2026-12-09..11 isST placeholder unverified (outside 2024 window); paper only, no orders.")
    print("DONE1178")

if __name__ == "__main__":
    main()
