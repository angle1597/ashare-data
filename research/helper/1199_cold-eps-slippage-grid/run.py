#!/usr/bin/env python3
"""1199 cold eps leg slippage x cost grid. Paper only, no orders, offline.
Frozen leg = 1132 maskA & PIT epsTTM>0 (latest pubDate<=signal day t-1,
missing excluded); engine helper981 Panel/run_cold verbatim (8 slots,
hold10, gate above[t-1], entry t close excl sealed-lu/held, exit t+10
close defer dnS/suspension). Panel helper942 ext to 2026-12-11
(2026-12-09..11 isST placeholder False unverified). Financials local
cache_fin_bs.parquet (pyarrow via /tmp/pylibs auto-added).
Grid: slippage 0/0.2/0.5/1% x cost 0.25/0.5/1%, 30 seeds/cell.
DEFINITION FROZEN: total friction = cost + slippage (roundtrip total),
passed as run_cold cost parameter. Hence in this model slippage and cost
are fully equivalent (same per-trade deduction at exit): this is ONLY a
total-friction sensitivity, it cannot distinguish slippage source;
real slippage unverified. Duplicate total-friction cells must match
exactly (printed as equivalence check). trials=12 descriptive, 0 search.
Anchor: slippage0 x cost0.5% term_med ~= 1.9868 (1132 new_eps_pos).
Controls: main-board equal weight (p.mret) recomputed; same-engine
random-from-elig recomputed at total friction 0.5% only, 30 seeds paired.
Breakeven total friction: linear interpolation of term_med=1 between
adjacent unique total-friction points; interpolation, NOT measured."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1199 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(d[:4]) for d in ret_dates])
    print(f"WINDOW1199 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1199 leg=maskA(helper981 verbatim) & PIT_epsTTM>0 (latest pubDate<=signal_day t-1, "
          "1132 convention; missing/NaN excluded); engine run_cold frozen 8slot hold10 gate_above[t-1] "
          "entry t close excl sealed-lu/held, exit t+10 close defer dnS/suspension; "
          "total_friction=cost+slippage passed as run_cold cost; trials=12 descriptive 0 search")

    # --- eps PIT mask, verbatim construction from 1132 run.py ---
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1199 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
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
        col = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
        eps[:, sym_idx[sym]] = col
    print(f"EPS1199 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy()
    mask_new = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1)
    n0 = int(mask_orig[sl].sum()); n1 = int(mask_new[sl].sum())
    loss = int((mask_orig[sl] & np.isfinite(eps[sl]) & (eps[sl] <= 0)).sum())
    miss = int((mask_orig[sl] & ~np.isfinite(eps[sl])).sum())
    print(f"POOL1199 to2026-12-11 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"loss_eps<=0={loss}={loss/n0:.4f} eps_missing={miss} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_new={int((mask_new[sl].sum(1)>0).sum())}")
    p.maskA = mask_new

    # equal-weight control
    ew_eq = np.cumprod(1 + p.mret[a:b+1]); ew_eq = ew_eq / ew_eq[0]
    ew_w = h.weekly_log(ew_eq, dates)
    print(f"EW1199 term={ew_eq[-1]:.4f} mdd={h.mdd(ew_eq):.4f} weeks={len(ew_w)}")

    def weekly_t(eqs, other_w=None):
        ts = []
        for k in range(len(eqs)):
            lw = h.weekly_log(eqs[k], dates)
            v = lw.values
            if other_w is not None:
                df = pd.concat([lw, other_w], axis=1, join='inner').dropna()
                v = (df.iloc[:, 0] - df.iloc[:, 1]).values
            ts.append(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))
        return float(np.median(ts)), len(v)

    def summarize(tag, eqs, ntr0, rand_eqs=None):
        eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
        tm, t10, t90 = h.stats(eqs[:, -1]); dm, d10, d90 = h.stats([h.mdd(e) for e in eqs])
        seg = {nm: float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
               for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
        yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))]))
               for y in range(2021, 2027)}
        t_self, nw = weekly_t(eqs); t_ew, _ = weekly_t(eqs, ew_w)
        extra = ""
        if rand_eqs is not None:
            diffs = []
            for k in range(len(eqs)):
                lw = h.weekly_log(eqs[k], dates); rw = h.weekly_log(rand_eqs[k], dates)
                df = pd.concat([lw, rw], axis=1, join='inner').dropna()
                v = (df.iloc[:, 0] - df.iloc[:, 1]).values
                diffs.append(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))
            extra = f" vsRAND_t_med={np.median(diffs):.2f}"
        med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
        roll = {f"{y0}-{y0+1}": float(np.prod(1 + r[(ret_yrs >= y0) & (ret_yrs <= y0 + 1)]))
                for y0 in range(2021, 2025)}
        print(f"CELL1199 {tag} ntr_seed0={ntr0} weeks={nw} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_med={t_self:.2f} vsEW_t_med={t_ew:.2f}{extra} gt1={'YES' if tm > 1 else 'NO'} "
              + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
        return tm

    # random control at total friction 0.5% only (anchor cell friction)
    rand_eqs, rand_ntr = [], None
    for sd in range(30):
        eq, tr = h.run_cold(p, a, b, 0.005, sd, rand=True)
        rand_eqs.append(eq); rand_ntr = len(tr) if sd == 0 else rand_ntr
    rand_eqs = np.array(rand_eqs)
    summarize("rand_elig total=0.0050", rand_eqs, rand_ntr)

    costs = (0.0025, 0.005, 0.01)
    slips = (0.0, 0.002, 0.005, 0.01)
    grid = {}
    for cost in costs:
        for slip in slips:
            total = cost + slip
            eqs, ntr0, ntrs = [], None, []
            for sd in range(30):
                eq, tr = h.run_cold(p, a, b, total, sd)
                eqs.append(eq); ntrs.append(len(tr))
                if sd == 0: ntr0 = len(tr)
            print(f"NTR1199 cost={cost:.4f} slip={slip:.4f} total={total:.4f} ntr_seed0={ntr0} "
                  f"ntr_med={np.median(ntrs):.0f} ntr_min={min(ntrs)} ntr_max={max(ntrs)}")
            tm = summarize(f"eps_pos cost={cost:.4f} slip={slip:.4f} total={total:.4f}",
                           eqs, ntr0, rand_eqs if abs(total - 0.005) < 1e-12 else None)
            grid[(cost, slip)] = tm

    print("GRID1199 term_med rows=cost cols=slip(0,0.002,0.005,0.01)")
    for cost in costs:
        print(f"GRID1199 cost={cost:.4f} " + " ".join(f"slip{slip:.4f}={grid[(cost, slip)]:.4f}" for slip in slips)
              + " gt1=" + ",".join('YES' if grid[(cost, slip)] > 1 else 'NO' for slip in slips))

    # equivalence check: duplicate totals must be identical
    print(f"EQUIV1199 total0.0100 cost0.005+slip0.005={grid[(0.005, 0.005)]:.4f} "
          f"cost0.01+slip0={grid[(0.01, 0.0)]:.4f} equal={grid[(0.005, 0.005)] == grid[(0.01, 0.0)]}; "
          f"total0.0150 cost0.005+slip0.01={grid[(0.005, 0.01)]:.4f} "
          f"cost0.01+slip0.005={grid[(0.01, 0.005)]:.4f} equal={grid[(0.005, 0.01)] == grid[(0.01, 0.005)]}")

    # breakeven on unique total-friction points, linear interpolation
    pts = sorted({round(c + s, 6): grid[(c, s)] for c in costs for s in slips}.items())
    print("UNIQUE1199 " + " ".join(f"total{t:.4f}={v:.4f}" for t, v in pts))
    be = None
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if (v0 - 1) * (v1 - 1) <= 0 and v0 != v1:
            be = t0 + (1 - v0) * (t1 - t0) / (v1 - v0)
            print(f"BREAKEVEN1199 interp_total_friction={be:.4f} ({be*100:.2f}%) between total{t0:.4f} term{v0:.4f} "
                  f"and total{t1:.4f} term{v1:.4f}; linear interpolation, NOT measured")
            break
    if be is None:
        print(f"BREAKEVEN1199 no crossing in grid range total{pts[0][0]:.4f}..{pts[-1][0]:.4f} "
              f"term{pts[0][1]:.4f}..{pts[-1][1]:.4f}; extrapolation not done")
    # implied slippage headroom at each cost tier (interp minus cost)
    if be is not None:
        for cost in costs:
            print(f"HEADROOM1199 cost={cost:.4f} interp_breakeven_slip={be - cost:.4f} ({(be - cost)*100:.2f}%) interpolation_not_measured")

    print(f"ANCHOR1199 slip0 cost0.0050 term_med={grid[(0.005, 0.0)]:.4f} expected1132=1.9868 "
          f"match={abs(grid[(0.005, 0.0)] - 1.9868) < 0.00005}")
    print("TRIALS1199 trials=12 descriptive grid, 0 search, 0 rule change; leg itself in-sample/pseudo-OOS "
          "(eps filter motivated by 1125 same-sample audit), true OOS unverified")
    print("NOTE1199 slippage and cost fully equivalent in this model (same per-trade deduction at exit): "
          "total-friction sensitivity only, cannot distinguish slippage source; real slippage unverified; "
          "2026-12-09..11 isST placeholder False/amount NaN unverified; fin PIT same-day pub intraday timing unverified; "
          "delisted final-crash completeness unverified; dividend adjustment unverified; Cf>=3 adjusted price raw unverified; "
          "8-slot leg conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1199")

if __name__ == "__main__":
    main()
