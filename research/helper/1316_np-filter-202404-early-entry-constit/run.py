#!/usr/bin/env python3
"""1316 np-filter 2024-04 EARLY entry-day constitution: daily candidate-pool
funnel / gate state / kept-vs-removed left-tail composition for entry
trading days 2024-04-01..2024-04-10 (the 1311 top LT10 entry days
04-01/02/03/08/10 plus any gate-off trading day in between), same frozen
cells as 1311. Per day: signal t-1 elig/maskA pool size split kept
(netProfit>0)/removed(<=0)/missing, gate EW-level vs MA20 at t-1 (and t),
attrition pool->not-traded/sealed-LU->executable split by kept/removed,
executable LT10/MID/RT counts+means split by kept/removed, distinct stocks
and overlap vs previous window day pool/executable set. Gate-off days:
executable set is HYPOTHETICAL only (not entered, not in CAND), hold-10
gross return computed identically for description. Base engine/yearly/
both-tails/1311-Apr sections inherited verbatim (tags renumbered) and
1311 key numbers asserted. Descriptive only, 0 new parameters, no frozen
change. Left tails etc as 1311: LT10 r<-0.10, MID -0.10<=r<=0.30, RT r>0.30.
Frozen (1274/1286 verbatim): 62 maskA (main-board 3446 incl delisted, PIT
isST excl, price>=3, listed>=120d, bad60==0, elig-inner r20 pct>0.6 &
off60 pct<=0.2 & amt20 pct<=0.2); gate main EW>MA20 judged t-1, entry t
close, 8 slots hold10 close sell, sealed-LU excl / LD-suspension defer,
random pick when pool>free slots. Engine helper981 Panel+run_cold; panel
helper942 ext to 2026-12-11 (2026-12-09..11 isST placeholder False, amount
missing, unverified). np = maskA & PIT latest-report (pubDate<=signal t-1)
netProfit>0 (YTD cumulative, not TTM). Anchors asserted first: anchor
0.5% term med 1.9978, np 2.1316, np yearly 1.0334/1.0964/1.0181/1.0373/
1.5712/1.1544 (1274/1286).

Attribution, two layers, both by ENTRY year (portfolio yearly factors are
by calendar return date; late-Dec entries exit next year, so layers do not
add up to yearly factors exactly):
 (1) CAND: every executable candidate entry (gate on at t-1, maskA[t-1],
     traded[t], not sealed-LU[t]), hypothetical hold-10 exit with the same
     LD/suspension defer to <=2026-12-11, gross return P[exit]/P[t]-1
     (P = cumprod(1+Rc) as in engine). Split kept (netProfit>0 at t-1) vs
     removed (netProfit<=0) vs missing. Overlapping entries (same stock
     many days, 10d holds overlap) are NOT independent; Welch t printed is
     naive/descriptive only.
 (2) SEL: anchor actually-selected closed trades pooled over 30 picking
     seeds @0.5%, split kept vs removed by netProfit sign at entry-1;
     plus np-selected trades (kept by construction) for composition shift.
     Same trade repeats across seeds; counts are seed-pooled, not
     independent samples.
Offline; pyarrow from /tmp/pylibs if present. Paper only, no orders."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    'h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

P = A = B = None
WEEK_PAIRS = EW_W = None
SEG_MASKS = YR_MASKS = ROLL_MASKS = None
ANCH_W = ANCH_TERM = ANCH_MDD = None

def run_fast(cand_by_t, cost, seed):
    """run_cold copy (1286); precomputed candidates, asserted vs engine."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
    entcap = [0.0] * K; eq = np.zeros(B - A + 1); trades = []
    traded, dnS, above, Pm = P.traded, P.dnS, P.above, P.P
    for t in range(A, B + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == B):
                r = Pm[t, i] / Pm[ent[j], i] - 1; cap[j] *= (1 + r - cost)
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
    return eq, trades

def cand_from_mask(mask):
    cand = [None] * (B + 1)
    for t in range(A, B):
        cand[t] = np.where(mask[t - 1] & P.traded[t] & ~P.luS[t])[0]
    cand[B] = np.empty(0, dtype=int)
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

def comp_line(tag, r):
    """Composition of gross per-entry/per-trade returns r (1d array)."""
    r = np.asarray(r, float); n = len(r)
    if n == 0:
        return f"{tag} n=0"
    srt = np.sort(r)
    return (f"{tag} n={n} mean={r.mean():+.4f} med={np.median(r):+.4f} sd={r.std(ddof=1) if n>1 else 0:.4f} "
            f"q10={np.percentile(r,10):+.4f} q90={np.percentile(r,90):+.4f} win={np.mean(r>0):.4f} "
            f"lt-0.20={np.mean(r<-0.20):.4f} lt-0.10={np.mean(r<-0.10):.4f} "
            f"gt0.10={np.mean(r>0.10):.4f} gt0.20={np.mean(r>0.20):.4f} gt0.50={np.mean(r>0.50):.4f} "
            f"sum={r.sum():+.4f} sum_pos={r[r>0].sum():+.4f} sum_neg={r[r<0].sum():+.4f} "
            f"worst5_sum={srt[:5].sum():+.4f} best5_sum={srt[-5:].sum():+.4f} "
            f"mean_net0.5={r.mean()-0.005:+.4f}")

def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 2 or len(b) < 2:
        return float('nan')
    return float((a.mean() - b.mean()) /
                 np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))

def main():
    global P, A, B, WEEK_PAIRS, EW_W, SEG_MASKS, YR_MASKS, ROLL_MASKS
    global ANCH_W, ANCH_TERM, ANCH_MDD
    ext = os.path.expanduser('~/workspace/helper942')
    P = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in P.files + [fin_path]:
        print(f"MANIFEST1316 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    A = P.di["2021-01-04"]; B = P.di["2026-12-11"]
    dates = P.days[A:B + 1]; ret_yrs = np.array([int(d[:4]) for d in dates[1:]])
    print(f"WINDOW1316 {dates[0]}..{dates[-1]} ndays={B-A+1} nrets={len(dates)-1} "
          f"panel={P.days[0]}..{P.days[-1]} T={P.T} N={P.N} main={int(P.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_amount_missing_unverified")
    print("CONV1316 anchor=maskA no filter; np=maskA&PIT latest-report netProfit>0 (pubDate<=signal t-1, "
          "YTD cumulative not TTM); attribution by ENTRY year: CAND=gate-on executable candidate entries "
          "(maskA[t-1]&traded[t]&~sealedLU[t]) hypothetical hold10 exit w/ LD-susp defer, gross P[exit]/P[t]-1, "
          "kept netProfit>0@t-1 vs removed netProfit<=0@t-1 vs missing; SEL=anchor selected closed trades "
          "pooled 30 seeds @0.5% split same way + np-selected; overlapping entries/seed repeats NOT independent, "
          "Welch t naive descriptive; gate EW>MA20 t-1, t close entry, 8slot hold10; descriptive only, no frozen change")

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
    print(f"FIN1316 rows={len(fin)} codes={fin['code'].nunique()} matched_to_panel={matched} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} netProfit_nan={int(fin['netProfit'].isna().sum())}")

    base = P.maskA.copy()
    np_pos = np.isfinite(npv) & (npv > 0)
    np_loss = np.isfinite(npv) & (npv <= 0)
    np_mask = base & np_pos
    # yearly pool composition (signal-day year, engine signal range a-1..b-1)
    sig_yrs = np.array([int(P.days[s][:4]) for s in range(A - 1, B)])
    for y in range(2021, 2027):
        rows = np.arange(A - 1, B)[sig_yrs == y]
        n0 = int(base[rows].sum()); kept = int(np_mask[rows].sum())
        loss = int((base[rows] & np_loss[rows]).sum())
        miss = int((base[rows] & ~np.isfinite(npv[rows])).sum())
        print(f"POOLYR1316 signal_yr{y} maskA_cells={n0} kept={kept} removed_loss={loss} "
              f"removed_share={loss/n0 if n0 else float('nan'):.4f} missing={miss} "
              f"signal_days={int((base[rows].sum(1)>0).sum())} "
              f"gate_on_signal_days={int(P.above[rows].sum())}")
    n0 = int(base[A:B + 1].sum()); kept = int(np_mask[A:B + 1].sum())
    print(f"POOL1316 window maskA_cells={n0} np_kept={kept} kept_share={kept/n0:.4f} "
          f"removed={n0-kept} removed_share={(n0-kept)/n0:.4f} "
          f"loss_cells={int((base[A:B+1]&np_loss[A:B+1]).sum())} "
          f"missing_cells={int((base[A:B+1]&~np.isfinite(npv[A:B+1])).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + P.mret[A + 1:B + 1])])
    ew_w = h.weekly_log(ew, dates)
    ew_y = {y: float(np.prod(1 + P.mret[A + 1:B + 1][ret_yrs == y])) for y in range(2021, 2027)}
    print(f"EW1316 term={ew[-1]:.4f} mdd={h.mdd(ew):.4f} nweeks={len(ew_w)} "
          + " ".join(f"yr{y}={ew_y[y]:.4f}" for y in range(2021, 2027)))
    dts = pd.to_datetime(dates)
    bin_end = dts + pd.to_timedelta(4 - dts.dayofweek, unit='D')
    all_bins = pd.date_range(bin_end[0], bin_end[-1], freq='7D')
    last_idx = {be: i for i, be in enumerate(bin_end)}
    bin_idx = np.array([last_idx.get(be, -1) for be in all_bins])
    ok = (bin_idx[:-1] >= 0) & (bin_idx[1:] >= 0)
    WEEK_PAIRS = (bin_idx[:-1][ok], bin_idx[1:][ok])
    le = np.log(np.maximum(ew, 1e-12))
    EW_W = le[WEEK_PAIRS[1]] - le[WEEK_PAIRS[0]]
    assert len(EW_W) == len(ew_w) and np.allclose(EW_W, ew_w.values)
    print(f"WEEK1316 nweekly_rets={len(EW_W)} vectorised==weekly_log asserted on EW")
    SEG_MASKS = [("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)]
    YR_MASKS = [(str(y), ret_yrs == y) for y in range(2021, 2027)]
    ROLL_MASKS = [(f"{y0}-{y0+1}", (ret_yrs >= y0) & (ret_yrs <= y0 + 1)) for y0 in range(2021, 2025)]

    cand_anchor, cand_np, cand_elig = cand_from_mask(base), cand_from_mask(np_mask), cand_from_mask(P.elig)
    for nm, mask, cand in (('anchor', base, cand_anchor), ('np', np_mask, cand_np)):
        P.maskA = mask
        for sd in range(3):
            eq0, tr0 = h.run_cold(P, A, B, 0.005, sd)
            eq1, tr1 = run_fast(cand, 0.005, sd)
            assert np.array_equal(eq0, eq1) and tr0 == tr1, (nm, sd)
    P.maskA = base
    print("FASTCHK1316 run_fast eq+trades identical to engine run_cold: anchor/np seeds0-2 @0.5%")

    def run30(cand, cost):
        eqs, ntrs, all_tr = [], [], []
        for sd in range(30):
            eq, tr = run_fast(cand, cost, sd)
            eqs.append(eq); ntrs.append(len(tr)); all_tr.append(tr)
        return np.array(eqs), ntrs, all_tr

    anchor_eqs = {c: run30(cand_anchor, c) for c in h.COSTS}
    ANCH_W = weekly_logs(anchor_eqs[0.005][0])
    ANCH_TERM = anchor_eqs[0.005][0][:, -1]
    ANCH_MDD = np.array([h.mdd(e) for e in anchor_eqs[0.005][0]])
    np_eqs = {c: run30(cand_np, c) for c in h.COSTS}
    rand_eqs, rand_ntrs, _ = run30(cand_elig, 0.005)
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
            print(curve_line(f"CURVE1316 {nm} cost={c:.3%}", s, extra))
    rs = summarize(rand_eqs, rand_ntrs); summ[('rand', 0.005)] = rs
    print(curve_line("RAND1316 elig_random cost=0.500%", rs,
                     f" paired_weekly_t_vs_anchor_med={rs['t_vs_anchor_med']:.2f}"))
    a_s, n_s = summ[('anchor', 0.005)], summ[('np', 0.005)]
    print(f"ANCHOR1316 anchor_term_med_0.5={a_s['term_med']:.4f} expected1.9978 diff={a_s['term_med']-1.9978:+.4f} "
          f"anchor_mdd_med={a_s['mdd_med']:.4f} expected-0.2458 ntr_seed0={a_s['ntr_seed0']} expected687 "
          + " ".join(f"yr{y}={a_s[f'yr{y}']:.4f}" for y in range(2021, 2027)))
    exp_yr = [1.0334, 1.0964, 1.0181, 1.0373, 1.5712, 1.1544]
    print(f"NP1316 np_term_med_0.5={n_s['term_med']:.4f} expected1274_2.1316 diff={n_s['term_med']-2.1316:+.4f} "
          f"np_mdd_med={n_s['mdd_med']:.4f} expected-0.1950 ntr_med={n_s['ntr_med']:.1f} expected620 "
          f"ntr_seed0={n_s['ntr_seed0']} paired_weekly_t_vs_anchor_med={n_s['t_vs_anchor_med']:.2f} expected0.21 "
          + " ".join(f"yr{y}={n_s[f'yr{y}']:.4f}" for y in range(2021, 2027))
          + " expected_yr=" + "/".join(f"{v:.4f}" for v in exp_yr))
    assert abs(a_s['term_med'] - 1.9978) < 5e-5 and abs(a_s['mdd_med'] + 0.2458) < 5e-5 and a_s['ntr_seed0'] == 687
    assert abs(n_s['term_med'] - 2.1316) < 5e-5 and abs(n_s['mdd_med'] + 0.1950) < 5e-5
    assert n_s['ntr_med'] == 620.0 and n_s['ntr_seed0'] == 619
    for y, v in zip(range(2021, 2027), exp_yr):
        assert abs(n_s[f'yr{y}'] - v) < 5e-5, (y, n_s[f'yr{y}'], v)
    print("ASSERT1316 anchor1.9978 np2.1316 np_yearly_all_match_1274_1286")

    # ---- layer 1: executable candidate entries, hypothetical hold10 ----
    # exit index per (entry t, stock i): first x>=t+10, x<=B, traded & ~dnS, else B
    cand_rows = []  # (entry_t, stock, gross_r, cls) cls: 1 kept, -1 removed, 0 missing
    for t in range(A, B):
        if not P.above[t - 1]:
            continue
        idx = cand_anchor[t]
        if len(idx) == 0:
            continue
        for i in idx:
            x = t + 10
            while x < B and not (P.traded[x, i] and not P.dnS[x, i]):
                x += 1
            if x > B:
                x = B
            r = P.P[x, i] / P.P[t, i] - 1
            v = npv[t - 1, i]
            cls = 1 if (np.isfinite(v) and v > 0) else (-1 if (np.isfinite(v) and v <= 0) else 0)
            cand_rows.append((t, int(i), float(r), cls, x))
    cand_rows = np.array([(t, i, r, c, x) for t, i, r, c, x in cand_rows],
                         dtype=[('t', int), ('i', int), ('r', float), ('c', int), ('x', int)])
    entry_yrs = np.array([int(P.days[t][:4]) for t in cand_rows['t']])
    print(f"CANDALL1316 executable_candidate_entries={len(cand_rows)} "
          f"kept={int((cand_rows['c']==1).sum())} removed={int((cand_rows['c']==-1).sum())} "
          f"missing={int((cand_rows['c']==0).sum())} entry_days={len(np.unique(cand_rows['t']))} "
          f"distinct_stocks={len(np.unique(cand_rows['i']))}")
    cand_stats = {}
    for y in list(range(2021, 2027)) + ['ALL']:
        m = np.ones(len(cand_rows), bool) if y == 'ALL' else entry_yrs == y
        sub = cand_rows[m]
        rk = sub['r'][sub['c'] == 1]; rr = sub['r'][sub['c'] == -1]; rm = sub['r'][sub['c'] == 0]
        cand_stats[y] = (rk, rr)
        print(comp_line(f"CAND1316 yr{y} all", sub['r']))
        print(comp_line(f"CAND1316 yr{y} kept_np_pos", rk))
        print(comp_line(f"CAND1316 yr{y} removed_np_loss", rr))
        if len(rm):
            print(comp_line(f"CAND1316 yr{y} missing", rm))
        share_r = len(rr) / len(sub) if len(sub) else float('nan')
        # decomposition of all-candidate mean: share_k*mean_k + share_r*mean_r (+missing)
        contrib_k = (len(rk) / len(sub)) * rk.mean() if len(rk) and len(sub) else 0.0
        contrib_r = (len(rr) / len(sub)) * rr.mean() if len(rr) and len(sub) else 0.0
        print(f"CANDDIFF1316 yr{y} n_all={len(sub)} removed_share={share_r:.4f} "
              f"distinct_kept={len(np.unique(sub['i'][sub['c']==1]))} "
              f"distinct_removed={len(np.unique(sub['i'][sub['c']==-1]))} "
              f"entry_days={len(np.unique(sub['t']))} "
              f"mean_kept_minus_removed={rk.mean()-rr.mean():+.4f} "
              f"med_kept_minus_removed={np.median(rk)-np.median(rr):+.4f} "
              f"win_kept_minus_removed={np.mean(rk>0)-np.mean(rr>0):+.4f} "
              f"naive_welch_t_kept_vs_removed={welch(rk, rr):+.2f} "
              f"contrib_to_all_mean_kept={contrib_k:+.4f} contrib_removed={contrib_r:+.4f} "
              f"all_mean_check={sub['r'].mean():+.4f}")

    # ---- layer 2: actually selected trades pooled over 30 seeds @0.5% ----
    def sel_rows(all_tr):
        rows = []
        for sd, tr in enumerate(all_tr):
            for ent, ex, i, r, cap in tr:
                v = npv[ent - 1, i]
                cls = 1 if (np.isfinite(v) and v > 0) else (-1 if (np.isfinite(v) and v <= 0) else 0)
                rows.append((ent, ex, i, r, cls, sd))
        return rows
    anch_sel = sel_rows(anchor_eqs[0.005][2])
    np_sel = sel_rows(np_eqs[0.005][2])
    assert all(c == 1 for *_, c, sd in [(e, x, i, r, c, s) for e, x, i, r, c, s in np_sel])
    print(f"SELALL1316 anchor_selected_pooled30={len(anch_sel)} "
          f"kept={sum(1 for r in anch_sel if r[4]==1)} removed={sum(1 for r in anch_sel if r[4]==-1)} "
          f"missing={sum(1 for r in anch_sel if r[4]==0)} np_selected_pooled30={len(np_sel)} (all kept asserted)")
    sel_stats = {}
    for y in list(range(2021, 2027)) + ['ALL']:
        def pick(rows, cls=None):
            return np.array([r[3] for r in rows
                             if (y == 'ALL' or int(P.days[r[0]][:4]) == y)
                             and (cls is None or r[4] == cls)], float)
        ak, ar, aa, nps = pick(anch_sel, 1), pick(anch_sel, -1), pick(anch_sel), pick(np_sel)
        sel_stats[y] = (ak, ar, nps)
        print(comp_line(f"SEL1316 yr{y} anchor_all_pooled30", aa))
        print(comp_line(f"SEL1316 yr{y} anchor_kept_np_pos", ak))
        print(comp_line(f"SEL1316 yr{y} anchor_removed_np_loss", ar))
        print(comp_line(f"SEL1316 yr{y} np_selected", nps))
        print(f"SELDIFF1316 yr{y} anchor_n_pooled={len(aa)} per_seed={len(aa)/30:.2f} "
              f"removed_share_anchor_sel={len(ar)/len(aa) if len(aa) else float('nan'):.4f} "
              f"np_n_pooled={len(nps)} per_seed={len(nps)/30:.2f} "
              f"mean_kept_minus_removed_anchor={ak.mean()-ar.mean() if len(ak) and len(ar) else float('nan'):+.4f} "
              f"mean_np_sel_minus_anchor_all={nps.mean()-aa.mean() if len(nps) and len(aa) else float('nan'):+.4f} "
              f"mean_np_sel_minus_anchor_kept={nps.mean()-ak.mean() if len(nps) and len(ak) else float('nan'):+.4f} "
              f"naive_welch_t_anchor_kept_vs_removed={welch(ak, ar):+.2f}")

    # ---- day-equal-weighted CAND (each entry day total weight 1, split
    # among that day's candidates; approximates slot/random-pick weighting
    # vs raw candidate count which lets huge-pool crash days dominate) ----
    day_n = {}
    for t in cand_rows['t']:
        day_n[int(t)] = day_n.get(int(t), 0) + 1
    w_all = np.array([1.0 / day_n[int(t)] for t in cand_rows['t']])
    for y in list(range(2021, 2027)) + ['ALL']:
        m = np.ones(len(cand_rows), bool) if y == 'ALL' else entry_yrs == y
        out = {}
        for cls, nm in ((1, 'kept'), (-1, 'removed')):
            mm = m & (cand_rows['c'] == cls)
            out[nm] = (float(np.sum(w_all[mm] * cand_rows['r'][mm]) / np.sum(w_all[mm])),
                       float(np.sum(w_all[mm])))
        print(f"CANDW1316 yr{y} day_equal_weighted kept_mean={out['kept'][0]:+.4f} "
              f"removed_mean={out['removed'][0]:+.4f} gap_kept_minus_removed={out['kept'][0]-out['removed'][0]:+.4f} "
              f"kept_dayweight_share={out['kept'][1]/(out['kept'][1]+out['removed'][1]):.4f} "
              f"removed_dayweight_share={out['removed'][1]/(out['kept'][1]+out['removed'][1]):.4f} "
              f"entry_days={len(np.unique(cand_rows['t'][m]))} "
              f"max_cand_one_day={max(day_n[int(t)] for t in np.unique(cand_rows['t'][m]))}")
    # monthly split for the two extreme years (entry month)
    for y in (2021, 2024):
        for mo in range(1, 13):
            ym = f"{y}-{mo:02d}"
            cm = np.array([P.days[t][:7] == ym for t in cand_rows['t']])
            def cstat(cls):
                r = cand_rows['r'][cm & (cand_rows['c'] == cls)]
                return f"n={len(r)} mean={r.mean():+.4f}" if len(r) else "n=0 mean=na"
            def sstat(rows, cls=None):
                r = np.array([r[3] for r in rows if P.days[r[0]][:7] == ym
                              and (cls is None or r[4] == cls)], float)
                return f"n={len(r)} mean={r.mean():+.4f}" if len(r) else "n=0 mean=na"
            print(f"MONTH1316 {ym} cand_kept[{cstat(1)}] cand_removed[{cstat(-1)}] "
                  f"sel_anchor_kept[{sstat(anch_sel,1)}] sel_anchor_removed[{sstat(anch_sel,-1)}] "
                  f"sel_np[{sstat(np_sel)}] cand_entry_days={len(np.unique(cand_rows['t'][cm])) if cm.any() else 0}")

    # ---- 2021 vs 2024 extreme contrast (1286 placebo pctiles 100.00 / 3.40) ----
    for layer, stats in (('CAND', cand_stats), ('SEL_anchor', {y: (v[0], v[1]) for y, v in sel_stats.items()})):
        k21, r21 = stats[2021]; k24, r24 = stats[2024]
        print(f"EXTREME1316 {layer} 2021 kept_mean={k21.mean():+.4f} removed_mean={r21.mean():+.4f} "
              f"gap={k21.mean()-r21.mean():+.4f} removed_share={len(r21)/(len(k21)+len(r21)):.4f} "
              f"removed_win={np.mean(r21>0):.4f} removed_lt-0.10={np.mean(r21<-0.10):.4f} "
              f"removed_gt0.20={np.mean(r21>0.20):.4f} | 2024 kept_mean={k24.mean():+.4f} "
              f"removed_mean={r24.mean():+.4f} gap={k24.mean()-r24.mean():+.4f} "
              f"removed_share={len(r24)/(len(k24)+len(r24)):.4f} removed_win={np.mean(r24>0):.4f} "
              f"removed_lt-0.10={np.mean(r24<-0.10):.4f} removed_gt0.20={np.mean(r24>0.20):.4f} | "
              f"gap_2021_minus_2024={(k21.mean()-r21.mean())-(k24.mean()-r24.mean()):+.4f}")
    # concentration: top-2 entry months by return-sum within a slice
    for y in (2021, 2024):
        for nm, rows in (('sel_anchor_removed', [r for r in anch_sel if r[4] == -1]),
                         ('sel_anchor_kept', [r for r in anch_sel if r[4] == 1]),
                         ('sel_np', np_sel)):
            sub = [r for r in rows if int(P.days[r[0]][:4]) == y]
            bym = {}
            for r in sub:
                bym.setdefault(P.days[r[0]][:7], []).append(r[3])
            top2 = sorted(bym.items(), key=lambda kv: -sum(kv[1]))[:2]
            top_r = [v for _, vs in top2 for v in vs]
            rest = [r[3] for r in sub if P.days[r[0]][:7] not in {k for k, _ in top2}]
            print(f"CONC1316 yr{y} {nm} n={len(sub)} mean={np.mean([r[3] for r in sub]):+.4f} "
                  f"top2_months_by_sum={[(k, len(vs), round(float(np.mean(vs)),4)) for k, vs in top2]} "
                  f"top2_n_share={len(top_r)/len(sub):.4f} top2_mean={np.mean(top_r):+.4f} "
                  f"ex_top2_n={len(rest)} ex_top2_mean={np.mean(rest) if rest else float('nan'):+.4f}")
        cm = entry_yrs == y
        for cls, nm in ((1, 'cand_kept'), (-1, 'cand_removed')):
            sub_t = cand_rows['t'][cm & (cand_rows['c'] == cls)]
            sub_r = cand_rows['r'][cm & (cand_rows['c'] == cls)]
            bym = {}
            for t, r in zip(sub_t, sub_r):
                bym.setdefault(P.days[t][:7], []).append(r)
            worst2 = sorted(bym.items(), key=lambda kv: sum(kv[1]))[:2]
            w_r = [v for _, vs in worst2 for v in vs]
            rest = [r for t, r in zip(sub_t, sub_r) if P.days[t][:7] not in {k for k, _ in worst2}]
            print(f"CONC1316 yr{y} {nm} n={len(sub_r)} mean={sub_r.mean():+.4f} "
                  f"worst2_months_by_sum={[(k, len(vs), round(float(np.mean(vs)),4)) for k, vs in worst2]} "
                  f"worst2_n_share={len(w_r)/len(sub_r):.4f} worst2_mean={np.mean(w_r):+.4f} "
                  f"ex_worst2_n={len(rest)} ex_worst2_mean={np.mean(rest) if rest else float('nan'):+.4f}")


    # ---- 1316 left-tail (<-0.10 / <-0.30) yearly composition (1296 mirror) ----
    # r = gross hold-10 return (before cost), same as CAND/SEL above.
    # tail_contrib_to_mean = tail_sum / n_group (additive, negative);
    # tail_log_contrib_per_entry = sum(log(1+r_tail))/n_group.
    # tail_share_of_group_sum can exceed 1 / flip sign when group sum is
    # small or negative -- denominator printed alongside, do not over-read.
    def tail_block(prefix, r, thr, stocks, months):
        t = r[r < thr]; n = len(r)
        ex = r[r >= thr]
        gsum = r.sum(); glog = np.log1p(np.maximum(r, -0.999999)).sum()
        tlog = np.log1p(np.maximum(t, -0.999999)).sum() if len(t) else 0.0
        tm = r < thr
        if tm.sum():
            vals, cnts = np.unique(months[tm], return_counts=True)
            k = int(np.argmax(cnts))
            conc = (f"{prefix}_distinct_stocks={len(np.unique(stocks[tm]))} "
                    f"{prefix}_entry_months={len(vals)} {prefix}_top_month={vals[k]} "
                    f"{prefix}_top_month_n={int(cnts[k])} {prefix}_top_month_share={cnts[k]/tm.sum():.4f}")
        else:
            conc = (f"{prefix}_distinct_stocks=0 {prefix}_entry_months=0 "
                    f"{prefix}_top_month=na {prefix}_top_month_n=0 {prefix}_top_month_share=na")
        return (f"{prefix}_n={len(t)} {prefix}_share_in_group={len(t)/n:.4f} "
                f"{prefix}_mean={t.mean() if len(t) else float('nan'):+.4f} "
                f"{prefix}_worst={t.min() if len(t) else float('nan'):+.4f} "
                f"{prefix}_sum={t.sum():+.4f} {prefix}_contrib_to_group_mean={t.sum()/n:+.4f} "
                f"{prefix}_share_of_group_sum={t.sum()/gsum if gsum!=0 else float('nan'):+.4f} "
                f"{prefix}_logsum={tlog:+.4f} {prefix}_log_contrib_per_entry={tlog/n:+.4f} "
                f"{prefix}_share_of_group_logsum={tlog/glog if glog!=0 else float('nan'):+.4f} "
                f"{prefix}_excess_below_thr_sum={np.sum(t-thr) if len(t) else 0.0:+.4f} "
                f"ex{prefix}_n={len(ex)} ex{prefix}_mean={ex.mean() if len(ex) else float('nan'):+.4f} "
                + conc)
    def tail_line(tag, r, stocks=None, months=None):
        r = np.asarray(r, float); n = len(r)
        if n == 0:
            print(f"{tag} n=0"); return
        stocks = np.asarray(stocks); months = np.asarray(months)
        rt = r[r > 0.30]
        print(f"{tag} n={n} mean={r.mean():+.4f} sum={r.sum():+.4f} "
              f"logsum={np.log1p(np.maximum(r,-0.999999)).sum():+.4f} "
              + tail_block("LT10", r, -0.10, stocks, months) + " "
              + tail_block("LT30", r, -0.30, stocks, months) + " "
              f"RT_gt0.30_n_xchk1296={len(rt)} RT_contrib_xchk1296={rt.sum()/n:+.4f}")
    def diff_fields(rk, rr):
        out = []
        for prefix, thr in (("LT10", -0.10), ("LT30", -0.30)):
            tk, tr = int((rk < thr).sum()), int((rr < thr).sum())
            ck = rk[rk < thr].sum()/len(rk); cr = rr[rr < thr].sum()/len(rr)
            out.append(
              f"{prefix}_n_kept={tk} {prefix}_n_removed={tr} {prefix}_n_all={tk+tr} "
              f"removed_share_of_{prefix}={tr/(tk+tr) if tk+tr else float('nan'):.4f} "
              f"{prefix}_enrichment_removed={(tr/(tk+tr))/(len(rr)/(len(rk)+len(rr))) if tk+tr and len(rr) else float('nan'):.4f} "
              f"{prefix}_share_gap_removed_minus_kept={tr/len(rr)-tk/len(rk) if len(rk) and len(rr) else float('nan'):+.4f} "
              f"{prefix}_contrib_gap_removed_minus_kept={cr-ck:+.4f} "
              f"ex{prefix}_mean_gap_kept_minus_removed="
              f"{rk[rk>=thr].mean()-rr[rr>=thr].mean() if (rk>=thr).any() and (rr>=thr).any() else float('nan'):+.4f}")
        return " ".join(out)
    print("TAILDEF1316 left_tails=gross_hold10_r<-0.10(LT10_strict)/r<-0.30(LT30_strict), mirror of 1306 right tail r>0.30 (RT n/contrib printed as xchk vs 1296); "
          "r before cost (net approx r-0.005 at 0.5% cost, thresholds on gross); "
          "LT_contrib_to_group_mean=LT_sum/n_group additive decomposition of group mean (negative); "
          "LT_log_contrib_per_entry=sum(log(1+r_LT))/n_group; LT_share_of_group_sum/logsum unstable "
          "if denominator small/negative (denominator sum/logsum printed); SEL pooled30 so per-seed LT_n=LT_n/30 avg; "
          "CAND overlapping entries / SEL seed repeats NOT independent")
    stab = {"CAND": [], "SEL": []}
    for y in list(range(2021, 2027)) + ['ALL']:
        m = np.ones(len(cand_rows), bool) if y == 'ALL' else entry_yrs == y
        sub = cand_rows[m]
        months = np.array([P.days[t][:7] for t in sub['t']])
        for cls, nm in ((1, 'kept_np_pos'), (-1, 'removed_np_loss')):
            mm = sub['c'] == cls
            tail_line(f"TAILCAND1316 yr{y} {nm}", sub['r'][mm], sub['i'][mm], months[mm])
        rk = sub['r'][sub['c'] == 1]; rr = sub['r'][sub['c'] == -1]
        print(f"TAILCANDDIFF1316 yr{y} n_kept={len(rk)} n_removed={len(rr)} "
              f"removed_share_n={len(rr)/(len(rk)+len(rr)) if len(rk)+len(rr) else float('nan'):.4f} "
              + diff_fields(rk, rr)
              + f" mean_gap_kept_minus_removed={rk.mean()-rr.mean():+.4f}")
        if y != 'ALL':
            stab["CAND"].append((y, float(np.mean(rr < -0.10) - np.mean(rk < -0.10)),
                                 float(rr[rr < -0.10].sum()/len(rr) - rk[rk < -0.10].sum()/len(rk)),
                                 int((rr < -0.30).sum()), int((rk < -0.30).sum())))
    for y in list(range(2021, 2027)) + ['ALL']:
        def pickrows(rows, cls=None):
            return [r for r in rows if (y == 'ALL' or int(P.days[r[0]][:4]) == y)
                    and (cls is None or r[4] == cls)]
        groups = {}
        for nm, rows in (('anchor_kept_np_pos', pickrows(anch_sel, 1)),
                         ('anchor_removed_np_loss', pickrows(anch_sel, -1)),
                         ('np_selected', pickrows(np_sel))):
            r = np.array([x[3] for x in rows], float); groups[nm] = r
            tail_line(f"TAILSEL1316 yr{y} {nm}", r,
                      np.array([x[2] for x in rows]), np.array([P.days[x[0]][:7] for x in rows]))
        rk, rr, rn = groups['anchor_kept_np_pos'], groups['anchor_removed_np_loss'], groups['np_selected']
        print(f"TAILSELDIFF1316 yr{y} n_kept_pooled30={len(rk)} n_removed_pooled30={len(rr)} "
              f"removed_share_n={len(rr)/(len(rk)+len(rr)) if len(rk)+len(rr) else float('nan'):.4f} "
              f"LT10_per_seed_kept={int((rk<-0.10).sum())/30:.2f} LT10_per_seed_removed={int((rr<-0.10).sum())/30:.2f} "
              f"LT10_per_seed_np_selected={int((rn<-0.10).sum())/30:.2f} "
              + diff_fields(rk, rr)
              + f" mean_gap_kept_minus_removed={rk.mean()-rr.mean():+.4f} "
              f"LT10_share_np_selected={np.mean(rn<-0.10):.4f} "
              f"LT10_contrib_np_selected={rn[rn<-0.10].sum()/len(rn):+.4f} "
              f"LT30_n_np_selected={int((rn<-0.30).sum())}")
        if y != 'ALL':
            stab["SEL"].append((y, float(np.mean(rr < -0.10) - np.mean(rk < -0.10)),
                                float(rr[rr < -0.10].sum()/len(rr) - rk[rk < -0.10].sum()/len(rk)),
                                int((rr < -0.30).sum()), int((rk < -0.30).sum())))
    for layer, rows in stab.items():
        print(f"STAB1316 {layer} yearly_LT10_share_gap_removed_minus_kept="
              + "/".join(f"{y}:{g:+.4f}" for y, g, c, a, b in rows)
              + f" years_removed_share_higher={sum(1 for _,g,_,_,_ in rows if g>0)}/6"
              + " yearly_LT10_contrib_gap_removed_minus_kept="
              + "/".join(f"{y}:{c:+.4f}" for y, g, c, a, b in rows)
              + f" years_removed_contrib_more_negative={sum(1 for _,_,c,_,_ in rows if c<0)}/6"
              + " yearly_LT30_n_removed/kept="
              + "/".join(f"{y}:{a}/{b}" for y, g, c, a, b in rows))

    # ---- 1316: 2024 single-window BOTH-tails merged attribution ----
    # Same frozen cells/returns as 1296 (RT r>0.30) + 1301 (LT10 r<-0.10,
    # LT30 r<-0.30). Three-bucket additive decomposition of each group mean:
    # mean = LT10_contrib + MID_contrib + RT_contrib, MID=-0.10<=r<=0.30,
    # contrib=sum(bucket)/n_group. Windows: entry-year 2024 vs ex2024
    # (2021-23+2025-26 pooled) vs ALL, CAND + SEL layers, kept vs removed.
    # Descriptive only: entry-year bucket gaps do NOT map 1:1 onto the
    # calendar-year 8-slot factor (compounding/slot timing), magnitude only.
    def buckets(r):
        r = np.asarray(r, float); n = len(r)
        lt = r[r < -0.10]; mid = r[(r >= -0.10) & (r <= 0.30)]; rt = r[r > 0.30]
        assert len(lt) + len(mid) + len(rt) == n
        return dict(n=n, mean=r.mean(), lt_n=len(lt), mid_n=len(mid), rt_n=len(rt),
                    lt_c=lt.sum()/n, mid_c=mid.sum()/n, rt_c=rt.sum()/n,
                    lt_mean=lt.mean() if len(lt) else float('nan'),
                    mid_mean=mid.mean() if len(mid) else float('nan'),
                    rt_mean=rt.mean() if len(rt) else float('nan'),
                    lt_logc=np.log1p(np.maximum(lt, -0.999999)).sum()/n if len(lt) else 0.0,
                    rt_logc=np.log1p(rt).sum()/n if len(rt) else 0.0,
                    exLT_mean=r[r >= -0.10].mean(), exRT_mean=r[r <= 0.30].mean())
    def bucket_line(tag, r):
        b = buckets(r)
        print(f"BOTH1316 {tag} n={b['n']} mean={b['mean']:+.4f} "
              f"LT10_n={b['lt_n']} LT10_share={b['lt_n']/b['n']:.4f} LT10_mean={b['lt_mean']:+.4f} LT10_contrib={b['lt_c']:+.4f} LT10_logcontrib={b['lt_logc']:+.4f} "
              f"MID_n={b['mid_n']} MID_share={b['mid_n']/b['n']:.4f} MID_mean={b['mid_mean']:+.4f} MID_contrib={b['mid_c']:+.4f} "
              f"RT_n={b['rt_n']} RT_share={b['rt_n']/b['n']:.4f} RT_mean={b['rt_mean']:+.4f} RT_contrib={b['rt_c']:+.4f} RT_logcontrib={b['rt_logc']:+.4f} "
              f"net_tail_contrib_LT10plusRT={b['lt_c']+b['rt_c']:+.4f} "
              f"exLT10_mean={b['exLT_mean']:+.4f} exRT_mean={b['exRT_mean']:+.4f} exBothTails_MID_mean={b['mid_mean']:+.4f} "
              f"decomp_check_LTplusMIDplusRT_minus_mean={b['lt_c']+b['mid_c']+b['rt_c']-b['mean']:+.6f}")
        return b
    def bucket_diff(tag, rk, rr):
        bk, br = buckets(rk), buckets(rr)
        gap = bk['mean'] - br['mean']
        dlt, dmid, drt = bk['lt_c']-br['lt_c'], bk['mid_c']-br['mid_c'], bk['rt_c']-br['rt_c']
        def pct(x):
            return f"{x/gap:+.4f}" if gap != 0 else "na"
        print(f"BOTHDIFF1316 {tag} mean_gap_kept_minus_removed={gap:+.4f} "
              f"LT10_contrib_diff={dlt:+.4f} LT10_diff_over_gap={pct(dlt)} "
              f"MID_contrib_diff={dmid:+.4f} MID_diff_over_gap={pct(dmid)} "
              f"RT_contrib_diff={drt:+.4f} RT_diff_over_gap={pct(drt)} "
              f"diff_sum_check={dlt+dmid+drt-gap:+.6f} "
              f"exLT10_gap={bk['exLT_mean']-br['exLT_mean']:+.4f} exRT_gap={bk['exRT_mean']-br['exRT_mean']:+.4f} "
              f"exBothTails_MID_gap={bk['mid_mean']-br['mid_mean']:+.4f} "
              f"net_tail_contrib_kept={bk['lt_c']+bk['rt_c']:+.4f} net_tail_contrib_removed={br['lt_c']+br['rt_c']:+.4f}")
        return bk, br
    # CAND groups
    cand_grp = {}
    for win, m in (("2024", entry_yrs == 2024), ("ex2024", entry_yrs != 2024), ("ALL", np.ones(len(cand_rows), bool))):
        sub = cand_rows[m]
        for cls, nm in ((1, 'kept'), (-1, 'removed')):
            cand_grp[(win, nm)] = sub[sub['c'] == cls]
            bucket_line(f"CAND_{win}_{nm}", cand_grp[(win, nm)]['r'])
        bucket_diff(f"CAND_{win}", cand_grp[(win, 'kept')]['r'], cand_grp[(win, 'removed')]['r'])
    # SEL groups (anchor kept/removed + np_selected reference)
    def selrows(rows, win, cls=None):
        return [x for x in rows if (win == 'ALL' or (int(P.days[x[0]][:4]) == 2024) == (win == '2024'))
                and (cls is None or x[4] == cls)]
    sel_grp = {}
    for win in ("2024", "ex2024", "ALL"):
        for nm, rows in (('kept', selrows(anch_sel, win, 1)), ('removed', selrows(anch_sel, win, -1)),
                         ('np_selected', selrows(np_sel, win))):
            sel_grp[(win, nm)] = rows
            bucket_line(f"SEL_{win}_{nm}_pooled30", np.array([x[3] for x in rows], float))
        bucket_diff(f"SEL_{win}_pooled30",
                    np.array([x[3] for x in sel_grp[(win, 'kept')]], float),
                    np.array([x[3] for x in sel_grp[(win, 'removed')]], float))
    # cross-checks vs 1301/1296 published counts (assert, same口径)
    lt24 = int((cand_grp[('2024','kept')]['r'] < -0.10).sum() + (cand_grp[('2024','removed')]['r'] < -0.10).sum())
    ltall = int((cand_grp[('ALL','kept')]['r'] < -0.10).sum() + (cand_grp[('ALL','removed')]['r'] < -0.10).sum())
    sel_rt_rem24 = [x for x in sel_grp[('2024','removed')] if x[3] > 0.30]
    assert (lt24, ltall) == (401, 513), (lt24, ltall)
    assert len(sel_rt_rem24) == 94 and len({x[2] for x in sel_rt_rem24}) == 4
    print(f"XCHK1316 CAND_LT10_2024={lt24} CAND_LT10_ALL={ltall} share2024={lt24/ltall:.4f} "
          f"SEL_removed_RT_2024_pooled30={len(sel_rt_rem24)} distinct_stocks={len({x[2] for x in sel_rt_rem24})} "
          f"match_1301_401of513_and_1296_4stocks_asserted")
    # concentration: top month/day/stock shares + share of ALL-period bucket
    def conc(tag, items, all_n):
        # items: list of (r, stock, month, day)
        n = len(items)
        if n == 0:
            print(f"CONC1316 {tag} n=0"); return
        from collections import Counter
        mc = Counter(x[2] for x in items); dc = Counter(x[3] for x in items); sc = Counter(x[1] for x in items)
        tm, td = mc.most_common(1)[0], dc.most_common(1)[0]
        top_stocks = sorted(sc.values(), reverse=True)
        ssum = {}
        for r, s, mo, d in items:
            ssum[s] = ssum.get(s, 0.0) + r
        tot = sum(x[0] for x in items)
        top1_sum_share = (max(ssum.values())/tot if tot > 0 else min(ssum.values())/tot) if tot != 0 else float('nan')
        print(f"CONC1316 {tag} n={n} share_of_ALLperiod_bucket={n/all_n:.4f} distinct_stocks={len(sc)} "
              f"entry_months={len(mc)} entry_days={len(dc)} top_month={tm[0]} top_month_n={tm[1]} top_month_share={tm[1]/n:.4f} "
              f"top_day={td[0]} top_day_n={td[1]} top_day_share={td[1]/n:.4f} "
              f"top1_stock_n_share={top_stocks[0]/n:.4f} top4_stock_n_share={sum(top_stocks[:4])/n:.4f} "
              f"top1_stock_sum_share_of_bucket_sum={top1_sum_share:+.4f} bucket_sum={tot:+.4f}")
    def cand_items(win, nm, pred):
        sub = cand_grp[(win, nm)]
        return [(float(r), int(i), P.days[t][:7], P.days[t]) for t, i, r in zip(sub['t'], sub['i'], sub['r']) if pred(r)]
    def sel_items(win, nm, pred):
        return [(float(x[3]), int(x[2]), P.days[x[0]][:7], P.days[x[0]]) for x in sel_grp[(win, nm)] if pred(x[3])]
    lt = lambda r: r < -0.10; rt = lambda r: r > 0.30
    conc("CAND_2024_LT10_kept", cand_items('2024','kept',lt), int((cand_grp[('ALL','kept')]['r'] < -0.10).sum()))
    conc("CAND_2024_LT10_removed", cand_items('2024','removed',lt), int((cand_grp[('ALL','removed')]['r'] < -0.10).sum()))
    conc("CAND_2024_LT10_all", cand_items('2024','kept',lt) + cand_items('2024','removed',lt), ltall)
    conc("CAND_2024_RT_kept", cand_items('2024','kept',rt), int((cand_grp[('ALL','kept')]['r'] > 0.30).sum()))
    conc("CAND_2024_RT_removed", cand_items('2024','removed',rt), int((cand_grp[('ALL','removed')]['r'] > 0.30).sum()))
    conc("SEL_2024_LT10_kept_pooled30", sel_items('2024','kept',lt), sum(1 for x in sel_grp[('ALL','kept')] if x[3] < -0.10))
    conc("SEL_2024_LT10_removed_pooled30", sel_items('2024','removed',lt), sum(1 for x in sel_grp[('ALL','removed')] if x[3] < -0.10))
    conc("SEL_2024_RT_kept_pooled30", sel_items('2024','kept',rt), sum(1 for x in sel_grp[('ALL','kept')] if x[3] > 0.30))
    conc("SEL_2024_RT_removed_pooled30", sel_items('2024','removed',rt), sum(1 for x in sel_grp[('ALL','removed')] if x[3] > 0.30))
    conc("SEL_2024_RT_np_selected_pooled30", sel_items('2024','np_selected',rt), sum(1 for x in sel_grp[('ALL','np_selected')] if x[3] > 0.30))
    # same-stock overlap between the two tails inside 2024
    for layer, get in (("CAND", cand_items), ("SEL_pooled30", sel_items)):
        for nm in ('kept', 'removed'):
            ls = {x[1] for x in get('2024', nm, lt)}; rs = {x[1] for x in get('2024', nm, rt)}
            lm = {x[2] for x in get('2024', nm, lt)}; rm = {x[2] for x in get('2024', nm, rt)}
            print(f"OVERLAP1316 {layer}_2024_{nm} LT10_stocks={len(ls)} RT_stocks={len(rs)} "
                  f"stock_overlap={len(ls & rs)} LT10_months={sorted(lm)} RT_months={sorted(rm)} month_overlap={sorted(lm & rm)}")
    # 2024 monthly both-tail counts (timing separation)
    for mo in [f"2024-{m:02d}" for m in range(1, 13)]:
        def cnt(items):
            return sum(1 for x in items if x[2] == mo)
        print(f"MON1316 {mo} CAND_kept_LT10={cnt(cand_items('2024','kept',lt))} CAND_kept_RT={cnt(cand_items('2024','kept',rt))} "
              f"CAND_removed_LT10={cnt(cand_items('2024','removed',lt))} CAND_removed_RT={cnt(cand_items('2024','removed',rt))} "
              f"SEL_removed_LT10_pooled30={cnt(sel_items('2024','removed',lt))} SEL_removed_RT_pooled30={cnt(sel_items('2024','removed',rt))} "
              f"SEL_kept_RT_pooled30={cnt(sel_items('2024','kept',rt))}")
    print(f"MAGNITUDE1316 calendar2024_factor_anchor={a_s['yr2024']:.4f} np={n_s['yr2024']:.4f} "
          f"np_minus_anchor={n_s['yr2024']-a_s['yr2024']:+.4f} (only large-negative year; placebo_pctile_1286_2024=3.40 quoted) "
          f"entry-year bucket gaps above are per-entry gross means, NOT factor attribution; "
          f"2024 share of CAND entries={(len(cand_grp[('2024','kept')])+len(cand_grp[('2024','removed')]))/len(cand_rows):.4f} "
          f"vs share of CAND LT10={lt24/ltall:.4f}")

    # ---- 1316: 2024-04 left-tail month concentration (291/401) ----
    # CAND primary: composition of the 291 LT10 entries with entry month
    # 2024-04 by entry day and by stock; ex-2024-04 bucket diffs =
    # 2024-exApr and ALL-ex2024-04 vs Apr-only / 2024-full, same
    # LT10/MID/RT additive decomposition as 1306. SEL pooled30 reference.
    # Descriptive only: overlapping hold-10 entries / seed repeats are
    # NOT independent; ex-month is a composition counterfactual on
    # per-entry gross means, NOT a tradable rule or factor attribution.
    from collections import Counter
    months_all = np.array([P.days[t][:7] for t in cand_rows['t']])
    apr = months_all == '2024-04'; y24 = entry_yrs == 2024
    ltm = cand_rows['r'] < -0.10
    assert int((apr & ltm).sum()) == 291
    assert int((apr & ltm & (cand_rows['c'] == 1)).sum()) == 153
    assert int((apr & ltm & (cand_rows['c'] == -1)).sum()) == 138
    assert int((y24 & ltm).sum()) == 401
    print("APRDEF1316 focus=CAND LT10 (gross hold10 r<-0.10 strict) entry-month 2024-04: 291 of 2024 LT10 401 "
          "(kept153/removed138 asserted vs 1306); composition by entry day and by stock; "
          "ex-month bucket diffs: 2024AprOnly vs 2024exApr vs ALLex2024-04 (LT10/MID/RT contrib, kept-removed), "
          "SEL pooled30 same windows as reference; descriptive composition counterfactual only, no rule change")
    for nm, cm in (('all', np.ones(len(cand_rows), bool)), ('kept', cand_rows['c'] == 1),
                   ('removed', cand_rows['c'] == -1)):
        a, al = apr & cm, apr & cm & ltm
        own24lt = int((y24 & cm & ltm).sum())
        print(f"APR1316 CAND_{nm} apr_entries={int(a.sum())} apr_LT10_n={int(al.sum())} "
              f"LT10_rate_in_apr_entries={al.sum()/a.sum():.4f} "
              f"share_of_2024LT10_all401={al.sum()/401:.4f} share_of_own2024LT10={al.sum()/own24lt:.4f} own2024LT10_n={own24lt} "
              f"apr_entry_days={len(np.unique(cand_rows['t'][a]))} apr_distinct_stocks={len(np.unique(cand_rows['i'][a]))} "
              f"aprLT10_distinct_stocks={len(np.unique(cand_rows['i'][al]))} "
              f"apr_mean_r={cand_rows['r'][a].mean():+.4f} aprLT10_mean_r={cand_rows['r'][al].mean():+.4f} "
              f"aprLT10_sum_r={cand_rows['r'][al].sum():+.4f} aprLT10_worst_r={cand_rows['r'][al].min():+.4f} "
              f"apr_share_of_2024_entries={a.sum()/max(int((y24 & cm).sum()),1):.4f}")
    day_rows = []
    for t in sorted(np.unique(cand_rows['t'][apr])):
        d = cand_rows['t'] == t; dl = d & ltm
        dk, dr = d & (cand_rows['c'] == 1), d & (cand_rows['c'] == -1)
        dlk, dlr = dl & (cand_rows['c'] == 1), dl & (cand_rows['c'] == -1)
        day_rows.append((P.days[t], int(dl.sum())))
        print(f"DAY1316 {P.days[t]} entries={int(d.sum())} kept={int(dk.sum())} removed={int(dr.sum())} "
              f"LT10={int(dl.sum())} LT10_share_of291={dl.sum()/291:.4f} LT10_rate_in_day={dl.sum()/d.sum():.4f} "
              f"LT10_kept={int(dlk.sum())} LT10_removed={int(dlr.sum())} "
              f"LT10_rate_kept={dlk.sum()/dk.sum() if dk.sum() else float('nan'):.4f} "
              f"LT10_rate_removed={dlr.sum()/dr.sum() if dr.sum() else float('nan'):.4f} "
              f"distinct_stocks={len(np.unique(cand_rows['i'][d]))} LT10_distinct_stocks={len(np.unique(cand_rows['i'][dl]))} "
              f"mean_r={cand_rows['r'][d].mean():+.4f} mean_r_kept={cand_rows['r'][dk].mean() if dk.sum() else float('nan'):+.4f} "
              f"mean_r_removed={cand_rows['r'][dr].mean() if dr.sum() else float('nan'):+.4f} "
              f"LT10_mean_r={cand_rows['r'][dl].mean() if dl.sum() else float('nan'):+.4f} LT10_sum_r={cand_rows['r'][dl].sum():+.4f} "
              f"exit_min={P.days[int(cand_rows['x'][d].min())]} exit_max={P.days[int(cand_rows['x'][d].max())]}")
    ds = sorted((n for _, n in day_rows), reverse=True)
    print(f"DAYCONC1316 apr_entry_days={len(day_rows)} LT10_by_day_desc={ds} "
          f"top1_day_share={ds[0]/291:.4f} top2_day_share={sum(ds[:2])/291:.4f} top3_day_share={sum(ds[:3])/291:.4f} "
          f"day_HHI={sum((n/291)**2 for n in ds):.4f} days_with_LT10={sum(1 for n in ds if n>0)}")
    lt_apr = cand_rows[apr & ltm]
    scnt = Counter(int(i) for i in lt_apr['i'])
    cnts = sorted(scnt.values(), reverse=True)
    dist = Counter(cnts)
    kept_st = {int(i) for i in lt_apr['i'][lt_apr['c'] == 1]}
    rem_st = {int(i) for i in lt_apr['i'][lt_apr['c'] == -1]}
    exapr24_lt_st = {int(i) for i in cand_rows['i'][y24 & ~apr & ltm]}
    apr_nonlt_st = {int(i) for i in cand_rows['i'][apr & ~ltm]}
    print(f"STOCK1316 aprLT10_n=291 distinct_stocks={len(scnt)} entries_per_stock_dist="
          + ",".join(f"{k}x{v}stocks" for k, v in sorted(dist.items()))
          + f" repeat_stocks_ge2={sum(1 for v in cnts if v>=2)} repeat_entries={sum(v for v in cnts if v>=2)} "
          f"repeat_entry_share={sum(v for v in cnts if v>=2)/291:.4f} "
          f"top1_stock_share={cnts[0]/291:.4f} top4_stock_share={sum(cnts[:4])/291:.4f} top10_stock_share={sum(cnts[:10])/291:.4f} "
          f"stock_HHI={sum((v/291)**2 for v in cnts):.4f} kept_distinct={len(kept_st)} removed_distinct={len(rem_st)} "
          f"kept_removed_stock_overlap={len(kept_st & rem_st)} "
          f"overlap_with_2024exApr_LT10_stocks={len(set(scnt) & exapr24_lt_st)} of_exApr2024LT10_distinct={len(exapr24_lt_st)} "
          f"also_nonLT10_in_apr={len(set(scnt) & apr_nonlt_st)}")
    for rank, (i, n) in enumerate(scnt.most_common(10), 1):
        s = lt_apr[lt_apr['i'] == i]
        print(f"STOCKTOP1316 rank{rank} sym={P.syms[i]} LT10_n={n} share291={n/291:.4f} "
              f"kept={int((s['c']==1).sum())} removed={int((s['c']==-1).sum())} "
              f"entry_days={len(np.unique(s['t']))} dates={','.join(P.days[t] for t in sorted(np.unique(s['t'])))} "
              f"mean_r={s['r'].mean():+.4f} sum_r={s['r'].sum():+.4f}")
    for win, wm in (('2024AprOnly', y24 & apr), ('2024exApr', y24 & ~apr), ('ALLex2024-04', ~apr)):
        sub = cand_rows[wm]
        for cls, nm in ((1, 'kept'), (-1, 'removed')):
            bucket_line(f"CAND_{win}_{nm}", sub['r'][sub['c'] == cls])
        bucket_diff(f"CAND_{win}", sub['r'][sub['c'] == 1], sub['r'][sub['c'] == -1])
        rk, rr = sub['r'][sub['c'] == 1], sub['r'][sub['c'] == -1]
        print(f"EXAPR1316 CAND_{win} n_kept={len(rk)} n_removed={len(rr)} "
              f"LT10_n_kept={int((rk<-0.10).sum())} LT10_n_removed={int((rr<-0.10).sum())} "
              f"LT10_share_gap_removed_minus_kept={np.mean(rr<-0.10)-np.mean(rk<-0.10):+.4f} "
              f"entry_days={len(np.unique(sub['t']))}")
    def sel_win(rows, win):
        out = []
        for x in rows:
            mo, yr = P.days[x[0]][:7], int(P.days[x[0]][:4])
            ok = (mo == '2024-04') if win == '2024AprOnly' else \
                 (yr == 2024 and mo != '2024-04') if win == '2024exApr' else (mo != '2024-04')
            if ok:
                out.append(x)
        return out
    for win in ('2024AprOnly', '2024exApr', 'ALLex2024-04'):
        groups = {}
        for nm, rows in (('kept', [x for x in sel_win(anch_sel, win) if x[4] == 1]),
                         ('removed', [x for x in sel_win(anch_sel, win) if x[4] == -1]),
                         ('np_selected', sel_win(np_sel, win))):
            groups[nm] = np.array([x[3] for x in rows], float)
            if len(groups[nm]):
                bucket_line(f"SEL_{win}_{nm}_pooled30", groups[nm])
            else:
                print(f"BOTH1316 SEL_{win}_{nm}_pooled30 n=0")
        if len(groups['kept']) and len(groups['removed']):
            bucket_diff(f"SEL_{win}_pooled30", groups['kept'], groups['removed'])
        print(f"EXAPR1316 SEL_{win}_pooled30 n_kept={len(groups['kept'])} n_removed={len(groups['removed'])} "
              f"n_np_selected={len(groups['np_selected'])} "
              f"LT10_n_kept={int((groups['kept']<-0.10).sum())} LT10_n_removed={int((groups['removed']<-0.10).sum())}")
    print("APRXCHK1316 aprLT10=291/401 kept153 removed138 asserted; day LT10 counts sum to 291 asserted="
          f"{sum(ds)==291} stock counts sum to 291 asserted={sum(cnts)==291}")


    # ---- 1316: 2024-04 early daily pool funnel / gate / kept-removed ----
    print("EARLYDEF1316 window=entry_trading_days_2024-04-01..2024-04-10 signal=t-1; "
          "pool=maskA[t-1] split kept_netProfit>0/removed<=0/missing at t-1; gate=EWlvl>MA20 at t-1 "
          "(lvl=cumprod(1+mret) recomputed, asserted ==P.above); funnel pool->not_traded[t]/sealedLU[t]->executable"
          "(traded&~sealedLU); executable hold10 gross r identical exit defer, LT10 r<-0.10/MID -0.10..0.30/RT r>0.30; "
          "gate_off executable=HYPOTHETICAL_not_entered_not_in_CAND; overlap vs previous window trading day; descriptive only")
    lvl1316 = np.cumprod(1 + P.mret)
    ma20_1316 = pd.Series(lvl1316).rolling(20).mean().values
    fin1316 = np.isfinite(ma20_1316)
    assert np.array_equal(P.above[fin1316], (lvl1316 > ma20_1316)[fin1316])
    early_ts = [t for t in range(A, B) if '2024-04-01' <= P.days[t] <= '2024-04-10']
    def cls_of(idxs, sday):
        v = npv[sday, idxs]
        return np.where(np.isfinite(v) & (v > 0), 1, np.where(np.isfinite(v) & (v <= 0), -1, 0))
    def hold10_r(t, idxs):
        out = []
        for i in idxs:
            x = t + 10
            while x < B and not (P.traded[x, i] and not P.dnS[x, i]):
                x += 1
            out.append(P.P[min(x, B), i] / P.P[t, i] - 1)
        return np.array(out, float)
    def bucket_str(r):
        if len(r) == 0:
            return "n=0 LT10=0 MID=0 RT=0 mean=na LT10_rate=na LT10_mean=na worst=na"
        lt = r[r < -0.10]
        return (f"n={len(r)} LT10={len(lt)} MID={int(((r>=-0.10)&(r<=0.30)).sum())} RT={int((r>0.30).sum())} "
                f"mean={r.mean():+.4f} LT10_rate={len(lt)/len(r):.4f} "
                f"LT10_mean={lt.mean() if len(lt) else float('nan'):+.4f} worst={r.min():+.4f}")
    prev_pool, prev_exec = set(), set()
    agg = {}
    for t in early_ts:
        sday = t - 1
        pool = np.where(base[sday])[0]
        pool_cls = cls_of(pool, sday)
        not_tr = pool[~P.traded[t, pool]]
        sealed = pool[P.traded[t, pool] & P.luS[t, pool]]
        exec_idx = pool[P.traded[t, pool] & ~P.luS[t, pool]]
        exec_cls = cls_of(exec_idx, sday)
        r_exec = hold10_r(t, exec_idx)
        gate = bool(P.above[sday])
        if gate:
            day_cand = cand_rows[cand_rows['t'] == t]
            assert len(day_cand) == len(exec_idx), (P.days[t], len(day_cand), len(exec_idx))
            assert int((day_cand['r'] < -0.10).sum()) == int((r_exec < -0.10).sum())
            assert int((day_cand['c'] == 1).sum()) == int((exec_cls == 1).sum())
        else:
            assert len(cand_rows[cand_rows['t'] == t]) == 0, P.days[t]
        def cnt(idxs, c):
            return int((cls_of(idxs, sday) == c).sum()) if len(idxs) else 0
        pool_set, exec_set = {int(i) for i in pool}, {int(i) for i in exec_idx}
        print(f"EARLY1316 entry={P.days[t]} signal={P.days[sday]} gate_on_t-1={int(gate)} "
              f"gate_ratio_t-1={lvl1316[sday]/ma20_1316[sday]-1:+.4f} gate_ratio_t={lvl1316[t]/ma20_1316[t]-1:+.4f} "
              f"above_t={int(bool(P.above[t]))} mret_signal={P.mret[sday]:+.4f} mret_entry={P.mret[t]:+.4f} "
              f"elig_pool={int(P.elig[sday].sum())} maskA_pool={len(pool)} "
              f"pool_kept={int((pool_cls==1).sum())} pool_removed={int((pool_cls==-1).sum())} pool_missing={int((pool_cls==0).sum())} "
              f"pool_removed_share={np.mean(pool_cls==-1) if len(pool) else float('nan'):.4f} "
              f"not_traded={len(not_tr)}(kept{cnt(not_tr,1)}/removed{cnt(not_tr,-1)}) "
              f"sealedLU={len(sealed)}(kept{cnt(sealed,1)}/removed{cnt(sealed,-1)}) "
              f"executable={len(exec_idx)} exec_kept={int((exec_cls==1).sum())} exec_removed={int((exec_cls==-1).sum())} "
              f"exec_missing={int((exec_cls==0).sum())} exec_share_of_pool={len(exec_idx)/len(pool) if len(pool) else float('nan'):.4f} "
              f"exec_removed_share={np.mean(exec_cls==-1) if len(exec_idx) else float('nan'):.4f} "
              f"pool_overlap_prev={len(pool_set & prev_pool)} pool_overlap_prev_share={len(pool_set & prev_pool)/len(pool_set) if pool_set else float('nan'):.4f} "
              f"exec_overlap_prev={len(exec_set & prev_exec)} exec_overlap_prev_share={len(exec_set & prev_exec)/len(exec_set) if exec_set else float('nan'):.4f} "
              f"entered={'CAND' if gate else 'HYPOTHETICAL_gate_off_not_entered'}")
        print(f"EARLYTAIL1316 entry={P.days[t]} gate_on={int(gate)} all[{bucket_str(r_exec)}] "
              f"kept[{bucket_str(r_exec[exec_cls==1])}] removed[{bucket_str(r_exec[exec_cls==-1])}] "
              f"LT10_share_of291={int((r_exec<-0.10).sum())/291 if gate else 0.0:.4f}")
        key = 'gate_on' if gate else 'gate_off_hypothetical'
        a = agg.setdefault(key, dict(days=0, pool=0, pool_k=0, pool_r=0, exec=0, exec_k=0, exec_r=0,
                                     lt=0, lt_k=0, lt_r=0, rsum=0.0, rsum_k=0.0, rsum_r=0.0,
                                     stocks=set(), lt_stocks=set()))
        a['days'] += 1; a['pool'] += len(pool); a['pool_k'] += int((pool_cls == 1).sum())
        a['pool_r'] += int((pool_cls == -1).sum()); a['exec'] += len(exec_idx)
        a['exec_k'] += int((exec_cls == 1).sum()); a['exec_r'] += int((exec_cls == -1).sum())
        a['lt'] += int((r_exec < -0.10).sum()); a['lt_k'] += int(((r_exec < -0.10) & (exec_cls == 1)).sum())
        a['lt_r'] += int(((r_exec < -0.10) & (exec_cls == -1)).sum())
        a['rsum'] += float(r_exec.sum()); a['rsum_k'] += float(r_exec[exec_cls == 1].sum())
        a['rsum_r'] += float(r_exec[exec_cls == -1].sum())
        a['stocks'] |= exec_set
        a['lt_stocks'] |= {int(i) for i, r in zip(exec_idx, r_exec) if r < -0.10}
        prev_pool, prev_exec = pool_set, exec_set
    for key, a in agg.items():
        print(f"EARLYAGG1316 {key} days={a['days']} pool_cells={a['pool']} pool_kept={a['pool_k']} pool_removed={a['pool_r']} "
              f"pool_removed_share={a['pool_r']/a['pool'] if a['pool'] else float('nan'):.4f} "
              f"executable={a['exec']} exec_kept={a['exec_k']} exec_removed={a['exec_r']} "
              f"exec_removed_share={a['exec_r']/a['exec'] if a['exec'] else float('nan'):.4f} "
              f"LT10={a['lt']} LT10_kept={a['lt_k']} LT10_removed={a['lt_r']} "
              f"LT10_rate={a['lt']/a['exec'] if a['exec'] else float('nan'):.4f} "
              f"LT10_rate_kept={a['lt_k']/a['exec_k'] if a['exec_k'] else float('nan'):.4f} "
              f"LT10_rate_removed={a['lt_r']/a['exec_r'] if a['exec_r'] else float('nan'):.4f} "
              f"mean_r={a['rsum']/a['exec'] if a['exec'] else float('nan'):+.4f} "
              f"mean_r_kept={a['rsum_k']/a['exec_k'] if a['exec_k'] else float('nan'):+.4f} "
              f"mean_r_removed={a['rsum_r']/a['exec_r'] if a['exec_r'] else float('nan'):+.4f} "
              f"distinct_exec_stocks={len(a['stocks'])} distinct_LT10_stocks={len(a['lt_stocks'])}")
    gon = agg.get('gate_on', {})
    assert (gon.get('days'), gon.get('exec'), gon.get('exec_k'), gon.get('exec_r'),
            gon.get('lt'), gon.get('lt_k'), gon.get('lt_r')) == (5, 397, 250, 147, 291, 153, 138), gon
    print(f"EARLYXCHK1316 gate_on_days={gon['days']} executable397=kept250+removed147 LT10_291=kept153+removed138 "
          f"match_1311_top5_asserted gate_off_days={agg.get('gate_off_hypothetical',{}).get('days',0)} "
          f"window_trading_days={len(early_ts)}")

    print(f"YEARFACTOR1316 anchor_yr=" + "/".join(f"{a_s[f'yr{y}']:.4f}" for y in range(2021, 2027))
          + " np_yr=" + "/".join(f"{n_s[f'yr{y}']:.4f}" for y in range(2021, 2027))
          + " np_minus_anchor_yr=" + "/".join(f"{n_s[f'yr{y}']-a_s[f'yr{y}']:+.4f}" for y in range(2021, 2027))
          + " placebo_pctile_1286=100.00/74.20/16.00/3.40/86.00/89.00 (quoted from 1286, not rerun)")
    print("TRIALS1316 trials=1 descriptive design / 0 new parameters / 0 search (2024-04-01..10 daily pool funnel+gate+kept/removed LT10/MID/RT, gate-off hypothetical executable labelled not-entered; 1311 Apr/exApr sections inherited as anchors) "
          "on anchor+np cells from 1274, placebo pctiles quoted from 1286; rule/np definition known on "
          "2021-2026 sample, hist ~15000 param-set selection bias not removed, pseudo-OOS, "
          "yearly gaps descriptive (overlapping entries, seed repeats, entry-year vs calendar-factor mismatch)")
    print("NOTE1316 2026-12-09..11 isST placeholder False/amount missing unverified; fin PIT pubDate<=t-1 "
          "same-day intraday timing unverified; netProfit YTD-cumulative not TTM, latest-report mixes stat "
          "quarters; restated financials unverified; delisted final-crash completeness unverified; dividend "
          "adjustment unverified; slippage beyond fixed cost unverified; CAND hypothetical entries ignore "
          "8-slot capacity/held-stock exclusion (SEL layer covers selected trades); 8-slot leg conflicts "
          "single-stock decision, research only. Paper only, no orders.")
    print("DONE1316")

if __name__ == "__main__":
    main()
