#!/usr/bin/env python3
"""1336 market-regime stratification: cold pool vs panic leg returns by
equal-weight index 20d trend state (paper only, no orders).

Pre-declared regime definition (task-given, NOT searched, threshold 2% fixed
before looking at results): dev[t] = lvl[t]/MA20(lvl)[t] - 1, lvl = cumprod
of main-board equal-weight daily returns mret (same lvl/MA20 as engine gate
`above = lvl > ma20` in helper981 Panel). Return day t is assigned the state
of t-1 (no same-day lookahead): dev[t-1] > +2% = UP, dev[t-1] < -2% = DOWN,
else FLAT. Binary control: above[t-1] (lvl>MA20) vs below.
Legs frozen from helper981: cold_A 8 slots hold10 lag1 close, gate above[t-1],
maskA; panic LD>=50 (nDN[t-1]>=50) 3 slots hold10 t+1 close entry.
Window 2021-01-04..2026-12-11, 30 paired seeds (cold seeds 0..29, panic
deterministic), costs 0.25/0.5/1% roundtrip, main 0.5%. Baselines to verify:
cold 0.5% terminal median 1.9978, panic 0.5% terminal 2.2082.
Per state: day count/share, cold/panic/EW daily mean + geometric annualised
(factor^(252/n)-1), win rate (ret>0 share, cold = median across seeds),
within-state cumulative factor (product of daily rets on state days, cold
median across seeds; per-seed product over 3 states == terminal, asserted),
zero-return day share, slot occupancy + value exposure entering the day
(holdings at prior close / prior eq), invested-day-only stats and
ret/exposure (approx selection effect net of exposure; exit-day cost is
inside daily ret so this is approximate), entries per state, excess vs EW.
Occupancy/exposure come from verbatim copies of run_cold/run_panic with
tracking added; eq curves asserted exactly equal to engine for every
seed/cost. Yearly state composition + year x state factors.
Trials: 1 descriptive stratification, 0 parameters searched (2% declared).
Panel 942 ext (2026-12-09..11 isST placeholder False, amount NaN, unverified).
Offline, local npz only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_panic, weekly_log, mdd, stats = h.Panel, h.run_cold, h.run_panic, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
MAIN = 0.005
THR = 0.02  # pre-declared, not searched

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

_CAND = {}
def cand_table(p, a, b):
    if 't' not in _CAND:
        tab = {}
        for t in range(a, b):
            if p.above[t-1]:
                tab[t] = [int(i) for i in np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]]
        _CAND['t'] = tab
    return _CAND['t']

def run_cold_occ(p, a, b, cost, seed):
    """Verbatim run_cold (cand scan precomputed, same content/order) +
    entering slot occupancy / value exposure / entries per day."""
    cand_tab = cand_table(p, a, b)
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    occ = np.zeros(b-a+1); expo = np.zeros(b-a+1); nent = np.zeros(b-a+1)
    for t in range(a, b+1):
        # holdings entering day t (set at prior close), valued at prior close
        held = [j for j in range(K) if hold[j] >= 0]
        occ[t-a] = len(held)/K
        if t > a and held:
            hv = sum(cap[j]*p.P[t-1, hold[j]]/p.P[ent[j], hold[j]] for j in held)
            expo[t-a] = hv/eq[t-a-1] if eq[t-a-1] > 0 else 0.0
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t-1]:
            cl0 = cand_tab.get(t, [])
            free = [j for j in range(K) if hold[j] < 0]; heldset = {x for x in hold if x >= 0}
            cl = [i for i in cl0 if i not in heldset]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
                nent[t-a] = len(pick)
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades, occ, expo, nent

def run_panic_occ(p, a, b, cost):
    """Verbatim run_panic (deterministic) + occupancy/exposure/entries."""
    K = 3
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    occ = np.zeros(b-a+1); expo = np.zeros(b-a+1); nent = np.zeros(b-a+1)
    for t in range(a, b+1):
        held = [j for j in range(K) if hold[j] >= 0]
        occ[t-a] = len(held)/K
        if t > a and held:
            hv = sum(cap[j]*p.Cf[t-1, hold[j]]/p.Cf[ent[j], hold[j]] for j in held)
            expo[t-a] = hv/eq[t-a-1] if eq[t-a-1] > 0 else 0.0
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i]/p.Cf[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                pool = [i for i in h.panic_picks(p, t-1) if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                        and i not in {x for x in hold if x >= 0}]
                pick = pool[:len(free)]
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
                nent[t-a] = len(pick)
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades, occ, expo, nent

def ann(factor, n):
    return factor**(252.0/n)-1 if n > 0 and factor > 0 else float('nan')

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1336 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1336 {dates[0]}..{dates[-1]} ndays={b-a+1} ret_days={len(ret_dates)}")
    print("CONV1336 regime pre-declared thr=2% not searched; dev=lvl/MA20-1 lvl=cumprod(1+mret) same as gate; return day t assigned state(t-1): dev>+2% UP, dev<-2% DOWN, else FLAT; binary control above[t-1]; cold 8slot hold10 gate above[t-1] maskA lag1 close; panic nDN[t-1]>=50 3slot hold10; 30 paired seeds cold, panic deterministic; costs 0.25/0.5/1% main 0.5%; ann=factor^(252/n)-1; occ/expo entering day (prior close holdings)")

    # regime series (recompute lvl/ma20 exactly as Panel.build)
    lvl = np.cumprod(1+p.mret); ma20 = pd.Series(lvl).rolling(20).mean().values
    assert np.array_equal(p.above, lvl > ma20)
    dev = lvl/ma20 - 1
    # return day index t=a+1..b -> state from t-1
    dev_lag = dev[a:b]                      # aligned to ret_dates
    above_lag = p.above[a:b]
    state = np.where(dev_lag > THR, "UP", np.where(dev_lag < -THR, "DOWN", "FLAT"))
    print(f"DEV1336 dev_lag min={dev_lag.min():.4f} p10={np.percentile(dev_lag,10):.4f} med={np.median(dev_lag):.4f} p90={np.percentile(dev_lag,90):.4f} max={dev_lag.max():.4f} nan={int(np.isnan(dev_lag).sum())}")
    for s in ("UP", "FLAT", "DOWN"):
        m = state == s
        # spell lengths in ret-day sequence
        spells = []; cur = 0
        for x in m:
            cur = cur+1 if x else 0
            if not x and cur == 0 and spells and False: pass
        # simpler run-length
        runs = []; i = 0
        while i < len(m):
            if m[i]:
                j = i
                while j < len(m) and m[j]: j += 1
                runs.append(j-i); i = j
            else: i += 1
        print(f"STATE1336 {s} n={int(m.sum())} share={m.mean():.4f} dev_mean={dev_lag[m].mean():.4f} dev_min={dev_lag[m].min():.4f} dev_max={dev_lag[m].max():.4f} spells={len(runs)} spell_mean={np.mean(runs):.2f} spell_max={max(runs)} above_share={above_lag[m].mean():.4f}")
    print(f"BINARY1336 above n={int(above_lag.sum())} share={above_lag.mean():.4f} below n={int((~above_lag).sum())} share={(~above_lag).mean():.4f}")

    ew_ret = p.mret[a+1:b+1]
    ew_eq = np.concatenate([[1.0], np.cumprod(1+ew_ret)])
    ew_w = weekly_log(ew_eq, dates)
    print(f"EW1336 term={ew_eq[-1]:.4f} mdd={mdd(ew_eq):.4f} nweeks={len(ew_w)}")

    store = {}
    for cost in COSTS:
        eqs, occs, expos, nents, ntr = [], [], [], [], []
        for sd in range(30):
            eq, tr, occ, expo, nent = run_cold_occ(p, a, b, cost, sd)
            eq_ref, tr_ref = run_cold(p, a, b, cost, sd)
            assert np.max(np.abs(eq-eq_ref)) < 1e-12 and len(tr) == len(tr_ref), (cost, sd)
            eqs.append(eq); occs.append(occ); expos.append(expo); nents.append(nent); ntr.append(len(tr))
        peq, ptr, pocc, pexpo, pnent = run_panic_occ(p, a, b, cost)
        peq_ref, ptr_ref, _ = run_panic(p, a, b, cost, 0)
        assert np.max(np.abs(peq-peq_ref)) < 1e-12 and len(ptr) == len(ptr_ref), cost
        store[cost] = dict(cold=np.array(eqs), occ=np.array(occs), expo=np.array(expos),
                           nent=np.array(nents), ntr=ntr, panic=peq, pocc=pocc, pexpo=pexpo,
                           pnent=pnent, pntr=len(ptr))
        tm, t10, t90 = stats(np.array(eqs)[:, -1])
        print(f"LEG1336 cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} ntr_med={np.median(ntr):.1f} ntr_min={min(ntr)} ntr_max={max(ntr)}")
        print(f"LEG1336 panic cost={cost:.3%} term={peq[-1]:.4f} mdd={mdd(peq):.4f} ntr={len(ptr)}")
    print(f"ASSERT1336 occ_copies_exact_vs_engine all costs/seeds cold+panic OK; baseline cold0.5 med={np.median(store[MAIN]['cold'][:,-1]):.4f} expected1.9978 panic0.5={store[MAIN]['panic'][-1]:.4f} expected2.2082 ew={ew_eq[-1]:.4f}")
    assert abs(np.median(store[MAIN]['cold'][:, -1]) - 1.9978) < 5e-5
    assert abs(store[MAIN]['panic'][-1] - 2.2082) < 5e-5

    def leg_rets(cost):
        c = store[cost]['cold']; cr = c[:, 1:]/c[:, :-1]-1
        pe = store[cost]['panic']; pr = pe[1:]/pe[:-1]-1
        return cr, pr

    # per-state main-cost detail + all-cost factors
    for label, masks in (("REGIME", {s: state == s for s in ("UP", "FLAT", "DOWN")}),
                         ("BINARY", {"ABOVE": above_lag, "BELOW": ~above_lag})):
        for s, m in masks.items():
            n = int(m.sum())
            cr, pr = leg_rets(MAIN)
            cfac_seed = np.prod(1+cr[:, m], axis=1)
            # identity: product over partition == terminal (checked once below)
            cmean_seed = cr[:, m].mean(axis=1); cwin_seed = (cr[:, m] > 0).mean(axis=1)
            czero_seed = (cr[:, m] == 0).mean(axis=1)
            pfac = float(np.prod(1+pr[m])); efac = float(np.prod(1+ew_ret[m]))
            occ_m = store[MAIN]['occ'][:, 1:][:, m]; expo_m = store[MAIN]['expo'][:, 1:][:, m]
            pocc_m = store[MAIN]['pocc'][1:][m]; pexpo_m = store[MAIN]['pexpo'][1:][m]
            # entries on day t (state of t-1 = same alignment): entry day index t in a..b-1,
            # its regime label uses dev[t-1]; map entry at t to ret-day slot t-a (return day t+1 slot t-a-? )
            # entry days t=a..b-1 align to state index t-a-? state[k] is dev[a+k] for ret day a+1+k.
            # entry at t uses dev[t-1] -> k=t-1-a. t=a has no k in window (dev[a-1] pre-window): count separately.
            cent = store[MAIN]['nent'][:, :-1]  # entry days a..b-1, cols t-a
            pent = store[MAIN]['pnent'][:-1]
            # state mask for entry cols 1.. (t=a+1..b-1 -> k=0..len-2); col0 excluded
            em = m[:-1] if len(m) > 1 else m
            cent_state = cent[:, 1:][:, em].sum(axis=1) if em.any() else np.zeros(30)
            pent_state = pent[1:][em].sum() if em.any() else 0
            print(f"{label}1336 {s} n={n} share={n/len(state):.4f} "
                  f"cold_mean_med={np.median(cmean_seed):.6f} cold_mean_p10={np.percentile(cmean_seed,10):.6f} cold_mean_p90={np.percentile(cmean_seed,90):.6f} "
                  f"cold_factor_med={np.median(cfac_seed):.4f} cold_factor_p10={np.percentile(cfac_seed,10):.4f} cold_factor_p90={np.percentile(cfac_seed,90):.4f} "
                  f"cold_ann_med={ann(np.median(cfac_seed),n):.4f} cold_win_med={np.median(cwin_seed):.4f} cold_zero_med={np.median(czero_seed):.4f} "
                  f"panic_mean={pr[m].mean():.6f} panic_factor={pfac:.4f} panic_ann={ann(pfac,n):.4f} panic_win={(pr[m]>0).mean():.4f} panic_zero={(pr[m]==0).mean():.4f} "
                  f"ew_mean={ew_ret[m].mean():.6f} ew_factor={efac:.4f} ew_ann={ann(efac,n):.4f} ew_win={(ew_ret[m]>0).mean():.4f} "
                  f"cold_excess_mean_med={np.median((cr[:,m]-ew_ret[m]).mean(axis=1)):.6f} panic_excess_mean={(pr[m]-ew_ret[m]).mean():.6f} "
                  f"cold_occ_mean_med={np.median(occ_m.mean(axis=1)):.4f} cold_expo_mean_med={np.median(expo_m.mean(axis=1)):.4f} "
                  f"panic_occ_mean={pocc_m.mean():.4f} panic_expo_mean={pexpo_m.mean():.4f} "
                  f"cold_entries_med={np.median(cent_state):.1f} panic_entries={int(pent_state)}")
            # invested-day only + ret/exposure (selection approx), main cost
            cinv_mean, cinv_fac, cinv_win, cper_seed, cinv_n = [], [], [], [], []
            for sd in range(30):
                inv = m & (store[MAIN]['expo'][sd, 1:] > 0)
                cinv_n.append(int(inv.sum()))
                cinv_mean.append(cr[sd, inv].mean() if inv.any() else np.nan)
                cinv_fac.append(np.prod(1+cr[sd, inv]) if inv.any() else np.nan)
                cinv_win.append((cr[sd, inv] > 0).mean() if inv.any() else np.nan)
                cper_seed.append((cr[sd, inv]/store[MAIN]['expo'][sd, 1:][inv]).mean() if inv.any() else np.nan)
            pinv = m & (store[MAIN]['pexpo'][1:] > 0)
            print(f"{label}INV1336 {s} cold_inv_n_med={np.median(cinv_n):.1f} cold_inv_share_med={np.median(cinv_n)/n:.4f} "
                  f"cold_inv_mean_med={np.nanmedian(cinv_mean):.6f} cold_inv_factor_med={np.nanmedian(cinv_fac):.4f} cold_inv_win_med={np.nanmedian(cinv_win):.4f} "
                  f"cold_ret_per_expo_mean_med={np.nanmedian(cper_seed):.6f} cold_inv_ew_mean_med={np.median([ew_ret[m & (store[MAIN]['expo'][sd,1:]>0)].mean() for sd in range(30)]):.6f} "
                  f"panic_inv_n={int(pinv.sum())} panic_inv_share={pinv.sum()/n:.4f} panic_inv_mean={pr[pinv].mean() if pinv.any() else float('nan'):.6f} "
                  f"panic_inv_factor={np.prod(1+pr[pinv]) if pinv.any() else float('nan'):.4f} panic_inv_win={(pr[pinv]>0).mean() if pinv.any() else float('nan'):.4f} "
                  f"panic_ret_per_expo_mean={(pr[pinv]/store[MAIN]['pexpo'][1:][pinv]).mean() if pinv.any() else float('nan'):.6f} panic_inv_ew_mean={ew_ret[pinv].mean() if pinv.any() else float('nan'):.6f}")
            # all cost tiers factors
            parts = []
            for cost in COSTS:
                cr2, pr2 = leg_rets(cost)
                parts.append(f"c{cost:.3%}:cold_fac_med={np.median(np.prod(1+cr2[:,m],axis=1)):.4f},panic_fac={np.prod(1+pr2[m]):.4f}")
            print(f"{label}COST1336 {s} " + " ".join(parts))
    # partition identity per seed (main cost)
    cr, pr = leg_rets(MAIN)
    prod3 = np.ones(30)
    for s in ("UP", "FLAT", "DOWN"):
        prod3 *= np.prod(1+cr[:, state == s], axis=1)
    assert np.max(np.abs(prod3 - store[MAIN]['cold'][:, -1])) < 1e-9
    pp = np.prod([np.prod(1+pr[state == s]) for s in ("UP", "FLAT", "DOWN")])
    assert abs(pp - store[MAIN]['panic'][-1]) < 1e-9
    print(f"IDENT1336 prod_state_factors_per_seed==terminal cold maxdiff={np.max(np.abs(prod3-store[MAIN]['cold'][:,-1])):.2e} panic_prod={pp:.4f} panic_term={store[MAIN]['panic'][-1]:.4f} ew_prod={np.prod([np.prod(1+ew_ret[state==s]) for s in ('UP','FLAT','DOWN')]):.4f}")

    # yearly composition + year x state factors (main cost)
    for y in range(2021, 2027):
        ym = ret_yrs == y; ny = int(ym.sum())
        parts = []
        for s in ("UP", "FLAT", "DOWN"):
            m = ym & (state == s); n = int(m.sum())
            if n:
                parts.append(f"{s}:n={n},share={n/ny:.4f},cold_fac_med={np.median(np.prod(1+cr[:,m],axis=1)):.4f},panic_fac={np.prod(1+pr[m]):.4f},ew_fac={np.prod(1+ew_ret[m]):.4f},cold_occ_med={np.median(store[MAIN]['occ'][:,1:][:,m].mean(axis=1)):.4f},panic_occ={store[MAIN]['pocc'][1:][m].mean():.4f}")
            else:
                parts.append(f"{s}:n=0,share=0.0000")
        print(f"YEAR1336 {y} ret_days={ny} " + " ".join(parts) +
              f" cold_year_fac_med={np.median(np.prod(1+cr[:,ym],axis=1)):.4f} panic_year_fac={np.prod(1+pr[ym]):.4f} ew_year_fac={np.prod(1+ew_ret[ym]):.4f} above_share={above_lag[ym].mean():.4f}")

    # P2 support: segments, yearly, weekly t, rolling, random-free (no random control this item)
    def curve_stats(name, eqs):
        eqs = np.atleast_2d(eqs); rets = eqs[:, 1:]/eqs[:, :-1]-1
        tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
        seg = {nm: float(np.median(np.prod(1+rets[:, m], axis=1))) for nm, m in
               (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
        yrs = {y: float(np.median(np.prod(1+rets[:, ret_yrs == y], axis=1))) for y in range(2021, 2027)}
        ts, te = [], []
        for k in range(len(eqs)):
            lw = weekly_log(eqs[k], dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            diff = (df.iloc[:, 0]-df.iloc[:, 1]).values
            te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        med = np.median(eqs, axis=0); r = med[1:]/med[:-1]-1
        roll = {f"{y0}-{y0+1}": float(np.prod(1+r[(ret_yrs >= y0) & (ret_yrs <= y0+1)])) for y0 in range(2021, 2025)}
        print(f"CURVE1336 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} " +
              " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027)) +
              f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} nweeks={len(ew_w)} " +
              " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
    curve_stats("cold cost=0.500%", store[MAIN]['cold'])
    curve_stats("panic cost=0.500%", store[MAIN]['panic'])
    curve_stats("ew", ew_eq)
    for cost in COSTS:
        if cost == MAIN: continue
        curve_stats(f"cold cost={cost:.3%}", store[cost]['cold'])
        curve_stats(f"panic cost={cost:.3%}", store[cost]['panic'])
    # overall occupancy
    print(f"OCC1336 cold_occ_mean_med={np.median(store[MAIN]['occ'][:,1:].mean(axis=1)):.4f} cold_expo_mean_med={np.median(store[MAIN]['expo'][:,1:].mean(axis=1)):.4f} "
          f"panic_occ_mean={store[MAIN]['pocc'][1:].mean():.4f} panic_expo_mean={store[MAIN]['pexpo'][1:].mean():.4f} "
          f"cold_entries_total_med={np.median(store[MAIN]['nent'].sum(axis=1)):.1f} panic_entries_total={int(store[MAIN]['pnent'].sum())} "
          f"panic_trigger_days={int((p.nDN[a:b]>=50).sum())}")
    print("TRIALS1336 trials=1 descriptive stratification; threshold 2% pre-declared by task, 0 searched, 0 new parameters; binary above/below is a declared control, not a search; legs/gate inherited frozen; historical ~15000 param sets (LESSONS) not in this item")
    print("NOTE1336 state assigned from t-1 (no same-day lookahead) but regime is contemporaneous description, not a tradable signal test; cold gate above[t-1] mechanically blocks new entries in DOWN (dev<-2% implies below MA20) and part of FLAT, so DOWN cold returns are mostly residual holdings decaying to cash - exposure vs selection separated via occ/expo/invested-day/ret-per-expo (ret-per-expo approx: exit-day roundtrip cost inside daily ret, slot caps drift); panic entries cluster after LD>=50 days which tend to sit in DOWN/FLAT, holdings then earn in later states; within-state factor compounds only state days (not a standalone tradable curve, gaps ignored); medians across seeds not additive; 2026-12-09..11 isST placeholder/amount NaN unverified; delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; pseudo-OOS (legs selected knowing 2021-2026), true OOS unverified. Paper only, no orders.")
    print("DONE1336")

if __name__ == "__main__":
    main()
