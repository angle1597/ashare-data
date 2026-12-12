#!/usr/bin/env python3
"""1120 three-leg combo industry top-5 concentration vs drawdown.
First check for an industry field in panel ~/workspace/helper942 ext npz
files and engine ~/workspace/helper981/run.py. If absent (expected: keys
are O/C/H/L/V/days/syms, isST/amt/days/syms, turn/days/syms only), industry
concentration is UNVERIFIED and NOT fabricated; substitute descriptive
holding concentration (non-industry): daily close combo stock weights
(sleeve weight drifted, monthly rebalance prior close, x within-leg MTM
position share; same stock summed across legs), n_hold, invested share,
max single-stock weight, top5 stock share (of combo equity), stock HHI
sum(w^2), effective N = invested^2/HHI. Relation to drawdown/next-day
return is correlation/state description only, NO filter, NO parameter
search. Legs 945/949/955 frozen via 981, panel 942 ext, window
2021-01-04..2026-12-11, 30 paired seeds (cold s + W4 s + panic
deterministic), concentration at 0.5% cost, P2 tiers 0.25/0.5/1%.
trials=1. Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util, re
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
LEGS = ("cold", "w4", "panic")
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

# slot-recording copies of eng.run_cold / eng.run_panic (1114, logic verbatim)
def run_cold_slots(p, a, b, cost, seed):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]), j, 0)); hold[j] = -1
        if t < b and p.above[t-1]:
            cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    for j in range(K):
        if hold[j] >= 0:
            trades.append((ent[j], b, hold[j], float(p.P[b, hold[j]]/p.P[ent[j], hold[j]]-1), float(entcap[j]), j, 1))
    return eq, trades

def run_panic_slots(p, a, b, cost, seed=0):
    rng = np.random.default_rng(seed); K = 3
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i]/p.Cf[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]), j, 0)); hold[j] = -1
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                pool = [i for i in eng.panic_picks(p, t-1) if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                        and i not in {h for h in hold if h >= 0}]
                for j, i in zip(free, pool[:len(free)]):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]]
        eq[t-a] = v.sum()
    for j in range(K):
        if hold[j] >= 0:
            trades.append((ent[j], b, hold[j], float(p.Cf[b, hold[j]]/p.Cf[ent[j], hold[j]]-1), float(entcap[j]), j, 1))
    return eq, trades

def leg_eq_and_positions(p, leg, trades, a, b, cost):
    """Unlimited reconstruction (1114 simulate u=1) + daily close position
    values in leg-equity units: pos[t-a] = {stock_idx: value}. Exit day
    close: position closed, excluded (cold/panic open-at-b included)."""
    eq = np.zeros(b-a+1); pos = [dict() for _ in range(b-a+1)]
    if leg == "w4":
        slots = [(1.0, sorted(trades))]
    else:
        K = 8 if leg == "cold" else 3
        slots = [(1.0/K, sorted([t for t in trades if t[5] == j])) for j in range(K)]
    for cap0, trs in slots:
        cap = cap0; cursor = a
        for tr in trs:
            en, x, i, r = tr[0], tr[1], tr[2], tr[3]
            assert en >= cursor, (leg, en, cursor)
            if en > cursor: eq[cursor-a:en-a] += cap
            f = tr[5] if leg == "w4" else 1.0
            if x > en:
                if leg == "cold": ratio = p.P[en:x, i]/p.P[en, i]
                elif leg == "panic": ratio = p.Cf[en:x, i]/p.Cf[en, i]
                else: ratio = p.Cf[en:x, i]/tr[6]
                eq[en-a:x-a] += cap*(1+f*(ratio-1))
                for k, t in enumerate(range(en, x)):
                    val = cap*f*ratio[k] if leg == "w4" else cap*ratio[k]
                    if val > 0: pos[t-a][i] = pos[t-a].get(i, 0.0)+float(val)
            open_end = (leg != 'w4' and len(tr) > 6 and tr[6] == 1)
            if open_end:  # still held at b close
                val = cap*(1+r)
                pos[b-a][i] = pos[b-a].get(i, 0.0)+float(val)
            cap = cap*(1+f*(r if open_end else r-cost)); cursor = x
        if cursor <= b: eq[cursor-a:] += cap
    return eq, pos

def combine_weights(leg_rets, dates, rebal_cost):
    """eng.combine eq-mode arithmetic + end-of-day sleeve weights (T,3)."""
    R = leg_rets.T; n = len(R); months = [d[:7] for d in dates]
    w = np.array([1/3, 1/3, 1/3]); val = 1.0; eq = [1.0]; wlog = [w.copy()]
    for t in range(n):
        if months[t+1] != months[t]:
            target = np.array([1/3, 1/3, 1/3])
            turn = float(np.abs(target-w).sum()/2); w = target
            val *= (1-turn*rebal_cost)
        r = float(w @ R[t]); val *= (1+r); eq.append(val)
        w = w*(1+R[t])/(1+r); wlog.append(w.copy())
    return np.array(eq), np.array(wlog)

def corr(x, y, spear=False):
    x = np.asarray(x, float); y = np.asarray(y, float)
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 30: return float('nan')
    if spear:
        x = pd.Series(x[m]).rank().values; y = pd.Series(y[m]).rank().values
    else:
        x, y = x[m], y[m]
    if x.std() == 0 or y.std() == 0: return float('nan')
    return float(np.corrcoef(x, y)[0, 1])

def med3(v):
    v = np.array(v, float); v = v[np.isfinite(v)]
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    # ---- industry field check (evidence) ----
    ind_keys = []
    for fn in ("cache_full5_v3_ext.npz", "bs_aligned_v3_ext.npz", "turn_aligned_v3_ext.npz"):
        path = f"{ext}/{fn}"; d = np.load(path, allow_pickle=False)
        keys = list(d.files)
        hits = [k for k in keys if re.search(r'indust|sector|行业|板块|申万|sw_|citic|中信', k, re.I)]
        ind_keys += hits
        print(f"FIELDS1120 {fn} keys={','.join(keys)} industry_like_keys={hits if hits else 'none'} "
              f"shapes=" + ",".join(f"{k}{d[k].shape}" for k in keys))
    eng_src = open(os.path.expanduser('~/workspace/helper981/run.py'), encoding='utf-8').read()
    eng_hits = re.findall(r'indust\w*|sector|行业|板块|申万', eng_src, re.I)
    print(f"FIELDS1120 engine981_run.py industry_keyword_hits={len(eng_hits)} panel_attrs_used=O/C/H/L/V/days/syms/isST/amt(+turn in ext file, unused by engine)")
    has_industry = len(ind_keys) > 0 or len(eng_hits) > 0
    print(f"INDUSTRY1120 has_industry_field={has_industry} -> " +
          ("industry concentration computed" if has_industry else
           "NO industry field in panel ext npz or 981 engine; industry top5/HHI UNVERIFIED, not fabricated; substitute=stock-level holding concentration (non-industry)"))

    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; T = b-a+1
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={T} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1120 legs=945/949/955 frozen via 981; eq sleeve1/3 monthly rebalance prior close drift net tau*c (949); panel=942 ext (12-09..11 isST placeholder False amt NaN unverified); "
          "concentration=close combo stock weights (drifted sleeve w x within-leg MTM share, same stock summed across legs, exit-day close excluded, cash=1-invested), top5=sum 5 largest stock weights/combo equity, HHI=sum w^2, effN=invested^2/HHI; "
          "relations per-seed corr/state medians across 30 seeds, descriptive only, no filter/search; industry absent -> unverified")
    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1120 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")

    # ---- capture trades once ----
    trades = {}; eng_eq05 = {}
    for leg in LEGS:
        seeds = range(30) if leg in ("cold", "w4") else [0]
        trades[leg] = []; eng_eq05[leg] = []
        for sd in seeds:
            if leg == "cold": eq, tr = run_cold_slots(p, a, b, 0.005, sd)
            elif leg == "panic": eq, tr = run_panic_slots(p, a, b, 0.005, sd)
            else: eq, tr = eng.run_w4(p, a, b, 0.005, sd, by)
            trades[leg].append(tr); eng_eq05[leg].append(eq)
        eng_eq05[leg] = np.array(eng_eq05[leg])
        ntr = [len(t) for t in trades[leg]]
        print(f"TRADES1120 {leg} nseeds={len(ntr)} ntr_seed0={ntr[0]} ntr_med={np.median(ntr):.0f}")
    eq_c0, _ = eng.run_cold(p, a, b, 0.005, 0)
    assert np.max(np.abs(eq_c0-eng_eq05["cold"][0])) < 1e-12
    eq_p0, _, _ = eng.run_panic(p, a, b, 0.005, 0)
    assert np.max(np.abs(eq_p0-eng_eq05["panic"][0])) < 1e-12

    # ---- P2 reconciliation, 3 cost tiers (reconstruction from fixed trades) ----
    expected = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    legs_by_cost = {}; combo_by_cost = {}
    for cost in eng.COSTS:
        legs = {}
        for leg in LEGS:
            eqs = np.array([leg_eq_and_positions(p, leg, trades[leg][sd], a, b, cost)[0]
                            for sd in range(len(trades[leg]))])
            if cost == 0.005:
                assert np.max(np.abs(eqs-eng_eq05[leg])) < 1e-9, leg
            legs[leg] = eqs
            tm, t10, t90 = eng.stats(eqs[:, -1])
            print(f"LEG1120 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in eqs])[0]:.4f}")
        eqs_net = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eqs_net.append(eng.combine(lr, dates, "eq", cost)[0])
        eqs_net = np.array(eqs_net)
        legs_by_cost[cost] = legs; combo_by_cost[cost] = eqs_net
        tm = float(np.median(eqs_net[:, -1]))
        assert abs(tm-expected[cost]) < 5e-5, (cost, tm)
        dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs_net])
        print(f"COMBO1120 eq3net cost={cost:.3%} term_med={tm:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in LEGS: eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1120 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches P2 (4dp); reconstruction==engine at 0.5% maxdiff<1e-9")

    # ---- random control 0.5% ----
    rlegs = {}
    for leg in LEGS:
        eqs = []
        for sd in range(30):
            if leg == "cold": eq, _ = eng.run_cold(p, a, b, 0.005, sd, rand=True)
            elif leg == "w4": eq, _ = eng.run_w4(p, a, b, 0.005, sd, by, rand=True)
            else: eq, _, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True)
            eqs.append(eq)
        rlegs[leg] = np.array(eqs)
        tm, t10, t90 = eng.stats(rlegs[leg][:, -1])
        print(f"RAND1120 {leg} cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in rlegs[leg]])[0]:.4f}")
    reqs = np.array([eng.combine(np.array([rlegs[leg][sd][1:]/rlegs[leg][sd][:-1]-1 for leg in LEGS]), dates, "eq", 0.005)[0] for sd in range(30)])
    print(f"RAND1120 combo cost=0.500% term_med={np.median(reqs[:,-1]):.4f} p10={np.percentile(reqs[:,-1],10):.4f} p90={np.percentile(reqs[:,-1],90):.4f} mdd_med={eng.stats([eng.mdd(e) for e in reqs])[0]:.4f}")
    eng.summarize("randcombo cost=0.500%", reqs, dates, ret_yrs, ew_w)
    ceqs = combo_by_cost[0.005]; ts = []
    for sd in range(30):
        df = pd.concat([eng.weekly_log(ceqs[sd], dates), eng.weekly_log(reqs[sd], dates)], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0]-df.iloc[:, 1]).values
        ts.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
    print(f"RAND1120 combo_vs_rand_weekly_diff_t_med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f}")

    # ---- daily combo holding concentration at 0.5% ----
    legs05 = legs_by_cost[0.005]
    pos_by_leg = {}
    for leg in LEGS:
        pos_by_leg[leg] = [leg_eq_and_positions(p, leg, trades[leg][sd], a, b, 0.005)[1]
                           for sd in range(len(trades[leg]))]
    # within-leg invested share (median across seeds of daily median)
    for leg in LEGS:
        inv = []
        for sd in range(len(trades[leg])):
            leq = legs05[leg][sd]
            inv.append([sum(pos_by_leg[leg][sd][t].values())/leq[t] if leq[t] > 0 else 0.0 for t in range(T)])
        inv = np.array(inv)
        print(f"LEGINV1120 {leg} invested_share_daily_med={np.median(inv):.4f} p10={np.percentile(inv,10):.4f} p90={np.percentile(inv,90):.4f} zero_invested_day_share={float((inv<1e-9).mean()):.4f}")
    metrics = {k: np.full((30, T), np.nan) for k in ("nhold", "invested", "maxw", "top5", "hhi", "effn", "cash", "maxsleeve")}
    maxleg_share = {leg: [] for leg in LEGS}
    for sd in range(30):
        lr = np.array([legs05["cold"][sd][1:]/legs05["cold"][sd][:-1]-1,
                       legs05["w4"][sd][1:]/legs05["w4"][sd][:-1]-1,
                       legs05["panic"][0][1:]/legs05["panic"][0][:-1]-1])
        eq, wlog = combine_weights(lr, dates, 0.005)
        assert np.max(np.abs(eq-ceqs[sd])) < 1e-12
        leg_sd = {"cold": sd, "w4": sd, "panic": 0}
        maxleg_count = {leg: 0 for leg in LEGS}; maxleg_days = 0
        for t in range(T):
            agg = {}; agg_leg = {}
            for li, leg in enumerate(LEGS):
                leq = legs05[leg][leg_sd[leg]][t]
                if leq <= 0: continue
                for i, val in pos_by_leg[leg][leg_sd[leg]][t].items():
                    wgt = wlog[t, li]*val/leq
                    agg[i] = agg.get(i, 0.0)+wgt
                    if wgt > agg_leg.get(i, (0.0, leg))[0]: agg_leg[i] = (wgt, leg)
            ws = np.array(sorted(agg.values(), reverse=True)) if agg else np.array([])
            invested = float(ws.sum()) if len(ws) else 0.0
            hhi = float((ws**2).sum()) if len(ws) else 0.0
            metrics["nhold"][sd, t] = len(ws)
            metrics["invested"][sd, t] = invested
            metrics["cash"][sd, t] = 1.0-invested
            metrics["maxw"][sd, t] = float(ws[0]) if len(ws) else 0.0
            metrics["top5"][sd, t] = float(ws[:5].sum()) if len(ws) else 0.0
            metrics["hhi"][sd, t] = hhi
            metrics["effn"][sd, t] = invested**2/hhi if hhi > 0 else np.nan
            metrics["maxsleeve"][sd, t] = float(wlog[t].max())
            if len(ws):
                imax = max(agg, key=agg.get)
                maxleg_count[agg_leg[imax][1]] += 1; maxleg_days += 1
        for leg in LEGS:
            maxleg_share[leg].append(maxleg_count[leg]/maxleg_days if maxleg_days else np.nan)
    for k in ("nhold", "invested", "cash", "maxw", "top5", "hhi", "effn", "maxsleeve"):
        v = metrics[k]
        print(f"CONC1120 {k} daily_med_across_seeds_days={np.nanmedian(v):.4f} p10={np.nanpercentile(v,10):.4f} p90={np.nanpercentile(v,90):.4f} "
              f"seed_median_med={np.nanmedian(np.nanmedian(v,axis=1)):.4f} seed_median_p10={np.nanpercentile(np.nanmedian(v,axis=1),10):.4f} seed_median_p90={np.nanpercentile(np.nanmedian(v,axis=1),90):.4f}")
    for leg in LEGS:
        print(f"MAXLEG1120 max_single_stock_from_{leg}_day_share_med={np.median(maxleg_share[leg]):.4f} p10={np.percentile(maxleg_share[leg],10):.4f} p90={np.percentile(maxleg_share[leg],90):.4f}")
    # yearly concentration (median across seeds of within-year daily median)
    yrs = np.array([int(d[:4]) for d in dates])
    for y in range(2021, 2027):
        m = yrs == y
        parts = " ".join(f"{k}={np.nanmedian(np.nanmedian(metrics[k][:, m], axis=1)):.4f}" for k in ("nhold", "invested", "maxw", "top5", "hhi"))
        print(f"YEARCONC1120 {y} ndays={int(m.sum())} {parts}")

    # ---- relation to next-day return / drawdown (per seed, then median) ----
    rets = ceqs[:, 1:]/ceqs[:, :-1]-1            # (30,T-1) dated dates[1:]
    depth = ceqs/np.maximum.accumulate(ceqs, axis=1)-1  # (30,T) <=0
    for k in ("nhold", "invested", "maxw", "top5", "hhi", "effn"):
        X = metrics[k][:, :-1]
        c_next = [corr(X[sd], rets[sd]) for sd in range(30)]
        s_next = [corr(X[sd], rets[sd], spear=True) for sd in range(30)]
        c_abs = [corr(X[sd], np.abs(rets[sd])) for sd in range(30)]
        c_down = [corr(X[sd], np.minimum(rets[sd], 0)) for sd in range(30)]
        c_depth = [corr(metrics[k][sd], depth[sd]) for sd in range(30)]
        s_depth = [corr(metrics[k][sd], depth[sd], spear=True) for sd in range(30)]
        c_same = [corr(metrics[k][sd, 1:], rets[sd]) for sd in range(30)]
        print(f"CORR1120 {k} vs_next_ret pearson_med={med3(c_next)[0]:.4f} p10={med3(c_next)[1]:.4f} p90={med3(c_next)[2]:.4f} spearman_med={med3(s_next)[0]:.4f} "
              f"vs_abs_next_med={med3(c_abs)[0]:.4f} vs_downside_next_med={med3(c_down)[0]:.4f} vs_depth_contemp_pearson_med={med3(c_depth)[0]:.4f} spearman_med={med3(s_depth)[0]:.4f} vs_same_day_ret_med={med3(c_same)[0]:.4f}")
    # quintiles of prior-day concentration -> next-day return (per seed)
    for k in ("maxw", "top5", "hhi", "nhold"):
        X = metrics[k][:, :-1]
        qmean = np.full((30, 5), np.nan); qmed = np.full((30, 5), np.nan); qneg = np.full((30, 5), np.nan); qx = np.full((30, 5), np.nan)
        for sd in range(30):
            x = X[sd]; m = np.isfinite(x)
            ranks = pd.Series(x[m]).rank(pct=True).values
            q = np.minimum((ranks*5).astype(int), 4)
            r = rets[sd][m]; xv = x[m]
            for qi in range(5):
                sel = q == qi
                if sel.sum() > 20:
                    qmean[sd, qi] = r[sel].mean(); qmed[sd, qi] = np.median(r[sel])
                    qneg[sd, qi] = float((r[sel] < 0).mean()); qx[sd, qi] = np.median(xv[sel])
        for qi in range(5):
            print(f"QUINT1120 {k} q{qi+1} x_med={np.nanmedian(qx[:,qi]):.4f} next_ret_mean_med={np.nanmedian(qmean[:,qi]):.4f} next_ret_median_med={np.nanmedian(qmed[:,qi]):.4f} next_neg_share_med={np.nanmedian(qneg[:,qi]):.4f}")
        print(f"QUINT1120 {k} q5_minus_q1_next_mean_med={np.nanmedian(qmean[:,4]-qmean[:,0]):.4f} q5_minus_q1_neg_share_med={np.nanmedian(qneg[:,4]-qneg[:,0]):.4f}")
    # drawdown-state concentration + next return
    states = [("depth<=-0.10", lambda d: d <= -0.10),
              ("-0.10<depth<=-0.05", lambda d: (d > -0.10) & (d <= -0.05)),
              ("-0.05<depth<=-0.02", lambda d: (d > -0.05) & (d <= -0.02)),
              ("depth>-0.02", lambda d: d > -0.02)]
    for name, fn in states:
        nd = []; nxt = []; conc = {k: [] for k in ("nhold", "invested", "maxw", "top5", "hhi")}
        for sd in range(30):
            m = fn(depth[sd, :-1])
            nd.append(int(m.sum())); nxt.append(float(np.mean(rets[sd][m])) if m.sum() else np.nan)
            for k in conc: conc[k].append(float(np.nanmedian(metrics[k][sd, :-1][m])) if m.sum() else np.nan)
        print(f"DDSTATE1120 {name} ndays_med={np.median(nd):.0f} next_ret_mean_med={np.nanmedian(nxt):.4f} " +
              " ".join(f"{k}_med={np.nanmedian(v):.4f}" for k, v in conc.items()))
    # worst next-return days: prior concentration vs all days
    for nworst in (20, 50):
        rows = {k: [] for k in ("maxw", "top5", "hhi", "nhold", "invested")}
        base = {k: [] for k in rows}; wret = []
        for sd in range(30):
            idx = np.argsort(rets[sd])[:nworst]
            wret.append(float(np.median(rets[sd][idx])))
            for k in rows:
                rows[k].append(float(np.nanmedian(metrics[k][sd, :-1][idx])))
                base[k].append(float(np.nanmedian(metrics[k][sd, :-1])))
        print(f"WORST1120 worst{nworst}_next_days ret_med={np.median(wret):.4f} " +
              " ".join(f"prior_{k}_med={np.median(rows[k]):.4f}/all={np.median(base[k]):.4f}" for k in rows))
    # max drawdown episode per seed: peak->trough concentration
    ep = []
    for sd in range(30):
        trough = int(np.argmin(depth[sd])); peak = int(np.argmax(ceqs[sd, :trough+1]))
        ep.append((peak, trough, float(depth[sd, trough])))
    print(f"MDEP1120 peak_date_seed0={dates[ep[0][0]]} trough_date_seed0={dates[ep[0][1]]} depth_seed0={ep[0][2]:.4f} "
          f"depth_med={np.median([e[2] for e in ep]):.4f} episode_len_days_med={np.median([e[1]-e[0] for e in ep]):.0f} "
          f"trough_year_counts=" + ",".join(f"{y}:{sum(dates[e[1]][:4]==str(y) for e in ep)}" for y in range(2021, 2027)))
    for k in ("nhold", "invested", "maxw", "top5", "hhi"):
        in_ep = [float(np.nanmedian(metrics[k][sd, ep[sd][0]:ep[sd][1]+1])) for sd in range(30)]
        out_ep = []
        for sd in range(30):
            mask = np.ones(T, bool); mask[ep[sd][0]:ep[sd][1]+1] = False
            out_ep.append(float(np.nanmedian(metrics[k][sd, mask])))
        print(f"MDEP1120 {k} in_maxdd_episode_med={np.median(in_ep):.4f} outside_med={np.median(out_ep):.4f}")
    print("TRIALS1120 trials=1; descriptive concentration only, 0 new parameters, 0 search, no filter proposed; legs/rebalance inherited 945/949/955 via 981, panel 942 ext; industry field absent")
    print("NOTE1120 industry top5/HHI UNVERIFIED (no industry/sector field in 942 ext npz keys O/C/H/L/V/days/syms, isST/amt/days/syms, turn/days/syms, nor in 981 engine); stock-level concentration is NOT industry concentration and must not be read as such; "
          "correlations are per-seed descriptive (seeds share panic leg and overlapping windows, not independent samples), same-day corr is partly mechanical (winners gain weight); "
          "pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; "
          "W4 auction-band fill unverified; rebalance tau*c combined convention unverified; 2026-12-09..11 isST placeholder unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1120")

if __name__ == "__main__":
    main()
