#!/usr/bin/env python3
"""1124 three-leg execution-price assumption: open / VWAP / close (buy+sell same
convention) vs current mixed convention anchor. Paper only, no orders.

Engine/selection/dates/limit handling verbatim from helper981 (legs 945/949/955
frozen): cold_A signal t-1, entry day t, 8 slots hold10, sealed-limit-up entry
excluded, limit-down/suspension exit deferred; W4 prior-day limit-up, entry day
open ratio [0.960,0.970] (selection unchanged in every mode), exit next close
day (limit-down deferred), single ticket, lot fraction f frozen at baseline
open-price lot sizing to isolate execution price; panic LD>=50 trigger t-1,
entry day t, 3 slots hold10. Sleeve 1/3, monthly rebalance at prior close,
intra-month drift, rebalance cost tau*c (949). Panel helper942 ext to
2026-12-11; 2026-12-09..11 isST placeholder False, amount/turnover missing,
unverified. Window 2021-01-04..2026-12-11.

IMPORTANT label correction: current ("base") is NOT pure next-day open. It is
mixed: cold close-buy/close-sell, panic close/close, W4 open-buy/close-sell.
Base combo 0.5% median asserted = 2.6656. The three trials are pure
conventions applied to BOTH buy and sell on the SAME transaction days as base
(entry day = day after signal; exit day = scheduled/deferred exit day):
  open : buy at entry-day open, sell at exit-day open (adjusted O)
  vwap : buy at entry-day VWAP, sell at exit-day VWAP
  close: buy at entry-day close, sell at exit-day close (adjusted C)
Selection, picks (same seeds/RNG), holding days, limit-up exclusion and
limit-down deferral are frozen from base in all modes ("limit handling same
as current"); hence open/VWAP fills are assumed even if that intraday price
was sealed limit-up/down - a stated limitation, not modelled.

VWAP units: V is in lots (942: shares->lots, V=volume/100), amt in yuan, so
raw VWAP = amt/(V*100) yuan/share. O/C/H/L are forward-adjusted (qfq): raw
VWAP / adjusted close median ~1.001 but p90 ~1.20 and max >>1 (adjustment
factor), so raw VWAP must NOT be mixed with adjusted O/C as a price level.
VWAP trade return is therefore raw/raw: VWAP_raw[exit]/VWAP_raw[entry]-1
(both raw, units cancel). Daily MTM for VWAP mode marks held positions at
adjusted close relative to entry close (cold: P ratio; panic/W4: Cf ratio),
with the VWAP-vs-close execution difference recognised as a lump at exit;
terminal values are exact under this convention, daily MDD/weekly t for VWAP
are approximate. Corporate actions (dividend/split) inside a holding period
are not captured by raw/raw VWAP ratio (adjusted close captures them);
divergence vs close ratio is counted in DIAG1124, unverified.
VWAP missing (amt missing 2026-12-09..11 or amt/V invalid): that trade falls
back to close ratio, counted. Open missing/invalid: that side falls back to
close, counted. Cost tiers 0.25/0.5/1% roundtrip subtracted as in base
(cap *= exit/entry - cost; W4 cap *= 1+f*(r-cost)).
trials=3 pure conventions, all reported; base is an inherited anchor, not a
searched trial. No parameter search. Offline, local npz only."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, combine, weekly_log, mdd, stats = h.Panel, h.combine, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
MODES = ["base", "open", "vwap", "close"]

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

class P1124(Panel):
    def build(self):
        super().build()
        with np.errstate(invalid='ignore', divide='ignore'):
            vw = self.AMT / (self.V * 100.0)   # yuan / (lots*100 shares) = yuan/share, raw
        vw[~(np.isfinite(vw) & (vw > 0) & (self.V > 0) & (self.AMT > 0))] = np.nan
        self.VW = vw

def diag0():
    return dict(ntr=0, vwap_fallback=0, open_fallback=0, vwap_div05=0, vwap_div10=0, divs=[])

def exec_ratio(p, mode, leg, en, x, i, dg):
    """Gross trade return r under mode. leg cold uses P-scaled prices, others Cf."""
    if leg == "cold":
        base_en, base_x = p.P[en, i], p.P[x, i]
        def adj(t): return p.P[t, i] / p.Cf[t, i]   # scale adjusted price into P units
    else:
        base_en, base_x = p.Cf[en, i], p.Cf[x, i]
        def adj(t): return 1.0
    close_r = base_x / base_en - 1
    if mode == "close":
        return close_r
    if mode == "base":
        if leg == "w4":
            return p.Cf[x, i] / p.O[en, i] - 1
        return close_r
    if mode == "open":
        oe, ox = p.O[en, i], p.O[x, i]
        if not (np.isfinite(oe) and oe > 0): oe = p.Cf[en, i]; dg['open_fallback'] += 1
        if not (np.isfinite(ox) and ox > 0): ox = p.Cf[x, i]; dg['open_fallback'] += 1
        return (ox * adj(x)) / (oe * adj(en)) - 1
    if mode == "vwap":
        ve, vx = p.VW[en, i], p.VW[x, i]
        if not (np.isfinite(ve) and np.isfinite(vx)):
            dg['vwap_fallback'] += 1
            return close_r
        r = vx / ve - 1
        sdiv = np.log((1 + r) / (1 + close_r)) if (1 + close_r) > 0 else np.inf
        dg['divs'].append(float(sdiv))
        if abs(sdiv) > 0.05: dg['vwap_div05'] += 1
        if abs(sdiv) > 0.10: dg['vwap_div10'] += 1
        return r
    raise ValueError(mode)

def entry_mark_den(p, mode, leg, en, i):
    """Denominator for daily MTM mark ratio (adjusted-close units).
    open: entry open; base W4: entry open, else entry close; close/vwap: entry close
    (vwap difference lumped at exit, see docstring). Cold marks in P units."""
    if leg == "cold":
        if mode == "open" and np.isfinite(p.O[en, i]) and p.O[en, i] > 0:
            return p.P[en, i] * p.O[en, i] / p.Cf[en, i]
        return p.P[en, i]
    if mode == "open" or (mode == "base" and leg == "w4"):
        oe = p.O[en, i]
        return oe if (np.isfinite(oe) and oe > 0) else p.Cf[en, i]
    return p.Cf[en, i]

def run_cold(p, a, b, cost, seed, mode):
    rng = np.random.default_rng(seed); K = 8; dg = diag0()
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
    eq = np.zeros(b - a + 1); ntr = 0
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = exec_ratio(p, mode, "cold", ent[j], t, i, dg)
                cap[j] *= (1 + r - cost); hold[j] = -1; ntr += 1
        if t < b and p.above[t - 1]:
            cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {x for x in hold if x >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + 10
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j] * p.P[t, hold[j]] / entry_mark_den(p, mode, "cold", ent[j], hold[j])
        eq[t - a] = v.sum()
    dg['ntr'] = ntr
    return eq, dg

def run_w4(p, a, b, cost, seed, by, mode):
    rng = np.random.default_rng(seed); cap = 1.0; eq = np.ones(b - a + 1); dg = diag0()
    cur = None; free_after = -1; ntr = 0
    for t in range(a, b + 1):
        if cur and t >= cur[2]:
            i, en, x, f = cur
            r = exec_ratio(p, mode, "w4", en, x, i, dg)
            cap *= (1 + f * (r - cost)); free_after = x; cur = None; ntr += 1
        if cur is None and t > free_after and t in by and t < b:
            lst = by[t]; i, op, x = lst[int(rng.choice(len(lst)))]
            px = p.O[t, i]  # f frozen at baseline open lot sizing
            sh = int(10000 // (px * 100)) * 100; f = sh * px / 10000 if sh > 0 else 0.0
            if x > b: x = b
            cur = (i, t, x, f)
        if cur:
            i, en, x, f = cur
            eq[t - a] = cap * (1 + f * (p.Cf[t, i] / entry_mark_den(p, mode, "w4", en, i) - 1))
        else:
            eq[t - a] = cap
    if cur:
        i, en, x, f = cur
        r = exec_ratio(p, mode, "w4", en, b, i, dg)
        eq[-1] = cap * (1 + f * (r - cost)); ntr += 1
    dg['ntr'] = ntr
    return eq, dg

def run_panic(p, a, b, cost, mode):
    K = 3; dg = diag0()
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
    eq = np.zeros(b - a + 1); ntr = 0
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = exec_ratio(p, mode, "panic", ent[j], t, i, dg)
                cap[j] *= (1 + r - cost); hold[j] = -1; ntr += 1
        if t < b and t - 1 >= 0 and p.nDN[t - 1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                pool = [i for i in h.panic_picks(p, t - 1) if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                        and i not in {x for x in hold if x >= 0}]
                for j, i in zip(free, pool[:len(free)]): hold[j] = int(i); ent[j] = t; exd[j] = t + 10
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j] * p.Cf[t, hold[j]] / entry_mark_den(p, mode, "panic", ent[j], hold[j])
        eq[t - a] = v.sum()
    dg['ntr'] = ntr
    return eq, dg

def summarize(name, eqs, dates, ret_yrs, ew_w):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = {nm: float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
           for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
    yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)}
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
    roll = {f"{y0}-{y0+1}": float(np.prod(1 + r[(ret_yrs >= y0) & (ret_yrs <= y0 + 1)])) for y0 in range(2021, 2025)}
    print(f"CURVE1124 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
          + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
    return tm

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = P1124(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    # unit check: raw VWAP vs adjusted close
    m = np.isfinite(p.C) & np.isfinite(p.VW) & (p.C > 0)
    ratio = (p.VW / p.C)[m]
    print(f"UNIT1124 V=lots amt=yuan VWAP_raw=amt/(V*100) yuan/share; VWAP_raw/adjClose n={int(m.sum())} "
          f"med={np.median(ratio):.4f} p10={np.percentile(ratio,10):.4f} p90={np.percentile(ratio,90):.4f} "
          f"frac_gt1.10={np.mean(ratio>1.10):.4f} frac_lt0.90={np.mean(ratio<0.90):.4f} "
          f"amt_missing_days_last3=" + ",".join(f"{p.days[t]}:{int((np.isfinite(p.AMT[t])&(p.AMT[t]>0)).sum())}" for t in range(p.T-3, p.T)))
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = h.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1124 base=current mixed (cold close/close, panic close/close, W4 open-buy/close-sell) anchor asserted 2.6656 at 0.5%; "
          "trials=3 pure open/vwap/close, buy+sell SAME convention on SAME transaction days as base (entry day=day after signal, exit day=scheduled/deferred exit), "
          "selection/picks/seeds/holding/limit-up exclusion/limit-down deferral frozen from base, W4 lot f frozen at baseline open; "
          "vwap return=rawVWAP[exit]/rawVWAP[entry]-1 (amt/(V*100), V lots), MTM at adj close rel entry close with vwap diff lumped at exit, missing vwap->close fallback counted; "
          "open missing->close fallback counted; sleeve1/3 monthly rebalance prior close drift net tau*c; panel942ext 12-09..11 isST placeholder/amt missing unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1124 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} yr2026={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")
    store = {}   # (mode,cost) -> dict legs, combo eqs
    for mode in MODES:
        for cost in COSTS:
            legs = {}; ntr0 = {}; diags = {}
            for leg in ("cold", "w4", "panic"):
                seeds = range(30) if leg in ("cold", "w4") else [0]
                eqs = []; dgs = []
                for sd in seeds:
                    if leg == "cold": eq, dg = run_cold(p, a, b, cost, sd, mode)
                    elif leg == "w4": eq, dg = run_w4(p, a, b, cost, sd, by, mode)
                    else: eq, dg = run_panic(p, a, b, cost, mode)
                    eqs.append(eq); dgs.append(dg)
                    if sd == 0: ntr0[leg] = dg['ntr']
                legs[leg] = np.array(eqs); diags[leg] = dgs
                tm, t10, t90 = stats(legs[leg][:, -1])
                print(f"LEG1124 mode={mode} {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                      f"mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
            eqs_net = []; turns_all = []
            for sd in range(30):
                lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                               legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                               legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
                eq, turns, _ = combine(lr, dates, "eq", cost)
                eqs_net.append(eq); turns_all += turns
            eqs_net = np.array(eqs_net)
            store[(mode, cost)] = (legs, eqs_net)
            print(f"COMBO1124 mode={mode} eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} "
                  f"p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} "
                  f"turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
            summarize(f"mode={mode} eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"):
                summarize(f"mode={mode} {leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
            if cost == 0.005:
                for leg in ("cold", "w4", "panic"):
                    dgs = diags[leg]
                    print(f"DIAG1124 mode={mode} {leg} cost=0.500% seed_trades={sum(d['ntr'] for d in dgs)} nseeds={len(dgs)} "
                          f"vwap_fallback={sum(d['vwap_fallback'] for d in dgs)} open_fallback_sides={sum(d['open_fallback'] for d in dgs)} "
                          f"vwap_div_gt05={sum(d['vwap_div05'] for d in dgs)} vwap_div_gt10={sum(d['vwap_div10'] for d in dgs)} "
                          f"div_log_med={np.median([x for d in dgs for x in d['divs']]) if any(d['divs'] for d in dgs) else 0:.4f} "
                          f"div_log_sum_per_seed_med={np.median([sum(d['divs']) for d in dgs]) if any(d['divs'] for d in dgs) else 0:.4f} "
                          f"div_neg05={sum(1 for d in dgs for x in d['divs'] if x<-0.05)} div_pos05={sum(1 for d in dgs for x in d['divs'] if x>0.05)}")
    # ratios vs base, per-seed paired
    for mode in ("open", "vwap", "close"):
        for cost in COSTS:
            legs_b, combo_b = store[("base", cost)]; legs_m, combo_m = store[(mode, cost)]
            rc = combo_m[:, -1] / combo_b[:, -1]
            parts = []
            for leg in ("cold", "w4"):
                r = legs_m[leg][:, -1] / legs_b[leg][:, -1]
                parts.append(f"{leg}_ratio_med={np.median(r):.4f}")
            parts.append(f"panic_ratio={legs_m['panic'][0,-1]/legs_b['panic'][0,-1]:.4f}")
            print(f"RATIO1124 mode={mode} cost={cost:.3%} combo_ratio_med={np.median(rc):.4f} combo_ratio_p10={np.percentile(rc,10):.4f} "
                  f"combo_ratio_p90={np.percentile(rc,90):.4f} seeds_above_base={int((rc>1).sum())}/30 " + " ".join(parts))
    # asserts: base anchor + identities
    exp_combo = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    for cost, exp in exp_combo.items():
        got = float(np.median(store[("base", cost)][1][:, -1]))
        assert abs(got - exp) < 5e-5, (cost, got, exp)
    legs_b, _ = store[("base", 0.005)]
    for leg, exp in (("cold", 1.9978), ("w4", 3.4146), ("panic", 2.2082)):
        got = float(np.median(legs_b[leg][:, -1])); assert abs(got - exp) < 5e-5, (leg, got)
    legs_c, _ = store[("close", 0.005)]
    assert np.max(np.abs(legs_c["cold"][:, -1] - legs_b["cold"][:, -1])) < 1e-12
    assert abs(legs_c["panic"][0, -1] - legs_b["panic"][0, -1]) < 1e-12
    print(f"ASSERT1124 base combo term_med 0.25/0.5/1% = "
          + "/".join(f"{np.median(store[('base',c)][1][:,-1]):.4f}" for c in COSTS)
          + f" expected 3.3397/2.6656/1.6991; base legs0.5 cold={np.median(legs_b['cold'][:,-1]):.4f} w4={np.median(legs_b['w4'][:,-1]):.4f} panic={legs_b['panic'][0,-1]:.4f}; "
          f"close-mode cold/panic terminals identical to base (maxdiff<1e-12) as constructed")
    print("TRIALS1124 trials=3 pure execution conventions (open/vwap/close, buy+sell same), all reported, 0 search, 0 new strategy parameters; base mixed convention is inherited anchor only; legs/selection inherited 945/949/955 via 981, panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE1124 Dec2026 to 2026-12-11, 12-09..11 isST placeholder False/amount missing unverified (vwap fallback there, counted); "
          "raw VWAP ratio misses dividend/split inside holding period (divergence counted, unverified); open/vwap fills assumed even if intraday sealed limit (limit handling frozen from base, per task), auction queue/fill unverified; "
          "vwap daily MTM lump-at-exit approximation (terminal exact under convention, MDD/weekly t approximate); W4 lot f frozen at baseline open; "
          "delisted final-crash completeness unverified; dividend adjustment in adj prices unverified; slippage beyond fixed cost unverified; "
          "combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1124")

if __name__ == "__main__":
    main()
