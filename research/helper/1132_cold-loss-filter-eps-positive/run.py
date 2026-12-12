#!/usr/bin/env python3
"""1132 pre-registered one-cell: cold maskA + PIT epsTTM>0, rest frozen.
Paper only, no orders. trials=1, exactly one added filter, no search.
Engine/maskA verbatim helper981 Panel+run_cold (cold_A 8 slots hold10 lag1
close, gate above[t-1]); filtered leg swaps p.maskA -> maskA & epsTTM>0 and
reuses run_cold unchanged. eps PIT as 1125: latest pubDate<=signal day
(signal=t-1 in run_cold), local cache_fin_bs.parquet; missing/NaN eps excluded
(counted). Window 2021-01-04..2026-12-11 as original cold leg (981/1125 P2);
2026-12-09..11 isST placeholder False unverified, affects both legs alike;
truncated-to-12-08 sensitivity also printed (not a parameter search).
Controls: main-board equal weight (p.mret) + same-engine random-from-elig
(run_cold rand=True), 30 seeds paired. Costs 0.25/0.5/1% roundtrip per trade.
Requires pyarrow (PYTHONPATH=/tmp/pylibs auto-added if present). Offline."""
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
        print(f"MANIFEST1132 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; b8 = p.di["2026-12-08"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(d[:4]) for d in ret_dates])
    print(f"WINDOW1132 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("RULE1132 orig=maskA(helper981 verbatim); new=maskA & PIT_epsTTM>0 (latest pubDate<=signal_day t-1, "
          "1125 convention; missing/NaN excluded); engine run_cold frozen 8slot hold10 gate_above[t-1] "
          "entry t close excl sealed-lu/held, exit t+10 close defer dnS/suspension; trials=1")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1132 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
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
    print(f"EPS1132 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy()
    mask_new = mask_orig & np.isfinite(eps) & (eps > 0)
    for tag, bb in (("to2026-12-08", b8), ("to2026-12-11", b)):
        sl = slice(a, bb + 1)
        n0 = int(mask_orig[sl].sum()); n1 = int(mask_new[sl].sum())
        loss = int((mask_orig[sl] & np.isfinite(eps[sl]) & (eps[sl] <= 0)).sum())
        miss = int((mask_orig[sl] & ~np.isfinite(eps[sl])).sum())
        print(f"POOL1132 {tag} maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
              f"loss_eps<=0={loss}={loss/n0:.4f} eps_missing={miss} "
              f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_new={int((mask_new[sl].sum(1)>0).sum())}")

    # equal-weight control curve + weekly
    ew_eq = np.cumprod(1 + p.mret[a:b+1]); ew_eq = ew_eq / ew_eq[0]
    ew_w = h.weekly_log(ew_eq, dates)
    print(f"EW1132 term={ew_eq[-1]:.4f} mdd={h.mdd(ew_eq):.4f} weeks={len(ew_w)}")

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
            # paired-seed weekly log diff vs random control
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
        print(f"CURVE1132 {tag} ntr_seed0={ntr0} weeks={nw} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_med={t_self:.2f} vsEW_t_med={t_ew:.2f}{extra} "
              + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
        return tm, dm

    results = {}
    for cost in (0.0025, 0.005, 0.01):
        rand_eqs, rand_ntr = [], None
        for sd in range(30):
            eq, tr = h.run_cold(p, a, b, cost, sd, rand=True)
            rand_eqs.append(eq); rand_ntr = len(tr) if sd == 0 else rand_ntr
        rand_eqs = np.array(rand_eqs)
        summarize(f"rand_elig cost={cost:.4f}", rand_eqs, rand_ntr)
        for tag, mask in (("orig_maskA", mask_orig), ("new_eps_pos", mask_new)):
            p.maskA = mask
            eqs, ntr0, ntrs = [], None, []
            for sd in range(30):
                eq, tr = h.run_cold(p, a, b, cost, sd)
                eqs.append(eq); ntrs.append(len(tr))
                if sd == 0: ntr0 = len(tr)
            print(f"NTR1132 {tag} cost={cost:.4f} ntr_seed0={ntr0} ntr_med={np.median(ntrs):.0f} ntr_min={min(ntrs)} ntr_max={max(ntrs)}")
            results[(tag, cost)] = summarize(f"{tag} cost={cost:.4f}", eqs, ntr0, rand_eqs)
        p.maskA = mask_orig
    # truncated sensitivity at 0.5% (exclude placeholder days), same seeds
    for tag, mask in (("orig_maskA", mask_orig), ("new_eps_pos", mask_new)):
        p.maskA = mask
        terms, mdds, ntr0 = [], [], None
        for sd in range(30):
            eq, tr = h.run_cold(p, a, b8, 0.005, sd)
            terms.append(eq[-1]); mdds.append(h.mdd(eq))
            if sd == 0: ntr0 = len(tr)
        tm, t10, t90 = h.stats(terms)
        print(f"TRUNC1132 {tag} to2026-12-08 cost=0.0050 ntr_seed0={ntr0} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={np.median(mdds):.4f}")
    p.maskA = mask_orig
    o, n = results[("orig_maskA", 0.005)], results[("new_eps_pos", 0.005)]
    print(f"DELTA1132 cost=0.0050 term_med orig={o[0]:.4f} new={n[0]:.4f} diff={n[0]-o[0]:+.4f} "
          f"mdd_med orig={o[1]:.4f} new={n[1]:.4f} diff={n[1]-o[1]:+.4f}")
    print("ANCHOR1132 orig cost0.5% expected981/1125 term_med=1.9978 mdd_med=-0.2458 ntr_seed0=687")
    print("TRIALS1132 trials=1; one pre-registered filter epsTTM>0, 0 other changes, 0 search; "
          "note: filter motivated by 1125 audit of same sample, so in-sample/pseudo-OOS, true OOS unverified")
    print("NOTE1132 2026-12-09..11 isST placeholder False/amount NaN unverified (942), both legs alike, trunc sensitivity above; "
          "fin PIT pubDate<=signal (same-day pub intraday timing unverified); eps missing excluded; "
          "delisted final-crash completeness unverified; dividend adjustment unverified; Cf>=3 adjusted price, raw-price unverified; "
          "slippage beyond fixed cost unverified; 8-slot leg conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1132")

if __name__ == "__main__":
    main()
