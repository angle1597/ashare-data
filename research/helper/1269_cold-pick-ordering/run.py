#!/usr/bin/env python3
"""1269 cold-pool same-day candidate ordering when pool > free slots (paper only).

Frozen cold pool v2 = 62 maskA (main-board 3446 incl. delisted, PIT isST removed,
price>=3, listed>=120d, bad60==0, r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2;
gate t-1, entry t close, 8 slots hold 10d, sealed limit-up removed / limit-down
deferred, NO eps / NO stop). Engine ~/workspace/helper981/run.py Panel; run_cold
copied verbatim below with ONLY the pick step changed (asserted: random cell
seed0 eq+trades identical to helper981 run_cold at all 3 costs, and 30/30 seeds
at 0.5%). Panel ~/workspace/helper942/cache_full5_v3_ext.npz +
bs_aligned_v3_ext.npz (to 2026-12-11; 12-09..11 isST placeholder False,
amount/turnover NaN, unverified). 30 seeds. Anchor: random 0.5% terminal median
1.9978 reproduced and asserted.

Ordering cells PRE-SPECIFIED in the task spec before any result was seen, both
directions always reported (anti direction-picking), 5 cells total:
  random    = incumbent rng.choice without replacement (anchor)
  cap_asc   = PIT total market cap at signal day t-1 ascending (small first)
  cap_desc  = PIT total market cap at t-1 descending (large first)
  amt_asc   = amt20 (engine caliber, t-1) ascending (coldest first)
  amt_desc  = amt20 (t-1) descending
PIT cap = Cf[t-1] * latest totalShare with pubDate<=t-1 (same pubDate: max
statDate), from ~/workspace/ashare-data/research/data/cache_fin_bs.parquet
(1264: constructible, selected-trade coverage 100%). amt20 ordering within a
day is identical to amt20-percentile (pa) ordering. Deterministic cells: sort
by key, ties by panel index, missing key sorted last in BOTH directions
(counted); identical across seeds by construction, so their seed p10/p90 are
degenerate and paired diff vs random inherits only the random side's spread.
When pool <= free slots every cell takes the whole pool (ordering irrelevant);
binding day = entry-attempt day (gate open t-1, free>0, candidate pool nonempty
after held-exclusion) with pool > free slots. Binding stats reported first.
Motivation facts (not direction selection): 1263 amt20 mid tercile best / low
worst among selected; 1264 small-cap tercile contribution highest. Both
directions are still run and reported. Highest cell is NOT selected as a
parameter, frozen rule unchanged. trials=5 cells; historical ~15000 param-set
selection bias not removed; multiple comparisons uncorrected.
Offline: local files only. Needs pyarrow for parquet (falls back /tmp/pylibs)."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
try:
    import pyarrow  # noqa
except ImportError:
    if os.path.isdir('/tmp/pylibs'):
        sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
import importlib.util

ENG = os.path.expanduser('~/workspace/helper981/run.py')
spec = importlib.util.spec_from_file_location('eng981', ENG)
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
Panel, run_cold_ref, mdd, stats, weekly_log = eng.Panel, eng.run_cold, eng.mdd, eng.stats, eng.weekly_log
COSTS = [0.0025, 0.005, 0.01]
CELLS = ['random', 'cap_asc', 'cap_desc', 'amt_asc', 'amt_desc']

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

# ---- copied engine: helper981 run_cold verbatim except pick step + binding log ----
def run_cold_ord(p, a, b, cost, seed, cell, CAP, AMT20, rand=False):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    bind = dict(attempt=0, binding=0, pool_sum=0, free_sum=0, excess_sum=0,
                picks=0, picks_binding=0, missing_key_cand=0)
    pools, frees = [], []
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
                bind['attempt'] += 1; bind['pool_sum'] += len(cl); bind['free_sum'] += len(free)
                pools.append(len(cl)); frees.append(len(free))
                if len(cl) > len(free):
                    bind['binding'] += 1; bind['excess_sum'] += len(cl)-len(free)
                    bind['picks_binding'] += len(free)
                bind['picks'] += min(len(free), len(cl))
                if len(cl) > len(free):
                    if cell == 'random':
                        pick = list(rng.choice(cl, len(free), replace=False))
                    else:
                        key = CAP if cell.startswith('cap') else AMT20
                        vals = np.array([key[t-1, i] for i in cl], float)
                        bind['missing_key_cand'] += int((~np.isfinite(vals)).sum())
                        sgn = 1.0 if cell.endswith('asc') else -1.0
                        order = sorted(range(len(cl)),
                                       key=lambda k: (0, sgn*vals[k], cl[k]) if np.isfinite(vals[k])
                                       else (1, 0.0, cl[k]))
                        pick = [cl[k] for k in order[:len(free)]]
                else:
                    pick = list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    bind['pool_med'] = float(np.median(pools)) if pools else float('nan')
    bind['free_med'] = float(np.median(frees)) if frees else float('nan')
    bind['pool_max'] = int(max(pools)) if pools else 0
    return eq, trades, bind

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    cache, bsfile = f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz"
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in (cache, bsfile, fin_path):
        print(f"MANIFEST1269 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    p = Panel(cache, bsfile)
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1269 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={len(ret_dates)} panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_amount_turnover_NaN_unverified")
    print("CONV1269 cold=maskA_no_eps_no_stop 8slots hold10 lag1close gate_t-1; cells_prespecified_both_directions=random/cap_asc/cap_desc/amt_asc/amt_desc; cap=Cf[t-1]*totalShare_latest_pubDate<=t-1(same_pub_max_statDate); amt20=engine_20d_mean_Cf*V_at_t-1(order==pa_order_within_day); deterministic_tie=panel_index missing_key_last_both_directions; binding=attempt_day(gate_open,free>0,pool_nonempty)_with_pool>free; trials=5cells")

    # ---- PIT totalShare -> cap (1264 construction) ----
    fin = pd.read_parquet(fin_path)
    fin['totalShare'] = pd.to_numeric(fin['totalShare'], errors='coerce')
    fin = fin.sort_values(['code', 'pubDate', 'statDate'])
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    days_arr = np.array(p.days)
    TS = np.full((p.T, p.N), np.nan); matched = 0
    for code, g in fin.groupby('code'):
        sym = str(code).replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values.astype(str), days_arr, side='right') - 1
        vals = g['totalShare'].values.astype(float)
        TS[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    CAP = p.Cf * TS
    sl = slice(a, b+1)
    print(f"PIT1269 fin_rows={len(fin)} fin_codes_matched={matched}/{fin['code'].nunique()} panel_without_fin={p.N-matched} "
          f"totalShare_finite_frac elig={np.isfinite(TS[sl][p.elig[sl]]).mean():.6f} maskA={np.isfinite(TS[sl][p.maskA[sl]]).mean():.6f} maskA_cells={int(p.maskA[sl].sum())}")
    # amt20 engine caliber (981 Panel.build)
    AMTc = np.where(p.traded, p.Cf*np.nan_to_num(p.V), 0.0)
    cs = np.cumsum(AMTc, 0, dtype=float); AMT20 = cs.copy()
    AMT20[20:] = cs[20:] - cs[:-20]; AMT20 = AMT20/20

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    def seg_yr(eqs):
        rets = eqs[:, 1:]/eqs[:, :-1] - 1
        seg = [float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
               for m in (ret_yrs <= 2023, ret_yrs >= 2024)]
        yrs = [float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))]))
               for y in range(2021, 2027)]
        return seg, yrs
    def wk_t(eqs):
        ts, te = [], []
        for k in range(len(eqs)):
            lw = weekly_log(eqs[k], dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            diff = (df.iloc[:, 0]-df.iloc[:, 1]).values
            te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        return float(np.median(ts)), float(np.median(te)), len(ew_w)
    print(f"EW1269 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f} "
          + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), seg_yr(ew[None, :])[1]))
          + f" seg21-23={seg_yr(ew[None,:])[0][0]:.4f} seg24-26={seg_yr(ew[None,:])[0][1]:.4f}")

    # ---- run 5 cells x 3 costs x 30 seeds ----
    store, binds, ntrs = {}, {}, {}
    for cell in CELLS:
        for cost in COSTS:
            eqs, bl, nl = [], [], []
            for sd in range(30):
                eq, tr, bind = run_cold_ord(p, a, b, cost, sd, cell, CAP, AMT20)
                eqs.append(eq); bl.append(bind); nl.append(len(tr))
                if cell == 'random' and sd == 0:
                    eq_ref, tr_ref = run_cold_ref(p, a, b, cost, 0)
                    assert np.array_equal(eq, eq_ref) and tr == tr_ref, (cost,)
                if cell == 'random' and cost == 0.005:
                    eq_ref, tr_ref = run_cold_ref(p, a, b, cost, sd)
                    assert np.array_equal(eq, eq_ref) and tr == tr_ref, (sd,)
            store[(cell, cost)] = np.array(eqs); binds[(cell, cost)] = bl; ntrs[(cell, cost)] = nl
    print("ASSERT1269 copied_engine random seed0 eq+trades identical to helper981 run_cold at 3 costs; 30/30 seeds identical at 0.5%")
    med05 = float(np.median(store[('random', 0.005)][:, -1]))
    assert abs(med05 - 1.9978) < 5e-5, med05
    print(f"ASSERT1269 anchor random 0.5% term_med={med05:.4f} expected~1.9978 match4dp seed0_closed={ntrs[('random',0.005)][0]}")

    # ---- binding days first (0.5%; binding path is cost-independent given cell/seed) ----
    for cell in CELLS:
        bl = binds[(cell, 0.005)]
        att = np.array([x['attempt'] for x in bl], float); bnd = np.array([x['binding'] for x in bl], float)
        share = bnd/att
        print(f"BIND1269 {cell} attempt_days_med={np.median(att):.1f} binding_days_med={np.median(bnd):.1f} binding_days_p10={np.percentile(bnd,10):.1f} binding_days_p90={np.percentile(bnd,90):.1f} "
              f"binding_share_of_attempt_med={np.median(share):.4f} binding_share_p10={np.percentile(share,10):.4f} binding_share_p90={np.percentile(share,90):.4f} "
              f"pool_med_of_med={np.median([x['pool_med'] for x in bl]):.1f} pool_max_med={np.median([x['pool_max'] for x in bl]):.1f} free_med_of_med={np.median([x['free_med'] for x in bl]):.1f} "
              f"pool_mean_med={np.median([x['pool_sum']/x['attempt'] for x in bl]):.2f} free_mean_med={np.median([x['free_sum']/x['attempt'] for x in bl]):.2f} "
              f"excess_candidates_med={np.median([x['excess_sum'] for x in bl]):.1f} picks_med={np.median([x['picks'] for x in bl]):.1f} picks_on_binding_days_med={np.median([x['picks_binding'] for x in bl]):.1f} "
              f"picks_binding_share_med={np.median([x['picks_binding']/x['picks'] for x in bl]):.4f} missing_key_cand_med={np.median([x['missing_key_cand'] for x in bl]):.1f}")

    # ---- per-cell summary ----
    for cell in CELLS:
        for cost in COSTS:
            eqs = store[(cell, cost)]
            tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
            seg, yrs = seg_yr(eqs); ts_, te_, nw = wk_t(eqs)
            print(f"CELL1269 {cell} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
                  + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs))
                  + f" weekly_t_self_med={ts_:.2f} vsEW_t_med={te_:.2f} nweeks={nw} ntr_med={np.median(ntrs[(cell,cost)]):.1f} ntr_min={min(ntrs[(cell,cost)])} ntr_max={max(ntrs[(cell,cost)])}")
    # ---- paired diff vs random (same seed), all costs ----
    for cell in CELLS[1:]:
        for cost in COSTS:
            diff = store[(cell, cost)][:, -1] - store[('random', cost)][:, -1]
            ldiff = np.log(store[(cell, cost)][:, -1]) - np.log(store[('random', cost)][:, -1])
            print(f"PAIR1269 {cell}_minus_random cost={cost:.3%} term_diff_med={np.median(diff):.4f} p10={np.percentile(diff,10):.4f} p90={np.percentile(diff,90):.4f} "
                  f"min={diff.min():.4f} max={diff.max():.4f} log_diff_med={np.median(ldiff):.4f} seeds_cell_gt_random={int((diff>0).sum())}/30")
    # paired weekly log-diff t per seed (0.5%), cell vs random same seed
    rand_w = [weekly_log(store[('random', 0.005)][k], dates) for k in range(30)]
    for cell in CELLS[1:]:
        ts = []
        for k in range(30):
            lw = weekly_log(store[(cell, 0.005)][k], dates)
            df = pd.concat([lw, rand_w[k]], axis=1, join='inner').dropna()
            diff = (df.iloc[:, 0]-df.iloc[:, 1]).values
            ts.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))) if diff.std(ddof=1) > 0 else np.nan)
        print(f"PAIRWK1269 {cell}_vs_random cost=0.500% weekly_logdiff_t_per_seed_med={np.nanmedian(ts):.2f} p10={np.nanpercentile(ts,10):.2f} p90={np.nanpercentile(ts,90):.2f} seeds_t_pos={int((np.array(ts)>0).sum())}/30")
    # deterministic degeneracy check
    for cell in CELLS[1:]:
        eqs = store[(cell, 0.005)]
        print(f"DEGEN1269 {cell} distinct_terminal_values_30seeds={len(np.unique(np.round(eqs[:,-1],12)))} distinct_eq_curves={len(np.unique(np.round(eqs,12),axis=0))}")
    # random-cold control (elig pool, no maskA), 0.5%, for P2 table
    eqs, nl = [], []
    for sd in range(30):
        eq, tr, _ = run_cold_ord(p, a, b, 0.005, sd, 'random', CAP, AMT20, rand=True)
        eqs.append(eq); nl.append(len(tr))
    eqs = np.array(eqs); seg, yrs = seg_yr(eqs); ts_, te_, _ = wk_t(eqs)
    print(f"CTRL1269 random_cold_elig cost=0.500% term_med={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
          f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} yr2026={yrs[5]:.4f} weekly_t_self_med={ts_:.2f} vsEW_t_med={te_:.2f} ntr_med={np.median(nl):.1f}")
    # rolling 24m on random median curve (pseudo-OOS), 0.5%
    med_curve = np.median(store[('random', 0.005)], axis=0); r = med_curve[1:]/med_curve[:-1]-1
    rolls = []
    for y0 in range(2021, 2025):
        m = (ret_yrs >= y0) & (ret_yrs <= y0+1); rolls.append(float(np.prod(1+r[m])))
    print("ROLL1269 random 24m_median_curve_cost0.500% " + " ".join(f"{y0}-{y0+1}={v:.4f}" for y0, v in zip(range(2021, 2025), rolls)) + " pseudo_OOS")
    print("TRIALS1269 trials=5 cells (random anchor + cap asc/desc + amt20 asc/desc, directions pre-specified in task spec, both directions reported); highest cell not selected, frozen rule unchanged; multiple comparisons uncorrected; historical ~15000 param-set selection bias not removed")
    print("NOTE1269 deterministic cells identical across seeds by construction (tie=panel index), seed p10/p90 degenerate, paired diff spread comes from random side only; ordering only binds on binding days, other days all cells take whole pool but holdings paths diverge after first differing pick so binding counts differ by cell; PIT cap pubDate intraday timing and cache restatement/backfill unverified, Cf dividend adjustment unverified so cap level approximate (within-day rank only matters here); amt20 ordering == pa ordering within day; 2026-12-09..11 placeholder unverified; delisted final-crash completeness, slippage beyond fixed cost, true OOS unverified. Paper only, no orders, no passing candidate claimed unless stated in report.")
    print("DONE1269")

if __name__ == '__main__':
    main()
