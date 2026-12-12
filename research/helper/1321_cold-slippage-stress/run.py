#!/usr/bin/env python3
"""1321 cold-pool slippage stress (paper only, no orders).
CORRECTION of TODO wording: frozen cold_A is lag1 CLOSE buy (candidate/gate at
t-1, entry at t close, 8 slots hold10, exit close), NOT open buy. Slippage is
therefore added to the entry price: r = P[exit]/(P[ent]*(1+slip))-1, then
roundtrip cost deducted: cap *= (1+r-cost). Interim MTM likewise uses
P[t]/(P[ent]*(1+slip)). A true open-buy variant is a different, untested rule.
Grid: slip 0/0.3/0.5/1% x cost 0.25/0.5/1% = 12 stress cells (not parameter
selection), 30 seeds, 2021-01-04..2026-12-11. Panel/engine reused verbatim
from helper981 (Panel, run_cold, weekly_log, mdd, stats); 942 ext panel to
2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN, unverified).
slip=0 must match engine run_cold per-trade and equity exactly (asserted,
all 3 costs x 30 seeds); baseline 0.5% terminal median must reproduce 1.9978.
Random control: run_cold rand=True (elig pool, same gate/slots/hold), same
cost, slip-matched, 30 paired seeds. Offline, local npz only."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, weekly_log, mdd, stats = h.Panel, h.run_cold, h.weekly_log, h.mdd, h.stats
SLIPS = [0.0, 0.003, 0.005, 0.01]
COSTS = [0.0025, 0.005, 0.01]

_CAND = {}
def cand_table(p, a, b, rand):
    # precomputed candidate lists, identical content/order to verbatim
    # np.where(base & traded[t] & ~luS[t]) under gate above[t-1]; speed only,
    # slip=0 exact assert vs engine below proves equivalence
    key = (id(p), a, b, rand)
    if key not in _CAND:
        tab = {}
        for t in range(a, b):
            if p.above[t-1]:
                base = p.elig[t-1] if rand else p.maskA[t-1]
                tab[t] = [int(i) for i in np.where(base & p.traded[t] & ~p.luS[t])[0]]
        _CAND[key] = tab
    return _CAND[key]

def run_cold_slip(p, a, b, cost, seed, slip=0.0, rand=False):
    # verbatim copy of helper981 run_cold, only slip added to entry price
    # (candidate scan precomputed, see cand_table)
    cand_tab = cand_table(p, a, b, rand)
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/(p.P[ent[j], i]*(1+slip))-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and t in cand_tab:
            free = [j for j in range(K) if hold[j] < 0]; held = {x for x in hold if x >= 0}
            cl = [i for i in cand_tab[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/(p.P[ent[j], hold[j]]*(1+slip))
        eq[t-a] = v.sum()
    return eq, trades

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def cell_stats(eqs, dates, ret_yrs, ew_w, rand_eqs=None):
    eqs = np.array(eqs); rets = eqs[:, 1:]/eqs[:, :-1]-1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = {nm: float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
           for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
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
    return dict(term=tm, p10=t10, p90=t90, mdd=dm, mdd10=d10, mdd90=d90, seg=seg, yrs=yrs,
                t_self=float(np.median(ts)), t_ew=float(np.median(te)),
                t_rand=float(np.median(tr)) if tr else float('nan'), roll=roll, nweeks=len(ew_w))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1321 frozen cold_A lag1 close buy (NOT open buy; TODO wording corrected): t-1 maskA+gate(above MA20), t close entry, 8 slots hold10 close exit, sealed-LU excluded, LD/suspension defer; "
          "slip added to entry price r=Pexit/(Pent*(1+slip))-1 then minus roundtrip cost, MTM likewise; true open-buy = different untested rule; "
          "grid slip0/0.3/0.5/1% x cost0.25/0.5/1%=12 stress cells, 30 seeds, main cost0.5%; random=elig pool same gate/slots/hold slip-matched paired seeds; "
          "panel 942 ext to 2026-12-11, 12-09..11 isST placeholder False/amount NaN unverified")
    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    ew_rets = ew[1:]/ew[:-1]-1
    ew_seg = {nm: float(np.prod(1+ew_rets[m])) for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
    ew_yrs = {y: float(np.prod(1+ew_rets[ret_yrs == y])) for y in range(2021, 2027)}
    print(f"EW1321 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} seg21-23={ew_seg['21-23']:.4f} seg24-26={ew_seg['24-26']:.4f} "
          + " ".join(f"yr{y}={ew_yrs[y]:.4f}" for y in range(2021, 2027)))
    results = {}
    for cost in COSTS:
        for slip in SLIPS:
            eqs, reqs, ntr = [], [], []
            for sd in range(30):
                eq, tr = run_cold_slip(p, a, b, cost, sd, slip)
                eqs.append(eq); ntr.append(len(tr))
                req, _ = run_cold_slip(p, a, b, cost, sd, slip, rand=True)
                reqs.append(req)
                if slip == 0.0:
                    eq0, tr0 = run_cold(p, a, b, cost, sd)
                    assert np.max(np.abs(eq-eq0)) == 0.0, (cost, sd)
                    assert len(tr) == len(tr0) and all(x[:3] == y[:3] and x[3] == y[3] and x[4] == y[4] for x, y in zip(tr, tr0)), (cost, sd)
            s = cell_stats(eqs, dates, ret_yrs, ew_w, np.array(reqs))
            rs = cell_stats(reqs, dates, ret_yrs, ew_w)
            results[(cost, slip)] = (s, rs)
            print(f"CELL1321 cost={cost:.3%} slip={slip:.3%} term_med={s['term']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
                  f"mdd_med={s['mdd']:.4f} mdd_p10={s['mdd10']:.4f} mdd_p90={s['mdd90']:.4f} seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} "
                  + " ".join(f"yr{y}={s['yrs'][y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={s['t_self']:.2f} vsEW_t_med={s['t_ew']:.2f} vsRAND_t_med={s['t_rand']:.2f} "
                  + " ".join(f"roll{k}={v:.4f}" for k, v in s['roll'].items())
                  + f" ntr_med={np.median(ntr):.1f} ntr_min={min(ntr)} ntr_max={max(ntr)} nweeks={s['nweeks']}")
            print(f"RAND1321 cost={cost:.3%} slip={slip:.3%} term_med={rs['term']:.4f} p10={rs['p10']:.4f} p90={rs['p90']:.4f} mdd_med={rs['mdd']:.4f} "
                  f"seg21-23={rs['seg']['21-23']:.4f} seg24-26={rs['seg']['24-26']:.4f} weekly_t_self_med={rs['t_self']:.2f} vsEW_t_med={rs['t_ew']:.2f}")
    base = results[(0.005, 0.0)][0]['term']
    assert abs(base-1.9978) < 5e-5, base
    print(f"ASSERT1321 slip0_matches_engine_run_cold exact eq+trades all 3 costs x30 seeds; baseline cost0.5% slip0 term_med={base:.4f} expected981=1.9978")
    # degradation summary at main cost + breakeven slip (log-linear interp/extrap, labelled)
    for cost in COSTS:
        pts = [(slip, results[(cost, slip)][0]['term']) for slip in SLIPS]
        print(f"DEGRADE1321 cost={cost:.3%} " + " ".join(f"slip{sl:.3%}={t:.4f}/ratio_vs_slip0={t/pts[0][1]:.4f}" for sl, t in pts))
        for target_name, target in (("term=1", 1.0), ("term=EW", float(ew[-1]))):
            # log(term) linear in slip; find bracketing segment, else extrapolate last segment
            xs = np.array([x for x, _ in pts]); ys = np.log(np.array([y for _, y in pts])); lt = np.log(target)
            kind = None; xstar = float('nan')
            for i in range(len(xs)-1):
                if (ys[i]-lt)*(ys[i+1]-lt) <= 0 and ys[i] != ys[i+1]:
                    xstar = xs[i]+(lt-ys[i])*(xs[i+1]-xs[i])/(ys[i+1]-ys[i]); kind = "interp"; break
            if kind is None:
                xstar = xs[-1]+(lt-ys[-1])*(xs[-1]-xs[-2])/(ys[-1]-ys[-2]); kind = "extrap_outside_grid_unverified"
            print(f"BREAKEVEN1321 cost={cost:.3%} target={target_name}({target:.4f}) slip_star={xstar:.4%} method=log-linear_{kind}")
    print("TRIALS1321 trials=12 stress cells (4 slip x 3 cost), descriptive stress only, no parameter selection; rule/params frozen inherited, 0 new picking parameters; hist ~15000 param sets (LESSONS) not counted here")
    print("NOTE1321 pseudo-OOS (rule selected knowing 2021-2026 outcomes); rolling 24m factors are median-curve slices, not true OOS; "
          "2026-12-09..11 placeholder unverified; delisted final-crash completeness unverified; dividend adjustment unverified; "
          "slip model is uniform % on entry price only (no volume/queue/partial-fill, exit slip not modelled separately - cost tier covers roundtrip); "
          "true open-buy variant untested; medians across seeds not additive. Paper only, no orders.")
    print("DONE1321")

if __name__ == "__main__":
    main()
