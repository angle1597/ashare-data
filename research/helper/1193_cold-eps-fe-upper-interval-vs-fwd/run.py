#!/usr/bin/env python3
"""1193: magnitude restatement only. FE interval under 1188 upper-bound
(c=1) SE vs kept-group 10-day forward mean/volatility. Descriptive,
trials=1, no filter, no rule change, no significance claim.

Predeclared, all reported:
 (1) FE/SE anchors recomputed exactly as 1188/1183 (helper981 Panel,
     PIT epsTTM, gate above[t-1], traded[t]&~luS[t], entry t close,
     fwd10 gross, 2024-04 five both-side days, dedup=first only);
     c grid {0,0.25,0.5,1} with c=1 the 1183 upper bound.
 (2) FE mechanical interval FE +/- k*SE_up(c=1) for k in {1, 1.96},
     each of HC1 / eff_unw / classical SE variants, plus widest
     envelope across variants. k=1.96 is a scale multiple only:
     G=5, April selected on removed-tail outcome, true c unverified,
     so this is NOT a confidence interval and crossing/not-crossing
     zero is not a significance statement.
 (3) Kept-group (eps>0, dedup n=80) fwd10 distribution: mean, sd,
     median, p10, p90, meanabs, min, max; removed (n=43) and pooled
     dedup (n=123) same stats for context; five daily kept/removed
     means; share-weighted daily kept/removed means (weights = FE
     day shares, so weighted removed - weighted kept = FE exactly)
     vs unweighted pooled group means and their raw diff.
 (4) Magnitude ratios: |FE|/kept_sd, |FE|/|kept_mean| (pooled and
     share-weighted), SE_up/kept_sd, half-width(1.96*SE_up)/kept_sd
     and /|kept_mean|, interval endpoints vs kept mean (endpoint
     minus kept mean, endpoint/kept mean), kept mean vs FE itself.
     Kept fwd10 is the level the within-day diff is measured against;
     ratios are scale yardsticks only, not an explanation of FE.
Offline, paper only."""
import os, sys, hashlib, warnings, importlib.util, itertools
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
        rows.append(dict(date=date, t=int(g.t.iloc[0]), rn=len(r), kn=len(k),
                         rmean=r.fwd.mean(), kmean=k.fwd.mean(),
                         rsd=r.fwd.std(ddof=1), ksd=k.fwd.std(ddof=1)))
    return pd.DataFrame(rows)

def stats(x):
    x = np.asarray(x, float)
    return dict(n=len(x), mean=float(x.mean()), sd=float(x.std(ddof=1)),
                median=float(np.median(x)), p10=float(np.percentile(x, 10)),
                p90=float(np.percentile(x, 90)), meanabs=float(np.abs(x).mean()),
                min=float(x.min()), max=float(x.max()))

def fmt(tag, s):
    return (f"{tag} n={s['n']} mean={s['mean']:.4f} sd={s['sd']:.4f} "
            f"median={s['median']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
            f"meanabs={s['meanabs']:.4f} min={s['min']:.4f} max={s['max']:.4f}")

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1193 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    print(f"WINDOW1193 {p.days[a]}..{p.days[b]} ndays={b-a+1} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1193 descriptive magnitude only; FE interval under 1188 c=1 upper-bound SE vs kept-group "
          "fwd10 mean/vol; predeclared all reported: k=1/1.96 x 3 SE variants + envelope, kept/removed/"
          "pooled fwd10 stats, daily means, share-weighted vs pooled means, ratios; trials=1, no filter, "
          "no rule change, interval is mechanical scale multiple not a confidence interval")
    # --- FE anchors, verbatim 1188/1183 ---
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
    print(f"FIN1193 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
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
    w = 1.0 / (1.0 / dtab.rn.values + 1.0 / dtab.kn.values)
    d = dtab.rmean.values - dtab.kmean.values
    W = float(w.sum()); fe = float((w * d).sum() / W)
    share = w / W; Q0 = float((share**2).sum()); eff0 = 1.0 / Q0
    ts = dtab.t.values.astype(int); G = len(dtab)
    assert dates5 == ['2024-04-01', '2024-04-02', '2024-04-03', '2024-04-08', '2024-04-10']
    assert (len(sub), sub.sym.nunique(), len(ded)) == (397, 123, 123)
    assert abs(fe - (-0.0739)) < 5.1e-5 and abs(W - 27.3600) < 5.1e-5 and abs(eff0 - 2.5149) < 5.1e-5
    print(f"ANCHOR1193 dates={','.join(dates5)} cells={len(sub)} dedup_cells={len(ded)} "
          f"removed={int((ded.grp=='removed').sum())} kept={int((ded.grp=='kept').sum())} "
          f"dedup_FE={fe:.4f} W={W:.4f} max_share={share.max():.4f} share_HHI_Q0={Q0:.4f} "
          f"effective_days={eff0:.4f} G={G} matches_1188")
    day_id = ded.date.map({dt: j for j, dt in enumerate(dates5)}).values
    N = len(ded); K = G + 1
    X = np.zeros((N, K)); X[np.arange(N), day_id] = 1.0
    X[:, G] = (ded.grp == 'removed').values.astype(float)
    y = ded.fwd.values
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ (X.T @ y); e = y - X @ beta
    assert abs(beta[G] - fe) < 1e-10
    s = float(np.sqrt((e @ e) / (N - K)))
    se_class = float(np.sqrt((s**2) * XtX_inv[G, G]))
    meat_hc = (X * e[:, None]).T @ (X * e[:, None])
    se_hc1 = float(np.sqrt((XtX_inv @ meat_hc @ XtX_inv)[G, G])) * np.sqrt(N / (N - K))
    sd_d = float(d.std(ddof=1))
    se_eff_unw = sd_d / np.sqrt(eff0)
    assert abs(se_class - 0.0176) < 5.1e-5 and abs(se_hc1 - 0.0153) < 5.1e-5
    assert abs(se_eff_unw - 0.0154) < 5.1e-5
    cons = dict(HC1=se_hc1, eff_unw=se_eff_unw, classical=se_class)
    print("CONS1193 " + " ".join(f"{k}_SE={v:.4f}_t={fe/v:.2f}" for k, v in cons.items()) +
          f" s={s:.4f} sd_d={sd_d:.4f} matches_1188")
    rho_up = np.eye(G)
    for g1, g2 in itertools.combinations(range(G), 2):
        gap = abs(int(ts[g1] - ts[g2])); shared = max(0, 10 - gap)
        rho_up[g1, g2] = rho_up[g2, g1] = shared / 10.0
    se_up = {}
    for c in (0.0, 0.25, 0.5, 1.0):
        R = np.eye(G) + c * (rho_up - np.eye(G))
        Q = float(share @ R @ share); vif = Q / Q0; infl = np.sqrt(vif)
        adj = {k: v * infl for k, v in cons.items()}
        if c == 1.0: se_up = adj
        print(f"DISCOUNT1193 c={c:.2f} Q={Q:.4f} eff_days={1/Q:.4f} VIF={vif:.4f} "
              f"SE_inflation={infl:.4f} eff_W={W/vif:.4f} " +
              " ".join(f"{k}_SEadj={v:.4f}_t={fe/v:.2f}" for k, v in adj.items()))
    assert abs(se_up['HC1'] - 0.0228) < 5.1e-5 and abs(se_up['classical'] - 0.0262) < 5.1e-5
    # --- FE mechanical interval under upper SE ---
    for kk in (1.0, 1.96):
        for name, sev in se_up.items():
            lo, hi = fe - kk * sev, fe + kk * sev
            print(f"INTERVAL1193 k={kk:.2f} SE_variant={name} SEup={sev:.4f} half_width={kk*sev:.4f} "
                  f"FE_interval={lo:.4f}..{hi:.4f} width={hi-lo:.4f} "
                  f"upper_endpoint_below_zero_by={-hi:.4f} dist_to_zero_in_SEup={abs(fe)/sev:.4f}")
        lo_e = fe - kk * max(se_up.values()); hi_e = fe + kk * max(se_up.values())
        print(f"INTERVALENV1193 k={kk:.2f} widest_envelope_across_SE_variants={lo_e:.4f}..{hi_e:.4f} "
              f"note=mechanical_scale_multiple_not_confidence_interval")
    # --- kept / removed / pooled fwd10 distribution ---
    kept = ded[ded.grp == 'kept'].fwd.values
    rem = ded[ded.grp == 'removed'].fwd.values
    sk, sr, sp = stats(kept), stats(rem), stats(ded.fwd.values)
    print(fmt("KEPTFWD1193 kept_eps_pos_dedup", sk))
    print(fmt("REMFWD1193 removed_eps_nonpos_or_missing_dedup", sr))
    print(fmt("POOLFWD1193 pooled_dedup", sp))
    print(f"KEPTSHARE1193 kept_frac_pos={float((kept>0).mean()):.4f} removed_frac_pos={float((rem>0).mean()):.4f} "
          f"kept_q25={float(np.percentile(kept,25)):.4f} kept_q75={float(np.percentile(kept,75)):.4f} "
          f"kept_IQR={float(np.percentile(kept,75)-np.percentile(kept,25)):.4f}")
    for j in range(G):
        r = dtab.iloc[j]
        print(f"DAILY1193 {dates5[j]} exit={p.days[ts[j]+10]} rn={int(r.rn)} kn={int(r.kn)} "
              f"removed_mean={r.rmean:.4f} kept_mean={r.kmean:.4f} d={d[j]:.4f} "
              f"removed_sd={r.rsd:.4f} kept_sd={r.ksd:.4f} share={share[j]:.4f}")
    wk_mean = float((share * dtab.kmean.values).sum())
    wr_mean = float((share * dtab.rmean.values).sum())
    assert abs((wr_mean - wk_mean) - fe) < 1e-12
    print(f"WMEAN1193 share_weighted_kept_mean={wk_mean:.4f} share_weighted_removed_mean={wr_mean:.4f} "
          f"diff_equals_FE={wr_mean-wk_mean:.4f} pooled_kept_mean={sk['mean']:.4f} "
          f"pooled_removed_mean={sr['mean']:.4f} pooled_raw_diff={sr['mean']-sk['mean']:.4f} "
          f"FE_minus_pooled_raw_diff={fe-(sr['mean']-sk['mean']):.4f}")
    # --- magnitude ratios vs kept level/vol ---
    for lab, kmean in (("pooled", sk['mean']), ("share_weighted", wk_mean)):
        print(f"RATIO1193 kept_mean_ref={lab} kept_mean={kmean:.4f} kept_sd_pooled={sk['sd']:.4f} "
              f"absFE_over_kept_sd={abs(fe)/sk['sd']:.4f} absFE_over_abs_kept_mean={abs(fe)/abs(kmean):.4f} "
              f"FE_minus_kept_mean={fe-kmean:.4f} kept_mean_over_absFE={kmean/abs(fe):.4f} "
              f"abs_kept_mean_over_kept_sd={abs(kmean)/sk['sd']:.4f}")
    for name, sev in se_up.items():
        hw = 1.96 * sev
        print(f"RATIOSE1193 SE_variant={name} SEup={sev:.4f} SEup_over_kept_sd={sev/sk['sd']:.4f} "
              f"SEup_over_abs_kept_mean_pooled={sev/abs(sk['mean']):.4f} "
              f"halfwidth196={hw:.4f} halfwidth196_over_kept_sd={hw/sk['sd']:.4f} "
              f"halfwidth196_over_abs_kept_mean_pooled={hw/abs(sk['mean']):.4f} "
              f"interval196={fe-hw:.4f}..{fe+hw:.4f} "
              f"upper196_minus_kept_mean_pooled={fe+hw-sk['mean']:.4f} "
              f"lower196_minus_kept_mean_pooled={fe-hw-sk['mean']:.4f} "
              f"upper196_over_kept_mean_pooled={(fe+hw)/sk['mean']:.4f}")
    print(f"RATIO1193 ref=residual_s s={s:.4f} kept_sd_over_s={sk['sd']/s:.4f} "
          f"removed_sd_over_s={sr['sd']/s:.4f} pooled_sd_over_s={sp['sd']/s:.4f} "
          f"absFE_over_s={abs(fe)/s:.4f} " +
          " ".join(f"{k}_SEup_over_s={v/s:.4f}_halfwidth196_over_s={1.96*v/s:.4f}"
                   for k, v in se_up.items()))
    print("P2SRC1193 combination-leg numbers not rerun in this item (see 1183 report); "
          "P2 table marks them not-applicable/unverified here; all numbers in this report from this output")
    print("TRIALS1193 trials=1 descriptive only; FE interval is FE +/- k*SE_up(c=1) mechanical scale "
          "multiple, not a confidence interval: G=5, true c unverified, April selected on removed-tail "
          "outcome (selection bias in no SE); kept fwd10 level/vol is a scale yardstick only and does "
          "not explain or validate FE; t magnitudes are not significance")
    print("NOTE1193 fwd gross no cost; kept/removed windows overlap across five days (same crash segment), "
          "n=80/43 are not independent observations; fin PIT same-day pub timing, delisted final-crash, "
          "Cf>=3 raw price unverified; 2026-12-09..11 isST placeholder unverified (outside 2024 window); "
          "paper only, no orders.")
    print("DONE1193")

if __name__ == "__main__":
    main()
