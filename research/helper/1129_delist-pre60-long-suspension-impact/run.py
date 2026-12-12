#!/usr/bin/env python3
"""1129 delisted-proxy & long-suspension sample impact on three legs + combo.
Frozen engine ~/workspace/helper981/run.py (cold_A/W4/panic, P1), panel
~/workspace/helper942 ext, window 2021-01-04..2026-12-11 (12-09..11 isST
placeholder False, amount/turnover NaN, unverified). Combo = eq sleeve 1/3,
monthly rebalance prior close, drift, net tau*c (949/981), 30 paired seeds
(cold s + W4 s + panic deterministic). Assert original combo 0.5% term_med
2.6656 (981 COMBO959).
DELIST PROXY (1117 caliber, unverified): panel has no delist flag; proxy =
ever traded and last traded day >60 trading days before panel end (172
names; delisting vs long suspension vs data gap indistinguishable,
unverified; 77 never-traded excluded from proxy).
CHOSEN CALIBER (declared, one of two): EXCLUDE ENTRY whose entry day t lies
within the 60 trading days before the proxy stock's last traded day
(last-60 < t <= last), in all three legs (cold candidate filtered, W4 event
list filtered - empty list = no trade that day, panic same-day next-ranked
substitution). Trigger/gate/event generation unchanged. This uses future
info (last traded day known only later) => lookahead diagnostic only, NOT
tradable. Alternative caliber (zeroing pre-60d returns of held proxy names)
NOT run. Note entries earlier than last-60 in proxy names are kept, unlike
1117 whole-life exclusion of panic picks.
LONG SUSPENSION counting (descriptive): internal non-traded runs between
first and last traded day (traded = finite C & V>0; suspension vs data gap
indistinguishable, unverified), episodes >=10/20/60 trading days, stocks
affected; plus base trades whose exit was deferred past schedule
(cold/panic exit>ent+10, W4 exit>en+1) as suspension-in-holding sample.
trials=1 (+1 declared diagnostic variant, 0 search). Paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from collections import Counter
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, q): return float(np.percentile(np.asarray(v, float), q))

# ---- variant runners: copies of 981 legs + barred[t,i] entry filter ----
def run_cold_var(p, a, b, cost, seed, barred=None):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t-1]:
            cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held and (barred is None or not barred[t, i])]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

def run_w4_var(p, a, b, cost, seed, by, barred=None):
    rng = np.random.default_rng(seed); cap = 1.0; eq = np.ones(b-a+1); trades = []
    cur = None; free_after = -1
    for t in range(a, b+1):
        if cur and t >= cur[2]:
            i, en, x, px, f, capb = cur; r = p.Cf[x, i]/px-1; cap *= (1+f*(r-cost))
            trades.append((en, x, i, float(r), float(capb), float(f), float(px)))
            free_after = x; cur = None
        if cur is None and t > free_after and t in by and t < b:
            lst = by[t] if barred is None else [e for e in by[t] if not barred[t, e[0]]]
            if lst:
                i, op, x = lst[int(rng.choice(len(lst)))]
                px = p.O[t, i]; sh = int(10000//(px*100))*100
                f = sh*px/10000 if sh > 0 else 0.0
                if x > b: x = b
                cur = (i, t, x, px, f, cap)
        eq[t-a] = cap*(1+cur[4]*(p.Cf[t, cur[0]]/cur[3]-1)) if cur else cap
    if cur:
        i, en, x, px, f, capb = cur; r = p.Cf[b, i]/px-1
        trades.append((en, b, i, float(r), float(capb), float(f), float(px)))
        eq[-1] = cap*(1+f*(r-cost))
    return eq, trades

def run_panic_var(p, a, b, cost, barred=None):
    K = 3
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []; panic_days = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i]/p.Cf[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            panic_days.append(p.days[t-1])
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                pool = [i for i in eng.panic_picks(p, t-1)
                        if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                        and i not in {h for h in hold if h >= 0}
                        and (barred is None or not barred[t, i])][:len(free)]
                for j, i in zip(free, pool):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades, panic_days

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} panel_T={p.T} N={p.N} main={int(p.main.sum())}")
    print("CONV1129 legs=981 frozen (cold_A 8slot hold10 lag1/W4 open[.96,.97] next-close/panic LD>=50 3slot hold10); combo eq sleeve1/3 monthly rebalance prior close drift net tau*c; 30 paired seeds panic deterministic; panel=942 ext (12-09..11 isST placeholder False unverified); delist proxy=1117 caliber ever-traded & last traded >60 trading days before panel end (unverified, no delist flag); CHOSEN caliber=exclude entry with entry day in (last-60,last] for proxy names in all 3 legs, trigger/gate/events unchanged, FUTURE INFO lookahead diagnostic NOT tradable; alternative zero-pre60-returns caliber NOT run; entries earlier than last-60 in proxy names kept")
    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1129 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} " +
          " ".join(f"yr{y}={float(np.prod(1+p.mret[a+1:b+1][ret_yrs==y])):.4f}" for y in range(2021, 2027)))

    # ---- delist proxy + barred matrix ----
    last = np.array([np.where(p.traded[:, i])[0][-1] if p.traded[:, i].any() else -1
                     for i in range(p.N)])
    first = np.array([np.where(p.traded[:, i])[0][0] if p.traded[:, i].any() else -1
                      for i in range(p.N)])
    ever = last >= 0; gap = (p.T-1)-last
    proxy = ever & (gap > 60)
    print(f"DELIST1129 never_traded={int((~ever).sum())} ever_traded={int(ever.sum())} "
          f"proxy_gap_gt60={int(proxy.sum())} proxy_main={int((proxy & p.main).sum())} "
          f"proxy_gap_gt20={int((ever & (gap > 20)).sum())} proxy_gap_gt120={int((ever & (gap > 120)).sum())} "
          "last_traded_year_counter=" + ",".join(
              f"{y}:{c}" for y, c in sorted(Counter(
                  p.days[last[i]][:4] for i in np.where(proxy)[0]).items())) +
          " (proxy only: delist vs long suspension/data gap indistinguishable, unverified)")
    barred = np.zeros((p.T, p.N), bool)
    for i in np.where(proxy)[0]:
        barred[max(0, last[i]-59):last[i]+1, i] = True  # entry in last 60 trading days incl last
    print(f"BARRED1129 barred_stock_days_in_window={int(barred[a:b+1].sum())} "
          f"barred_traded_stock_days_in_window={int((barred[a:b+1] & p.traded[a:b+1]).sum())} "
          f"proxy_names_with_barred_days_in_window={int((barred[a:b+1].any(0) & proxy).sum())}")

    # ---- long suspension episodes (internal non-traded runs) ----
    for scope, cols in (("all", np.arange(p.N)), ("main", np.where(p.main)[0]),
                        ("proxy", np.where(proxy)[0])):
        eps = []  # (len, stock)
        for i in cols:
            if not ever[i]: continue
            seg = p.traded[first[i]:last[i]+1, i]
            run = 0
            for v in seg:
                if not v: run += 1
                elif run: eps.append((run, i)); run = 0
            if run: eps.append((run, i))
        parts = []
        for th in (10, 20, 60):
            sel = [e for e in eps if e[0] >= th]
            parts.append(f"ge{th}_episodes={len(sel)} ge{th}_stocks={len({e[1] for e in sel})}")
        mx = max(eps) if eps else (0, -1)
        print(f"SUSP1129 scope={scope} stocks={len(cols)} " + " ".join(parts) +
              f" max_episode_days={mx[0]} max_sym={p.syms[mx[1]] if mx[1]>=0 else 'na'} "
              "(internal non-traded runs first..last traded; suspension vs data gap indistinguishable, unverified)")

    # candidate-level: does the barred filter ever bind before picking?
    cold_cand = sum(int((p.maskA[t-1] & p.traded[t] & ~p.luS[t] & barred[t]).sum())
                    for t in range(a, b) if p.above[t-1])
    cold_cand_all = sum(int((p.maskA[t-1] & p.traded[t] & ~p.luS[t]).sum())
                        for t in range(a, b) if p.above[t-1])
    w4_ev = [e for en, lst in by.items() for e in lst]
    w4_barred = sum(1 for en, lst in by.items() for e in lst if barred[en, e[0]])
    pan_top_barred = 0; pan_days = 0
    for t in range(a, b):
        if t-1 >= 0 and p.nDN[t-1] >= 50:
            pan_days += 1
            pan_top_barred += sum(1 for i in eng.panic_picks(p, t-1)[:10] if barred[t, i])
    print(f"CAND1129 cold_candidate_stock_days_gate_on={cold_cand_all} cold_barred_candidate_stock_days={cold_cand} "
          f"w4_events={len(w4_ev)} w4_barred_events={w4_barred} "
          f"panic_trigger_days={pan_days} panic_barred_in_top10_picks={pan_top_barred} "
          "(candidate layer before seed picking; zero barred candidates => exclusion never binds)")

    # ---- base vs excl, 3 costs ----
    results = {}
    for variant, bar in (("base", None), ("excl_pre60_entry", barred)):
        for cost in eng.COSTS:
            legs = {}; trades_all = {}
            for leg in ("cold", "w4", "panic"):
                seeds = range(30) if leg in ("cold", "w4") else [0]
                eqs = []; trs = []
                for sd in seeds:
                    if leg == "cold": eq, tr = run_cold_var(p, a, b, cost, sd, bar)
                    elif leg == "w4": eq, tr = run_w4_var(p, a, b, cost, sd, by, bar)
                    else: eq, tr, _ = run_panic_var(p, a, b, cost, bar)
                    eqs.append(eq); trs.append(tr)
                legs[leg] = np.array(eqs); trades_all[leg] = trs
                tm, t10, t90 = eng.stats(legs[leg][:, -1])
                ntr = [len(t) for t in trs]
                n_proxy = [sum(1 for t in tr if proxy[t[2]]) for tr in trs]
                n_pre60 = [sum(1 for t in tr if barred[t[0], t[2]]) for tr in trs]
                print(f"LEG1129 variant={variant} leg={leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                      f"mdd_med={med([eng.mdd(e) for e in legs[leg]]):.4f} ntr_med={med(ntr):.1f} ntr_seed0={ntr[0]} "
                      f"trades_in_proxy_med={med(n_proxy):.1f} trades_in_proxy_seed0={n_proxy[0]} "
                      f"trades_entry_pre60_med={med(n_pre60):.1f} trades_entry_pre60_seed0={n_pre60[0]} nseeds={len(eqs)}")
            combos = []
            for sd in range(30):
                lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                               legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                               legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
                combos.append(eng.combine(lr, dates, "eq", cost)[0])
            combos = np.array(combos)
            results[(variant, cost)] = (legs, combos, trades_all)
            tm, t10, t90 = eng.stats(combos[:, -1])
            print(f"COMBO1129 variant={variant} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={med([eng.mdd(e) for e in combos]):.4f}")
            eng.summarize(f"{variant} combo cost={cost:.3%}", combos, dates, ret_yrs, ew_w)

    # asserts: variant base == 981 engine (seed0 legs) and combo anchor
    eq_c, _ = eng.run_cold(p, a, b, 0.005, 0)
    eq_w, _ = eng.run_w4(p, a, b, 0.005, 0, by)
    eq_p, _, _ = eng.run_panic(p, a, b, 0.005, 0)
    legs05, combos05, trades05 = results[("base", 0.005)]
    for nm, got, exp in (("cold", legs05["cold"][0], eq_c), ("w4", legs05["w4"][0], eq_w),
                         ("panic", legs05["panic"][0], eq_p)):
        assert np.max(np.abs(got-exp)) < 1e-12, nm
    assert abs(med(combos05[:, -1]) - 2.6656) < 5e-5, med(combos05[:, -1])
    print(f"ASSERT1129 base variant-runner == 981 engine seed0 all 3 legs exact; "
          f"original combo 0.5% term_med={med(combos05[:,-1]):.4f} == 2.6656 anchor (981 COMBO959)")

    # diffs per leg + combo, per cost (median diff + paired-seed diff for cold/w4/combo)
    for cost in eng.COSTS:
        bl, bc, _ = results[("base", cost)]; xl, xc, _ = results[("excl_pre60_entry", cost)]
        for leg in ("cold", "w4", "panic"):
            bt, xt = bl[leg][:, -1], xl[leg][:, -1]
            if leg == "panic":
                print(f"DIFF1129 leg={leg} cost={cost:.3%} base_term={bt[0]:.4f} excl_term={xt[0]:.4f} "
                      f"diff={xt[0]-bt[0]:+.4f} ratio={xt[0]/bt[0]:.4f}")
            else:
                d = xt-bt; r = xt/bt
                print(f"DIFF1129 leg={leg} cost={cost:.3%} base_term_med={med(bt):.4f} excl_term_med={med(xt):.4f} "
                      f"diff_of_meds={med(xt)-med(bt):+.4f} ratio_of_meds={med(xt)/med(bt):.4f} "
                      f"paired_diff_med={med(d):+.4f} paired_diff_p10={pct(d,10):+.4f} paired_diff_p90={pct(d,90):+.4f} "
                      f"paired_ratio_med={med(r):.4f} seeds_excl_higher={int((d>0).sum())}/30")
        d = xc[:, -1]-bc[:, -1]; r = xc[:, -1]/bc[:, -1]
        print(f"DIFF1129 leg=combo cost={cost:.3%} base_term_med={med(bc[:,-1]):.4f} excl_term_med={med(xc[:,-1]):.4f} "
              f"diff_of_meds={med(xc[:,-1])-med(bc[:,-1]):+.4f} ratio_of_meds={med(xc[:,-1])/med(bc[:,-1]):.4f} "
              f"paired_diff_med={med(d):+.4f} paired_diff_p10={pct(d,10):+.4f} paired_diff_p90={pct(d,90):+.4f} "
              f"paired_ratio_med={med(r):.4f} seeds_excl_higher={int((d>0).sum())}/30")

    # base trades touching proxy / pre60 / deferred exit (0.5%, seed0 + medians)
    for leg in ("cold", "w4", "panic"):
        trs = trades05[leg]
        sched = 1 if leg == "w4" else 10
        defs = [[t[1]-t[0]-sched for t in tr if t[1]-t[0] > sched] for tr in trs]
        print(f"HOLD1129 leg={leg} cost=0.500% deferred_exit_trades_med={med([len(x) for x in defs]):.1f} "
              f"deferred_exit_trades_seed0={len(defs[0])} max_defer_days_seed0={max(defs[0]) if defs[0] else 0} "
              f"max_defer_days_allseeds={max([max(x) if x else 0 for x in defs])} "
              f"(exit past ent+{sched}: untraded/limit-down-close deferral, suspension sample in holding)")
        for t in trs[0]:
            if proxy[t[2]] or barred[t[0], t[2]]:
                print(f"PROXYTRADE1129 leg={leg} seed0 sym={p.syms[t[2]]} entry={p.days[t[0]]} exit={p.days[t[1]]} "
                      f"gross_r={t[3]:.4f} entry_in_pre60={int(barred[t[0], t[2]])} "
                      f"last_traded={p.days[last[t[2]]]} gap_to_panel_end={int(gap[t[2]])}")
        # gross of pre60-entry trades across seeds
        g = [t[3] for tr in trs for t in tr if barred[t[0], t[2]]]
        gp = [t[3] for tr in trs for t in tr if proxy[t[2]]]
        print(f"PROXYGROSS1129 leg={leg} pre60_entry_trades_allseeds={len(g)} "
              f"gross_med={med(g) if g else float('nan'):.4f} gross_mean={float(np.mean(g)) if g else float('nan'):.4f} "
              f"proxy_trades_allseeds={len(gp)} proxy_gross_med={med(gp) if gp else float('nan'):.4f}")
    print("TRIALS1129 trials=1; 1 declared diagnostic variant (exclude pre-60d entry in delist-proxy names, future info) vs frozen base, 0 new parameters, 0 search; engine 981, panel 942 ext, proxy caliber 1117")
    print("NOTE1129 delist proxy unverified (no delist flag; long suspension/data gap indistinguishable; final-crash completeness unverified); exclusion uses last-traded-day future info, NOT tradable, diff measures sample sensitivity not achievable gain; replacement picks differ per seed (cold/W4 RNG stream shifts after filtering) so paired diff mixes removal + replacement + RNG-path effects; entries before last-60 in proxy names kept, holdings entered earlier that run into delisting/suspension remain in both variants; suspension episodes are non-traded-run proxy, reason unverified; 2026-12-09..11 isST placeholder False unverified; pseudo-OOS legs selected knowing full sample (hist ~15000 param sets); dividend adjustment/slippage beyond fixed cost unverified; combo needs 3 sleeves, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1129")

if __name__ == "__main__":
    main()
