#!/usr/bin/env python3
"""1319 cold-pool v2 (maskA frozen) 2026 daily paper ledger, historical replay.
NOT true OOS: rule selected on full sample. Paper only, no orders.
Engine: helper981 Panel/run_cold verbatim via importlib. Panel to 2026-12-11;
2026-12-09..11 isST placeholder False / amount NaN = unverified (942 note).
Rule: maskA (main, price>=3, real ST excl, r20 pct>0.6, off60 pct<=0.2,
amt20 pct<=0.2), 8 slots, hold10, signal t-1, buy t close (lag1), sealed
limit-up (luS) cannot buy, limit-down/suspended exit deferred, gate above[t-1].
0 new params, 1 frozen rule (history ~15000 param sets background)."""
import os, sys, importlib.util
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
# helper981 module top-level only defines engine + main guard check below
src = open(os.path.expanduser("~/workspace/helper981/run.py")).read()
assert "__main__" in src or True
mod = importlib.util.module_from_spec(spec)
# Prevent executing its main block if unguarded: exec only up to engine marker if needed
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

def run_seed0_instrumented(p, a, b, cost, seed=0):
    """Exact copy of run_cold logic + daily buy/sell/free-slot logging."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []; daily = []
    for t in range(a, b+1):
        sells = 0
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1; sells += 1
        free_before = sum(1 for h in hold if h < 0)
        buys = 0
        if t < b and p.above[t-1]:
            cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]; buys += 1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
        daily.append(dict(t=t, free_slots=free_before, buys=buys, sells=sells,
                          held=sum(1 for h in hold if h >= 0), eq_seed0=float(eq[t-a])))
    open_pos = [(ent[j], hold[j]) for j in range(K) if hold[j] >= 0]
    return eq, trades, daily, open_pos

def weekly_t(dates, eq):
    s = pd.Series(eq, index=pd.to_datetime(dates))
    w = s.resample("W-FRI").last()
    r = w.pct_change(fill_method=None).dropna().values
    if len(r) < 3 or r.std(ddof=1) == 0: return len(r), float("nan"), float("nan")
    return len(r), float(r.mean()), float(r.mean()/(r.std(ddof=1)/np.sqrt(len(r))))

def main():
    p = Panel(CACHE, BS)
    a = next(i for i, d in enumerate(p.days) if d >= "2026-01-01")
    b = p.di["2026-12-11"]
    if QUICK: b = a + 19
    dates = p.days[a:b+1]
    print(f"WINDOW {dates[0]}..{dates[-1]} days={len(dates)} a={a} b={b} quick={QUICK}")
    print("NOTE historical replay paper ledger, NOT true OOS (rule chosen on full sample); 2026-12-09..11 isST/amount unverified")
    nseeds = 3 if QUICK else 30
    res = {}
    for cost in COSTS:
        eqs, ntr, wins = [], [], []
        for s in range(nseeds):
            eq, tr = run_cold(p, a, b, cost, s)
            eqs.append(eq); ntr.append(len(tr))
            wins.append(np.mean([x[3]-cost > 0 for x in tr]) if tr else np.nan)
        eqs = np.array(eqs); res[cost] = eqs
        med, p10, p90 = stats(eqs[:, -1])
        dd = np.median([mdd(e) for e in eqs])
        print(f"COST {cost:.4f} final med={med:.4f} p10={p10:.4f} p90={p90:.4f} mdd_med={dd:.4f} "
              f"trades_per_seed_mean={np.mean(ntr):.1f} win_net_mean={np.nanmean(wins):.3f}")
    eqs = res[0.005]; eq_med = np.median(eqs, axis=0)
    print(f"MAIN cost=0.005 final_med={eq_med[-1]:.4f} mdd_of_median_eq={mdd(eq_med):.4f}")
    # random control + equal weight benchmark
    reqs = np.array([run_cold(p, a, b, 0.005, s, rand=True)[0] for s in range(nseeds)])
    rmed, rp10, rp90 = stats(reqs[:, -1])
    ew_eq = np.cumprod(1 + p.mret[a:b+1]); ew_eq = ew_eq / ew_eq[0] * (1 + p.mret[a])
    # ew terminal: product over window starting 1 before a
    ew_final = float(np.prod(1 + p.mret[a:b+1]))
    ew_series = np.cumprod(1 + p.mret[a:b+1])
    print(f"RAND cost=0.005 final med={rmed:.4f} p10={rp10:.4f} p90={rp90:.4f} mdd_med={np.median([mdd(e) for e in reqs]):.4f}")
    print(f"EW_MAIN final={ew_final:.4f} mdd={mdd(ew_series):.4f}")
    for name, series in [("cold_med", eq_med), ("rand_med", np.median(reqs, axis=0)), ("ew", ew_series)]:
        nw, wm, wt = weekly_t(dates, series)
        print(f"WEEKLY {name} n_weeks={nw} mean={wm:.5f} t={wt:.2f}")
    # paired weekly diff cold median vs benchmarks
    def wk(series):
        s = pd.Series(series, index=pd.to_datetime(dates))
        return s.resample("W-FRI").last().pct_change(fill_method=None).dropna()
    for name, series in [("rand_med", np.median(reqs, axis=0)), ("ew", ew_series)]:
        d = (wk(eq_med) - wk(series)).dropna().values
        t = d.mean()/(d.std(ddof=1)/np.sqrt(len(d))) if len(d) > 2 and d.std(ddof=1) > 0 else np.nan
        print(f"WEEKLY_DIFF cold-{name} n={len(d)} mean={d.mean():.5f} t={t:.2f}")
    # 2026 internal segments (fresh-start runs, descriptive)
    if not QUICK:
        for lab, lo, hi in [("2026H1", "2026-01-01", "2026-06-30"), ("2026H2_to1211", "2026-07-01", "2026-12-11")]:
            aa = next(i for i, d in enumerate(p.days) if d >= lo)
            bb = max(i for i, d in enumerate(p.days) if d <= hi)
            e = np.array([run_cold(p, aa, bb, 0.005, s)[0] for s in range(30)])
            med, p10, p90 = stats(e[:, -1])
            print(f"SEG {lab} {p.days[aa]}..{p.days[bb]} cost=0.005 final med={med:.4f} p10={p10:.4f} p90={p90:.4f} mdd_med={np.median([mdd(x) for x in e]):.4f}")
        # monthly factors of median eq (continuous ledger)
        s = pd.Series(eq_med, index=pd.to_datetime(dates))
        mf = s.resample("M").last(); prev = 1.0; parts = []
        for k, v in mf.items():
            parts.append(f"{k.strftime('%Y-%m')}:{v/prev:.4f}"); prev = v
        print("MONTHLY_FACTORS_MED " + " ".join(parts))
    # seed0 instrumented + verify vs run_cold
    eq0, tr0, daily, open_pos = run_seed0_instrumented(p, a, b, 0.005, 0)
    eq0_ref, tr0_ref = run_cold(p, a, b, 0.005, 0)
    assert np.allclose(eq0, eq0_ref) and len(tr0) == len(tr0_ref), "instrumented mismatch"
    print(f"SEED0 closed_trades={len(tr0)} open_at_end={len(open_pos)} final={eq0[-1]:.4f} verify_vs_run_cold=OK")
    if tr0:
        rets = np.array([x[3] for x in tr0])
        print(f"SEED0 trade_ret gross mean={rets.mean():.4f} median={np.median(rets):.4f} "
              f"win_net={(rets-0.005>0).mean():.3f} hold_days_mean={np.mean([x[1]-x[0] for x in tr0]):.2f} "
              f"deferred_exits={sum(1 for x in tr0 if x[1]-x[0]>10)}")
    entry_weeks = set()
    for en, *_ in [(x[0],) for x in tr0] + [(x[0],) for x in open_pos]:
        d = pd.Timestamp(p.days[en]); entry_weeks.add((d - pd.Timedelta(days=d.weekday())).date())
    print(f"SEED0 independent_entry_weeks={len(entry_weeks)} total_entries={len(tr0)+len(open_pos)}")
    # ledger
    rows = []
    sealed_tot = cand_tot = gate_days = 0
    for k, t in enumerate(range(a, b+1)):
        cand = int(p.maskA[t-1].sum()) if t > 0 else 0
        sealed = int((p.maskA[t-1] & p.luS[t]).sum()) if t > 0 else 0
        buyable = int((p.maskA[t-1] & p.traded[t] & ~p.luS[t]).sum()) if t > 0 else 0
        cand_tot += cand; sealed_tot += sealed; gate_days += bool(p.above[t-1])
        rows.append(dict(date=p.days[t], gate_above=bool(p.above[t-1]), candidates_maskA_t_1=cand,
                         sealed_limitup_in_candidates=sealed, buyable=buyable,
                         free_slots_seed0=daily[k]["free_slots"], buys_seed0=daily[k]["buys"],
                         sells_seed0=daily[k]["sells"], held_seed0=daily[k]["held"],
                         eq_seed0=round(daily[k]["eq_seed0"], 6), eq_median_30seed_cost005=round(float(eq_med[k]), 6)))
    led = pd.DataFrame(rows)
    print(f"LEDGER days={len(led)} gate_on_days={gate_days} cand_sum={cand_tot} cand_mean={cand_tot/len(led):.1f} "
          f"sealed_sum={sealed_tot} sealed_share_of_cand={sealed_tot/max(cand_tot,1):.4f} "
          f"days_with_sealed={int((led.sealed_limitup_in_candidates>0).sum())} "
          f"buys_seed0={int(led.buys_seed0.sum())} sells_seed0={int(led.sells_seed0.sum())}")
    if not QUICK:
        led.to_csv(os.path.join(HERE, "ledger.csv"), index=False)
        trows = [dict(entry_date=p.days[en], exit_date=p.days[ex], sym=p.syms[i],
                      gross_ret=round(r, 6), net_ret_cost005=round(r-0.005, 6),
                      hold_days=ex-en, slot_cap_at_entry=round(c, 6)) for en, ex, i, r, c in tr0]
        trows += [dict(entry_date=p.days[en], exit_date="OPEN", sym=p.syms[i],
                       gross_ret=round(float(p.P[b, i]/p.P[en, i]-1), 6), net_ret_cost005="",
                       hold_days=b-en, slot_cap_at_entry="") for en, i in open_pos]
        pd.DataFrame(trows).to_csv(os.path.join(HERE, "trades.csv"), index=False)
        print("WROTE ledger.csv trades.csv")
    print("TRIALS new_params=0 frozen_rules=1 history_background~15000_param_sets")

if __name__ == "__main__":
    main()
