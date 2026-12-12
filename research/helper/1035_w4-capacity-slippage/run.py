#!/usr/bin/env python3
"""1035 W4 main-line capital capacity + slippage tiers; descriptive grid, no selection.
Engine imported from ~/workspace/helper981/run.py (945/949/955 frozen legs, zero new
strategy parameters): cold_A 8 slots hold10 lag1 close (gate t-1); W4 prev-day
limit-up, no limit-up t-2, rp60<=0.5, open/prev-close in [0.96,0.97] buy at open,
sell next close (limit-down defer), single ticket, seed pick among same-day signals,
baseline f = 100-share lot fraction of 10000 yuan; panic LD>=50, 3 slots hold10.
Sleeve 1/3 monthly rebalance prior close, drift, net tau*c (949) for P2 table only.
Panel 942 ext 2021-01-04..2026-12-11 (12-09..11 isST placeholder False,
amount/turnover NaN, unverified). 30 seeds, costs 0.25/0.5/1% for P2.

1035 adds ONLY two descriptive grids, every cell reported, none selected:
(1) Slippage tiers 0.3/0.5/1.0% ADDED to the 0.5% baseline roundtrip cost
    (total cost 0.8/1.0/1.5%). Approximation declared: slippage is folded into
    the fixed per-trade cost term f*(r-cost); real slippage unverified, and
    auction-open fill slippage in the narrow [0.96,0.97] band especially
    unverified (no auction/minute fill data in panel).
(2) Capacity: single-ticket capital tiers 1/10/100/1000 wan yuan, buy amount
    capped at 1/2/5% of entry-day amount AMT (yuan, bs_aligned panel), excess
    stays idle cash (f_eff shrinks, ticket still occupied, same seed picks).
    Two declared sizing conventions, both reported:
      fixed  : ticket nominal = initial tier C0; shares =
               floor(min(C0, pct*AMT)/(px*100))*100; f_eff = shares*px/C0.
               C0=1wan uncapped reproduces baseline f exactly (asserted).
               Constraint does NOT tighten as equity compounds -> optimistic
               upper bound on capacity.
      equity : equity at entry = C0*cap (cap unitless, starts 1, compounds);
               shares = floor(min(equity, pct*AMT)/(px*100))*100;
               f_eff = shares*px/equity. Position grows with equity, so the
               AMT cap binds progressively harder -> realistic compounding
               convention. 1wan uncapped differs from baseline only by lot
               rounding on grown equity.
    AMT missing/non-positive on entry day (incl. 2026-12-09..11 NaN):
    capacity unverifiable -> f_eff=0 (no buy, ticket occupied, as engine f=0),
    counted and reported. Entry-day AMT is full-day amount, known only after
    close: sizing uses it ex post, so this is an ex-post capacity bound, NOT
    executable at 09:25 auction (full-day AMT unknown then; unverified).
    Sell side uncapped (exit-day amount constraint not modelled, unverified).
    Capacity runs at 0.5% cost, no extra slippage; capacity x slippage
    interaction not run (real large-capital outcome likely worse, unverified).
run_w4_cap below is a COPY of helper981 run_w4 with ONLY the f computation
replaced (marked 1035-MOD); signal, seed pick, entry/exit, deferral, MTM and
cost arithmetic unchanged. Offline, local npz only. Paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def run_w4_cap(p, a, b, cost, seed, by, capital0, amt_pct, mode):
    """COPY of helper981.run_w4; only f computation replaced (1035-MOD).
    amt_pct=None means uncapped. Returns eq, trades; trade tuple extended with
    (buy_yuan, amt_entry, amt_capped_flag, amt_missing_flag)."""
    rng = np.random.default_rng(seed); cap = 1.0; eq = np.ones(b-a+1); trades = []
    cur = None; free_after = -1
    for t in range(a, b+1):
        if cur and t >= cur[2]:
            i, en, x, px, f, capb, buy, amt, capped, miss = cur
            r = p.Cf[x, i]/px - 1; cap *= (1 + f*(r-cost))
            trades.append((en, x, i, float(r), float(capb), float(f), float(px),
                           float(buy), float(amt), int(capped), int(miss)))
            free_after = x; cur = None
        if cur is None and t > free_after and t in by and t < b:
            lst = by[t]; i, op, x = lst[int(rng.choice(len(lst)))]
            px = p.O[t, i]
            # ---- 1035-MOD begin: capacity-constrained lot fraction ----
            amt = float(p.AMT[t, i]); miss = not (np.isfinite(amt) and amt > 0)
            base_yuan = capital0 if mode == 'fixed' else capital0 * cap
            if miss and amt_pct is not None:
                sh = 0; capped = 0
            else:
                limit = base_yuan if amt_pct is None else min(base_yuan, amt_pct * amt)
                capped = int(amt_pct is not None and amt_pct * amt < base_yuan)
                sh = int(limit // (px*100)) * 100
            buy = sh * px
            f = buy / base_yuan if base_yuan > 0 else 0.0
            # ---- 1035-MOD end ----
            if x > b: x = b
            cur = (i, t, x, px, f, cap, buy, amt, capped, int(miss))
        eq[t-a] = cap*(1+cur[4]*(p.Cf[t, cur[0]]/cur[3]-1)) if cur else cap
    if cur:
        i, en, x, px, f, capb, buy, amt, capped, miss = cur
        r = p.Cf[b, i]/px - 1
        trades.append((en, b, i, float(r), float(capb), float(f), float(px),
                       float(buy), float(amt), int(capped), int(miss)))
        eq[-1] = cap*(1+f*(r-cost))
    return eq, trades

def curve_stats(eqs, ret_yrs):
    eqs = np.array(eqs); rets = eqs[:, 1:]/eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1])
    seg1 = float(np.median([np.prod(1+rets[k, ret_yrs <= 2023]) for k in range(len(eqs))]))
    seg2 = float(np.median([np.prod(1+rets[k, ret_yrs >= 2024]) for k in range(len(eqs))]))
    yrs = [float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))]))
           for y in range(2021, 2027)]
    return tm, t10, t90, stats([mdd(e) for e in eqs])[0], seg1, seg2, yrs

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1035 descriptive capacity+slippage grid only, no selection, no pass claim; engine imported helper981 (945/949/955 frozen via 959/964/981), panel 942 ext; slippage 0.3/0.5/1.0% added to 0.5% baseline cost (total 0.8/1.0/1.5%), folded into fixed cost term, real/auction-open slippage unverified; capacity tiers 1/10/100/1000wan, buy<=1/2/5% of entry-day AMT (yuan), excess idle cash, f_eff shrink, ticket occupied, same seed picks; fixed=ticket nominal C0 (1wan uncapped=baseline, optimistic), equity=position scales with compounded equity C0*cap (realistic); AMT missing->f_eff=0 counted; entry-day AMT is ex-post full-day amount, not known at 09:25 auction, unverified as executable sizing; sell side uncapped unverified; capacity at 0.5% cost no extra slippage, interaction not run")
    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1035 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")

    # ---- P2 replication: three legs + combo, costs 0.25/0.5/1% (1005口径) ----
    store = {}
    for cost in COSTS:
        legs = {}; legs_tr = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]; eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = run_panic(p, a, b, cost, sd)
                eqs.append(eq); legs_tr.setdefault(leg, []).append(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = stats(legs[leg][:, -1])
            print(f"LEG1035 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost)
            eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1035 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"):
                summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    w4_base = {c: float(np.median(store[c][0]["w4"][:, -1])) for c in COSTS}
    assert abs(w4_base[0.005] - 3.4146) < 5e-5, w4_base
    assert abs(w4_base[0.0025] - 4.8644) < 5e-5 and abs(w4_base[0.01] - 1.6782) < 5e-5, w4_base
    print(f"ASSERT1035 w4_term_med cost0.25={w4_base[0.0025]:.4f} cost0.5={w4_base[0.005]:.4f} cost1.0={w4_base[0.01]:.4f} expected1005 4.8644/3.4146/1.6782")

    # ---- (1) slippage tiers added to 0.5% baseline ----
    for slip in (0.003, 0.005, 0.01):
        total = 0.005 + slip
        eqs = []; ntr = []
        for sd in range(30):
            eq, tr = run_w4(p, a, b, total, sd, by); eqs.append(eq); ntr.append(len(tr))
        tm, t10, t90, dm, s1, s2, yrs = curve_stats(eqs, ret_yrs)
        print(f"SLIP1035 slip={slip:.3%} base_cost=0.500% total_cost={total:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"ratio_vs_base05={tm/w4_base[0.005]:.4f} mdd_med={dm:.4f} seg21-23={s1:.4f} seg24-26={s2:.4f} "
              + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs))
              + f" ntr_seed0={ntr[0]} ntr_med={float(np.median(ntr)):.1f}")
        if abs(total - 0.01) < 1e-12:
            assert abs(tm - w4_base[0.01]) < 1e-9
            print(f"SLIPCHECK1035 total1.0% equals P2 cost1.0% tier term_med={tm:.4f}")

    # ---- entry AMT distribution: distinct signals + pooled picked (0.5% baseline picks) ----
    sig_amt = []
    for en in sorted(by):
        for (i, op, x) in by[en]:
            sig_amt.append(float(p.AMT[en, i]))
    sig_amt = np.array(sig_amt); sig_ok = sig_amt[np.isfinite(sig_amt) & (sig_amt > 0)]
    print(f"AMT1035 distinct_signals={len(sig_amt)} amt_missing={int(len(sig_amt)-len(sig_ok))} "
          f"amt_yuan_p10={np.percentile(sig_ok,10):.0f} p25={np.percentile(sig_ok,25):.0f} med={np.median(sig_ok):.0f} "
          f"p75={np.percentile(sig_ok,75):.0f} p90={np.percentile(sig_ok,90):.0f} min={sig_ok.min():.0f} max={sig_ok.max():.0f}")
    for tier in (10000, 100000, 1000000, 10000000):
        print(f"AMTSHARE1035 tier_yuan={tier} buy_over_amt_med={np.median(tier/sig_ok):.4f} "
              + " ".join(f"share_gt_{int(pct*100)}pct={float(np.mean(tier/sig_ok > pct)):.4f}" for pct in (0.01, 0.02, 0.05)))

    # ---- (2) capacity grid ----
    base_term = w4_base[0.005]; cap_res = {}
    for mode in ("fixed", "equity"):
        for tier in (10000, 100000, 1000000, 10000000):
            for pct in (None, 0.01, 0.02, 0.05):
                eqs = []; alltr = []
                for sd in range(30):
                    eq, tr = run_w4_cap(p, a, b, 0.005, sd, by, tier, pct, mode)
                    eqs.append(eq); alltr += tr
                tm, t10, t90, dm, s1, s2, yrs = curve_stats(eqs, ret_yrs)
                cap_res[(mode, tier, pct)] = tm
                fs = np.array([t[5] for t in alltr]); buys = np.array([t[7] for t in alltr])
                amts = np.array([t[8] for t in alltr])
                ok = np.isfinite(amts) & (amts > 0)
                print(f"CAP1035 mode={mode} tier_yuan={tier} amt_pct={'none' if pct is None else f'{pct:.0%}'} cost=0.500% "
                      f"term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} ratio_vs_w4base05={tm/base_term:.4f} mdd_med={dm:.4f} "
                      f"seg21-23={s1:.4f} seg24-26={s2:.4f} "
                      + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs))
                      + f" pooled_trades={len(alltr)} capped_share={np.mean([t[9] for t in alltr]):.4f} "
                      f"amt_missing_share={np.mean([t[10] for t in alltr]):.4f} f_eff_med={np.median(fs):.4f} f_eff_mean={np.mean(fs):.4f} "
                      f"idle_mean={1-np.mean(fs):.4f} f0_share={float(np.mean(fs==0)):.4f} "
                      f"buy_yuan_med={np.median(buys):.0f} buy_over_amt_med={np.median(buys[ok]/amts[ok]):.4f}")
                if mode == "fixed" and tier == 10000 and pct is None:
                    assert abs(tm - base_term) < 1e-9, (tm, base_term)
                    print(f"CAPCHECK1035 fixed 1wan uncapped reproduces baseline term_med={tm:.4f}")
    for mode in ("fixed", "equity"):
        for tier in (10000, 100000, 1000000, 10000000):
            unc = cap_res[(mode, tier, None)]
            print(f"CAPRATIO1035 mode={mode} tier_yuan={tier} uncapped_term_med={unc:.4f} "
                  + " ".join(f"cap{int(pct*100)}pct_ratio_vs_same_tier_uncapped={cap_res[(mode,tier,pct)]/unc:.4f}" for pct in (0.01, 0.02, 0.05)))
    print("TRIALS1035 trials=35 new descriptive configs all reported, none selected: slippage 3 (total cost 0.8/1.0/1.5%, 1.0 overlaps P2 tier) + capacity 32 (2 modes x 4 tiers x [uncapped+1/2/5% AMT]); P2 three-leg replication inherited 945/949/955 via 981, 0 new strategy parameters, 0 search, no tier/cap chosen, no pass claim; hist ~15000 param sets selection bias unchanged")
    print("NOTE1035 slippage folded into fixed cost is an approximation: real slippage unverified, auction-open fill in [0.96,0.97] band especially unverified, partial fills/queue unverified; capacity uses ex-post entry-day full AMT (unknown at 09:25), sell side uncapped, AMT missing->f=0, fixed mode optimistic (no compounding tightening), equity mode position compounds with equity; capacity x slippage interaction not run; 2026-12-09..11 isST placeholder/AMT NaN unverified (942); dividend adjustment unverified; delisted final-crash completeness unverified; medians not additive; pseudo-OOS (W4 selected knowing 2021-2026). Paper only, no orders.")
    print("DONE1035")

if __name__ == "__main__":
    main()
