#!/usr/bin/env python3
"""1333 cost sensitivity + stamp-duty regime split (paper only, no orders).
Policy premise (given in task, NOT verified online in this run -> unverified):
securities transaction stamp duty halved from 2023-08-28, sell side
0.10% -> 0.05%, i.e. roundtrip cost falls by 0.05pp for sells on/after that
date. Construction per task: nominal total roundtrip cost c in {0.25,0.5,1%}
applies BEFORE 2023-08-28; after, total = c - 0.05pp (fixed part c-0.10pp
commission/etc + stamp 0.05pp). Cost is deducted at exit in the frozen
engine (cap *= 1+r-cost), so the regime is assigned by EXIT (sell) date:
exit < 2023-08-28 -> c, exit >= 2023-08-28 -> c-0.0005. Trades straddling
the date get the post rate, as stamp duty is charged on the sell.
Cells: CONST c (all period) vs SEG c->c-0.05pp for main tiers 0.25/0.5/1%;
pure 0.05pp effect two ways: (i) actual post-only SEG vs CONST, (ii)
hypothetical full-period CONST(c-0.05pp) vs CONST(c); stamp-only cells
CONST 0.10% vs SEG 0.10%->0.05% (zero fixed part). Extra nominal grid
0/0.75/1.25/1.5% (CONST) and 0.75/1.25/1.5% (SEG) only to bracket the
breakeven-cost interpolation (term = EW / = 1). Random control (elig pool,
same gate/slots/hold, cost-schedule matched, paired seeds) for the 6 main
cells. Frozen cold_A: lag1 close buy, maskA, gate above MA20 at t-1,
8 slots hold10 close exit. Panel/engine reused from helper981 (Panel,
run_cold, weekly_log, mdd, stats); 942 ext panel to 2026-12-11
(12-09..11 isST placeholder False, amount/turnover NaN, unverified).
CONST mode must match engine run_cold exactly (asserted, 3 tiers x 30
seeds); baseline CONST 0.5% terminal median must reproduce 1.9978; trade
lists (entry/exit/symbol) asserted identical across all cost cells per
seed (cost does not feed back into selection), so all differences are
pure cost arithmetic on identical trades. Offline, local npz only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, weekly_log, mdd, stats = h.Panel, h.run_cold, h.weekly_log, h.mdd, h.stats
MAIN = [0.0025, 0.005, 0.01]
STAMP_CUT = "2023-08-28"
DELTA = 0.0005  # 0.05pp stamp-duty halving, sell side

_CAND = {}
def cand_table(p, a, b, rand):
    key = (id(p), a, b, rand)
    if key not in _CAND:
        tab = {}
        for t in range(a, b):
            if p.above[t-1]:
                base = p.elig[t-1] if rand else p.maskA[t-1]
                tab[t] = [int(i) for i in np.where(base & p.traded[t] & ~p.luS[t])[0]]
        _CAND[key] = tab
    return _CAND[key]

def run_cold_cost(p, a, b, cost_pre, cost_post, cut_idx, seed, rand=False):
    """Verbatim copy of helper981 run_cold; only change: cost deducted at
    exit is cost_pre if exit index < cut_idx else cost_post (candidate scan
    precomputed, identical content/order; CONST exact assert proves it)."""
    cand_tab = cand_table(p, a, b, rand)
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1
                cap[j] *= (1+r-(cost_pre if t < cut_idx else cost_post))
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and t in cand_tab:
            free = [j for j in range(K) if hold[j] < 0]; held = {x for x in hold if x >= 0}
            cl = [i for i in cand_tab[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def cell_stats(eqs, dates, ret_yrs, ret_dates, ew_w, rand_eqs=None):
    eqs = np.array(eqs); rets = eqs[:, 1:]/eqs[:, :-1]-1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = {nm: float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
           for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
    pre_m = np.array([d < STAMP_CUT for d in ret_dates])
    stamp = {nm: float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
             for nm, m in (("pre", pre_m), ("post", ~pre_m))}
    yrs = {y: float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)}
    ts, te, tr = [], [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0]-df.iloc[:, 1]).values
        te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        if rand_eqs is not None:
            rw = weekly_log(rand_eqs[k], dates)
            df2 = pd.concat([lw, rw], axis=1, join='inner').dropna()
            d2 = (df2.iloc[:, 0]-df2.iloc[:, 1]).values
            tr.append(d2.mean()/(d2.std(ddof=1)/np.sqrt(len(d2))))
    med = np.median(eqs, axis=0); r = med[1:]/med[:-1]-1
    roll = {f"{y0}-{y0+1}": float(np.prod(1+r[(ret_yrs >= y0) & (ret_yrs <= y0+1)])) for y0 in range(2021, 2025)}
    return dict(term=tm, p10=t10, p90=t90, mdd=dm, mdd10=d10, mdd90=d90, seg=seg, stamp=stamp,
                yrs=yrs, t_self=float(np.median(ts)), t_ew=float(np.median(te)),
                t_rand=float(np.median(tr)) if tr else float('nan'), roll=roll, nweeks=len(ew_w))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    cut = p.di[STAMP_CUT]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} stamp_cut={STAMP_CUT} cut_idx_in_panel={cut} "
          f"trading_days_pre_cut={cut-a} trading_days_from_cut={b-cut+1} day_before_cut={p.days[cut-1]}")
    print("CONV1333 frozen cold_A lag1 close buy: t-1 maskA+gate(above MA20), t close entry, 8 slots hold10 close exit, "
          "sealed-LU excluded, LD/suspension defer; roundtrip cost deducted at exit, regime by EXIT date; "
          "CONST c all period vs SEG c before 2023-08-28 then c-0.05pp (stamp sell 0.10%->0.05% premise given in task, "
          "not verified online = unverified; fixed part=c-0.10pp); pure 0.05pp effect: SEG-vs-CONST (post-only, actual) and "
          "CONST(c-0.05pp)-vs-CONST(c) (full-period hypothetical); stamp-only CONST0.10% vs SEG0.10%->0.05%; "
          "extra grid CONST0/0.75/1.25/1.5% SEG0.75/1.25/1.5% for breakeven bracketing only; "
          "random=elig pool same gate/slots/hold cost-schedule-matched paired seeds, 6 main cells; "
          "panel 942 ext to 2026-12-11, 12-09..11 isST placeholder False/amount NaN unverified")
    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    ew_rets = ew[1:]/ew[:-1]-1
    ew_seg = {nm: float(np.prod(1+ew_rets[m])) for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
    ew_yrs = {y: float(np.prod(1+ew_rets[ret_yrs == y])) for y in range(2021, 2027)}
    pre_m = np.array([d < STAMP_CUT for d in ret_dates])
    print(f"EW1333 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} seg21-23={ew_seg['21-23']:.4f} seg24-26={ew_seg['24-26']:.4f} "
          f"stamp_pre_factor={np.prod(1+ew_rets[pre_m]):.4f} stamp_post_factor={np.prod(1+ew_rets[~pre_m]):.4f} "
          + " ".join(f"yr{y}={ew_yrs[y]:.4f}" for y in range(2021, 2027)))

    # cell list: (mode, nominal, cost_pre, cost_post, is_main)
    cells = []
    for c in [0.0, 0.0025, 0.005, 0.0075, 0.01, 0.0125, 0.015]:
        cells.append(("CONST", c, c, c, c in MAIN))
    for c in [0.0025, 0.005, 0.0075, 0.01, 0.0125, 0.015]:
        cells.append(("SEG", c, c, c-DELTA, c in MAIN))
    for c in MAIN:
        cells.append(("CONST_MINUS05", c, c-DELTA, c-DELTA, False))
    cells.append(("STAMP_ONLY_CONST", 0.001, 0.001, 0.001, False))
    cells.append(("STAMP_ONLY_SEG", 0.001, 0.001, 0.001-DELTA, False))

    results = {}; eq_store = {}; sig0 = None
    for mode, nom, cpre, cpost, is_main in cells:
        eqs, ntr, npost, reqs = [], [], [], []
        for sd in range(30):
            eq, tr = run_cold_cost(p, a, b, cpre, cpost, cut, sd)
            eqs.append(eq); ntr.append(len(tr)); npost.append(sum(1 for x in tr if x[1] >= cut))
            sig = tuple((x[0], x[1], x[2]) for x in tr)
            if sig0 is None:
                sig0 = {}
            if sd not in sig0:
                sig0[sd] = sig
            else:
                assert sig == sig0[sd], (mode, nom, sd)  # identical trades, pure cost arithmetic
            if mode == "CONST" and nom in MAIN:
                eq0, tr0 = run_cold(p, a, b, nom, sd)
                assert np.max(np.abs(eq-eq0)) == 0.0, (nom, sd)
                assert len(tr) == len(tr0) and all(x[:3] == y[:3] and x[3] == y[3] and x[4] == y[4]
                                                   for x, y in zip(tr, tr0)), (nom, sd)
            if is_main:
                req, _ = run_cold_cost(p, a, b, cpre, cpost, cut, sd, rand=True)
                reqs.append(req)
        eqs = np.array(eqs); eq_store[(mode, nom)] = eqs
        s = cell_stats(eqs, dates, ret_yrs, ret_dates, ew_w, np.array(reqs) if reqs else None)
        results[(mode, nom)] = s
        print(f"CELL1333 mode={mode} nominal={nom:.3%} cost_pre={cpre:.3%} cost_post={cpost:.3%} "
              f"term_med={s['term']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
              f"mdd_med={s['mdd']:.4f} mdd_p10={s['mdd10']:.4f} mdd_p90={s['mdd90']:.4f} "
              f"seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} "
              f"stamp_pre={s['stamp']['pre']:.4f} stamp_post={s['stamp']['post']:.4f} "
              + " ".join(f"yr{y}={s['yrs'][y]:.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_med={s['t_self']:.2f} vsEW_t_med={s['t_ew']:.2f} vsRAND_t_med={s['t_rand']:.2f} "
              + " ".join(f"roll{k}={v:.4f}" for k, v in s['roll'].items())
              + f" ntr_med={np.median(ntr):.1f} ntr_min={min(ntr)} ntr_max={max(ntr)} "
                f"ntr_exit_post_med={np.median(npost):.1f} ntr_exit_post_min={min(npost)} ntr_exit_post_max={max(npost)} "
                f"nweeks={s['nweeks']}")
        if reqs:
            rs = cell_stats(np.array(reqs), dates, ret_yrs, ret_dates, ew_w)
            print(f"RAND1333 mode={mode} nominal={nom:.3%} cost_pre={cpre:.3%} cost_post={cpost:.3%} "
                  f"term_med={rs['term']:.4f} p10={rs['p10']:.4f} p90={rs['p90']:.4f} mdd_med={rs['mdd']:.4f} "
                  f"seg21-23={rs['seg']['21-23']:.4f} seg24-26={rs['seg']['24-26']:.4f} "
                  f"weekly_t_self_med={rs['t_self']:.2f} vsEW_t_med={rs['t_ew']:.2f}")

    base = results[("CONST", 0.005)]['term']
    assert abs(base-1.9978) < 5e-5, base
    assert abs(float(ew[-1])-1.3572) < 5e-5, ew[-1]
    print(f"ASSERT1333 CONST_matches_engine_run_cold exact eq+trades 3 tiers x30 seeds; baseline CONST0.5% term_med={base:.4f} "
          f"expected=1.9978; EW term={ew[-1]:.4f} expected=1.3572; trade lists identical across all {len(cells)} cost cells per seed")

    def paired_diff(name, nom, hi_key, lo_key):
        hi = eq_store[hi_key][:, -1]; lo = eq_store[lo_key][:, -1]
        ratio = hi/lo
        print(f"DIFF1333 {name} nominal={nom:.3%} term_hi_med={np.median(hi):.4f} term_lo_med={np.median(lo):.4f} "
              f"abs_diff_of_medians={np.median(hi)-np.median(lo):+.4f} ratio_of_medians={np.median(hi)/np.median(lo):.4f} "
              f"paired_ratio_med={np.median(ratio):.4f} paired_ratio_p10={np.percentile(ratio,10):.4f} "
              f"paired_ratio_p90={np.percentile(ratio,90):.4f} paired_logdiff_med={np.median(np.log(ratio)):+.4f} "
              f"paired_absdiff_med={np.median(hi-lo):+.4f}")
        return float(np.median(np.log(ratio)))

    for c in MAIN:
        log_seg = paired_diff("SEG_vs_CONST_postonly_stamp_effect", c, ("SEG", c), ("CONST", c))
        log_full = paired_diff("CONST_MINUS05_vs_CONST_fullperiod_005pp", c, ("CONST_MINUS05", c), ("CONST", c))
        print(f"SHARE1333 nominal={c:.3%} postonly_log_effect={log_seg:+.4f} fullperiod_log_effect={log_full:+.4f} "
              f"postonly_share_of_fullperiod={log_seg/log_full:.4f}")
    paired_diff("STAMP_ONLY_SEG_vs_CONST", 0.001, ("STAMP_ONLY_SEG", 0.001), ("STAMP_ONLY_CONST", 0.001))
    paired_diff("GROSS_CONST0_vs_CONST05", 0.005, ("CONST", 0.0), ("CONST", 0.005))

    # breakeven nominal cost: log(term_med) linear in nominal cost, bracketing segment
    for mode, grid in (("CONST", [0.0, 0.0025, 0.005, 0.0075, 0.01, 0.0125, 0.015]),
                       ("SEG", [0.0025, 0.005, 0.0075, 0.01, 0.0125, 0.015])):
        pts = [(c, results[(mode, c)]['term']) for c in grid]
        print(f"GRID1333 mode={mode} " + " ".join(f"c{c:.3%}={t:.4f}" for c, t in pts))
        for tname, target in (("term=EW", float(ew[-1])), ("term=1", 1.0)):
            xs = np.array([x for x, _ in pts]); ys = np.log(np.array([y for _, y in pts])); lt = np.log(target)
            kind, xstar, bracket = None, float('nan'), ""
            for i in range(len(xs)-1):
                if (ys[i]-lt)*(ys[i+1]-lt) <= 0 and ys[i] != ys[i+1]:
                    xstar = xs[i]+(lt-ys[i])*(xs[i+1]-xs[i])/(ys[i+1]-ys[i]); kind = "interp"
                    bracket = f"[{xs[i]:.3%},{xs[i+1]:.3%}]"; break
            if kind is None:
                xstar = xs[-1]+(lt-ys[-1])*(xs[-1]-xs[-2])/(ys[-1]-ys[-2])
                kind = "extrap_outside_grid_unverified"; bracket = f"[{xs[-2]:.3%},{xs[-1]:.3%}]"
            print(f"BREAKEVEN1333 mode={mode} target={tname}({target:.4f}) nominal_cost_star={xstar:.4%} "
                  f"method=log-linear_{kind} bracket={bracket}")

    print(f"TRIALS1333 trials={len(cells)} cost cells (7 CONST grid + 6 SEG grid + 3 CONST_MINUS05 + 2 stamp-only) "
          f"+ 6 random controls, descriptive sensitivity only, no parameter selection; rule/params frozen inherited, "
          f"0 new picking parameters; hist ~15000 param sets (LESSONS) not counted here")
    print("NOTE1333 stamp-duty premise (2023-08-28 halving, sell 0.10%->0.05%) taken from task as policy common "
          "knowledge, NOT verified online in this run = unverified; commission/other fixed part assumed unchanged across "
          "the cut and equal to nominal-0.10pp (unverified); nominal is defined as PRE-cut total, so SEG is cheaper "
          "than CONST by construction - if a quoted all-in cost is a POST-cut figure, the pre-cut total would instead "
          "be nominal+0.05pp (that mirror variant not run); pseudo-OOS (rule selected knowing 2021-2026 outcomes); "
          "rolling 24m factors are median-curve slices, not true OOS; 2026-12-09..11 placeholder unverified; "
          "delisted final-crash completeness unverified; dividend adjustment unverified; slippage/impact beyond the "
          "fixed cost tier unverified; medians across seeds not additive (paired ratios reported alongside). "
          "Paper only, no orders.")
    print("DONE1333")

if __name__ == "__main__":
    main()
