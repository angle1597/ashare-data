#!/usr/bin/env python3
"""1331 limit-up/down fill-restriction audit (paper only, no orders).
Engine: helper981 Panel/run_cold via importlib; panel helper942 *_v3_ext to 2026-12-11
(2026-12-09..11 isST placeholder False / amount NaN = unverified).
luS = sealed limit-up proxy (traded & R>=9.5% & close>=high*0.999);
dnS = sealed limit-down proxy (traded & R<=-9.5% & close<=low*1.001).
9.5% threshold: main-board non-ST limit is 10% (rounding to tick makes ~9.5-10.5%);
ST limit 5% and STAR/ChiNext 20% are NOT covered by 9.5% -- panel is main-board
only (no STAR/ChiNext) and market-wide counts below exclude isST; cold maskA
already excludes isST. Actual queue fill / partial fill unverified (no tick data).
One-word (yizi): limit-up & max(O,H,L,C)-min(O,H,L,C) <= tol;
T-word: limit-up & L < O-tol & max(O,H,C)-min(O,H,C) <= tol;
tol = max(0.011 yuan [1 tick], 0.001*C). Ordinary = other limit-up.
Cold rule frozen maskA, 8 slots, hold10, signal t-1, buy t close, gate above[t-1].
Counterfactuals (unexecutable, impact sizing only): allow buying luS at close;
ignore dnS deferral on exit (sell t+10 if traded). 0 new params."""
import os, sys, importlib.util
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
src = open(os.path.expanduser("~/workspace/helper981/run.py")).read()
mod = importlib.util.module_from_spec(spec)
if 'if __name__' in src:
    spec.loader.exec_module(mod)
else:
    cut = src.index("# ---- 945 main")
    exec(compile(src[:cut], "h981_engine", "exec"), mod.__dict__)
Panel, run_cold, mdd, stats = mod.Panel, mod.run_cold, mod.mdd, mod.stats

CACHE = os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz")
BS = os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz")
COSTS = [0.0025, 0.005, 0.01]
QUICK = "--quick" in sys.argv

def run_variant(p, a, b, cost, seed, allow_lu=False, ignore_dn=False):
    """run_cold copy with two counterfactual switches; both False == engine."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            sellable = p.traded[t, i] and (ignore_dn or not p.dnS[t, i]) if i >= 0 else False
            if i >= 0 and t >= exd[j] and (sellable or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t-1]:
            cand = np.where(p.maskA[t-1] & p.traded[t] & (True if allow_lu else ~p.luS[t]))[0] \
                if allow_lu else np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

def weekly_t(dates, eq):
    s = pd.Series(eq, index=pd.to_datetime(dates))
    r = s.resample("W-FRI").last().pct_change(fill_method=None).dropna().values
    if len(r) < 3 or r.std(ddof=1) == 0: return len(r), float("nan")
    return len(r), float(r.mean()/(r.std(ddof=1)/np.sqrt(len(r))))

def fwd10(p, t, i, b):
    """Hypothetical buy t close, exit first sellable day >=t+10 (engine rule)."""
    x = t + 10
    while x <= b and not (p.traded[x, i] and not p.dnS[x, i]):
        x += 1
    if x > b: return None
    return float(p.P[x, i]/p.P[t, i]-1)

def summ(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) == 0: return "n=0"
    return f"n={len(v)} mean={v.mean():+.4f} med={np.median(v):+.4f} win={(v>0).mean():.3f}"

def main():
    p = Panel(CACHE, BS)
    a = next(i for i, d in enumerate(p.days) if d >= "2021-01-01")
    b = p.di["2026-12-11"]
    if QUICK: b = a + 59
    dates = p.days[a:b+1]; years = [int(d[:4]) for d in dates]
    nseeds = 3 if QUICK else 30
    print(f"WINDOW {dates[0]}..{dates[-1]} days={len(dates)} a={a} b={b} quick={QUICK} main={int(p.main.sum())} N={p.N}")
    print("NOTE paper only; luS/dnS are 9.5% proxies (main non-ST limit 10%; ST 5%/STAR-ChiNext 20% not covered, panel main-board only, market counts excl isST); queue/partial fill unverified; 2026-12-09..11 isST/amount unverified")
    print("DEF tol=max(0.011,0.001*C); yizi=LU&spread(O,H,L,C)<=tol; T=LU&L<O-tol&spread(O,H,C)<=tol; ordinary=other LU; LU=valid&R>=9.5%")

    # ---- baseline + counterfactuals ----
    res, trades_by_cost = {}, {}
    for cost in COSTS:
        eqs, trs = [], []
        for s in range(nseeds):
            eq, tr = run_cold(p, a, b, cost, s); eqs.append(eq); trs.append(tr)
        eqs = np.array(eqs); res[cost] = eqs; trades_by_cost[cost] = trs
        med, p10, p90 = stats(eqs[:, -1])
        print(f"BASE cost={cost:.4f} final med={med:.4f} p10={p10:.4f} p90={p90:.4f} "
              f"mdd_med={np.median([mdd(e) for e in eqs]):.4f} trades_per_seed_mean={np.mean([len(t) for t in trs]):.1f}")
    if not QUICK:
        med05 = float(np.median(res[0.005][:, -1]))
        print(f"ANCHOR1331 base_cost0.5_term_med={med05:.4f} expected=1.9978 diff={med05-1.9978:+.4f}")
        assert abs(med05 - 1.9978) < 5e-5, "baseline anchor mismatch"
    # variant identity check
    eqv, trv = run_variant(p, a, b, 0.005, 0)
    eqr, trr = run_cold(p, a, b, 0.005, 0)
    assert np.allclose(eqv, eqr) and len(trv) == len(trr)
    print("VERIFY variant(both False)==run_cold seed0 OK")
    for lab, kw in [("allow_lu_buy_HYPOTHETICAL", dict(allow_lu=True)),
                    ("ignore_dn_defer_HYPOTHETICAL", dict(ignore_dn=True)),
                    ("both_HYPOTHETICAL", dict(allow_lu=True, ignore_dn=True))]:
        for cost in COSTS:
            eqs = np.array([run_variant(p, a, b, cost, s, **kw)[0] for s in range(nseeds)])
            med, p10, p90 = stats(eqs[:, -1]); basemed = float(np.median(res[cost][:, -1]))
            print(f"COUNTERFACT {lab} cost={cost:.4f} final med={med:.4f} p10={p10:.4f} p90={p90:.4f} "
                  f"ratio_vs_base_med={med/basemed:.4f} mdd_med={np.median([mdd(e) for e in eqs]):.4f}")
    eq_med = np.median(res[0.005], axis=0)
    nw, wt = weekly_t(dates, eq_med)
    ew = np.cumprod(1 + p.mret[a:b+1])
    reqs = np.array([run_cold(p, a, b, 0.005, s, rand=True)[0] for s in range(nseeds)])
    rmed, rp10, rp90 = stats(reqs[:, -1])
    print(f"MAIN cost=0.005 final_med={eq_med[-1]:.4f} mdd_of_median_eq={mdd(eq_med):.4f} weekly_n={nw} weekly_t={wt:.2f}")
    print(f"EW_MAIN final={ew[-1]:.4f} mdd={mdd(ew):.4f} weekly_t={weekly_t(dates, ew)[1]:.2f}")
    print(f"RAND cost=0.005 final med={rmed:.4f} p10={rp10:.4f} p90={rp90:.4f} mdd_med={np.median([mdd(e) for e in reqs]):.4f}")
    if not QUICK:
        for lab, lo, hi in [("2021-23", "2021-01-01", "2023-12-31"), ("2024-26", "2024-01-01", "2026-12-11")] + \
                           [(str(y), f"{y}-01-01", f"{y}-12-31") for y in range(2021, 2027)]:
            aa = next(i for i, d in enumerate(p.days) if d >= lo)
            bb = max(i for i, d in enumerate(p.days) if d <= hi)
            e = np.array([run_cold(p, aa, bb, 0.005, s)[0] for s in range(nseeds)])
            med, p10, p90 = stats(e[:, -1])
            print(f"SEG fresh {lab} {p.days[aa]}..{p.days[bb]} cost=0.005 final med={med:.4f} p10={p10:.4f} p90={p90:.4f} mdd_med={np.median([mdd(x) for x in e]):.4f}")

    # ---- market-wide limit-up composition by year ----
    O, H, L, C = p.O, p.H, p.L, p.C
    tol = np.maximum(0.011, 0.001*np.nan_to_num(C))
    fin = np.isfinite(O) & np.isfinite(H) & np.isfinite(L) & np.isfinite(C)
    spread_all = np.where(fin, np.nanmax(np.stack([O, H, L, C]), 0) - np.nanmin(np.stack([O, H, L, C]), 0), np.nan)
    spread_ohc = np.where(fin, np.nanmax(np.stack([O, H, C]), 0) - np.nanmin(np.stack([O, H, C]), 0), np.nan)
    LU = p.LU & p.main & ~p.ISST
    yizi = LU & fin & (spread_all <= tol)
    tword = LU & fin & (L < O - tol) & (spread_ohc <= tol)
    ordinary = LU & ~yizi & ~tword
    sealed_mkt = p.luS & p.main & ~p.ISST
    dn_mkt = p.dnS & p.main & ~p.ISST
    print("MARKET by year (main non-ST stock-days): year days LU LU_per_day yizi yizi_share T T_share ordinary sealed_luS sealed_share_of_LU dnS")
    for y in sorted(set(years)):
        idx = [t for t in range(a, b+1) if int(p.days[t][:4]) == y]
        nlu = int(LU[idx].sum())
        print(f"MARKET {y} days={len(idx)} LU={nlu} LU_per_day={nlu/len(idx):.1f} "
              f"yizi={int(yizi[idx].sum())} yizi_share={yizi[idx].sum()/max(nlu,1):.4f} "
              f"T={int(tword[idx].sum())} T_share={tword[idx].sum()/max(nlu,1):.4f} "
              f"ordinary={int(ordinary[idx].sum())} ordinary_share={ordinary[idx].sum()/max(nlu,1):.4f} "
              f"sealed_luS={int(sealed_mkt[idx].sum())} sealed_share_of_LU={sealed_mkt[idx].sum()/max(nlu,1):.4f} "
              f"dnS={int(dn_mkt[idx].sum())} dnS_per_day={dn_mkt[idx].sum()/len(idx):.1f}")
    idx_all = list(range(a, b+1)); nlu = int(LU[idx_all].sum())
    print(f"MARKET ALL days={len(idx_all)} LU={nlu} yizi={int(yizi[idx_all].sum())} yizi_share={yizi[idx_all].sum()/nlu:.4f} "
          f"T={int(tword[idx_all].sum())} T_share={tword[idx_all].sum()/nlu:.4f} ordinary={int(ordinary[idx_all].sum())} "
          f"sealed_luS={int(sealed_mkt[idx_all].sum())} sealed_share_of_LU={sealed_mkt[idx_all].sum()/nlu:.4f} dnS={int(dn_mkt[idx_all].sum())}")

    # ---- cold candidates: sealed share by year, all-days and gate-on ----
    # actual bought trades pooled (0.5%, gross ret stored by engine)
    bought = [tr for trs in trades_by_cost[0.005] for tr in trs]
    print("COLD_CAND by entry year t (cand=maskA[t-1]): cand sealed sealed_rate yizi_in_cand T_in_cand not_traded buyable | gate-on: cand sealed rate gate_days | fwd10 sealed-hypothetical vs buyable-cand vs actual-bought(pooled seeds, gross)")
    tot = dict(cand=0, sealed=0, gcand=0, gsealed=0, yizi=0, tword=0, nt=0, buy=0)
    f_sealed_all, f_buy_all = [], []
    for y in sorted(set(years)):
        cand_n = sealed_n = yizi_n = t_n = nt_n = buy_n = gcand = gsealed = gdays = days_y = 0
        f_sealed, f_buyable, cens = [], [], 0
        for t in range(a, b+1):
            if int(p.days[t][:4]) != y or t == 0: continue
            days_y += 1
            cand = p.maskA[t-1]
            cand_n += int(cand.sum())
            sealed_idx = np.where(cand & p.luS[t])[0]
            sealed_n += len(sealed_idx)
            yizi_n += int((cand & yizi[t]).sum()); t_n += int((cand & tword[t]).sum())
            nt_n += int((cand & ~p.traded[t]).sum())
            buy_idx = np.where(cand & p.traded[t] & ~p.luS[t])[0]
            buy_n += len(buy_idx)
            if p.above[t-1]:
                gdays += 1; gcand += int(cand.sum()); gsealed += len(sealed_idx)
            for i in sealed_idx:
                r = fwd10(p, t, int(i), b)
                if r is None: cens += 1
                else: f_sealed.append(r)
            for i in buy_idx:
                r = fwd10(p, t, int(i), b)
                if r is not None: f_buyable.append(r)
        bought_y = [r for en, ex, i, r, c in bought if int(p.days[en][:4]) == y]
        tot['cand'] += cand_n; tot['sealed'] += sealed_n; tot['gcand'] += gcand; tot['gsealed'] += gsealed
        tot['yizi'] += yizi_n; tot['tword'] += t_n; tot['nt'] += nt_n; tot['buy'] += buy_n
        f_sealed_all += f_sealed; f_buy_all += f_buyable
        print(f"COLD_CAND {y} days={days_y} cand={cand_n} cand_per_day={cand_n/days_y:.2f} sealed={sealed_n} "
              f"sealed_rate={sealed_n/max(cand_n,1):.4f} yizi_in_cand={yizi_n} T_in_cand={t_n} not_traded={nt_n} buyable={buy_n} | "
              f"gate_days={gdays} gate_cand={gcand} gate_sealed={gsealed} gate_sealed_rate={gsealed/max(gcand,1):.4f}")
        print(f"FWD10 {y} sealed_hypothetical[{summ(f_sealed)} censored={cens}] buyable_cand[{summ(f_buyable)}] actual_bought_pooled[{summ(bought_y)}]")
    print(f"COLD_CAND ALL cand={tot['cand']} sealed={tot['sealed']} sealed_rate={tot['sealed']/max(tot['cand'],1):.4f} "
          f"yizi_in_cand={tot['yizi']} T_in_cand={tot['tword']} yiziT_share_of_sealed={(tot['yizi']+tot['tword'])/max(tot['sealed'],1):.4f} "
          f"not_traded={tot['nt']} buyable={tot['buy']} gate_cand={tot['gcand']} gate_sealed={tot['gsealed']} gate_sealed_rate={tot['gsealed']/max(tot['gcand'],1):.4f}")
    print(f"FWD10 ALL sealed_hypothetical[{summ(f_sealed_all)}] buyable_cand[{summ(f_buy_all)}] actual_bought_pooled[{summ([r for en,ex,i,r,c in bought])}]")
    if not QUICK:
        # 1319 cross-check: 2026 cand/sealed (1319: 936 / 15 / 1.60%)
        c26 = sum(int(p.maskA[t-1].sum()) for t in range(a, b+1) if p.days[t] >= "2026-01-01")
        s26 = sum(int((p.maskA[t-1] & p.luS[t]).sum()) for t in range(a, b+1) if p.days[t] >= "2026-01-01")
        print(f"XCHECK1319 2026 cand={c26} sealed={s26} rate={s26/c26:.4f} expected1319 cand=936 sealed=15 rate=0.0160")
        assert (c26, s26) == (936, 15), "1319 cross-check mismatch"

    # ---- sell side: deferral (pooled 0.5% trades, by entry year) ----
    print("SELL_DEFER pooled 30-seed trades cost=0.005 by entry year: trades deferred(hold>10) share extra_days dist(1/2/3+) mean_extra blocked_dnS_days blocked_nottraded_days ret_deferred ret_nondeferred deferral_gain_vs_t+10close")
    all_extra = []
    for y in sorted(set(years)) + [0]:
        tr_y = [tr for tr in bought if y == 0 or int(p.days[tr[0]][:4]) == y]
        deferred = [tr for tr in tr_y if tr[1] - tr[0] > 10]
        extra = [tr[1] - tr[0] - 10 for tr in deferred]
        if y == 0: all_extra = extra
        dn_days = nt_days = 0; gains = []
        for en, ex, i, r, c in deferred:
            for x in range(en+10, ex):
                if p.dnS[x, i]: dn_days += 1
                elif not p.traded[x, i]: nt_days += 1
            if np.isfinite(p.C[en+10, i]):
                gains.append(r - (p.P[en+10, i]/p.P[en, i]-1))
        dist = {k: int(sum(1 for e in extra if e == k)) for k in (1, 2)}
        dist['3+'] = int(sum(1 for e in extra if e >= 3))
        lab = "ALL" if y == 0 else str(y)
        print(f"SELL_DEFER {lab} trades={len(tr_y)} deferred={len(deferred)} share={len(deferred)/max(len(tr_y),1):.4f} "
              f"extra_dist_1={dist[1]} 2={dist[2]} 3plus={dist['3+']} mean_extra={np.mean(extra) if extra else float('nan'):.2f} "
              f"max_extra={max(extra) if extra else 0} blocked_dnS_days={dn_days} blocked_nottraded_days={nt_days} "
              f"ret_deferred[{summ([r for *_, r, c in [(e,x,i,r,c) for e,x,i,r,c in deferred]])}] "
              f"ret_nondeferred[{summ([r for en,ex,i,r,c in tr_y if ex-en<=10])}] deferral_gain[{summ(gains)}]")
    uniq = sorted({(en, ex, i) for en, ex, i, r, c in bought})
    udef = [u for u in uniq if u[1]-u[0] > 10]
    print(f"SELL_DEFER_UNIQUE unique_trades={len(uniq)} unique_deferred={len(udef)} share={len(udef)/max(len(uniq),1):.4f} "
          f"deferred_list={[(p.days[en], p.days[ex], p.syms[i]) for en, ex, i in udef]}")
    print("TRIALS new_params=0 frozen_rules=1 counterfactual_variants=2(+both) history_background~15000_param_sets")

if __name__ == "__main__":
    main()
