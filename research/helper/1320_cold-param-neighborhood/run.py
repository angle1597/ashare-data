#!/usr/bin/env python3
"""1320 cold-pool parameter neighbourhood heat table (paper only, no orders).

Pre-declared cells ONLY (no sweep / no picking the best cell):
  price floor : Cf>=3 (baseline, inside maskA) / maskA & Cf>=4 / maskA & Cf>=5
                (percentiles still computed on the >=3 eligible universe)
  earnings    : no earnings filter (baseline) / maskA & PIT epsTTM>0 /
                maskA & PIT epsTTM>=0 -- the >=0 cell is run only if its mask
                differs from >0 by >=1% of baseline maskA cells in-window
                (pre-declared 'almost no difference' rule); otherwise the
                cell-count difference is reported and only two cells are run.
  'mktcap tier': NO share-count data (unverified) -> amt20 percentile cap
                0.1 / 0.2 (baseline) / 0.3 as a LIQUIDITY-tier proxy, NOT
                market cap. amt20 recomputed as engine (Cf*V, 20d mean of
                traded amount, /20) and percentiles recomputed with the
                engine pct() over elig; reconstructed maskA asserted equal
                to the engine maskA cell-for-cell.
Baseline frozen maskA (main board, Cf>=3, real PIT isST excluded,
r20 pct>0.6, off60 pct<=0.2, amt20 pct<=0.2), 8 slots hold10 lag1 close
buy, sealed limit-up unbuyable, limit-down/suspension exit deferral,
gate above[t-1] (EW>MA20). Window 2021-01-04..2026-12-11, 30 seeds,
costs 0.25/0.5/1% roundtrip, main 0.5%. run_cold only reads p.maskA, so
p.maskA is temporarily replaced per cell and restored after.
Baseline anchor: cold 0.5% terminal median ~=1.9978 (1314); asserted
before any neighbour cell is run -- mismatch stops the script.
Panel: helper942 ext npz to 2026-12-11 (2026-12-09..11 isST placeholder
False / amount NaN, unverified). Earnings: cache_fin_bs.parquet,
pubDate<=signal day (1314/1203 PIT construction; same-day publication
timing unverified). Historical replay, pseudo-OOS only (rules selected
knowing 2021-2026, hist ~15000 param sets). Trials = cells actually run,
counted in output. Conclusion judges plateau vs spike only; no cell is
upgraded. Offline; pyarrow in /tmp/pylibs if present."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'eng981', os.path.expanduser('~/workspace/helper981/run.py'))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser(
        '~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1320 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(d[:4]) for d in ret_dates])
    print(f"WINDOW1320 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_amount_missing_unverified")
    print("CONV1320 predeclared cells only: price Cf>=3base/4/5 (pct on >=3 universe); "
          "eps none-base/PIT_epsTTM>0/(>=0 only if mask diff>=1% of base cells); "
          "amt20pct<=0.1/0.2base/0.3 LIQUIDITY proxy NOT mktcap (no share data, unverified); "
          "8slot hold10 lag1 close gate above[t-1] sealed-LU excl LD-defer; 30 seeds; "
          "costs 0.25/0.5/1 main0.5; plateau-vs-spike only, no best-cell upgrade")

    mask_orig = p.maskA.copy()
    sl = slice(a, b+1)
    base_cells = int(mask_orig[sl].sum())

    # ---- recompute amt20 + percentiles exactly as engine, assert maskA ----
    C, H, V, Cf = p.C, p.H, p.V, p.Cf
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy()
        out[w:] = cs[w:] - cs[:-w]; return out
    AMTc = np.where(p.traded, Cf*np.nan_to_num(V), 0.0)
    amt20 = rsum(AMTc, 20)/20
    Hf = np.where(np.isfinite(H), H, Cf)
    from numpy.lib.stride_tricks import sliding_window_view as sw
    hi60 = np.full_like(C, np.nan)
    if p.T >= 60:
        hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = Cf/hi60 - 1
    def pct(x, el):
        P_ = np.full_like(x, np.nan)
        for t in range(p.T):
            idx = np.where(el[t])[0]
            if len(idx) < 300:
                continue
            o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
        return P_
    pr, pa, po = pct(p.r20, p.elig), pct(amt20, p.elig), pct(off60, p.elig)
    recon = p.elig & (pr > 0.6) & (po <= 0.2) & (pa <= 0.2)
    assert np.array_equal(recon, mask_orig), "recomputed maskA != engine maskA"
    print(f"RECON1320 maskA_reconstructed_equal=True base_cells_inwindow={base_cells} "
          f"signal_days={int((mask_orig[sl].sum(1)>0).sum())} "
          f"avg_cand_per_day={mask_orig[sl].sum(1).mean():.2f}")

    # ---- PIT epsTTM panel (1314/1203 construction) ----
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1320 rows={len(fin)} codes={fin['code'].nunique()} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
          f"epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days)
    eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx:
            continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    mask_eps_gt = mask_orig & np.isfinite(eps) & (eps > 0)
    mask_eps_ge = mask_orig & np.isfinite(eps) & (eps >= 0)
    extra_ge = int(mask_eps_ge[sl].sum()) - int(mask_eps_gt[sl].sum())
    run_ge = extra_ge >= 0.01 * base_cells
    print(f"EPS1320 fin_codes_matched={matched}/{fin['code'].nunique()} "
          f"eps_gt0_cells={int(mask_eps_gt[sl].sum())} "
          f"eps_ge0_cells={int(mask_eps_ge[sl].sum())} extra_ge0_cells={extra_ge} "
          f"extra_frac_of_base={extra_ge/base_cells:.6f} run_ge0_cell={run_ge} "
          f"(predeclared rule: run only if >=0.01)")

    cells = [
        ("base_price3_epsnone_amt02", "baseline", mask_orig),
        ("price4", "price", mask_orig & (Cf >= 4)),
        ("price5", "price", mask_orig & (Cf >= 5)),
        ("eps_gt0", "eps", mask_eps_gt),
    ]
    if run_ge:
        cells.append(("eps_ge0", "eps", mask_eps_ge))
    cells += [
        ("amt01", "amtliq", p.elig & (pr > 0.6) & (po <= 0.2) & (pa <= 0.1)),
        ("amt03", "amtliq", p.elig & (pr > 0.6) & (po <= 0.2) & (pa <= 0.3)),
    ]
    for name, dim, m in cells:
        print(f"POOL1320 {name} dim={dim} cells={int(m[sl].sum())} "
              f"kept_vs_base={int(m[sl].sum())/base_cells:.4f} "
              f"signal_days={int((m[sl].sum(1)>0).sum())} "
              f"avg_cand_per_day={m[sl].sum(1).mean():.2f} "
              f"med_cand_per_signalday="
              f"{med(m[sl].sum(1)[m[sl].sum(1)>0]):.1f}")

    # ---- controls: EW + random-elig (0.5%, 30 seeds) ----
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1320 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} "
          f"weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    rand_eqs, rand_ntr = [], []
    for sd in range(30):
        eq, tr = eng.run_cold(p, a, b, 0.005, sd, rand=True)
        rand_eqs.append(eq); rand_ntr.append(len(tr))
    rand_eqs = np.array(rand_eqs)
    rt, r10, r90 = q(rand_eqs[:, -1])
    print(f"RAND1320 cost=0.500% term_med={rt:.4f} p10={r10:.4f} p90={r90:.4f} "
          f"mdd_med={med([eng.mdd(e) for e in rand_eqs]):.4f} "
          f"ntr_med={med(rand_ntr):.1f}")

    def weekly_ts(eqs, other_w=None):
        ts, td = [], []
        for k in range(len(eqs)):
            lw = eng.weekly_log(eqs[k], dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            if other_w is not None:
                df = pd.concat([lw, other_w], axis=1, join='inner').dropna()
                diff = (df.iloc[:, 0]-df.iloc[:, 1]).values
                td.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        return ts, td
    rand_w = [eng.weekly_log(rand_eqs[k], dates) for k in range(30)]

    def run_cell(mask, cost):
        p.maskA = mask
        try:
            eqs, ntrs = [], []
            for sd in range(30):
                eq, tr = eng.run_cold(p, a, b, cost, sd)
                eqs.append(eq); ntrs.append(len(tr))
        finally:
            p.maskA = mask_orig
        return np.array(eqs), ntrs

    # ---- baseline anchor first; stop on mismatch ----
    base_eqs05, base_ntr05 = run_cell(mask_orig, 0.005)
    anchor = med(base_eqs05[:, -1])
    print(f"ANCHOR1320 base_cost0.5_term_med={anchor:.4f} expected1314=1.9978 "
          f"diff={anchor-1.9978:+.4f}")
    assert abs(anchor - 1.9978) < 5e-5, f"baseline anchor mismatch {anchor}"

    results = {}
    for name, dim, mask in cells:
        for cost in eng.COSTS:
            if name.startswith("base") and cost == 0.005:
                eqs, ntrs = base_eqs05, base_ntr05
            else:
                eqs, ntrs = run_cell(mask, cost)
            results[(name, cost)] = eqs
            tm, t10, t90 = q(eqs[:, -1])
            dm, d10, d90 = q([eng.mdd(e) for e in eqs])
            rets = eqs[:, 1:]/eqs[:, :-1] - 1
            seg = {}
            for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
                seg[nm] = med([np.prod(1+rets[k, m]) for k in range(30)])
            yrs = {y: med([np.prod(1+rets[k, ret_yrs == y]) for k in range(30)])
                   for y in range(2021, 2027)}
            ts, te = weekly_ts(eqs, ew_w)
            # paired-seed weekly diff vs random-elig control (0.5% only)
            trand = []
            if cost == 0.005:
                for k in range(30):
                    lw = eng.weekly_log(eqs[k], dates)
                    df = pd.concat([lw, rand_w[k]], axis=1, join='inner').dropna()
                    diff = (df.iloc[:, 0]-df.iloc[:, 1]).values
                    trand.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
            pair = ""
            if cost == 0.005 and not name.startswith("base"):
                lr = np.log(eqs[:, -1]/base_eqs05[:, -1])
                pair = (f" paired_logterm_vs_base_med={med(lr):+.4f} "
                        f"seeds_above_base={int((eqs[:,-1]>base_eqs05[:,-1]).sum())}/30 "
                        f"term_ratio_med={tm/anchor:.4f}")
            print(f"CELL1320 {name} dim={dim} cost={cost:.3%} term_med={tm:.4f} "
                  f"p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} "
                  f"max={eqs[:,-1].max():.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} "
                  f"mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} "
                  f"seg24-26={seg['24-26']:.4f} "
                  + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={med(ts):.2f} vsEW_t_med={med(te):.2f} "
                  + (f"vsRAND_t_med={med(trand):.2f} " if trand else "")
                  + f"ntr_med={med(ntrs):.1f} ntr_min={min(ntrs)} ntr_max={max(ntrs)}"
                  + pair)

    # pseudo-OOS 24m rolling on baseline median curve (labelled pseudo)
    medcurve = np.median(base_eqs05, axis=0)
    r = medcurve[1:]/medcurve[:-1] - 1
    rolls = []
    for y0 in range(2021, 2025):
        m = (ret_yrs >= y0) & (ret_yrs <= y0+1)
        rolls.append(f"roll{y0}-{y0+1}={np.prod(1+r[m]):.4f}")
    print("PSEUDOOOS1320 base_median_curve " + " ".join(rolls)
          + " pseudo_only_rules_selected_knowing_2021-2026_true_OOS_unverified")

    # plateau summary at 0.5%: neighbour term medians vs baseline
    neigh = [(n, med(results[(n, 0.005)][:, -1])) for n, d, m in cells
             if not n.startswith("base")]
    print("PLATEAU1320 cost=0.500%% base_term_med=%.4f neighbours=%s "
          "neigh_min=%.4f neigh_max=%.4f neigh_range_ratio=%.4f "
          "all_neigh_above1=%s" % (
              anchor, " ".join(f"{n}:{v:.4f}" for n, v in neigh),
              min(v for _, v in neigh), max(v for _, v in neigh),
              max(v for _, v in neigh)/min(v for _, v in neigh),
              all(v > 1 for _, v in neigh)))
    print(f"TRIALS1320 trials={len(cells)} cells_run="
          f"{','.join(n for n, d, m in cells)} (baseline counted once, "
          f"shared by 3 dims; eps_ge0 {'run' if run_ge else 'not run, mask diff below predeclared 1% rule'}); "
          f"predeclared neighbourhood only, no sweep, no best-cell selection/upgrade; "
          f"hist ~15000 param sets selection bias not removed")
    print("NOTE1320 amt20pct tiers are LIQUIDITY proxy, NOT market-cap tiers "
          "(no share-count data, unverified); price-floor cells keep percentiles "
          "on >=3 universe; eps same-day publication timing unverified, epsTTM "
          "restatement/PIT purity unverified; 2026-12-09..11 isST placeholder "
          "unverified; delisted final-crash completeness unverified; dividend "
          "adjustment unverified; slippage beyond fixed cost unverified "
          "(amt01 cell thinnest, impact cost likely higher, unverified); "
          "medians across seeds not additive; weekly t overlapping holds, "
          "independence overstated. Paper only, no orders.")
    print("DONE1320")

if __name__ == "__main__":
    main()
