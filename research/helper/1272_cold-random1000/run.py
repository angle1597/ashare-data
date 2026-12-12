#!/usr/bin/env python3
"""1272 cold-pool v2 random same-pool control, 1000 draws: distribution + empirical p.

Frozen: cold v2 = 62 maskA (main-board 3446 incl delisted, PIT isST excl,
price>=3, listed>=120d, bad60==0; elig-inner r20 pct>0.6 & off60 pct<=0.2 &
amt20 pct<=0.2); gate main EW>MA20 judged t-1; t close entry (lag1), 8 slots
hold10 close sell, sealed-LU excl / LD-suspension defer, pool>free slots
random pick. Engine: helper981 Panel+run_cold verbatim import (rand=True is
the elig-pool random control). Panel helper942 ext to 2026-12-11
(2026-12-09..11 isST placeholder False, amount missing, unverified).
Window 2021-01-04..2026-12-11. Main cost 0.5%.

"Same pool" two readings, declared before running:
 (MAIN) elig-pool random: same gate/slots/hold/cost/exclusions, candidates =
        elig[t-1] instead of maskA[t-1] (engine rand=True). Tests whether the
        maskA filter adds anything over random picks from the eligible pool.
 (SUB)  maskA-pool random = cold itself: 1000 seeds of run_cold(rand=False).
        This is the seed (pick-luck) distribution of the frozen rule, NOT a
        null/control: its median is the statistic being located in MAIN.
1000 seeds each (seed 0..999), 0.5% only for the 1000s; cold 30-seed anchors at
0.25/0.5/1% and rand 30-seed anchor (seeds 0..29 of the 1000) for the P2 table.
Percentile of x in rand1000 = 100*(#{rand<x}+0.5*#{rand==x})/1000.
Empirical one-sided p = (1+#{rand>=x})/(1000+1) (add-one). p is UNCORRECTED:
no multiplicity correction, and the 1000 draws are seed draws on one fixed
history, not a sampling distribution over histories; rule itself was selected
under hist ~15000 param-set search, bias not removed. Random-significant
!= passing the bar (term median>=2 etc.).
Compute: fast copy of run_cold with per-day candidate arrays precomputed and
rng.choice on an ndarray instead of a list (identical picks/rng stream,
asserted eq+trades identical to engine run_cold for cold+rand seeds 0..2);
fork Pool (default min(2,cpu), env NWORK1272), panel built once in parent and
shared copy-on-write; weekly t vectorised via week-end indices, asserted
equal to helper981 weekly_log on EW + cold seed0.
Descriptive only, trials=1 (one frozen rule vs its random control; 1000 draws
are Monte-Carlo size, not parameter trials). Offline, local npz only.
Paper only, no orders."""
import os, sys, time, hashlib, warnings, multiprocessing as mp
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, stats, COSTS

P = A = B = None
WEEK_PAIRS = None    # (prev_idx,next_idx) eq indices for valid consecutive W-FRI bins
EW_W = None          # EW weekly log returns, aligned with WEEK_PAIRS
SEG_MASKS = None     # list of (name, mask over daily rets)
CAND = None          # CAND[rand][t] = candidate idx array for entry day t
YR_MASKS = None

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def weekly_t(eq):
    le = np.log(np.maximum(eq, 1e-12))
    lw = le[WEEK_PAIRS[1]] - le[WEEK_PAIRS[0]]
    t_self = lw.mean() / (lw.std(ddof=1) / np.sqrt(len(lw)))
    d = lw - EW_W
    t_ew = d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))
    return float(t_self), float(t_ew)

def run_cold_fast(p, a, b, cost, seed, rand=False):
    """run_cold copy; only change: precomputed candidate arrays + rng.choice
    on ndarray (same values/order -> same picks, asserted vs engine)."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []
    cand_by_t = CAND[rand]
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t - 1]:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                cand = cand_by_t[t]
                held = [h for h in hold if h >= 0]
                cl = cand[~np.isin(cand, held)] if held else cand
                if len(cl):
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum()
    return eq, trades


def one(task):
    kind, seed, cost, keep_eq = task
    eq, tr = run_cold_fast(P, A, B, cost, seed, rand=(kind == 'rand'))
    rets = eq[1:] / eq[:-1] - 1
    ts, te = weekly_t(eq)
    out = dict(kind=kind, seed=seed, cost=cost, term=float(eq[-1]), mdd=mdd(eq),
               t_self=ts, t_ew=te, ntr=len(tr),
               seg=[float(np.prod(1 + rets[m])) for _, m in SEG_MASKS],
               yr=[float(np.prod(1 + rets[m])) for _, m in YR_MASKS])
    if keep_eq:
        out['eq'] = eq
    return out

def curve_stats(eqs, dates, ret_yrs, ew_w):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = {}; seg10 = {}; seg90 = {}
    for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
        vals = [np.prod(1 + rets[k, m]) for k in range(len(eqs))]
        seg[nm], seg10[nm], seg90[nm] = stats(vals)
    yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))]))
           for y in range(2021, 2027)}
    ts = []; te = []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
    roll = {}
    for y0 in range(2021, 2025):
        m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1); roll[f"{y0}-{y0+1}"] = float(np.prod(1 + r[m]))
    return dict(term=(tm, t10, t90), tmin=float(eqs[:, -1].min()), tmax=float(eqs[:, -1].max()),
                mdd=(dm, d10, d90), seg=seg, seg10=seg10, seg90=seg90, yrs=yrs,
                t_self=float(np.median(ts)), t_ew=float(np.median(te)), roll=roll)

def fmt_curve(tag, s, extra=""):
    tm, t10, t90 = s['term']; dm, d10, d90 = s['mdd']
    return (f"{tag} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={s['tmin']:.4f} max={s['tmax']:.4f} "
            f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
            f"seg21-23={s['seg']['21-23']:.4f} seg21-23_p10={s['seg10']['21-23']:.4f} seg21-23_p90={s['seg90']['21-23']:.4f} "
            f"seg24-26={s['seg']['24-26']:.4f} seg24-26_p10={s['seg10']['24-26']:.4f} seg24-26_p90={s['seg90']['24-26']:.4f} "
            + " ".join(f"yr{y}={s['yrs'][y]:.4f}" for y in range(2021, 2027))
            + f" weekly_t_self_med={s['t_self']:.2f} vsEW_t_med={s['t_ew']:.2f} "
            + " ".join(f"roll{k}={v:.4f}" for k, v in s['roll'].items()) + extra)

def dist_line(tag, v):
    v = np.asarray(v, float)
    qs = [1, 5, 10, 25, 50, 75, 90, 95, 99]
    return (f"{tag} n={len(v)} mean={v.mean():.4f} sd={v.std(ddof=1):.4f} min={v.min():.4f} "
            + " ".join(f"q{q}={np.percentile(v, q):.4f}" for q in qs)
            + f" max={v.max():.4f}")

def pct_p(rand_vals, x):
    r = np.asarray(rand_vals, float)
    pctile = 100.0 * ((r < x).sum() + 0.5 * (r == x).sum()) / len(r)
    ge = int((r >= x).sum())
    p_emp = (1 + ge) / (len(r) + 1)
    return pctile, ge, p_emp

def main():
    global P, A, B, WEEK_PAIRS, EW_W, SEG_MASKS, YR_MASKS, CAND
    t_start = time.time()
    ext = os.path.expanduser('~/workspace/helper942')
    P = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in P.files:
        print(f"MANIFEST1272 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    A = P.di["2021-01-04"]; B = P.di["2026-12-11"]
    dates = P.days[A:B + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1272 {dates[0]}..{dates[-1]} ndays={B-A+1} nrets={len(ret_dates)} main={int(P.main.sum())}")
    print("CONV1272 cold-v2=62 maskA no-eps; gate EW>MA20 t-1; t close entry lag1; 8slot hold10 close; "
          "sealedLU excl/LD-susp defer; pool>free rng.choice; MAIN rand=elig[t-1] pool same gate/slots/hold/cost "
          "(engine rand=True) 1000 seeds 0..999 @0.5%; SUB cold=maskA pool 1000 seeds 0..999 @0.5% (seed/pick-luck "
          "distribution, not a null); pctile=100*(#rand<x+0.5#rand==x)/1000; p_emp=(1+#rand>=x)/1001 uncorrected; "
          "trials=1 descriptive, 1000=MC size not param trials")
    ew = np.concatenate([[1.0], np.cumprod(1 + P.mret[A + 1:B + 1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1272 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} "
          f"weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    # week-end indices replicating weekly_log W-FRI resample-last
    dts = pd.to_datetime(dates)
    assert max(dts.dayofweek) <= 4, "weekend trading day present"
    bin_end = dts + pd.to_timedelta(4 - dts.dayofweek, unit='D')
    # replicate resample('W-FRI').last().diff().dropna(): calendar weeks with
    # no trading day are NaN bins; diff then drops that bin AND the next one.
    all_bins = pd.date_range(bin_end[0], bin_end[-1], freq='7D')
    last_idx = {}
    for i, be in enumerate(bin_end):
        last_idx[be] = i
    bin_idx = np.array([last_idx.get(be, -1) for be in all_bins])
    ok = (bin_idx[:-1] >= 0) & (bin_idx[1:] >= 0)
    WEEK_PAIRS = (bin_idx[:-1][ok], bin_idx[1:][ok])
    le = np.log(np.maximum(ew, 1e-12))
    EW_W = le[WEEK_PAIRS[1]] - le[WEEK_PAIRS[0]]
    assert len(EW_W) == len(ew_w) and np.allclose(EW_W, ew_w.values), "weekly vectorisation != weekly_log (EW)"
    SEG_MASKS = [("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)]
    YR_MASKS = [(str(y), ret_yrs == y) for y in range(2021, 2027)]
    print(f"WEEK1272 ncal_week_bins={len(all_bins)} nempty_bins={int((bin_idx<0).sum())} nweekly_rets={len(EW_W)} vectorised==weekly_log asserted on EW")

    CAND = {False: [None] * (B + 1), True: [None] * (B + 1)}
    for t in range(A, B):
        CAND[False][t] = np.where(P.maskA[t - 1] & P.traded[t] & ~P.luS[t])[0]
        CAND[True][t] = np.where(P.elig[t - 1] & P.traded[t] & ~P.luS[t])[0]
    for rand_ in (False, True):
        for sd in range(3):
            eq0, tr0 = run_cold(P, A, B, 0.005, sd, rand=rand_)
            eq1, tr1 = run_cold_fast(P, A, B, 0.005, sd, rand=rand_)
            assert np.array_equal(eq0, eq1) and tr0 == tr1, (rand_, sd)
    print("FASTCHK1272 run_cold_fast eq+trades identical to engine run_cold: cold seeds0-2 + rand seeds0-2 @0.5%")
    nwork = int(os.environ.get('NWORK1272', min(2, os.cpu_count() or 1)))
    tasks = ([('cold', s, c, True) for c in COSTS for s in range(30)]
             + [('cold', s, 0.005, False) for s in range(30, 1000)]
             + [('rand', s, 0.005, s < 30) for s in range(1000)])
    print(f"RUN1272 tasks={len(tasks)} workers={nwork} (fork, panel shared COW; per-seed identical to serial)")
    if nwork > 1:
        with mp.get_context('fork').Pool(nwork) as pool:
            res = pool.map(one, tasks, chunksize=10)
    else:
        res = [one(t) for t in tasks]
    elapsed = time.time() - t_start
    print(f"ELAPSED1272 total_sec={elapsed:.1f} workers={nwork} tasks={len(tasks)}")

    cold30 = {c: sorted([r for r in res if r['kind'] == 'cold' and r['cost'] == c and r['seed'] < 30],
                         key=lambda r: r['seed']) for c in COSTS}
    cold1000 = sorted([r for r in res if r['kind'] == 'cold' and r['cost'] == 0.005],
                      key=lambda r: r['seed'])
    rand1000 = sorted([r for r in res if r['kind'] == 'rand'], key=lambda r: r['seed'])
    assert len(cold1000) == 1000 and len(rand1000) == 1000
    assert [r['seed'] for r in cold1000] == list(range(1000))
    assert [r['seed'] for r in rand1000] == list(range(1000))

    # P2 anchor curves (30 seeds, original weekly_log path)
    for c in COSTS:
        eqs = np.array([r['eq'] for r in cold30[c]])
        s = curve_stats(eqs, dates, ret_yrs, ew_w)
        ntr = [r['ntr'] for r in cold30[c]]
        print(fmt_curve(f"CURVE1272 cold cost={c:.3%}", s,
                        f" ntr_med={np.median(ntr):.1f} ntr_seed0={ntr[0]} ntr_min={min(ntr)} ntr_max={max(ntr)}"))
    reqs = np.array([r['eq'] for r in rand1000[:30]])
    rs = curve_stats(reqs, dates, ret_yrs, ew_w)
    print(fmt_curve("RAND30_1272 elig-random cost=0.500%", rs,
                    f" ntr_med={np.median([r['ntr'] for r in rand1000[:30]]):.1f}"))
    # weekly vectorisation check on cold seed0
    lw0 = weekly_log(cold30[0.005][0]['eq'], dates)
    t_ref = lw0.values.mean() / (lw0.values.std(ddof=1) / np.sqrt(len(lw0)))
    assert abs(t_ref - cold30[0.005][0]['t_self']) < 1e-9, (t_ref, cold30[0.005][0]['t_self'])
    print(f"WEEKCHK1272 cold_seed0 weekly_t vectorised={cold30[0.005][0]['t_self']:.6f} weekly_log={t_ref:.6f} equal")

    cold_med30 = float(np.median([r['term'] for r in cold30[0.005]]))
    rand_med30 = float(np.median([r['term'] for r in rand1000[:30]]))
    print(f"ANCHOR1272 cold30_term_med_0.5={cold_med30:.4f} expected~1.9978 diff={cold_med30-1.9978:+.4f} "
          f"rand30_term_med_0.5={rand_med30:.4f} expected~0.9426 diff={rand_med30-0.9426:+.4f} "
          f"cold_ntr_med={np.median([r['ntr'] for r in cold30[0.005]]):.1f} cold_ntr_seed0={cold30[0.005][0]['ntr']}")
    assert abs(cold_med30 - 1.9978) < 5e-5 and abs(rand_med30 - 0.9426) < 5e-5

    def col(rows, k):
        return np.array([r[k] for r in rows], float)
    for name, rows in (("rand1000_MAIN_elig", rand1000), ("cold1000_SUB_maskA", cold1000)):
        print(dist_line(f"DIST1272 {name} term", col(rows, 'term')))
        print(dist_line(f"DIST1272 {name} mdd", col(rows, 'mdd')))
        print(dist_line(f"DIST1272 {name} weekly_t_self", col(rows, 't_self')))
        print(dist_line(f"DIST1272 {name} weekly_t_vsEW", col(rows, 't_ew')))
        print(dist_line(f"DIST1272 {name} seg21-23", [r['seg'][0] for r in rows]))
        print(dist_line(f"DIST1272 {name} seg24-26", [r['seg'][1] for r in rows]))
        for yi, y in enumerate(range(2021, 2027)):
            print(dist_line(f"DIST1272 {name} yr{y}", [r['yr'][yi] for r in rows]))
        print(dist_line(f"DIST1272 {name} ntr_closed", col(rows, 'ntr')))
        t = col(rows, 'term')
        print(f"SHARE1272 {name} term>=2 share={np.mean(t>=2):.4f} term>=1 share={np.mean(t>=1):.4f} "
              f"term>EW({ew[-1]:.4f}) share={np.mean(t>ew[-1]):.4f} mdd>=-0.25 share={np.mean(col(rows,'mdd')>=-0.25):.4f} "
              f"weekly_t_self>=2 share={np.mean(col(rows,'t_self')>=2):.4f}")

    # histogram of rand1000 / cold1000 terminal values
    bins = [0, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, np.inf]
    for name, rows in (("rand1000_MAIN_elig", rand1000), ("cold1000_SUB_maskA", cold1000)):
        h, _ = np.histogram(col(rows, 'term'), bins=bins)
        print(f"HIST1272 {name} term bins=" + ",".join(
            f"[{bins[i]:.2f},{bins[i+1]:.2f})={h[i]}" for i in range(len(h))))

    # locate cold statistics in rand1000 (MAIN null)
    stats_to_locate = []
    for label, rows30 in (("cold30med", cold30[0.005]),):
        stats_to_locate += [
            (label, 'term', float(np.median(col(rows30, 'term'))), col(rand1000, 'term')),
            (label, 'mdd', float(np.median(col(rows30, 'mdd'))), col(rand1000, 'mdd')),
            (label, 'weekly_t_self', float(np.median(col(rows30, 't_self'))), col(rand1000, 't_self')),
            (label, 'weekly_t_vsEW', float(np.median(col(rows30, 't_ew'))), col(rand1000, 't_ew')),
            (label, 'seg21-23', float(np.median([r['seg'][0] for r in rows30])),
             np.array([r['seg'][0] for r in rand1000])),
            (label, 'seg24-26', float(np.median([r['seg'][1] for r in rows30])),
             np.array([r['seg'][1] for r in rand1000])),
        ]
        for yi, y in enumerate(range(2021, 2027)):
            stats_to_locate.append((label, f'yr{y}',
                                    float(np.median([r['yr'][yi] for r in rows30])),
                                    np.array([r['yr'][yi] for r in rand1000])))
    for label in ("cold1000med",):
        stats_to_locate += [
            (label, 'term', float(np.median(col(cold1000, 'term'))), col(rand1000, 'term')),
            (label, 'mdd', float(np.median(col(cold1000, 'mdd'))), col(rand1000, 'mdd')),
            (label, 'weekly_t_self', float(np.median(col(cold1000, 't_self'))), col(rand1000, 't_self')),
            (label, 'weekly_t_vsEW', float(np.median(col(cold1000, 't_ew'))), col(rand1000, 't_ew')),
            (label, 'seg21-23', float(np.median([r['seg'][0] for r in cold1000])),
             np.array([r['seg'][0] for r in rand1000])),
            (label, 'seg24-26', float(np.median([r['seg'][1] for r in cold1000])),
             np.array([r['seg'][1] for r in rand1000])),
        ]
    for label, metric, x, rv in stats_to_locate:
        pctile, ge, p_emp = pct_p(rv, x)
        print(f"LOCATE1272 {label} {metric} x={x:.4f} rand1000_pctile={pctile:.2f} "
              f"n_rand>=x={ge}/1000 p_emp_addone={p_emp:.4f} rand_med={np.median(rv):.4f} "
              f"rand_q95={np.percentile(rv,95):.4f} rand_q99={np.percentile(rv,99):.4f} rand_max={rv.max():.4f}")

    # seed-level overlap (descriptive; same seed number != paired experiment)
    ct, rt = col(cold1000, 'term'), col(rand1000, 'term')
    print(f"OVERLAP1272 cold1000_term>rand1000_med({np.median(rt):.4f}) share={np.mean(ct>np.median(rt)):.4f} "
          f"cold>rand_q90({np.percentile(rt,90):.4f}) share={np.mean(ct>np.percentile(rt,90)):.4f} "
          f"cold>rand_q95({np.percentile(rt,95):.4f}) share={np.mean(ct>np.percentile(rt,95)):.4f} "
          f"cold>rand_q99({np.percentile(rt,99):.4f}) share={np.mean(ct>np.percentile(rt,99)):.4f} "
          f"same-seed-number cold>rand share={np.mean(ct>rt):.4f} (arbitrary pairing, descriptive only) "
          f"median_ratio_cold_over_rand_same_seed={np.median(ct/rt):.4f}")
    print("OLD1032_1272 reference only (1032 report via HELPER_TODO line): rand1000 cold term pctile=97.40 "
          "weekly_t pctile=98.60 seg21-23 pctile=78.20; panel/pool details of 1032 not re-verified here (unverified), "
          "compare LOCATE1272 cold30med lines above")
    print("TRIALS1272 trials=1; one frozen rule vs elig-random control, 1000+1000 seed draws = MC size not "
          "parameter trials; 0 new parameters, 0 search, no new filter/rule; rule frozen 62 maskA, engine 981, "
          "panel 942 ext; hist ~15000 param-set selection bias not removed; p uncorrected for multiplicity")
    print("NOTE1272 seed distribution on one fixed history is not a sampling distribution over histories; "
          "cold1000 (SUB) is pick-luck spread of the rule itself, not a null; rand1000 (MAIN) keeps gate/slots/"
          "hold/cost so it tests maskA filter vs elig-random only, not gate/timing value; "
          "2026-12-09..11 isST placeholder False/amount missing unverified; delisted final-crash completeness "
          "unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; "
          "random-significant != passing (term med>=2 / segment / t bars judged in report). Paper only, no orders.")
    print("DONE1272")

if __name__ == "__main__":
    main()
