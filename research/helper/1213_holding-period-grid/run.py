#!/usr/bin/env python3
"""1213 epscold holding-period grid 5/10/15/20d. Descriptive only, no selection.
Only holding period changes vs frozen epscold (1203/1132: maskA & PIT epsTTM>0,
8 slots, gate t-1, lag1 close entry, sealed-limit-up excluded at entry,
exit at entry+hold close deferred while suspended/limit-down-sealed, forced
at window end; T+1 satisfied hold>=5). 30 seeds, costs 0.25/0.5/1%.
Panel 942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified).
Window 2021-01-04..2026-12-11. Anchor hold10 asserted 2.3912/1.9868/1.3652.
Random control per hold at 0.5% (engine rand elig pool, same gate/slots/hold).
Grid = 4 holds x 3 costs = 12 configs reported in full, none selected.
Requires pyarrow (/tmp/pylibs auto-added). Offline, paper only."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, p): return float(np.percentile(np.asarray(v, float), p))

def run_cold_hold(p, a, b, cost, seed, hold_days, rand=False):
    """eng.run_cold verbatim except exd=t+hold_days (was t+10)."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t-1]:
            base = p.elig[t-1] if rand else p.maskA[t-1]
            cand = np.where(base & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+hold_days; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1213 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1213 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1213 epscold frozen (maskA&PIT_epsTTM>0, 8slot, gate t-1, lag1 close entry, "
          "sealed-LU excluded, exit entry+hold close deferred if suspended/LD-sealed, forced at end, "
          "T+1 ok); ONLY hold in {5,10,15,20} varies; 30 seeds; costs 0.25/0.5/1%; "
          "descriptive grid, no parameter selection; rand control 0.5% per hold (elig pool)")
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b+1)
    print(f"POOL1213 fin_codes_matched={matched}/{fin['code'].nunique()} maskA_cells={int(mask_orig[sl].sum())} "
          f"eps_pos_cells={int(mask_eps[sl].sum())} kept={mask_eps[sl].sum()/mask_orig[sl].sum():.4f} "
          f"signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1213 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp10 = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    p.maskA = mask_eps
    store = {}
    for hold in (5, 10, 15, 20):
        for cost in eng.COSTS:
            eqs, ntrs, alltr = [], [], []
            for sd in range(30):
                eq, tr = run_cold_hold(p, a, b, cost, sd, hold)
                eqs.append(eq); ntrs.append(len(tr)); alltr.append(tr)
            eqs = np.array(eqs); store[(hold, cost)] = eqs
            tm = med(eqs[:, -1])
            if hold == 10:
                assert abs(tm - exp10[cost]) < 5e-5, (cost, tm)
            mdds = [eng.mdd(e) for e in eqs]
            # per-trade gross stats pooled over seeds (descriptive; overlapping, not independent)
            rs = np.array([t[3] for tr in alltr for t in tr])
            hd = np.array([t[1]-t[0] for tr in alltr for t in tr], float)
            defer = float((hd > hold).mean()); forced = float(np.mean(
                [t[1] == b and t[1]-t[0] < hold for tr in alltr for t in tr]))
            rets = eqs[:, 1:]/eqs[:, :-1]-1
            print(f"GRID1213 hold={hold} cost={cost:.3%} term_med={tm:.4f} term_p10={pct(eqs[:,-1],10):.4f} "
                  f"term_p90={pct(eqs[:,-1],90):.4f} seeds_ge2={int((eqs[:,-1]>=2).sum())}/30 "
                  f"mdd_med={med(mdds):.4f} mdd_p10={pct(mdds,10):.4f} mdd_p90={pct(mdds,90):.4f} "
                  f"ntr_med={np.median(ntrs):.1f} ntr_seed0={ntrs[0]} "
                  f"trade_gross_mean={rs.mean():.4f} trade_gross_med={np.median(rs):.4f} "
                  f"trade_win={float((rs>cost).mean()):.4f} actual_hold_med={np.median(hd):.1f} "
                  f"actual_hold_mean={hd.mean():.2f} defer_share={defer:.4f} forced_end_share={forced:.4f} "
                  f"vol_med={med(rets.std(axis=1, ddof=1)*np.sqrt(252)):.4f} "
                  f"sharpe_med={med(rets.mean(axis=1)/rets.std(axis=1, ddof=1)*np.sqrt(252)):.4f} "
                  f"zero_ret_day_share_med={med((rets==0).mean(axis=1)):.4f}"
                  + (f" anchor10_expected={exp10[cost]:.4f}" if hold == 10 else ""))
            eng.summarize(f"hold{hold} cost={cost:.3%}", eqs, dates, ret_yrs, ew_w)
    print("ASSERT1213 hold10 0.25/0.5/1% = 2.3912/1.9868/1.3652 match 4dp (1203 anchor)")
    # paired vs hold10 at 0.5% (same seeds; descriptive, not selection)
    base = store[(10, 0.005)]
    for hold in (5, 15, 20):
        e = store[(hold, 0.005)]
        ratio = e[:, -1]/base[:, -1]
        mdd_d = np.array([eng.mdd(x) for x in e]) - np.array([eng.mdd(x) for x in base])
        ts = []
        for k in range(30):
            lw = eng.weekly_log(e[k], dates); rw = eng.weekly_log(base[k], dates)
            df = pd.concat([lw, rw], axis=1, join='inner').dropna()
            d = (df.iloc[:, 0]-df.iloc[:, 1]).values
            ts.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
        print(f"PAIR1213 hold{hold}_vs_hold10 cost=0.500% term_ratio_med={med(ratio):.4f} "
              f"ratio_p10={pct(ratio,10):.4f} ratio_p90={pct(ratio,90):.4f} seeds_ge={int((ratio>=1).sum())}/30 "
              f"mdd_diff_med={med(mdd_d):+.4f} seeds_shallower={int((mdd_d>0).sum())}/30 "
              f"weekly_logdiff_t_med={med(ts):.2f} t_p10={pct(ts,10):.2f} t_p90={pct(ts,90):.2f}")
    # random control per hold 0.5%
    p.maskA = mask_orig
    for hold in (5, 10, 15, 20):
        eqs, ntrs = [], []
        for sd in range(30):
            eq, tr = run_cold_hold(p, a, b, 0.005, sd, hold, rand=True)
            eqs.append(eq); ntrs.append(len(tr))
        eqs = np.array(eqs)
        print(f"RAND1213 hold={hold} cost=0.500% term_med={med(eqs[:,-1]):.4f} term_p10={pct(eqs[:,-1],10):.4f} "
              f"term_p90={pct(eqs[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in eqs]):.4f} ntr_med={np.median(ntrs):.1f} "
              f"eps_over_rand_medfac={med(store[(hold,0.005)][:,-1])/med(eqs[:,-1]):.4f}")
        eng.summarize(f"rand-hold{hold} cost=0.500%", eqs, dates, ret_yrs, ew_w)
    print("TRIALS1213 grid=4 holds x 3 costs = 12 configs + 4 rand controls, all reported, "
          "none selected (descriptive only, do not pick best hold from this table); "
          "eps filter frozen 1132, engine 981/1203, panel 942 ext; hist ~15000 param sets bias not removed")
    print("NOTE1213 hold change also changes turnover/slot occupancy/gate exposure (not a pure "
          "per-trade horizon effect); shorter hold = more trades = more cost drag; exit deferred "
          "while suspended/LD-sealed so actual hold > nominal for defer_share of trades; entry "
          "sealed-LU excluded, entry close fill/slippage beyond fixed cost unverified; legs selected "
          "knowing 2021-2026 in-sample/pseudo-OOS, true OOS unverified; 2026 incomplete to 2026-12-11; "
          "fin PIT pubDate<=signal (same-day intraday timing unverified); 2026-12-09..11 isST "
          "placeholder False/amount NaN unverified (942); delisted final-crash completeness, dividend "
          "adjustment unverified; per-trade pooled stats overlapping across seeds/slots, not independent; "
          "8 slots conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1213")

if __name__ == "__main__":
    main()
