#!/usr/bin/env python3
"""1188: magnitude restatement only. 1183 upper-bound (c=1) SE under
effective-day overlap discount: FE=-0.0739, SE_adj 0.0228-0.0262,
eff_days 1.1342. Compare |FE| and SE_adj magnitudes against main-board
equal-weight (EW) 10-day return volatility. Descriptive, trials=1,
no filter, no rule change, no significance claim.

Predeclared, all reported:
 (1) FE/SE anchors recomputed exactly as 1183 (helper981 Panel, PIT
     epsTTM, gate above[t-1], traded[t]&~luS[t], entry t close,
     fwd10 gross, 2024-04 five both-side days, dedup=first only);
     c grid {0,0.25,0.5,1} with c=1 the 1183 upper bound.
 (2) EW caliber = Panel.mret verbatim: daily equal-weight mean of Rc
     over main & traded & ~bad (|R|>0.25 excluded/zeroed); note it does
     NOT exclude ST / price<3 / listing age (differs from candidate
     universe). Level=cumprod(1+mret); EW10(t)=lvl[t+10]/lvl[t]-1,
     entry t close to t+10 close, same timing as candidate fwd10.
 (3) EW10 distribution: overlapping entries t in [2021-01-04, b-10];
     non-overlapping stride-10 blocks from a, plus all 10 stride
     offsets' sd range (stride arbitrariness); daily sd*sqrt(10) check.
 (4) EW10 sd by segment (entry 2021-23 vs 2024-26) and entry year.
 (5) The five 2024-04 entry days' own EW10 values, share-weighted and
     unweighted mean, sd across the five (windows overlap, not
     independent; descriptive only).
 (6) Ratios |FE|/sd_EW10, SE_adj(c=1)/sd_EW10, |FE|/mean|EW10|;
     secondary scale: residual s from the FE regression (single-stock
     10d dispersion). FE is a within-day removed-minus-kept diff: the
     EW level cancels inside it except via exposure differences, so
     this is a scale comparison only, not an explanation of FE.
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
                         rmean=r.fwd.mean(), kmean=k.fwd.mean()))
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
        print(f"MANIFEST1188 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    print(f"WINDOW1188 {p.days[a]}..{p.days[b]} ndays={b-a+1} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1188 descriptive magnitude only; 1183 c=1 upper-bound SE vs EW 10d volatility; "
          "predeclared all reported: overlapping EW10, stride-10 blocks + 10 offsets, daily sd*sqrt10, "
          "segments/years, five April days; trials=1, no filter, no rule change, no significance claim")
    print("EWCAL1188 EW=Panel.mret verbatim: daily equal-weight mean Rc over main&traded&~bad; "
          "does NOT exclude ST/price<3/listing-age (differs from candidate universe); "
          "EW10(t)=lvl[t+10]/lvl[t]-1 entry t close exit t+10 close")
    # --- FE anchors, verbatim 1183 ---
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
    print(f"FIN1188 rows={len(fin)} codes={fin['code'].nunique()} matched={matched} "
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
    print(f"ANCHOR1188 dates={','.join(dates5)} cells={len(sub)} dedup_cells={len(ded)} "
          f"removed={int((ded.grp=='removed').sum())} kept={int((ded.grp=='kept').sum())} "
          f"dedup_FE={fe:.4f} W={W:.4f} max_share={share.max():.4f} share_HHI_Q0={Q0:.4f} "
          f"effective_days={eff0:.4f} G={G} matches_1183")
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
    print("CONS1188 " + " ".join(f"{k}_SE={v:.4f}_t={fe/v:.2f}" for k, v in cons.items()) +
          f" s={s:.4f} sd_d={sd_d:.4f} matches_1183")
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
        print(f"DISCOUNT1188 c={c:.2f} Q={Q:.4f} eff_days={1/Q:.4f} VIF={vif:.4f} "
              f"SE_inflation={infl:.4f} eff_W={W/vif:.4f} " +
              " ".join(f"{k}_SEadj={v:.4f}_t={fe/v:.2f}" for k, v in adj.items()))
    assert abs(se_up['HC1'] - 0.0228) < 5.1e-5 and abs(se_up['classical'] - 0.0262) < 5.1e-5
    # --- EW 10d volatility ---
    lvl = np.cumprod(1 + p.mret)
    ew10 = np.full(p.T, np.nan)
    ew10[:p.T-10] = lvl[10:] / lvl[:-10] - 1
    ent = np.arange(a, b - 10 + 1)          # entry t, exit t+10<=b
    x = ew10[ent]
    so = stats(x)
    print(fmt(f"EW10OVERLAP1188 entries={p.days[ent[0]]}..{p.days[ent[-1]]} exit_last={p.days[b]}", so))
    blk = ent[::10]; sb = stats(ew10[blk])
    print(fmt(f"EW10BLOCK1188 stride10_from_{p.days[a]} first_entry={p.days[blk[0]]} "
              f"last_entry={p.days[blk[-1]]} last_exit={p.days[blk[-1]+10]}", sb))
    off_sds = [float(ew10[ent[o::10]].std(ddof=1)) for o in range(10)]
    off_ns = [len(ent[o::10]) for o in range(10)]
    print(f"EW10OFFSET1188 offsets=10 n_each={min(off_ns)}..{max(off_ns)} "
          f"sd_min={min(off_sds):.4f} sd_median={float(np.median(off_sds)):.4f} sd_max={max(off_sds):.4f} "
          f"sds=" + ",".join(f"{v:.4f}" for v in off_sds))
    daily = p.mret[a+1:b+1]                  # return days inside window
    sd_daily = float(daily.std(ddof=1))
    print(f"EWDAILY1188 return_days={p.days[a+1]}..{p.days[b]} n={len(daily)} "
          f"mean={daily.mean():.4f} sd_daily={sd_daily:.4f} sd_daily_x_sqrt10={sd_daily*np.sqrt(10):.4f} "
          f"ratio_sd10overlap_to_scaled={so['sd']/(sd_daily*np.sqrt(10)):.4f} "
          f"ratio_sd10block_to_scaled={sb['sd']/(sd_daily*np.sqrt(10)):.4f}")
    yrs = np.array([int(p.days[t][:4]) for t in ent])
    for lab, m in (("2021-23", yrs <= 2023), ("2024-26", yrs >= 2024)):
        print(fmt(f"EW10SEG1188 entry_{lab}", stats(x[m])))
    for yr in range(2021, 2027):
        print(fmt(f"EW10YEAR1188 entry_{yr}", stats(x[yrs == yr])))
    # five April days' own EW10
    ew5 = ew10[ts]
    for j in range(G):
        print(f"EWAPR1188 {dates5[j]} exit={p.days[ts[j]+10]} EW10={ew5[j]:.4f} "
              f"d={d[j]:.4f} share={share[j]:.4f}")
    s5 = stats(ew5)
    ew5_w = float((share*ew5).sum())
    print(fmt("EWAPR5_1188 overlapping_windows_not_independent", s5) +
          f" share_weighted_mean={ew5_w:.4f} absFE_over_sd5={abs(fe)/s5['sd']:.4f} "
          f"absFE_over_abs_share_weighted_EW10={abs(fe)/abs(ew5_w):.4f} "
          f"FE_minus_share_weighted_EW10={fe-ew5_w:.4f}")
    for lab, m in (("2021-23", yrs <= 2023), ("2024-26", yrs >= 2024),
                   ("2024", yrs == 2024)):
        sdref = float(x[m].std(ddof=1))
        print(f"RATIOSEG1188 entry_{lab} sd_EW10={sdref:.4f} absFE_over_sd={abs(fe)/sdref:.4f} "
              f"SEup_range_over_sd={se_up['HC1']/sdref:.4f}..{se_up['classical']/sdref:.4f}")
    # --- magnitude ratios (scale only) ---
    for lab, sdref, maref in (("overlap", so['sd'], so['meanabs']),
                              ("block", sb['sd'], sb['meanabs'])):
        print(f"RATIO1188 ref=EW10_{lab} sd={sdref:.4f} absFE_over_sd={abs(fe)/sdref:.4f} "
              f"absFE_over_meanabs={abs(fe)/maref:.4f} " +
              " ".join(f"{k}_SEup_over_sd={v/sdref:.4f}" for k, v in se_up.items()) +
              f" FE_plus_1SEup={fe+se_up['HC1']:.4f}..{fe+se_up['classical']:.4f} "
              f"FE_minus_1SEup={fe-se_up['classical']:.4f}..{fe-se_up['HC1']:.4f}")
    print(f"RATIO1188 ref=residual_s sd={s:.4f} absFE_over_s={abs(fe)/s:.4f} " +
          " ".join(f"{k}_SEup_over_s={v/s:.4f}" for k, v in se_up.items()) +
          f" sd_EW10overlap_over_s={so['sd']/s:.4f}")
    print("P2SRC1188 combination-leg numbers not rerun in this item (see 1183 report); "
          "P2 table marks them not-applicable/unverified here; all numbers in this report from this output")
    print("TRIALS1188 trials=1 descriptive only; FE is within-day removed-minus-kept diff, EW level "
          "cancels inside it except via exposure differences, so EW10 sd is a scale yardstick only and "
          "does not explain or validate FE; c=1 SE is 1183 upper bound, true c unverified, G=5, April "
          "selected on removed-tail outcome (selection bias in no SE); t magnitudes are not significance")
    print("NOTE1188 fwd/EW10 gross no cost; EW caliber includes ST/low-price (Panel.mret verbatim) unlike "
          "candidate universe; fin PIT same-day pub timing, delisted final-crash, Cf>=3 raw price "
          "unverified; 2026-12-09..11 isST placeholder unverified (outside 2024 window, inside EW span); "
          "paper only, no orders.")
    print("DONE1188")

if __name__ == "__main__":
    main()
