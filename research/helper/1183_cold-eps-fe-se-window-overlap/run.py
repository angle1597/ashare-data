#!/usr/bin/env python3
"""1183: cold eps FE conservative SE x 10d window-overlap discount magnitude.
1178: dedup FE -0.0739, conservative-end SE 0.0153-0.0176 (HC1/classical,
eff-days-unweighted 0.0154), G=5 entry days, effective days 2.5149, but the
five 10d forward windows overlap and cross-day independence fails, true SE
unverified. This item only converts that overlap into an effective-sample
discount MAGNITUDE under predeclared mechanical conventions, all reported:
 (1) pairwise shared return-days of windows (t, t+10] and Jaccard;
 (2) upper-bound cross-day correlation rho_gh = shared/10. Equality holds
     only if the day diff d_g were entirely a common window factor; with
     dedup-disjoint stocks and a within-day removed-minus-kept diff, the
     true rho is below this bound by an unverified factor c in [0,1];
 (3) sensitivity c in {0, 0.25, 0.5, 1} (all reported, none selected):
     Q(c)=share' R(c) share, eff_days=1/Q, VIF=Q/Q0 (Q0=sum share^2),
     SE_adj = SE_cons * sqrt(VIF), effective W' = W/VIF;
 (4) unweighted-mean analogue and span count (total return-days / 10
     non-overlapping blocks) as cross-checks.
t magnitudes are mechanical only: G=5, April selected on outcome, c
unverified. Descriptive, trials=1, no filter, no scan, no significance
claim. Caliber verbatim 1178/1173: helper981 Panel, PIT epsTTM, gate
above[t-1], traded[t]&~luS[t], entry t close, fwd10 gross, 2024-04 five
both-side days, dedup = first appearance only. P2 legs copied 1178/1173
(orig 1168/1164), engine not rerun. Offline."""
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
                         rmean=r.fwd.mean(), kmean=k.fwd.mean()))
    return pd.DataFrame(rows)

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1183 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    print(f"WINDOW1183 {p.days[a]}..{p.days[b]} ndays={b-a+1} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1183 descriptive only; overlap discount magnitude on 1178 conservative SE; "
          "predeclared all reported: pairwise shared return-days, rho_upper=shared/10, "
          "sensitivity c in {0,0.25,0.5,1}, weighted shares primary + unweighted + span blocks; "
          "trials=1, no filter, no scan, no significance claim, true c unverified")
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
    print(f"FIN1183 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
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
    print(f"ANCHOR1183 dates={','.join(dates5)} cells={len(sub)} dedup_cells={len(ded)} "
          f"removed={int((ded.grp=='removed').sum())} kept={int((ded.grp=='kept').sum())} "
          f"dedup_FE={fe:.4f} W={W:.4f} max_share={share.max():.4f} share_HHI_Q0={Q0:.4f} "
          f"effective_days={eff0:.4f} G={G} matches_1178")
    for j in range(G):
        print(f"DAY1183 {dates5[j]} t_offset={ts[j]-ts[0]} exit={p.days[ts[j]+10]} "
              f"window_return_days={p.days[ts[j]+1]}..{p.days[ts[j]+10]} rn={int(dtab.rn.iloc[j])} "
              f"kn={int(dtab.kn.iloc[j])} d={d[j]:.4f} w={w[j]:.4f} share={share[j]:.4f}")

    # conservative SE anchors recomputed (1178): classical, HC1, eff-unw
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
    se_unw_mean = sd_d / np.sqrt(G)
    assert abs(se_class - 0.0176) < 5.1e-5 and abs(se_hc1 - 0.0153) < 5.1e-5
    assert abs(se_eff_unw - 0.0154) < 5.1e-5
    cons = dict(HC1=se_hc1, eff_unw=se_eff_unw, classical=se_class)
    print("CONS1183 " + " ".join(f"{k}_SE={v:.4f}_t={fe/v:.2f}" for k, v in cons.items()) +
          f" s={s:.4f} sd_d={sd_d:.4f} unw_mean_SE={se_unw_mean:.4f} matches_1178")

    # (1) pairwise overlap of (t, t+10] return-day windows
    rho_up = np.eye(G); shared_m = np.zeros((G, G), int)
    for g1, g2 in itertools.combinations(range(G), 2):
        gap = abs(int(ts[g1] - ts[g2]))
        shared = max(0, 10 - gap); union = 10 + gap
        rho_up[g1, g2] = rho_up[g2, g1] = shared / 10.0
        shared_m[g1, g2] = shared_m[g2, g1] = shared
        print(f"PAIR1183 {dates5[g1]}|{dates5[g2]} trading_gap={gap} shared_return_days={shared} "
              f"shared_frac={shared/10:.4f} jaccard={shared/union:.4f} rho_upper={shared/10:.4f}")
    off = rho_up[np.triu_indices(G, 1)]
    print(f"OVERLAP1183 pairs={len(off)} mean_rho_upper={off.mean():.4f} min_rho_upper={off.min():.4f} "
          f"max_rho_upper={off.max():.4f} mean_shared_days={shared_m[np.triu_indices(G,1)].mean():.4f} "
          f"entry_span_trading_days={int(ts[-1]-ts[0])} total_return_day_span={int(ts[-1]+10-ts[0])} "
          f"span_nonoverlap_10d_blocks={(ts[-1]+10-ts[0])/10:.4f}")

    # (2)(3) sensitivity in c: R(c) = I + c*(rho_up - I)
    for c in (0.0, 0.25, 0.5, 1.0):
        R = np.eye(G) + c * (rho_up - np.eye(G))
        Q = float(share @ R @ share); vif = Q / Q0; infl = np.sqrt(vif)
        adj = {k: v * infl for k, v in cons.items()}
        print(f"DISCOUNT1183 c={c:.2f} Q={Q:.4f} eff_days={1/Q:.4f} VIF={vif:.4f} "
              f"SE_inflation={infl:.4f} eff_W={W/vif:.4f} " +
              " ".join(f"{k}_SEadj={v:.4f}_t={fe/v:.2f}" for k, v in adj.items()))
    # unweighted analogue at c=1 and c grid
    u = np.ones(G) / G
    for c in (0.0, 0.25, 0.5, 1.0):
        R = np.eye(G) + c * (rho_up - np.eye(G))
        Qu = float(u @ R @ u); vifu = Qu / (1.0 / G); infl = np.sqrt(vifu)
        print(f"UNW1183 c={c:.2f} Q_unw={Qu:.4f} eff_days_unw={1/Qu:.4f} VIF_unw={vifu:.4f} "
              f"SE_inflation={infl:.4f} unw_mean_SEadj={se_unw_mean*infl:.4f} "
              f"t_unw_mean={d.mean()/(se_unw_mean*infl):.2f}")
    # c that would make eff_days equal span blocks (mechanical crossing, descriptive)
    off_Q = float(share @ (rho_up - np.eye(G)) @ share)
    span_blocks = (ts[-1] + 10 - ts[0]) / 10.0
    c_span = (1.0 / span_blocks - Q0) / off_Q
    print(f"SPAN1183 span_blocks={span_blocks:.4f} eff_days_no_overlap={eff0:.4f} "
          f"c_making_eff_days_eq_span={c_span:.4f} (mechanical crossing only, c itself unverified)")
    print("P2SRC1183 leg numbers copied verbatim from 1178 report (orig 1173/1168/1164); "
          "this item recomputes only overlap discount magnitudes and asserts 1178 anchors; no engine rerun")
    print("TRIALS1183 trials=1 descriptive only; rho_upper=shared/10 is an upper bound attained only if "
          "day diffs were entirely a common window factor; dedup stocks are disjoint across days and d_g is a "
          "within-day removed-minus-kept diff so true cross-day correlation is c*rho_upper with c in [0,1] "
          "unverified and not estimable from G=5 one segment; April selected on removed-tail outcome "
          "(selection bias in no SE); adjusted t magnitudes are not significance")
    print("NOTE1183 fwd gross no cost, before held exclusion, no dnS/suspension deferral; "
          "fin PIT same-day pub timing, delisted final-crash, Cf>=3 raw price unverified; "
          "2026-12-09..11 isST placeholder unverified (outside 2024 window); paper only, no orders.")
    print("DONE1183")

if __name__ == "__main__":
    main()
