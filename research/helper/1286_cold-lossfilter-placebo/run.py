#!/usr/bin/env python3
"""1286 cold-pool loss-filter placebo: is the 1274 netProfit>0 filter gain
compatible with random removal of the same number of candidates?

Frozen (1274 verbatim): 62 maskA (main-board 3446 incl delisted, PIT isST
excl, price>=3, listed>=120d, bad60==0, elig-inner r20 pct>0.6 & off60
pct<=0.2 & amt20 pct<=0.2); gate main EW>MA20 judged t-1, entry t close,
8 slots hold10 close sell, sealed-LU excl / LD-suspension defer, random pick
when pool>free slots. Engine helper981 Panel+run_cold; panel helper942 ext
to 2026-12-11 (2026-12-09..11 isST placeholder False, amount missing,
unverified). np filter = maskA & PIT latest-report (pubDate<=signal t-1)
netProfit>0 (YTD cumulative, not TTM), 1274: term med 2.1316 / mdd -0.1950 /
ntr med 620 @0.5%, pool loss share 2976/8450=0.3522, paired weekly-diff t
vs anchor 0.21. Anchor (no filter) 1.9978 / -0.2458 / 687 seed0.

Placebo design, declared before running (one design, no variants searched):
for EVERY signal day s (whole panel), remove EXACTLY as many maskA[s]
candidates as the np filter removes that day (k_s = #{maskA[s] & not np>0}),
chosen uniformly without replacement from maskA[s] (placebo seed
1286000+j, j=0..499; 500 reps >= the 200 required). Kept pool size per day
is therefore identical to np day by day, not merely the same overall share.
Each placebo mask is run with the same 30 picking seeds 0..29 @0.5% as
anchor/np, and the SAME statistic is taken: median over the 30 seeds
(term, mdd, segments, years, weekly t, paired-vs-anchor diffs, rolling).
np's 30-seed median is located in the 500 placebo medians:
pctile=100*(#{plac<x}+0.5*#{plac==x})/500, empirical one-sided
p=(1+#{plac>=x})/501 (add-one; for mdd, >= means shallower/better).
p uncorrected across the several located statistics; 500 reps are seed draws
on one fixed history, not a sampling distribution over histories; the rule
and the np definition were selected on known 2021-2026 results under hist
~15000 param-set search, bias not removed. Placebo @0.5% only (declared);
anchor/np also @0.25/1% for the P2 table. Descriptive only: no frozen-rule
change (1216 memo: cold single leg not upgraded). Fast engine = run_cold
copy with precomputed candidate arrays + rng.choice on ndarray, asserted
eq-identical to engine run_cold (anchor/np seeds0-2, placebo0 seeds0-1).
Offline; pyarrow from /tmp/pylibs if present. Paper only, no orders."""
import os, sys, time, hashlib, warnings, importlib.util, multiprocessing as mp
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

N_PLACEBO = 500
P = A = B = None
WEEK_PAIRS = EW_W = None
SEG_MASKS = YR_MASKS = ROLL_MASKS = None
POOL_ROWS = POOL_COLS = POOL_NPPOS = DAY_START = KEEP_N = None
ANCH_W = ANCH_TERM = ANCH_MDD = None

def run_fast(cand_by_t, cost, seed, keep_trades=False):
    """run_cold copy; only change: precomputed candidate arrays + rng.choice
    on ndarray (same values/order -> same picks, asserted vs engine)."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
    entcap = [0.0] * K; eq = np.zeros(B - A + 1); trades = []; ntr = 0
    traded, dnS, above, Pm = P.traded, P.dnS, P.above, P.P
    for t in range(A, B + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == B):
                r = Pm[t, i] / Pm[ent[j], i] - 1; cap[j] *= (1 + r - cost); ntr += 1
                if keep_trades:
                    trades.append((ent[j], t, i, float(r), float(entcap[j])))
                hold[j] = -1
        if t < B and above[t - 1]:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                cand = cand_by_t[t]
                held = [x for x in hold if x >= 0]
                cl = cand[~np.isin(cand, held)] if held else cand
                if len(cl):
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j] * Pm[t, hold[j]] / Pm[ent[j], hold[j]]
        eq[t - A] = v.sum()
    return eq, (trades if keep_trades else ntr)

def cand_from_mask(mask):
    cand = [None] * (B + 1)
    for t in range(A, B):
        cand[t] = np.where(mask[t - 1] & P.traded[t] & ~P.luS[t])[0]
    cand[B] = np.empty(0, dtype=int)
    return cand

def placebo_kept_idx(j):
    """Original pool-cell indices kept by placebo j: per signal day keep
    exactly KEEP_N[s] of maskA[s], uniform without replacement (random keys,
    within-day rank)."""
    rng = np.random.default_rng(1286000 + j)
    keys = rng.random(len(POOL_ROWS))
    order = np.lexsort((-keys, POOL_ROWS))          # by day, then key desc
    rows_sorted = POOL_ROWS[order]
    pos = np.arange(len(POOL_ROWS)) - DAY_START[rows_sorted]
    keep_sorted = pos < KEEP_N[rows_sorted]
    return order[keep_sorted]

def cand_from_kept_idx(idx):
    rows, cols = POOL_ROWS[idx], POOL_COLS[idx]
    order = np.argsort(rows, kind='stable')
    rows, cols = rows[order], cols[order]
    cand = [None] * (B + 1); cand[B] = np.empty(0, dtype=int)
    ptr = int(np.searchsorted(rows, A - 1))
    for s in range(A - 1, B):
        k = int(KEEP_N[s]); day_cols = np.sort(cols[ptr:ptr + k]); ptr += k
        t = s + 1
        cand[t] = day_cols[P.traded[t, day_cols] & ~P.luS[t, day_cols]]
    return cand

def weekly_logs(eqs):
    le = np.log(np.maximum(eqs, 1e-12))
    return le[:, WEEK_PAIRS[1]] - le[:, WEEK_PAIRS[0]]

def t_rows(x):
    return x.mean(1) / (x.std(1, ddof=1) / np.sqrt(x.shape[1]))

def summarize(eqs, ntrs):
    eqs = np.asarray(eqs, float); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    mdds = np.array([h.mdd(e) for e in eqs]); lw = weekly_logs(eqs)
    out = dict(term_med=float(np.median(eqs[:, -1])),
               term_p10=float(np.percentile(eqs[:, -1], 10)),
               term_p90=float(np.percentile(eqs[:, -1], 90)),
               term_min=float(eqs[:, -1].min()), term_max=float(eqs[:, -1].max()),
               mdd_med=float(np.median(mdds)),
               mdd_p10=float(np.percentile(mdds, 10)),
               mdd_p90=float(np.percentile(mdds, 90)),
               t_self_med=float(np.median(t_rows(lw))),
               t_ew_med=float(np.median(t_rows(lw - EW_W))),
               ntr_med=float(np.median(ntrs)), ntr_seed0=int(ntrs[0]),
               ntr_min=int(min(ntrs)), ntr_max=int(max(ntrs)))
    for nm, m in SEG_MASKS:
        vals = np.prod(1 + rets[:, m], axis=1)
        out[f'seg{nm}'] = float(np.median(vals))
        out[f'seg{nm}_p10'] = float(np.percentile(vals, 10))
        out[f'seg{nm}_p90'] = float(np.percentile(vals, 90))
    for nm, m in YR_MASKS:
        out[f'yr{nm}'] = float(np.median(np.prod(1 + rets[:, m], axis=1)))
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
    for nm, m in ROLL_MASKS:
        out[f'roll{nm}'] = float(np.prod(1 + r[m]))
    if ANCH_W is not None:
        out['t_vs_anchor_med'] = float(np.median(t_rows(lw - ANCH_W)))
        out['dterm_vs_anchor_med'] = float(np.median(eqs[:, -1] - ANCH_TERM))
        out['dmdd_vs_anchor_med'] = float(np.median(mdds - ANCH_MDD))
        out['seeds_term_above_anchor'] = int((eqs[:, -1] > ANCH_TERM).sum())
        out['seeds_mdd_better_anchor'] = int((mdds > ANCH_MDD).sum())
    return out

def placebo_one(j):
    idx = placebo_kept_idx(j)
    cand = cand_from_kept_idx(idx)
    eqs, ntrs = [], []
    for sd in range(30):
        eq, ntr = run_fast(cand, 0.005, sd)
        eqs.append(eq); ntrs.append(ntr)
    out = summarize(eqs, ntrs)
    out['j'] = j
    out['kept_overlap_nppos_share'] = float(POOL_NPPOS[idx].mean())
    out['kept_cells'] = int(len(idx))
    return out

def curve_line(tag, s, extra=""):
    return (f"{tag} term_med={s['term_med']:.4f} p10={s['term_p10']:.4f} p90={s['term_p90']:.4f} "
            f"min={s['term_min']:.4f} max={s['term_max']:.4f} mdd_med={s['mdd_med']:.4f} "
            f"mdd_p10={s['mdd_p10']:.4f} mdd_p90={s['mdd_p90']:.4f} "
            f"seg21-23={s['seg21-23']:.4f} seg21-23_p10={s['seg21-23_p10']:.4f} seg21-23_p90={s['seg21-23_p90']:.4f} "
            f"seg24-26={s['seg24-26']:.4f} seg24-26_p10={s['seg24-26_p10']:.4f} seg24-26_p90={s['seg24-26_p90']:.4f} "
            + " ".join(f"yr{y}={s[f'yr{y}']:.4f}" for y in range(2021, 2027))
            + f" weekly_t_self_med={s['t_self_med']:.2f} vsEW_t_med={s['t_ew_med']:.2f} "
            f"ntr_med={s['ntr_med']:.1f} ntr_seed0={s['ntr_seed0']} ntr_min={s['ntr_min']} ntr_max={s['ntr_max']} "
            + " ".join(f"roll{k}={s[f'roll{k}']:.4f}" for k in
                       ('2021-2022', '2022-2023', '2023-2024', '2024-2025')) + extra)

def dist_line(tag, v):
    v = np.asarray(v, float); qs = [1, 5, 10, 25, 50, 75, 90, 95, 99]
    return (f"{tag} n={len(v)} mean={v.mean():.4f} sd={v.std(ddof=1):.4f} min={v.min():.4f} "
            + " ".join(f"q{q}={np.percentile(v, q):.4f}" for q in qs) + f" max={v.max():.4f}")

def locate(tag, plac, x):
    r = np.asarray(plac, float)
    pct = 100.0 * ((r < x).sum() + 0.5 * (r == x).sum()) / len(r)
    ge = int((r >= x).sum()); p_emp = (1 + ge) / (len(r) + 1)
    print(f"LOCATE1286 {tag} x={x:.4f} placebo_pctile={pct:.2f} placebo_ge={ge}/{len(r)} p_emp_addone={p_emp:.4f}")
    return pct, ge, p_emp

def main():
    global P, A, B, WEEK_PAIRS, EW_W, SEG_MASKS, YR_MASKS, ROLL_MASKS
    global POOL_ROWS, POOL_COLS, POOL_NPPOS, DAY_START, KEEP_N
    global ANCH_W, ANCH_TERM, ANCH_MDD
    t_start = time.time()
    ext = os.path.expanduser('~/workspace/helper942')
    P = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in P.files + [fin_path]:
        print(f"MANIFEST1286 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    A = P.di["2021-01-04"]; B = P.di["2026-12-11"]
    dates = P.days[A:B + 1]; ret_yrs = np.array([int(d[:4]) for d in dates[1:]])
    print(f"WINDOW1286 {dates[0]}..{dates[-1]} ndays={B-A+1} nrets={len(dates)-1} "
          f"panel={P.days[0]}..{P.days[-1]} T={P.T} N={P.N} main={int(P.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_amount_missing_unverified")
    print("CONV1286 anchor=maskA no filter; np=maskA&PIT latest-report netProfit>0 (pubDate<=signal t-1, "
          "YTD cumulative not TTM); placebo500: every signal day s remove exactly k_s=#{maskA[s] & not np>0} "
          "uniformly w/o replacement from maskA[s] (seed1286000+j), kept pool size/day identical to np; "
          "each placebo 30 picking seeds0-29 @0.5%, statistic=30-seed median, same as np; "
          "pctile=100*(#plac<x+0.5#plac==x)/500 p=(1+#plac>=x)/501 uncorrected; gate EW>MA20 t-1, "
          "t close entry, 8slot hold10, sealedLU excl/LD-susp defer; descriptive only, no frozen change")

    # PIT latest-report netProfit (1274 build, np only)
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'statDate', 'netProfit'])
    fin['netProfit'] = pd.to_numeric(fin['netProfit'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin['statDate'] = fin['statDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate', 'statDate'])
    days_arr = np.array(P.days); sym_idx = {s: i for i, s in enumerate(P.syms)}
    npv = np.full((P.T, P.N), np.nan); matched = 0
    for code, g in fin.groupby('code', sort=False):
        sym = code.replace('.', '')
        if sym not in sym_idx:
            continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        ok = k >= 0; kk = np.maximum(k, 0)
        npv[:, sym_idx[sym]] = np.where(ok, g['netProfit'].values.astype(float)[kk], np.nan)
    print(f"FIN1286 rows={len(fin)} codes={fin['code'].nunique()} matched_to_panel={matched} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} netProfit_nan={int(fin['netProfit'].isna().sum())}")

    base = P.maskA.copy()
    np_pos = np.isfinite(npv) & (npv > 0)
    np_mask = base & np_pos
    for nm, sl in (('window_slice_a..b', slice(A, B + 1)), ('engine_signal_a-1..b-1', slice(A - 1, B)),
                   ('whole_panel', slice(0, P.T))):
        n0 = int(base[sl].sum()); kept = int(np_mask[sl].sum())
        loss = int((base[sl] & np.isfinite(npv[sl]) & (npv[sl] <= 0)).sum())
        miss = int((base[sl] & ~np.isfinite(npv[sl])).sum())
        print(f"POOL1286 {nm} maskA_cells={n0} np_kept={kept} kept_share={kept/n0:.4f} "
              f"np_removed={n0-kept} removed_share={(n0-kept)/n0:.4f} loss_cells={loss} missing_cells={miss} "
              f"signal_days_anchor={int((base[sl].sum(1)>0).sum())} signal_days_np={int((np_mask[sl].sum(1)>0).sum())}")
    pool_n = base.sum(1); KEEP_N = np_mask.sum(1)
    print(f"REMOVAL1286 per_day pool_n_med={np.median(pool_n[A-1:B]):.1f} keep_n_med={np.median(KEEP_N[A-1:B]):.1f} "
          f"removed_n_med={np.median((pool_n-KEEP_N)[A-1:B]):.1f} days_pool_gt0={int((pool_n[A-1:B]>0).sum())} "
          f"days_keep_eq_pool={int((KEEP_N[A-1:B]==pool_n[A-1:B]).sum())} "
          f"days_keep_eq0_pool_gt0={int(((KEEP_N[A-1:B]==0)&(pool_n[A-1:B]>0)).sum())} "
          f"(engine signal days a-1..b-1; placebo removes exactly pool_n-keep_n per day)")

    POOL_ROWS, POOL_COLS = np.where(base)
    POOL_NPPOS = np_pos[POOL_ROWS, POOL_COLS]
    DAY_START = np.zeros(P.T + 1, dtype=int)
    np.cumsum(pool_n, out=DAY_START[1:])
    assert DAY_START[-1] == len(POOL_ROWS) and int(KEEP_N.sum()) == int(np_mask.sum())

    ew = np.concatenate([[1.0], np.cumprod(1 + P.mret[A + 1:B + 1])])
    ew_w = h.weekly_log(ew, dates)
    ew_y = {y: float(np.prod(1 + P.mret[A + 1:B + 1][ret_yrs == y])) for y in range(2021, 2027)}
    print(f"EW1286 term={ew[-1]:.4f} mdd={h.mdd(ew):.4f} nweeks={len(ew_w)} "
          + " ".join(f"yr{y}={ew_y[y]:.4f}" for y in range(2021, 2027)))
    dts = pd.to_datetime(dates)
    assert max(dts.dayofweek) <= 4
    bin_end = dts + pd.to_timedelta(4 - dts.dayofweek, unit='D')
    all_bins = pd.date_range(bin_end[0], bin_end[-1], freq='7D')
    last_idx = {be: i for i, be in enumerate(bin_end)}
    bin_idx = np.array([last_idx.get(be, -1) for be in all_bins])
    ok = (bin_idx[:-1] >= 0) & (bin_idx[1:] >= 0)
    WEEK_PAIRS = (bin_idx[:-1][ok], bin_idx[1:][ok])
    le = np.log(np.maximum(ew, 1e-12))
    EW_W = le[WEEK_PAIRS[1]] - le[WEEK_PAIRS[0]]
    assert len(EW_W) == len(ew_w) and np.allclose(EW_W, ew_w.values)
    print(f"WEEK1286 ncal_week_bins={len(all_bins)} nempty_bins={int((bin_idx<0).sum())} "
          f"nweekly_rets={len(EW_W)} vectorised==weekly_log asserted on EW")
    SEG_MASKS = [("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)]
    YR_MASKS = [(str(y), ret_yrs == y) for y in range(2021, 2027)]
    ROLL_MASKS = [(f"{y0}-{y0+1}", (ret_yrs >= y0) & (ret_yrs <= y0 + 1)) for y0 in range(2021, 2025)]

    cand_anchor, cand_np, cand_elig = cand_from_mask(base), cand_from_mask(np_mask), cand_from_mask(P.elig)
    # fast-engine equivalence vs 981 run_cold
    for nm, mask, cand in (('anchor', base, cand_anchor), ('np', np_mask, cand_np)):
        P.maskA = mask
        for sd in range(3):
            eq0, tr0 = h.run_cold(P, A, B, 0.005, sd)
            eq1, tr1 = run_fast(cand, 0.005, sd, keep_trades=True)
            assert np.array_equal(eq0, eq1) and tr0 == tr1, (nm, sd)
    idx0 = placebo_kept_idx(0)
    plac0_mask = np.zeros_like(base); plac0_mask[POOL_ROWS[idx0], POOL_COLS[idx0]] = True
    assert (plac0_mask.sum(1) == KEEP_N).all() and (plac0_mask & ~base).sum() == 0
    P.maskA = plac0_mask
    cand_p0 = cand_from_kept_idx(idx0)
    for sd in range(2):
        eq0, tr0 = h.run_cold(P, A, B, 0.005, sd)
        eq1, tr1 = run_fast(cand_p0, 0.005, sd, keep_trades=True)
        assert np.array_equal(eq0, eq1) and tr0 == tr1, ('placebo0', sd)
    P.maskA = base
    print("FASTCHK1286 run_fast eq+trades identical to engine run_cold: anchor/np seeds0-2 + placebo0 seeds0-1 @0.5%; "
          "placebo0 kept-per-day==np kept-per-day all days asserted")

    def run30(cand, cost):
        eqs, ntrs = [], []
        for sd in range(30):
            eq, ntr = run_fast(cand, cost, sd)
            eqs.append(eq); ntrs.append(ntr)
        return np.array(eqs), ntrs

    anchor_eqs = {c: run30(cand_anchor, c) for c in h.COSTS}
    ANCH_W = weekly_logs(anchor_eqs[0.005][0])
    ANCH_TERM = anchor_eqs[0.005][0][:, -1]
    ANCH_MDD = np.array([h.mdd(e) for e in anchor_eqs[0.005][0]])
    np_eqs = {c: run30(cand_np, c) for c in h.COSTS}
    rand_eqs, rand_ntrs = run30(cand_elig, 0.005)
    rand_w = weekly_logs(rand_eqs)
    summ = {}
    for nm, store in (('anchor', anchor_eqs), ('np', np_eqs)):
        for c in h.COSTS:
            s = summarize(store[c][0], store[c][1]); summ[(nm, c)] = s
            extra = ""
            if c == 0.005:
                extra = (f" vsRAND_t_med={np.median(t_rows(weekly_logs(store[c][0]) - rand_w)):.2f}"
                         f" paired_dterm_vs_anchor_med={s['dterm_vs_anchor_med']:+.4f}"
                         f" paired_dmdd_vs_anchor_med={s['dmdd_vs_anchor_med']:+.4f}"
                         f" paired_weekly_t_vs_anchor_med={s['t_vs_anchor_med']:.2f}"
                         f" seeds_term_above_anchor={s['seeds_term_above_anchor']}/30"
                         f" seeds_mdd_better_anchor={s['seeds_mdd_better_anchor']}/30")
            print(curve_line(f"CURVE1286 {nm} cost={c:.3%}", s, extra))
    rs = summarize(rand_eqs, rand_ntrs); summ[('rand', 0.005)] = rs
    print(curve_line("RAND1286 elig_random cost=0.500%", rs,
                     f" paired_weekly_t_vs_anchor_med={rs['t_vs_anchor_med']:.2f}"))
    a_s, n_s = summ[('anchor', 0.005)], summ[('np', 0.005)]
    print(f"ANCHOR1286 anchor_term_med_0.5={a_s['term_med']:.4f} expected1.9978 diff={a_s['term_med']-1.9978:+.4f} "
          f"anchor_mdd_med={a_s['mdd_med']:.4f} expected-0.2458 ntr_seed0={a_s['ntr_seed0']} expected687")
    print(f"NP1286 np_term_med_0.5={n_s['term_med']:.4f} expected1274_2.1316 diff={n_s['term_med']-2.1316:+.4f} "
          f"np_mdd_med={n_s['mdd_med']:.4f} expected-0.1950 ntr_med={n_s['ntr_med']:.1f} expected620 "
          f"ntr_seed0={n_s['ntr_seed0']} paired_weekly_t_vs_anchor_med={n_s['t_vs_anchor_med']:.2f} expected0.21")
    assert abs(a_s['term_med'] - 1.9978) < 5e-5 and abs(a_s['mdd_med'] + 0.2458) < 5e-5 and a_s['ntr_seed0'] == 687
    assert abs(n_s['term_med'] - 2.1316) < 5e-5 and abs(n_s['mdd_med'] + 0.1950) < 5e-5
    assert n_s['ntr_med'] == 620.0 and n_s['ntr_seed0'] == 619 and abs(n_s['t_vs_anchor_med'] - 0.21) < 0.005

    nwork = int(os.environ.get('NWORK1286', min(2, os.cpu_count() or 1)))
    print(f"RUN1286 placebo_reps={N_PLACEBO} picking_seeds_per_rep=30 cost=0.500% workers={nwork} "
          f"(fork, panel shared COW; per-rep identical to serial)")
    if nwork > 1:
        with mp.get_context('fork').Pool(nwork) as pool:
            plac = pool.map(placebo_one, range(N_PLACEBO), chunksize=5)
    else:
        plac = [placebo_one(j) for j in range(N_PLACEBO)]
    plac = sorted(plac, key=lambda r: r['j'])
    assert [r['j'] for r in plac] == list(range(N_PLACEBO))
    assert all(r['kept_cells'] == int(KEEP_N.sum()) for r in plac)
    print(f"ELAPSED1286 total_sec={time.time()-t_start:.1f} workers={nwork} placebo_runs={N_PLACEBO*30}")

    def col(k): return np.array([r[k] for r in plac], float)
    stats_keys = ['term_med', 'mdd_med', 'seg21-23', 'seg24-26',
                  'yr2021', 'yr2022', 'yr2023', 'yr2024', 'yr2025', 'yr2026',
                  't_self_med', 't_ew_med', 't_vs_anchor_med',
                  'dterm_vs_anchor_med', 'dmdd_vs_anchor_med', 'ntr_med',
                  'roll2021-2022', 'roll2022-2023', 'roll2023-2024', 'roll2024-2025',
                  'kept_overlap_nppos_share']
    for k in stats_keys:
        print(dist_line(f"DIST1286 placebo500 {k}", col(k)))
    for k in stats_keys[:-1]:
        locate(f"np {k}", col(k), n_s[k])
    for k in ('term_med', 'mdd_med', 'seg21-23', 'seg24-26', 't_self_med'):
        locate(f"anchor {k} (no-removal, descriptive)", col(k), a_s[k])
    pt, pm = col('term_med'), col('mdd_med')
    print(f"SHARE1286 placebo term_med>=2 share={np.mean(pt>=2):.4f} ({int((pt>=2).sum())}/{N_PLACEBO}) "
          f">=np_term share={np.mean(pt>=n_s['term_med']):.4f} ({int((pt>=n_s['term_med']).sum())}/{N_PLACEBO}) "
          f">=anchor_term share={np.mean(pt>=a_s['term_med']):.4f} ({int((pt>=a_s['term_med']).sum())}/{N_PLACEBO}) "
          f"mdd_med>=np_mdd(shallower) share={np.mean(pm>=n_s['mdd_med']):.4f} ({int((pm>=n_s['mdd_med']).sum())}/{N_PLACEBO}) "
          f"mdd_med>=anchor_mdd share={np.mean(pm>=a_s['mdd_med']):.4f} ({int((pm>=a_s['mdd_med']).sum())}/{N_PLACEBO}) "
          f"both_term>=np_and_mdd>=np share={np.mean((pt>=n_s['term_med'])&(pm>=n_s['mdd_med'])):.4f} "
          f"({int(((pt>=n_s['term_med'])&(pm>=n_s['mdd_med'])).sum())}/{N_PLACEBO}) "
          f"seg21-23>1_and_seg24-26>1 share={np.mean((col('seg21-23')>1)&(col('seg24-26')>1)):.4f}")
    bins = [0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 99]
    hist, _ = np.histogram(pt, bins=bins)
    print("HIST1286 placebo term_med bins " + " ".join(
        f"[{bins[i]:.2f},{bins[i+1]:.2f})={hist[i]}" for i in range(len(hist))))
    bins_m = [-9, -0.30, -0.25, -0.20, -0.15, 0]
    hist_m, _ = np.histogram(pm, bins=bins_m)
    print("HIST1286 placebo mdd_med bins " + " ".join(
        f"[{bins_m[i]:.2f},{bins_m[i+1]:.2f})={hist_m[i]}" for i in range(len(hist_m))))
    print("TRIALS1286 trials=1 placebo design (per-day exact-count random removal, 500 reps x 30 picking seeds "
          "= Monte-Carlo size, not parameter trials) + anchor + np cell from 1274; 0 new parameters, 0 search, "
          "no frozen-rule change; np definition/rule known on 2021-2026 sample, hist ~15000 param-set "
          "selection bias not removed, p uncorrected across located statistics, pseudo-OOS")
    print("NOTE1286 2026-12-09..11 isST placeholder False/amount missing unverified; fin PIT pubDate<=t-1 "
          "same-day intraday timing unverified; netProfit YTD-cumulative not TTM, latest-report mixes stat "
          "quarters; restated financials unverified; delisted final-crash completeness unverified; dividend "
          "adjustment unverified; slippage beyond fixed cost unverified; placebo removes candidates uniformly "
          "within day only (no industry/size matching), so it tests random thinning, not every confound; "
          "8-slot leg conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1286")

if __name__ == "__main__":
    main()
