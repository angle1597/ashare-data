#!/usr/bin/env python3
"""1198 cold eps-leg capacity: entry participation cap 5%/10% of entry-day
turnover, total capital C in {100k,1M,10M} CNY. Paper only, no orders.
Frozen leg = 1132: maskA & PIT epsTTM>0 (latest pubDate<=signal day t-1,
missing excluded), engine helper981 Panel/run_cold (8 slots, hold10,
gate above[t-1], signal t-1, entry t close excl sealed-lu/held, exit t+10
close defer dnS/suspension). eps mask build + summarize reused from
helper-2337/1132/run.py verbatim in structure.
Capacity model pre-fixed, no search (6 descriptive cells = 2 rates x 3 C):
slot target nominal = cap[j]*C (cap relative, compounds with curve);
entry cap = part*AMT[t,i] (p.AMT, unit checked below vs close*volume:
V is in lots so AMT/(C*V)~100 => AMT in CNY); invested fraction
f=min(1, cap/nominal), uninvested stays cash (0 return, no cost);
slot value during hold = cap*((1-f)+f*P[t]/P[ent]); exit cap*=1+f*(r-cost).
Exit NOT truncated (assumed fully sellable) -- optimistic, stated.
AMT NaN entries (2026-12-09..11) f=1, counted, unverified.
Main cost 0.5%; extra cells 0.25%/1% for no-cap and 10M@5%.
Anchors: no-cap eps 0.5% term_med ~1.9868, orig maskA ~1.9978 (1132).
30 seeds, paired (picks identical across capacity cells, only f/cap differ).
Panel helper942 ext to 2026-12-11 (12-09..11 isST placeholder False,
amount NaN unverified). Requires pyarrow (PYTHONPATH=/tmp/pylibs auto)."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def run_cold_cap(p, a, b, cost, seed, C=None, part=None):
    """run_cold verbatim + entry participation truncation. C=None => no cap
    (must reproduce run_cold exactly). Returns eq, trades, entry stats list
    of (f, nominal, amt, amt_nan)."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    entcap = [0.0]*K; frac = [1.0]*K
    eq = np.zeros(b-a+1); trades = []; estats = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1
                cap[j] *= (1 + frac[j]*(r-cost))
                trades.append((ent[j], t, i, float(r), float(entcap[j]), float(frac[j])))
                hold[j] = -1
        if t < b and p.above[t-1]:
            cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]
            held = {x for x in hold if x >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
                    amt = float(p.AMT[t, i]); nominal = float(cap[j]*C) if C else np.nan
                    if C is None:
                        f = 1.0
                    elif not np.isfinite(amt):
                        f = 1.0
                    else:
                        f = min(1.0, part*amt/nominal) if nominal > 0 else 1.0
                    frac[j] = f
                    estats.append((f, nominal, amt, int(not np.isfinite(amt))))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j]*((1-frac[j]) + frac[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]])
        eq[t-a] = v.sum()
    return eq, trades, estats

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1198 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(d[:4]) for d in ret_dates])
    print(f"WINDOW1198 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_amountNaN_unverified")
    # AMT unit check
    amt = p.AMT[a:b+1]; cv = (p.C*p.V)[a:b+1]
    va = amt[np.isfinite(amt) & (amt > 0)]
    m = np.isfinite(amt) & np.isfinite(cv) & (amt > 0) & (cv > 0)
    ratio = amt[m]/cv[m]
    print(f"AMT1198 unit_check AMT_med={np.median(va):.0f} AMT_p10={np.percentile(va,10):.0f} "
          f"AMT_p90={np.percentile(va,90):.0f} AMT_nan_cells={int(np.isnan(amt).sum())} "
          f"ratio_AMT_over_close_x_volume med={np.median(ratio):.2f} p10={np.percentile(ratio,10):.2f} "
          f"p90={np.percentile(ratio,90):.2f} => V in lots(100sh), AMT unit=CNY_yuan, use p.AMT directly")
    print("RULE1198 leg=maskA & PIT_epsTTM>0 (1132 frozen); capacity C in {100000,1000000,10000000} "
          "part in {0.05,0.10} entry-only truncation f=min(1,part*AMT[t,i]/(cap[j]*C)), cash remainder 0, "
          "exit assumed fully sellable (optimistic), AMT_NaN f=1 counted unverified; trials=6 descriptive cells, 0 search")

    # eps mask, verbatim 1132
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1198 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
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
    print(f"EPS1198 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy()
    mask_new = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b+1)
    print(f"POOL1198 maskA_cells={int(mask_orig[sl].sum())} eps_pos_cells={int(mask_new[sl].sum())} "
          f"kept={mask_new[sl].sum()/mask_orig[sl].sum():.4f}")

    ew_eq = np.cumprod(1 + p.mret[a:b+1]); ew_eq = ew_eq/ew_eq[0]
    ew_w = h.weekly_log(ew_eq, dates)
    print(f"EW1198 term={ew_eq[-1]:.4f} mdd={h.mdd(ew_eq):.4f} weeks={len(ew_w)}")

    def weekly_t(eqs, other_w=None):
        ts = []
        for k in range(len(eqs)):
            lw = h.weekly_log(eqs[k], dates); v = lw.values
            if other_w is not None:
                df = pd.concat([lw, other_w], axis=1, join='inner').dropna()
                v = (df.iloc[:, 0]-df.iloc[:, 1]).values
            ts.append(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
        return float(np.median(ts)), len(v)

    def summarize(tag, eqs, ntr0, rand_eqs=None):
        eqs = np.array(eqs); rets = eqs[:, 1:]/eqs[:, :-1]-1
        tm, t10, t90 = h.stats(eqs[:, -1]); dm, d10, d90 = h.stats([h.mdd(e) for e in eqs])
        seg = {nm: float(np.median([np.prod(1+rets[k, mm]) for k in range(len(eqs))]))
               for nm, mm in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
        yrs = {y: float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))]))
               for y in range(2021, 2027)}
        t_self, nw = weekly_t(eqs); t_ew, _ = weekly_t(eqs, ew_w)
        extra = ""
        if rand_eqs is not None:
            diffs = []
            for k in range(len(eqs)):
                lw = h.weekly_log(eqs[k], dates); rw = h.weekly_log(rand_eqs[k], dates)
                df = pd.concat([lw, rw], axis=1, join='inner').dropna()
                v = (df.iloc[:, 0]-df.iloc[:, 1]).values
                diffs.append(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
            extra = f" vsRAND_t_med={np.median(diffs):.2f}"
        med = np.median(eqs, axis=0); r = med[1:]/med[:-1]-1
        roll = {f"{y0}-{y0+1}": float(np.prod(1+r[(ret_yrs >= y0) & (ret_yrs <= y0+1)]))
                for y0 in range(2021, 2025)}
        print(f"CURVE1198 {tag} ntr_seed0={ntr0} weeks={nw} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_med={t_self:.2f} vsEW_t_med={t_ew:.2f}{extra} "
              + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
        return tm, dm

    def run_cell(tag, cost, C=None, part=None, rand_eqs=None):
        eqs, ntrs, all_est = [], [], []
        for sd in range(30):
            eq, tr, es = run_cold_cap(p, a, b, cost, sd, C, part)
            eqs.append(eq); ntrs.append(len(tr)); all_est.append(es)
        flat = [e for es in all_est for e in es]
        f_arr = np.array([e[0] for e in flat]); nom = np.array([e[1] for e in flat], float)
        amts = np.array([e[2] for e in flat], float); nans = int(sum(e[3] for e in flat))
        trunc = f_arr < 1-1e-12
        per_seed_share = [np.mean([e[0] < 1-1e-12 for e in es]) if es else 0 for es in all_est]
        if C is None:
            print(f"CAP1198 {tag} entries_pooled30={len(flat)} amt_nan_entries={nans} "
                  f"entry_AMT_med={np.nanmedian(amts):.0f} entry_AMT_p10={np.nanpercentile(amts,10):.0f} "
                  f"entry_AMT_p90={np.nanpercentile(amts,90):.0f} ntr_med={np.median(ntrs):.0f}")
        else:
            w_trunc = float(np.nansum((1-f_arr)*nom)/np.nansum(nom))
            print(f"CAP1198 {tag} entries_pooled30={len(flat)} trunc_entries={int(trunc.sum())} "
                  f"trunc_share={trunc.mean():.4f} trunc_share_seedmed={np.median(per_seed_share):.4f} "
                  f"mean_f={f_arr.mean():.4f} med_f={np.median(f_arr):.4f} "
                  f"med_f_trunc_only={np.median(f_arr[trunc]) if trunc.any() else float('nan'):.4f} "
                  f"mean_f_trunc_only={f_arr[trunc].mean() if trunc.any() else float('nan'):.4f} "
                  f"nominal_weighted_uninvested_share={w_trunc:.4f} amt_nan_entries_f1={nans} "
                  f"nominal_med={np.nanmedian(nom):.0f} nominal_p90={np.nanpercentile(nom,90):.0f} "
                  f"entry_AMT_med={np.nanmedian(amts):.0f} entry_AMT_p10={np.nanpercentile(amts,10):.0f} "
                  f"ntr_med={np.median(ntrs):.0f}")
        return summarize(tag, eqs, ntrs[0], rand_eqs)

    # random control 0.5% (same-engine elig, 1132 convention)
    rand_eqs, rand_ntr = [], None
    for sd in range(30):
        eq, tr = h.run_cold(p, a, b, 0.005, sd, rand=True)
        rand_eqs.append(eq); rand_ntr = len(tr) if sd == 0 else rand_ntr
    rand_eqs = np.array(rand_eqs)
    summarize("rand_elig cost=0.0050", rand_eqs, rand_ntr)

    # anchors: orig + eps no-cap 0.5%; cross-check run_cold_cap(C=None)==run_cold
    p.maskA = mask_orig
    eq_chk, _, _ = run_cold_cap(p, a, b, 0.005, 0)
    eq_ref, _ = h.run_cold(p, a, b, 0.005, 0)
    print(f"CHECK1198 run_cold_cap_nocap_vs_run_cold seed0 maxabsdiff={np.max(np.abs(eq_chk-eq_ref)):.3e}")
    res = {}
    res['orig_nocap'] = run_cell("orig_maskA_nocap cost=0.0050", 0.005, rand_eqs=rand_eqs)
    p.maskA = mask_new
    res['eps_nocap_05'] = run_cell("eps_nocap cost=0.0050", 0.005, rand_eqs=rand_eqs)
    for C in (100000, 1000000, 10000000):
        for part in (0.05, 0.10):
            res[(C, part)] = run_cell(f"eps C={C} part={part:.2f} cost=0.0050", 0.005, C, part, rand_eqs)
    for cost in (0.0025, 0.01):
        res[('nocap', cost)] = run_cell(f"eps_nocap cost={cost:.4f}", cost)
        res[('10M5', cost)] = run_cell(f"eps C=10000000 part=0.05 cost={cost:.4f}", cost, 10000000, 0.05)
    p.maskA = mask_orig
    base = res['eps_nocap_05'][0]
    print(f"ANCHOR1198 eps_nocap cost0.5% term_med={base:.4f} expected1132=1.9868 "
          f"orig_nocap term_med={res['orig_nocap'][0]:.4f} expected1132=1.9978")
    for C in (100000, 1000000, 10000000):
        for part in (0.05, 0.10):
            tm = res[(C, part)][0]
            print(f"DELTA1198 C={C} part={part:.2f} term_med={tm:.4f} vs_nocap={tm-base:+.4f} ratio={tm/base:.4f}")
    print("TRIALS1198 capacity cells 2x3=6 descriptive, 0 search, 0 parameter tuning; "
          "extra cost cells pre-fixed; leg itself pseudo-OOS per 1132, true OOS unverified")
    print("NOTE1198 exit not truncated (optimistic: sell side assumed fully executable); entry cap uses "
          "full entry-day AMT incl. own hypothetical volume (optimistic); no price impact beyond participation cap; "
          "100-share lot rounding ignored (binds at 100k, unverified); AMT NaN entries f=1 unverified; "
          "2026-12-09..11 isST placeholder False unverified; delisted final-crash/div adjustment/slippage beyond "
          "fixed cost unverified; 8-slot leg conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1198")

if __name__ == "__main__":
    main()
