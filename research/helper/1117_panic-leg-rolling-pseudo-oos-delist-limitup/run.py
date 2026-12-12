#!/usr/bin/env python3
"""1117 panic-leg rolling pseudo-OOS by year + delisted-proxy / limit-up
entry-exclusion before-after. Frozen engine ~/workspace/helper981/run.py
run_panic, panel ~/workspace/helper942 ext, window 2021-01-04..2026-12-11
(12-09..11 isST placeholder False, amount/turnover NaN, unverified).
Panic rule frozen: trigger nDN[t-1]>=50 (main-board limit-down count,
non-ST), entry close t, 3 slots, picks = lowest qr(r20)+qr(vr) at t-1
among main&valid&nonST&Cf>=3, hold 10d, exit close t+10 deferred while
untraded/limit-down-close, roundtrip cost once at exit (1+r-cost),
open-at-end marked in eq without exit cost (trades list only completed;
eq[-1] includes open MTM). Deterministic: single path, p10=p90=term.
HONESTY (same as 1116): rule/params selected knowing full sample
(hist ~15000 param sets) => pseudo-OOS only, NO refit (refit = new
search, no pre-declared single param), identical rule each fold,
2021 initial year not a test fold, test folds 2022-2026 restart empty
slots base=prior year last trading day, true OOS from 2026-12-12 freeze.
Extra diagnostics (1117):
 (a) delisted-proxy exclusion: panel has no delist flag; proxy = ever
     traded and last traded day >60 trading days before panel end
     (172 names; cannot distinguish delisting vs long suspension/data
     gap, unverified). Excluding them from picks uses future info
     (lookahead diagnostic only, NOT tradable); trigger nDN unchanged
     to isolate pick effect. 77 never-traded syms excluded from proxy.
 (b) limit-up unbuyable: engine current = entry-day R[t]>=0.095 names
     skipped and SAME-DAY substitution by next-ranked candidate (no
     next-day deferral of the skipped name; it is only revisited if
     re-ranked on a later panic day). This is BROADER than one-word
     sealed limit-up (luS: traded&R>=0.095&Cf>=Hf*0.999). Variants:
     allow_all (no entry R filter, includes sealed entries that could
     not be bought) and sealed_only (exclude luS only, allow non-sealed
     limit-up close). Exit side engine already defers limit-down close.
Assert panic 0.5% term 2.2082. trials=1 (+2 declared diagnostic
variants, 0 search). Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
import pandas as pd
from collections import Counter

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, p): return float(np.percentile(np.asarray(v, float), p))

def weekly_t(eq, dates, ew_w=None):
    lw = eng.weekly_log(np.asarray(eq, float), dates)
    v = lw.values
    t_self = float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v)))) if len(v) > 2 and v.std(ddof=1) > 0 else float('nan')
    t_ew = float('nan')
    if ew_w is not None:
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        if len(d) > 2 and d.std(ddof=1) > 0:
            t_ew = float(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    return t_self, t_ew, len(v)

def run_panic_var(p, a, b, cost, exclude=None, entry_mode="base"):
    """Copy of 981 run_panic pick logic with declared diagnostic switches.
    entry_mode base: skip R[t]>=0.095 (engine); allow_all: no R filter;
    sealed_only: skip luS[t] only. exclude: bool[N] names barred from picks.
    Returns eq, trades, panic_days, skip_counts dict."""
    K = 3
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []; panic_days = []
    sk = Counter()
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i] / p.Cf[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and t - 1 >= 0 and p.nDN[t - 1] >= 50:
            panic_days.append(p.days[t - 1])
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = {h for h in hold if h >= 0}
                pool = []
                for i in eng.panic_picks(p, t - 1):
                    if len(pool) >= len(free):
                        break
                    if i in held:
                        sk['held'] += 1; continue
                    if not np.isfinite(p.C[t, i]):
                        sk['no_close'] += 1; continue
                    if exclude is not None and exclude[i]:
                        sk['excluded_delisted_proxy'] += 1; continue
                    if entry_mode == "base" and p.R[t, i] >= 0.095:
                        sk['limitup_Rge095'] += 1
                        if p.luS[t, i]:
                            sk['of_which_sealed_luS'] += 1
                        continue
                    if entry_mode == "sealed_only" and p.luS[t, i]:
                        sk['sealed_luS'] += 1; continue
                    pool.append(i)
                for j, i in zip(free, pool):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
                    if p.R[t, i] >= 0.095:
                        sk['entered_Rge095'] += 1
                    if p.luS[t, i]:
                        sk['entered_sealed_luS'] += 1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j] * p.Cf[t, hold[j]] / p.Cf[ent[j], hold[j]]
        eq[t - a] = v.sum()
    return eq, trades, panic_days, sk

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} ret_days={len(ret_dates)}")
    print("CONV1117 panic frozen via 981 run_panic: trigger nDN[t-1]>=50, picks lowest qr(r20)+qr(vr) at t-1 (main&valid&nonST(PIT)&Cf>=3), 3 slots, entry close t skipping R[t]>=0.095 with same-day next-ranked substitution (no next-day deferral), exit close t+10 deferred if untraded/limit-down-close, cost once at exit (1+r-cost), open-at-end MTM in eq no exit cost; deterministic single path; panel=942 ext (12-09..11 isST placeholder False unverified); pseudo-OOS only: params selected on full sample, NO refit, rule identical every fold, true OOS from 2026-12-12 freeze; 2021 initial not test fold; test folds 2022-2026 restart empty slots base=prior year last trading day")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    ew_yr = {y: float(np.prod(1 + p.mret[a + 1:b + 1][ret_yrs == y])) for y in range(2021, 2027)}
    print(f"EW1117 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} " +
          " ".join(f"yr{y}={ew_yr[y]:.4f}" for y in range(2021, 2027)))

    # delisted proxy
    last = np.array([np.where(p.traded[:, i])[0][-1] if p.traded[:, i].any() else -1
                     for i in range(p.N)])
    ever = last >= 0; gap = (p.T - 1) - last
    delist_proxy = ever & (gap > 60)
    print(f"DELIST1117 never_traded={int((~ever).sum())} ever_traded={int(ever.sum())} "
          f"proxy_gap_gt60={int(delist_proxy.sum())} proxy_gap_gt20={int((ever & (gap > 20)).sum())} "
          f"proxy_gap_gt120={int((ever & (gap > 120)).sum())} "
          "last_traded_year_counter=" + ",".join(
              f"{y}:{c}" for y, c in sorted(Counter(
                  p.days[last[i]][:4] for i in np.where(delist_proxy)[0]).items())) +
          " (proxy only: delist vs long suspension/data gap indistinguishable, unverified; exclusion uses future info, lookahead diagnostic)")

    # ---- full-period panic, 3 costs ----
    full = {}
    for cost in eng.COSTS:
        eq, tr, pdays = eng.run_panic(p, a, b, cost, 0)
        full[cost] = (eq, tr, pdays)
        print(f"PANIC1117 cost={cost:.3%} term={eq[-1]:.4f} p10={eq[-1]:.4f} p90={eq[-1]:.4f} "
              f"mdd={eng.mdd(eq):.4f} ntr_completed={len(tr)} panic_trigger_days={len(pdays)} nseeds=1(deterministic)")
        eng.summarize(f"panic cost={cost:.3%}", eq[None, :], dates, ret_yrs, ew_w)
    assert abs(full[0.005][0][-1] - 2.2082) < 5e-5, full[0.005][0][-1]
    print("ASSERT1117 panic term 0.5% = 2.2082 required anchor (4dp)")
    eq05, tr05, pdays05 = full[0.005]
    rets05 = eq05[1:] / eq05[:-1] - 1
    exp_yr = {2021: 1.3301, 2022: 1.1554, 2023: 1.0280, 2024: 1.1423, 2025: 1.3179, 2026: 0.9284}
    for y in range(2021, 2027):
        fac = float(np.prod(1 + rets05[ret_yrs == y]))
        assert abs(fac - exp_yr[y]) < 5e-5, (y, fac)
    print("ASSERT1117 continuous yearly factors 0.5% 2021-2026 = 1.3301/1.1554/1.0280/1.1423/1.3179/0.9284 matches prior CURVE959 panic")

    # variant runner must reproduce engine in base mode
    eqv, trv, pdv, skv = run_panic_var(p, a, b, 0.005)
    assert np.max(np.abs(eqv - eq05)) < 1e-12 and len(trv) == len(tr05)
    print(f"ASSERT1117 variant-runner base mode reproduces 981 run_panic exactly (max eq diff {np.max(np.abs(eqv-eq05)):.2e}); "
          f"base_skip_counts={dict(skv)} entry_Rge095_in_trades={sum(1 for t in tr05 if p.R[t[0],t[2]]>=0.095)} "
          f"entry_sealed_luS_in_trades={sum(1 for t in tr05 if p.luS[t[0],t[2]])}")

    # ---- random control 0.5%, 30 seeds ----
    reqs, rntr = [], []
    for sd in range(30):
        eq, tr, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True)
        reqs.append(eq); rntr.append(len(tr))
    reqs = np.array(reqs)
    tm, t10, t90 = eng.stats(reqs[:, -1])
    print(f"RAND1117 cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={med([eng.mdd(e) for e in reqs]):.4f} ntr_med={med(rntr):.1f} ntr_seed0={rntr[0]} "
          "pool=main&valid&nonST&Cf>=3&R[t]<0.095 same trigger/slots/hold")
    eng.summarize("rand cost=0.500%", reqs, dates, ret_yrs, ew_w)
    # diff t: panic (single) vs EW; panic vs each rand seed weekly log diff
    _, t_ew, nw = weekly_t(eq05, dates, ew_w)
    lp = eng.weekly_log(eq05, dates)
    d_pr = []
    for sd in range(30):
        lr = eng.weekly_log(reqs[sd], dates)
        df = pd.concat([lp, lr], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        d_pr.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    ts_self, _, _ = weekly_t(eq05, dates)
    print(f"DIFFT1117 weekly_log_t panic_self={ts_self:.2f} panic_vs_EW={t_ew:.2f} "
          f"panic_vs_rand_med={med(d_pr):.2f} panic_vs_rand_p10={pct(d_pr,10):.2f} panic_vs_rand_p90={pct(d_pr,90):.2f} nweeks={nw}")

    # ---- yearly folds restart + continuous ----
    yr_idx = {}
    for y in range(2021, 2027):
        idx = [t for t in range(a, b + 1) if int(p.days[t][:4]) == y]
        yr_idx[y] = (idx[0], idx[-1])
    print("FOLDDEF1117 test_years=2022-2026 (2021 initial, not OOS); restart base=prior year last trading day, empty slots, identical frozen rule, refit=none; chained pseudo-OOS = product of restart yearly factors (deterministic)")
    chained = {c: 1.0 for c in eng.COSTS}
    chained21 = {c: 1.0 for c in eng.COSTS}
    for y in range(2021, 2027):
        y0, y1 = yr_idx[y]
        base = y0 - 1 if y > 2021 else a
        ydates = p.days[base:y1 + 1]
        nret = int((ret_yrs == y).sum())
        trig = int((p.nDN[base:y1] >= 50).sum())  # trigger days t-1 in [base,y1)
        if y > 2021:
            prior_s = f"prior_cont_fac={float(np.prod(1+rets05[ret_yrs<y])):.4f} prior_years=2021-{y-1}"
        else:
            prior_s = "prior_cont_fac=na prior_years=none(initial)"
        cfac = float(np.prod(1 + rets05[ret_yrs == y]))
        ex_c = sum(1 for tr in tr05 if int(p.days[tr[1]][:4]) == y)
        en_c = sum(1 for tr in tr05 if int(p.days[tr[0]][:4]) == y)
        ew_y = np.concatenate([[1.0], np.cumprod(1 + p.mret[base + 1:y1 + 1])])
        ew_wy = eng.weekly_log(ew_y, ydates)
        print(f"YEARSTATE1117 year={y} ret_days={nret} base={p.days[base]} end={p.days[y1]} "
              f"panic_trigger_days_in_fold={trig} ew_fac={ew_yr[y]:.4f} {prior_s} refit=none")
        print(f"YEARCONT1117 year={y} cost=0.500% fac={cfac:.4f} trades_exit={ex_c} trades_entry={en_c} (continuous curve slice, carryover included)")
        for cost in eng.COSTS:
            eq, tr, pdays = eng.run_panic(p, base, y1, cost, 0)
            fac = float(eq[-1] / eq[0])
            chained21[cost] *= fac
            if y >= 2022:
                chained[cost] *= fac
            ts_, te_, nw_ = weekly_t(eq, ydates, ew_wy)
            print(f"YEAR1117 year={y} cost={cost:.3%} restart_fac={fac:.4f} weekly_t_self={ts_:.2f} "
                  f"weekly_t_vsEW={te_:.2f} nweeks={nw_} trades_completed={len(tr)} "
                  f"panic_trigger_days={len(pdays)} mdd={eng.mdd(eq/eq[0]):.4f} ew_fac={ew_yr[y]:.4f} fac_minus_ew={fac-ew_yr[y]:+.4f}")
        rfacs, rntrs = [], []
        for sd in range(30):
            eq, tr, _ = eng.run_panic(p, base, y1, 0.005, sd, rand=True)
            rfacs.append(eq[-1] / eq[0]); rntrs.append(len(tr))
        print(f"YEARRAND1117 year={y} cost=0.500% restart_fac_med={med(rfacs):.4f} fac_p10={pct(rfacs,10):.4f} "
              f"fac_p90={pct(rfacs,90):.4f} trades_completed_med={med(rntrs):.1f}")
    for cost in eng.COSTS:
        print(f"CHAIN1117 cost={cost:.3%} pseudoOOS_2022-2026_chained_restart={chained[cost]:.4f} chained_2021-2026={chained21[cost]:.4f}")
    cont22 = float(np.prod(1 + rets05[ret_yrs >= 2022]))
    ew22 = float(np.prod(1 + p.mret[a + 1:b + 1][ret_yrs >= 2022]))
    print(f"CHAIN1117 continuous_2022-2026_fac={cont22:.4f} ew_2022-2026_fac={ew22:.4f} (difference vs chained restart = year-boundary carryover/empty-slot restart)")

    # ---- diagnostics: delisted-proxy exclusion & limit-up entry variants ----
    print("DIAGDEF1117 variants at all 3 costs, trigger nDN unchanged in all: "
          "base=engine (skip R[t]>=0.095, same-day substitution); "
          "excl_delist_proxy=base+bar 172 proxy names from picks (lookahead); "
          "allow_all=no entry R filter (sealed one-word entries allowed, unbuyable in reality); "
          "sealed_only=skip luS only, allow non-sealed limit-up close entry; "
          "excl_delist+sealed_only=both")
    variants = [
        ("base", None, "base"),
        ("excl_delist_proxy", delist_proxy, "base"),
        ("allow_all_limitup", None, "allow_all"),
        ("sealed_only_excl", None, "sealed_only"),
        ("excl_delist_plus_sealed_only", delist_proxy, "sealed_only"),
    ]
    base_term = {}
    for name, excl, mode in variants:
        for cost in eng.COSTS:
            eq, tr, pdays, sk = run_panic_var(p, a, b, cost, exclude=excl, entry_mode=mode)
            if name == "base":
                base_term[cost] = eq[-1]
                assert abs(eq[-1] - full[cost][0][-1]) < 1e-12
            n_delist_tr = sum(1 for t in tr if delist_proxy[t[2]])
            print(f"DIAG1117 variant={name} cost={cost:.3%} term={eq[-1]:.4f} "
                  f"diff_vs_base={eq[-1]-base_term[cost]:+.4f} ratio_vs_base={eq[-1]/base_term[cost]:.4f} "
                  f"mdd={eng.mdd(eq):.4f} ntr_completed={len(tr)} trades_in_delist_proxy={n_delist_tr} "
                  f"skip={dict(sk)}")
    # which base trades are in delist proxy / near-limit entry or exit
    for t in tr05:
        if delist_proxy[t[2]]:
            print(f"DELISTTRADE1117 sym={p.syms[t[2]]} entry={p.days[t[0]]} exit={p.days[t[1]]} "
                  f"gross_r={t[3]:.4f} last_traded={p.days[last[t[2]]]} gap_days={int(gap[t[2]])}")
    print(f"LIMIT1117 base_trades_entry_Rge095={sum(1 for t in tr05 if p.R[t[0],t[2]]>=0.095)} "
          f"base_trades_entry_sealed_luS={sum(1 for t in tr05 if p.luS[t[0],t[2]])} "
          f"base_trades_exit_Rle-095={sum(1 for t in tr05 if p.R[t[1],t[2]]<=-0.095)} "
          "(exit limit-down already deferred by engine except final day b)")
    print("ASSERT1117 all anchors passed (panic 0.5% term 2.2082, continuous yearly, variant-runner==engine)")
    print("TRIALS1117 trials=1; yearly pseudo-OOS folds of frozen panic only + 2 declared diagnostic exclusion variants (delist-proxy, limit-up entry), 0 new parameters, 0 refit, 0 search; engine 981, panel 942 ext, convention 1116")
    print("NOTE1117 pseudo-OOS not true OOS: rule/params selected knowing 2021-2026 (hist ~15000 param sets), yearly folds cannot remove selection bias; true OOS from 2026-12-12 freeze, no data yet; deterministic single path (no seed dispersion, p10=p90=term is not a confidence interval); restart folds start empty slots at prior year-end base, chained restart != continuous curve; 2026 incomplete to 2026-12-11, 12-09..11 isST placeholder False/amount NaN unverified (942); yearly weekly t ~52 weeks noisy, 10d overlapping holds + clustered panic entries make weekly returns autocorrelated, t overstated; delist proxy unverified (no delist flag in panel, long suspension/data gap indistinguishable, exclusion lookahead); sealed luS is price-shape proxy, order-book queue/fill at close unverified; dividend adjustment unverified; slippage beyond fixed cost unverified. Paper only, no orders.")
    print("DONE1117")

if __name__ == "__main__":
    main()
