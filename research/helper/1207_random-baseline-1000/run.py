#!/usr/bin/env python3
"""1207 random baseline x1000 vs epscold / eps two-leg. Paper only, no orders.
Descriptive only, trials=1, zero new parameters, no search.
Random caliber = engine (981) existing rand pools, extended seeds 0..999:
 rand-cold: run_cold(rand=True) semantics -- same gate (above[t-1]), 8 slots,
   hold10 lag1 close, candidate pool = elig[t-1] (full main-board eligible:
   main, traded, hist>=120, price>=3, PIT non-ST, bad60==0, r20/off60 finite,
   amt20>0) & traded[t] & not sealed-limit-up[t], minus held, uniform without
   replacement; NO maskA cold filter, NO eps filter.
 rand-panic: run_panic(rand=True) semantics -- same trigger (LD>=50 at t-1),
   3 slots, hold10 t+1 close, pool = main & valid[t] & non-ST[t] & price>=3
   & R[t]<0.095, minus held, uniform without replacement; NO panic score.
 rand-two: sleeve 1/2 + 1/2, monthly rebalance prior close, drift, tau*c
   (1137/1203 combine_k), paired seed s (rand-cold s + rand-panic s).
Selection is cost-independent, so each seed is drawn once and equity curves
for costs 0.25/0.5/1% are reconstructed from its trades (closed trade factor
1+r-cost at exit close; position still open at window end marked to market,
no cost -- engine convention). Replica uses precomputed candidate arrays but
identical rng.choice calls/order as engine; validated exact vs engine
run_cold/run_panic(rand=True) for seeds 0..29 at all 3 costs (eq curves),
and rand-two 30-seed median @0.5% asserted = 1.1660 (1134/1203 anchor).
Observed: epscold (1132 maskA & PIT epsTTM>0) and eps two-leg, 30 paired
seeds, anchors asserted 2.3912/1.9868/1.3652 and 2.5198/2.1780/1.6293.
p-values: (a) single-run empirical p = (1+#{rand term >= observed 30-seed
median})/1001, plus raw share; (b) like-for-like median-of-30 bootstrap:
20000 resamples of 30 rand terminals (rng seed 1207, declared), p =
(1+#{boot median >= observed median})/20001. Also per-seed percentiles of
the 30 observed terminals inside the 1000 rand terminals.
Panel 942 ext to 2026-12-11 (12-09..11 isST placeholder False, amt NaN,
unverified). Window 2021-01-04..2026-12-11. Requires pyarrow
(/tmp/pylibs auto-added). Offline: local files only."""
import os, sys, hashlib, warnings, importlib.util, time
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

def combine_k(leg_rets, dates, rebal_cost):
    """1137/1203 verbatim (single seed, for validation)."""
    R = leg_rets.T; k = R.shape[1]
    months = [d[:7] for d in dates]
    w = np.full(k, 1.0/k); val = 1.0; eq = [1.0]; turns = []
    for t in range(len(R)):
        if months[t+1] != months[t]:
            target = np.full(k, 1.0/k)
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            val *= (1 - turn * rebal_cost)
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns

def combine_vec(cold_eqs, panic_eqs, dates, cost):
    """combine_k vectorized over seeds; validated vs combine_k in main."""
    Rc = cold_eqs[:, 1:] / cold_eqs[:, :-1] - 1
    Rp = panic_eqs[:, 1:] / panic_eqs[:, :-1] - 1
    S, n = Rc.shape
    months = [d[:7] for d in dates]
    w = np.full((S, 2), 0.5); val = np.ones(S)
    eq = np.empty((S, n + 1)); eq[:, 0] = 1.0; turns = []
    for t in range(n):
        if months[t+1] != months[t]:
            target = np.full((S, 2), 0.5)
            turn = np.abs(target - w).sum(axis=1) / 2; turns.append(turn)
            w = target; val = val * (1 - turn * cost)
        R = np.column_stack([Rc[:, t], Rp[:, t]])
        r = (w * R).sum(axis=1); val = val * (1 + r); eq[:, t+1] = val
        w = w * (1 + R) / (1 + r)[:, None]
    return eq, np.array(turns)  # turns: (n_rebal, S)

# ---- exact replicas of engine rand legs (precomputed pools, same rng calls) ----
def rand_cold_trades(p, a, b, seed, cand):
    rng = np.random.default_rng(seed); K = 8
    hold = [-1]*K; ent = [0]*K; exd = [0]*K; trades = []
    traded, dnS = p._traded_l, p._dnS_l
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t][i] and not dnS[t][i]) or t == b):
                trades.append((j, ent[j], t, i, float(p.P[t, i]/p.P[ent[j], i]-1), True))
                hold[j] = -1
        if t < b and cand[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = [h for h in hold if h >= 0]
                cl = cand[t]
                if held:
                    hs = np.array(sorted(held))
                    pos = np.searchsorted(cl, hs)
                    keep = (pos < len(cl)) & (cl[np.minimum(pos, len(cl)-1)] == hs)
                    pos = pos[keep]
                    if len(pos):
                        cl = np.delete(cl, pos)
                if len(cl):
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + 10
    for j in range(K):
        if hold[j] >= 0:
            i = hold[j]
            trades.append((j, ent[j], b, i, float(p.P[b, i]/p.P[ent[j], i]-1), False))
    return trades

def rand_panic_trades(p, a, b, seed, pool):
    rng = np.random.default_rng(seed); K = 3
    hold = [-1]*K; ent = [0]*K; exd = [0]*K; trades = []
    valid, Rl = p._valid_l, p._R_l
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((valid[t][i] and Rl[t][i] > -0.095) or t == b):
                trades.append((j, ent[j], t, i, float(p.Cf[t, i]/p.Cf[ent[j], i]-1), True))
                hold[j] = -1
        if t < b and pool[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = [h for h in hold if h >= 0]
                pl = pool[t]
                if held:
                    hs = np.array(sorted(held))
                    pos = np.searchsorted(pl, hs)
                    keep = (pos < len(pl)) & (pl[np.minimum(pos, len(pl)-1)] == hs)
                    pos = pos[keep]
                    if len(pos):
                        pl = np.delete(pl, pos)
                if len(pl):
                    pick = list(rng.choice(pl, min(len(free), len(pl)), replace=False))
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + 10
    for j in range(K):
        if hold[j] >= 0:
            i = hold[j]
            trades.append((j, ent[j], b, i, float(p.Cf[b, i]/p.Cf[ent[j], i]-1), False))
    return trades

def eq_from_trades(trades, K, a, b, cost, M):
    """Reconstruct engine eq curve. M = price matrix for MTM (P cold / Cf panic)."""
    eq = np.zeros(b - a + 1)
    by_slot = [[] for _ in range(K)]
    for tr in trades:
        by_slot[tr[0]].append(tr)
    for j in range(K):
        cap = 1.0 / K; cur = a
        for (_, en, x, i, r, closed) in sorted(by_slot[j], key=lambda z: z[1]):
            if en > cur:
                eq[cur-a:en-a] += cap
            if closed:
                if x > en:
                    eq[en-a:x-a] += cap * M[en:x, i] / M[en, i]
                cap = cap * (1 + r - cost); cur = x
            else:
                eq[en-a:b-a+1] += cap * M[en:b+1, i] / M[en, i]
                cur = b + 1
        if cur <= b:
            eq[cur-a:b-a+1] += cap
    return eq

def week_end_idx(dates):
    """Week-end (last trading day per W-FRI bin) indices + valid-diff mask.
    Engine weekly_log resamples W-FRI: empty holiday weeks become NaN and
    diff/dropna removes both that week and the following 2-week return, so
    only diffs whose Friday labels are exactly 7 days apart are kept."""
    d = pd.to_datetime(dates)
    label = d + pd.to_timedelta(4 - d.weekday, unit='D')  # Friday of week (Mon-Fri trading)
    idx = [i for i in range(len(dates)) if i == len(dates)-1 or label[i+1] != label[i]]
    lab = label[idx]
    valid = np.array([(lab[i+1] - lab[i]).days == 7 for i in range(len(idx)-1)])
    return np.array(idx), valid

def weekly_t(eqs, widx, wvalid, ew_wret):
    lw = np.log(np.maximum(eqs[:, widx], 1e-12))
    wr = np.diff(lw, axis=1)[:, wvalid]
    t_self = wr.mean(1) / (wr.std(1, ddof=1) / np.sqrt(wr.shape[1]))
    d = wr - ew_wret[None, :]
    t_ew = d.mean(1) / (d.std(1, ddof=1) / np.sqrt(d.shape[1]))
    return t_self, t_ew, wr.shape[1]

def main():
    t_start = time.time()
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1207 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1207 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"panic_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1207 rand=engine981 rand pools extended seeds0..999 (rand-cold elig pool same gate/8slot/hold10, "
          "no maskA no eps; rand-panic main-valid pool same LD>=50 trigger/3slot/hold10, no score; "
          "rand-two sleeve1/2 monthly rebalance tau*c paired seed); selection cost-independent, "
          "curves reconstructed per cost; observed epscold+eps-two 30 paired seeds; "
          "p_single=(1+#rand>=obs_med)/1001; p_boot_med30 20000 resamples rng1207; trials=1 descriptive 0 new params")

    # eps PIT panel, verbatim 1203 construction
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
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
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1)
    print(f"EPS1207 fin_codes_matched={matched}/{fin['code'].nunique()} maskA_cells={int(mask_orig[sl].sum())} "
          f"eps_pos_cells={int(mask_eps[sl].sum())} kept={mask_eps[sl].sum()/mask_orig[sl].sum():.4f}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    widx, wvalid = week_end_idx(dates)
    ew_wret = np.diff(np.log(np.maximum(ew[widx], 1e-12)))[wvalid]
    ew_w_eng = eng.weekly_log(ew, dates).values
    assert len(ew_wret) == len(ew_w_eng) and np.max(np.abs(ew_wret - ew_w_eng)) < 1e-12
    print(f"EW1207 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_wret)} weekly_replica_vs_engine_maxdiff={np.max(np.abs(ew_wret-ew_w_eng)):.2e}")

    # ---- observed anchors: epscold / panic / two-leg, 30 seeds, 3 costs ----
    exp_two = {0.0025: 2.5198, 0.005: 2.1780, 0.01: 1.6293}
    exp_leg = {0.0025: dict(epscold=2.3912, panic=2.4369),
               0.005: dict(epscold=1.9868, panic=2.2082),
               0.01: dict(epscold=1.3652, panic=1.8118)}
    obs = {}
    for cost in eng.COSTS:
        curves = {}
        for leg in ("epscold", "panic"):
            p.maskA = mask_eps if leg == "epscold" else mask_orig
            seeds = range(30) if leg == "epscold" else [0]
            eqs, ntr = [], []
            for sd in seeds:
                if leg == "panic":
                    eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
                else:
                    eq, tr = eng.run_cold(p, a, b, cost, sd)
                eqs.append(eq); ntr.append(len(tr))
            curves[leg] = np.array(eqs)
            tm = med(curves[leg][:, -1])
            assert abs(tm - exp_leg[cost][leg]) < 5e-5, (leg, cost, tm)
            print(f"OBS1207 {leg} cost={cost:.3%} term_med={tm:.4f} expected={exp_leg[cost][leg]:.4f} "
                  f"term_p10={pct(curves[leg][:,-1],10):.4f} term_p90={pct(curves[leg][:,-1],90):.4f} "
                  f"mdd_med={med([eng.mdd(e) for e in curves[leg]]):.4f} ntr_med={np.median(ntr):.1f} nseeds={len(eqs)}")
        p.maskA = mask_orig
        two, turns_all = [], []
        for sd in range(30):
            lr = np.array([curves["epscold"][sd][1:]/curves["epscold"][sd][:-1]-1,
                           curves["panic"][0][1:]/curves["panic"][0][:-1]-1])
            eq, tn = combine_k(lr, dates, cost)
            two.append(eq); turns_all += tn
        curves["two"] = np.array(two)
        tm = med(curves["two"][:, -1])
        assert abs(tm - exp_two[cost]) < 5e-5, (cost, tm)
        print(f"OBS1207 eps-two cost={cost:.3%} term_med={tm:.4f} expected={exp_two[cost]:.4f} "
              f"term_p10={pct(curves['two'][:,-1],10):.4f} term_p90={pct(curves['two'][:,-1],90):.4f} "
              f"mdd_med={med([eng.mdd(e) for e in curves['two']]):.4f} turn_mean={np.mean(turns_all):.4f}")
        obs[cost] = curves
    print("ASSERT1207 anchors epscold 2.3912/1.9868/1.3652 two-leg 2.5198/2.1780/1.6293 panic 2.4369/2.2082/1.8118 all match 4dp")

    # ---- precompute rand pools (engine rand semantics) ----
    p._traded_l = p.traded.tolist(); p._dnS_l = p.dnS.tolist()
    p._valid_l = p.valid.tolist(); p._R_l = p.R.tolist()
    cand = [None] * p.T; pool = [None] * p.T
    cand_sizes, pool_sizes = [], []
    for t in range(a, b):
        if p.above[t-1]:
            cand[t] = np.where(p.elig[t-1] & p.traded[t] & ~p.luS[t])[0]
            cand_sizes.append(len(cand[t]))
        if t - 1 >= 0 and p.nDN[t-1] >= 50:
            pool[t] = np.where(p.main & p.valid[t] & ~p.ISST[t] & (p.Cf[t] >= 3) & (p.R[t] < 0.095))[0]
            pool_sizes.append(len(pool[t]))
    print(f"POOL1207 randcold_gate_days={len(cand_sizes)} cand_size_med={np.median(cand_sizes):.0f} "
          f"cand_size_min={min(cand_sizes)} cand_size_max={max(cand_sizes)} "
          f"randpanic_trigger_days={len(pool_sizes)} pool_size_med={np.median(pool_sizes):.0f} "
          f"pool_size_min={min(pool_sizes)} pool_size_max={max(pool_sizes)}")

    # ---- validate replica exact vs engine, seeds 0..29, all costs ----
    maxdiff = 0.0
    for sd in range(30):
        tr_c = rand_cold_trades(p, a, b, sd, cand)
        tr_p = rand_panic_trades(p, a, b, sd, pool)
        for cost in eng.COSTS:
            eq_e, _ = eng.run_cold(p, a, b, cost, sd, rand=True)
            eq_r = eq_from_trades(tr_c, 8, a, b, cost, p.P)
            maxdiff = max(maxdiff, float(np.max(np.abs(eq_e - eq_r))))
            eq_e2, _, _ = eng.run_panic(p, a, b, cost, sd, rand=True)
            eq_r2 = eq_from_trades(tr_p, 3, a, b, cost, p.Cf)
            maxdiff = max(maxdiff, float(np.max(np.abs(eq_e2 - eq_r2))))
    assert maxdiff < 1e-9, maxdiff
    print(f"VALID1207 replica_vs_engine seeds0..29 costs3 randcold+randpanic eq_maxdiff={maxdiff:.2e}")

    # ---- 1000 seeds ----
    S = 1000
    cold_trades = [rand_cold_trades(p, a, b, sd, cand) for sd in range(S)]
    panic_trades = [rand_panic_trades(p, a, b, sd, pool) for sd in range(S)]
    ntr_c = np.array([sum(1 for z in tr if z[5]) for tr in cold_trades], float)
    ntr_p = np.array([sum(1 for z in tr if z[5]) for tr in panic_trades], float)
    open_c = np.array([sum(1 for z in tr if not z[5]) for tr in cold_trades], float)
    open_p = np.array([sum(1 for z in tr if not z[5]) for tr in panic_trades], float)
    print(f"TRADES1207 randcold closed_med={np.median(ntr_c):.0f} p10={pct(ntr_c,10):.0f} p90={pct(ntr_c,90):.0f} "
          f"open_at_end_med={np.median(open_c):.0f} randpanic closed_med={np.median(ntr_p):.0f} "
          f"p10={pct(ntr_p,10):.0f} p90={pct(ntr_p,90):.0f} open_at_end_med={np.median(open_p):.0f}")

    boot_rng = np.random.default_rng(1207)
    boot_idx = boot_rng.integers(0, S, size=(20000, 30))
    rand = {}
    for cost in eng.COSTS:
        cold_eqs = np.array([eq_from_trades(tr, 8, a, b, cost, p.P) for tr in cold_trades])
        panic_eqs = np.array([eq_from_trades(tr, 3, a, b, cost, p.Cf) for tr in panic_trades])
        two_eqs, turns = combine_vec(cold_eqs, panic_eqs, dates, cost)
        rand[cost] = dict(cold=cold_eqs, panic=panic_eqs, two=two_eqs)
        if cost == 0.005:
            # validate vectorized combine + rand-two anchor (30 seeds)
            md = 0.0
            for sd in range(30):
                lr = np.array([cold_eqs[sd][1:]/cold_eqs[sd][:-1]-1,
                               panic_eqs[sd][1:]/panic_eqs[sd][:-1]-1])
                eq_k, _ = combine_k(lr, dates, cost)
                md = max(md, float(np.max(np.abs(eq_k - two_eqs[sd]))))
            assert md < 1e-12, md
            med30 = med(two_eqs[:30, -1])
            assert abs(med30 - 1.1660) < 5e-5, med30
            print(f"VALID1207 combine_vec_vs_combine_k maxdiff={md:.2e} randtwo_30seed_med@0.5%={med30:.4f} expected1134/1203=1.1660")
        for name in ("cold", "panic", "two"):
            term = rand[cost][name][:, -1]
            mdds = np.array([eng.mdd(e) for e in rand[cost][name]])
            qs = " ".join(f"p{q}={pct(term,q):.4f}" for q in (1, 5, 10, 25, 50, 75, 90, 95, 99))
            print(f"RAND1207 rand-{name} cost={cost:.3%} n=1000 term_mean={term.mean():.4f} term_sd={term.std(ddof=1):.4f} "
                  f"term_min={term.min():.4f} term_max={term.max():.4f} {qs} "
                  f"share_ge1={(term>=1).mean():.4f} share_ge2={(term>=2).mean():.4f} "
                  f"mdd_med={med(mdds):.4f} mdd_p10={pct(mdds,10):.4f} mdd_p90={pct(mdds,90):.4f} "
                  f"turn_mean={turns.mean():.4f}" if name == "two" else
                  f"RAND1207 rand-{name} cost={cost:.3%} n=1000 term_mean={term.mean():.4f} term_sd={term.std(ddof=1):.4f} "
                  f"term_min={term.min():.4f} term_max={term.max():.4f} {qs} "
                  f"share_ge1={(term>=1).mean():.4f} share_ge2={(term>=2).mean():.4f} "
                  f"mdd_med={med(mdds):.4f} mdd_p10={pct(mdds,10):.4f} mdd_p90={pct(mdds,90):.4f}")
        # p-values vs observed
        for obs_name, rand_name in (("epscold", "cold"), ("two", "two"), ("panic", "panic")):
            term_r = rand[cost][rand_name][:, -1]
            obs_term = obs[cost][obs_name][:, -1]
            obs_med = med(obs_term)
            k_ge = int((term_r >= obs_med).sum())
            p_single = (1 + k_ge) / (S + 1)
            boot_med = np.median(term_r[boot_idx], axis=1)
            k_boot = int((boot_med >= obs_med).sum())
            p_boot = (1 + k_boot) / (len(boot_med) + 1)
            seed_pct = np.array([(term_r < x).mean() for x in obs_term])
            print(f"PVAL1207 {obs_name}_vs_rand-{rand_name} cost={cost:.3%} obs_med30={obs_med:.4f} "
                  f"rand_med={med(term_r):.4f} ratio_obs_over_randmed={obs_med/med(term_r):.4f} "
                  f"rand_ge_obsmed={k_ge}/1000 share={k_ge/S:.4f} p_single={p_single:.4f} "
                  f"boot_med30_p50={med(boot_med):.4f} boot_med30_p95={pct(boot_med,95):.4f} "
                  f"boot_med30_p99={pct(boot_med,99):.4f} boot_ge={k_boot}/20000 p_boot={p_boot:.4f} "
                  f"obs_seed_pctile_in_rand med={med(seed_pct):.4f} min={seed_pct.min():.4f} max={seed_pct.max():.4f}")

    # ---- 0.5% detail: segments / yearly / weekly t (vectorized) ----
    cost = 0.005
    def detail(name, eqs):
        rets = eqs[:, 1:] / eqs[:, :-1] - 1
        seg = {}
        for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
            seg[nm] = med(np.prod(1 + rets[:, m], axis=1))
        yrs = {y: med(np.prod(1 + rets[:, ret_yrs == y], axis=1)) for y in range(2021, 2027)}
        ts, te, nw = weekly_t(eqs, widx, wvalid, ew_wret)
        print(f"DETAIL1207 {name} cost=0.500% n={len(eqs)} term_med={med(eqs[:,-1]):.4f} "
              f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_med={med(ts):.2f} weekly_t_self_p10={pct(ts,10):.2f} weekly_t_self_p90={pct(ts,90):.2f} "
                f"vsEW_t_med={med(te):.2f} vsEW_t_p10={pct(te,10):.2f} vsEW_t_p90={pct(te,90):.2f} nweeks={nw}")
    for name in ("cold", "panic", "two"):
        detail(f"rand-{name}", rand[cost][name])
    detail("epscold", obs[cost]["epscold"])
    detail("eps-two", obs[cost]["two"])
    detail("panic-obs", obs[cost]["panic"])
    detail("mainboardEW", ew[None, :])
    # rolling 24m on median curve @0.5%
    for name, eqs in (("rand-two", rand[cost]["two"]), ("rand-cold", rand[cost]["cold"]),
                      ("eps-two", obs[cost]["two"]), ("epscold", obs[cost]["epscold"])):
        medcurve = np.median(eqs, axis=0)
        r = medcurve[1:] / medcurve[:-1] - 1
        roll = {}
        for y0 in range(2021, 2025):
            m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1)
            roll[f"{y0}-{y0+1}"] = float(np.prod(1 + r[m]))
        print(f"ROLL1207 {name} cost=0.500% median_curve " +
              " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))

    print("TRIALS1207 trials=1; random-baseline distribution only, 0 new parameters, 0 search, "
          "no rule/filter/weight change; rand pools frozen engine981, eps filter frozen 1132, "
          "legs/rebalance inherited 945/949/955 via 981/1137, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed by random baseline")
    print("NOTE1207 p_single compares observed median-of-30 against single random runs (not like-for-like; "
          "median-of-30 has lower seed variance, so p_boot_med30 is the like-for-like figure); "
          "random pool is elig-unfiltered (includes maskA/eps names at population frequency, not excluded), "
          "so null = same gate/slots/hold/trigger with unfiltered uniform picks, not 'no skill vs matched pool'; "
          "rand-panic pool differs from obs panic pool (no score, wider pool) by engine rand design; "
          "legs selected knowing 2021-2026: in-sample/pseudo-OOS, true OOS unverified, random p-value does not "
          "correct selection across hist param sets; 2026 incomplete to 2026-12-11, 2021 from 2021-01-04; "
          "fin PIT pubDate<=signal (same-day pub intraday timing unverified); "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); delisted final-crash completeness "
          "unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; "
          "rebalance tau*c combined convention unverified; open-at-end positions MTM no exit cost (engine); "
          "two sleeves conflicts single-stock decision, research only. Paper only, no orders.")
    print(f"RUNTIME1207 seconds={time.time()-t_start:.1f}")
    print("DONE1207")

if __name__ == "__main__":
    main()
