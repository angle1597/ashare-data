#!/usr/bin/env python3
"""1045 turnover + cost sensitivity / breakeven; descriptive only, trials=1.
Engine imported from ~/workspace/helper981/run.py (945/949/955 frozen legs,
zero new parameters): cold_A 8 slots hold10 lag1 close (gate t-1); W4 prev-day
limit-up, no limit-up t-2, rp60<=0.5, open/prev-close in [0.96,0.97] buy open,
sell next close (limit-down defer), single ticket, 1wan 100-share lot fraction f;
panic LD>=50, 3 slots hold10 t+1 close. Sleeve 1/3 monthly rebalance prior
close, drift, net tau*c (949). Panel 942 ext to 2026-12-11 (12-09..11 isST
placeholder False, amount/turnover NaN, unverified). Window 2021-01-04..2026-12-11.

Cost c in this engine is a ROUNDTRIP cost charged once per closed trade on
entry notional: cold/panic cap *= (1+r-c) on slot capital; W4 cap *= (1+f*(r-c))
on invested fraction f; combo rebalance deducts tau*c (tau=one-way turnover).
So tier '1%' = 1% roundtrip, roughly 0.5% per side, not 1% per side.

Turnover definitions (declared, main tier c=0.5%; trade identities/dates are
cost-invariant in this engine, notionals/NAV are not):
- buy_notional: cold/panic slot capital at entry (entcap); W4 capb*f.
- sell_notional: pre-cost exit value entcap*(1+r) (cold/panic), capb*f*(1+r) (W4).
  Terminal forced exits at window end are counted as sells (engine closes all).
- avgNAV = mean of daily MTM equity over the window (leg units, start=1).
- annual turnover (double-sided) = (buy+sell) / avgNAV / years,
  years = ndays/252 trading years; one-sided = double/2; buy-only and sell-only
  also printed. Calendar-year variant printed for reference only.
- aux NAV-relative turnover = sum(notional / NAV at trade) / years
  (buy: entcap/eq_entry cold/panic, f for W4; sell: sell/(eq_exit+cost_notional)
  cold/panic, f*(1+r)/(1+f*r) W4). This is the quantity that maps to cost drag:
  annual drag ~= c * buy-side NAV-relative turnover.
- combo internal turnover: leg trade notionals scaled into combo units by
  sleeve factor k_i(t) = sleeve_value/leg_eq, reset at each monthly rebalance
  (sleeve = post-rebalance-cost combo val/3 at prior close; k=1/3 before first
  rebalance), entry uses k at entry date, exit uses k at exit date; plus
  rebalance turnover one-way tau*val_pre (double = 2*tau*val_pre).
  Combo avgNAV = mean combo equity. Combo trades/yr = internal leg trades
  (median seed) + rebalances, reported separately.
- holding days = exit index - entry index in trading days.

Cost sensitivity: predeclared grid c = 0/0.25/0.5/0.75/1/1.5% roundtrip,
median terminal across 30 paired seeds (panic deterministic). Breakeven c for
terminal=1 and terminal=2 by log-linear interpolation of median terminal vs c
between bracketing grid points; if outside grid, log-linear extrapolation from
the two nearest grid points, flagged EXTRAP_UNVERIFIED. No parameter search,
no selection on the grid. Offline, local npz only. Paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
GRID = [0.0, 0.0025, 0.005, 0.0075, 0.01, 0.015]
MAIN = 0.005
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def leg_notionals(leg, tr, eq, a, cost):
    """Return buy, sell, buy_rel, sell_rel, hold_days for one trade."""
    en, x, i, r = tr[0], tr[1], tr[2], tr[3]
    if leg in ("cold", "panic"):
        entcap = tr[4]
        buy = entcap; sell = entcap*(1+r)
        buy_rel = entcap/eq[en-a]
        sell_rel = sell/(eq[x-a] + entcap*cost)  # eq[x] is post-cost; add cost back
    else:
        capb, f = tr[4], tr[5]
        buy = capb*f; sell = capb*f*(1+r)
        buy_rel = f
        sell_rel = f*(1+r)/(1+f*r) if (1+f*r) != 0 else 0.0
    return buy, sell, buy_rel, sell_rel, x-en

def breakeven(costs, terms, target):
    """Log-linear interp of median terminal vs cost. Returns (c, kind, bracket)."""
    lt = np.log(np.array(terms, float)); y = np.log(target)
    for k in range(len(costs)-1):
        if (lt[k]-y)*(lt[k+1]-y) <= 0 and lt[k] != lt[k+1]:
            c = costs[k] + (y-lt[k])*(costs[k+1]-costs[k])/(lt[k+1]-lt[k])
            return float(c), "interp", (costs[k], costs[k+1])
    # outside grid: extrapolate from two nearest points
    if lt[0] < y:  # even at lowest cost below target (not expected here)
        k = 0
    else:
        k = len(costs)-2
    c = costs[k] + (y-lt[k])*(costs[k+1]-costs[k])/(lt[k+1]-lt[k])
    return float(c), "EXTRAP_UNVERIFIED", (costs[k], costs[k+1])

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_dates = dates[1:]; ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    ndays = b-a+1; years_tr = ndays/252.0
    cal_years = (pd.Timestamp(dates[-1])-pd.Timestamp(dates[0])).days/365.25
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={ndays} years_trading252={years_tr:.4f} years_calendar={cal_years:.4f} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1045 descriptive turnover+cost-sensitivity only, trials=1, 0 new params, grid predeclared 0/0.25/0.5/0.75/1/1.5% roundtrip (c charged once per closed trade on entry notional; combo rebalance tau*c), no selection on grid; turnover main tier 0.5%: double-sided=(buy+sell)/avgNAV/years_trading252, one-sided=double/2, buy/sell-only printed, avgNAV=mean daily MTM equity, sell=pre-cost exit value, terminal forced exits counted; aux NAV-relative=sum(notional/NAV_at_trade)/years; combo internal notionals scaled by sleeve factor k reset monthly + rebalance 2*tau*val_pre double-sided; breakeven=log-linear interp of median terminal vs c, outside grid=EXTRAP_UNVERIFIED; engine 981 (945/949/955 frozen), panel 942 ext (12-09..11 isST placeholder unverified)")
    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1045 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")

    store = {}   # cost -> dict legs eqs, combo eqs, trades, turns+vals
    for cost in GRID:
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
            print(f"LEG1045 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost)
            eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net)
        tm, t10, t90 = stats(eqs_net[:, -1])
        print(f"COMBO1045 eq3net cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        store[cost] = dict(legs=legs, combo=eqs_net, tr=legs_tr)
    # P2 support lines at 0.5% (summarize prints seg/yearly/weekly/roll)
    legs = store[MAIN]["legs"]; eqs_net = store[MAIN]["combo"]
    summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
    for leg in ("cold", "w4", "panic"):
        summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    # baseline reconciliation (task-given 0.5% terminals)
    base = {"combo": float(np.median(eqs_net[:, -1])),
            "cold": float(np.median(legs["cold"][:, -1])),
            "w4": float(np.median(legs["w4"][:, -1])),
            "panic": float(legs["panic"][0, -1])}
    exp = {"combo": 2.6656, "cold": 1.9978, "w4": 3.4146, "panic": 2.2082}
    for k in exp:
        assert abs(base[k]-exp[k]) < 5e-5, (k, base[k], exp[k])
    print("ASSERT1045 baseline0.5% " + " ".join(f"{k}={base[k]:.4f}/exp{exp[k]:.4f}" for k in exp) + " all match 4dp")

    # ---- turnover at main tier ----
    tr_main = store[MAIN]["tr"]
    leg_turn = {}
    for leg in ("cold", "w4", "panic"):
        nseeds = 30 if leg in ("cold", "w4") else 1
        rows = []
        for sd in range(nseeds):
            eq = legs[leg][sd]; trs = tr_main[leg][sd]
            buys = sells = buy_rel = sell_rel = 0.0; holds = []
            for tr in trs:
                bu, se, br, sr, hd = leg_notionals(leg, tr, eq, a, MAIN)
                buys += bu; sells += se; buy_rel += br; sell_rel += sr; holds.append(hd)
            avg = float(np.mean(eq))
            rows.append(dict(n=len(trs), avg=avg,
                dbl=(buys+sells)/avg/years_tr, one=(buys+sells)/2/avg/years_tr,
                buyonly=buys/avg/years_tr, sellonly=sells/avg/years_tr,
                dbl_cal=(buys+sells)/avg/cal_years,
                buy_rel_yr=buy_rel/years_tr, sell_rel_yr=sell_rel/years_tr,
                dbl_rel_yr=(buy_rel+sell_rel)/years_tr,
                hold_mean=float(np.mean(holds)), hold_med=float(np.median(holds)),
                hold_p90=float(np.percentile(holds, 90)), hold_max=float(np.max(holds)),
                n_per_yr=len(trs)/years_tr))
        leg_turn[leg] = rows
        def med(k): return float(np.median([r[k] for r in rows]))
        def pctl(k, q): return float(np.percentile([r[k] for r in rows], q))
        print(f"TURN1045 {leg} cost=0.500% nseeds={nseeds} trades_med={med('n'):.1f} trades_p10={pctl('n',10):.1f} trades_p90={pctl('n',90):.1f} trades_per_yr_med={med('n_per_yr'):.2f} "
              f"avgNAV_med={med('avg'):.4f} turn_double_med={med('dbl'):.4f} turn_double_p10={pctl('dbl',10):.4f} turn_double_p90={pctl('dbl',90):.4f} "
              f"turn_oneway_med={med('one'):.4f} turn_buyonly_med={med('buyonly'):.4f} turn_sellonly_med={med('sellonly'):.4f} turn_double_calyr_med={med('dbl_cal'):.4f} "
              f"navrel_buy_per_yr_med={med('buy_rel_yr'):.4f} navrel_sell_per_yr_med={med('sell_rel_yr'):.4f} navrel_double_per_yr_med={med('dbl_rel_yr'):.4f} "
              f"hold_mean_med={med('hold_mean'):.2f} hold_med_med={med('hold_med'):.1f} hold_p90_med={med('hold_p90'):.1f} hold_max_med={med('hold_max'):.0f} "
              f"implied_drag_at_0.5pct_med={0.005*med('buy_rel_yr'):.4f}")
    # combo turnover: internal scaled + rebalance, per seed
    months = [d[:7] for d in dates]
    rebal_idx = [t for t in range(len(dates)-1) if months[t+1] != months[t]]  # eq index of prior close
    combo_rows = []
    for sd in range(30):
        lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                       legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                       legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
        # replicate combine eq-mode to get val_pre and tau per rebalance
        R = lr.T; w = np.array([1/3, 1/3, 1/3]); val = 1.0
        rebal_double = 0.0; taus = []
        kfac = {leg: np.full(len(dates), 1/3) for leg in ("cold", "w4", "panic")}
        # k before first rebalance: sleeve (1/3)/leg_eq[0]=1/3 (leg_eq[0]=1)
        cur_k = {leg: 1/3 for leg in kfac}
        ri = 0
        for t in range(len(R)):
            if months[t+1] != months[t]:
                target = np.array([1/3, 1/3, 1/3])
                tau = float(np.abs(target-w).sum()/2); taus.append(tau)
                rebal_double += 2*tau*val
                val_post = val*(1-tau*MAIN); w = target
                for li, leg in enumerate(("cold", "w4", "panic")):
                    cur_k[leg] = (val_post/3)/legs[leg][sd if leg != "panic" else 0][t]
                val = val_post
            for leg in kfac: kfac[leg][t] = cur_k[leg]
            r = float(w @ R[t]); val *= (1+r); w = w*(1+R[t])/(1+r)
        for leg in kfac: kfac[leg][-1] = cur_k[leg]
        assert abs(val - eqs_net[sd, -1]) < 1e-9
        int_buy = int_sell = 0.0; n_int = 0; holds_all = []
        for leg in ("cold", "w4", "panic"):
            trs = tr_main[leg][sd if leg != "panic" else 0]
            eq_leg = legs[leg][sd if leg != "panic" else 0]
            for tr in trs:
                bu, se, br, sr, hd = leg_notionals(leg, tr, eq_leg, a, MAIN)
                int_buy += bu*kfac[leg][tr[0]-a]; int_sell += se*kfac[leg][tr[1]-a]
                n_int += 1; holds_all.append(hd)
        avg = float(np.mean(eqs_net[sd]))
        combo_rows.append(dict(n_int=n_int, n_rebal=len(taus), tau_mean=float(np.mean(taus)),
            avg=avg, int_dbl=(int_buy+int_sell)/avg/years_tr,
            rebal_dbl=rebal_double/avg/years_tr,
            tot_dbl=(int_buy+int_sell+rebal_double)/avg/years_tr,
            tot_one=(int_buy+int_sell+rebal_double)/2/avg/years_tr,
            buyonly=int_buy/avg/years_tr, sellonly=int_sell/avg/years_tr,
            hold_mean=float(np.mean(holds_all))))
    def cmed(k): return float(np.median([r[k] for r in combo_rows]))
    def cpctl(k, q): return float(np.percentile([r[k] for r in combo_rows], q))
    print(f"TURN1045 combo cost=0.500% nseeds=30 internal_trades_med={cmed('n_int'):.1f} internal_trades_per_yr_med={cmed('n_int')/years_tr:.2f} rebal_per_seed={combo_rows[0]['n_rebal']} rebal_per_yr={combo_rows[0]['n_rebal']/years_tr:.2f} tau_mean_med={cmed('tau_mean'):.4f} "
          f"avgNAV_med={cmed('avg'):.4f} turn_internal_double_med={cmed('int_dbl'):.4f} turn_rebal_double_med={cmed('rebal_dbl'):.4f} "
          f"turn_total_double_med={cmed('tot_dbl'):.4f} turn_total_double_p10={cpctl('tot_dbl',10):.4f} turn_total_double_p90={cpctl('tot_dbl',90):.4f} "
          f"turn_total_oneway_med={cmed('tot_one'):.4f} turn_buyonly_med={cmed('buyonly'):.4f} turn_sellonly_med={cmed('sellonly'):.4f} hold_mean_alltrades_med={cmed('hold_mean'):.2f}")

    # ---- cost sensitivity + breakeven ----
    series = {}
    for name in ("combo", "cold", "w4", "panic"):
        terms = []
        for cost in GRID:
            if name == "combo": v = store[cost]["combo"][:, -1]
            else: v = store[cost]["legs"][name][:, -1]
            terms.append(float(np.median(v)))
        series[name] = terms
        print(f"SENS1045 {name} " + " ".join(f"c{cost:.3%}={t:.4f}" for cost, t in zip(GRID, terms))
              + f" ratio_0.25_to_0.5={terms[1]/terms[2]:.4f} ratio_1_to_0.5={terms[4]/terms[2]:.4f} ratio_1.5_to_0={terms[5]/terms[0]:.4f}")
    for name in ("combo", "cold", "w4", "panic"):
        for target in (1.0, 2.0):
            c, kind, br = breakeven(GRID, series[name], target)
            print(f"BREAKEVEN1045 {name} target={target:.0f} c_star={c:.4%} c_star_decimal={c:.6f} kind={kind} bracket={br[0]:.3%}..{br[1]:.3%} "
                  f"term_at_bracket={series[name][GRID.index(br[0])]:.4f}..{series[name][GRID.index(br[1])]:.4f}")
    # sanity: drag identity check, log terminal drop 0->0.5% vs c*buy_rel*years (approx)
    for leg in ("cold", "w4", "panic"):
        rows = leg_turn[leg]; br = float(np.median([r['buy_rel_yr'] for r in rows]))
        drop = float(np.log(series[leg][0]/series[leg][2]))
        print(f"DRAGCHK1045 {leg} log_drop_0_to_0.5pct={drop:.4f} approx_c_x_buyrel_x_years={0.005*br*years_tr:.4f} ratio={drop/(0.005*br*years_tr):.4f}")
    print("TRIALS1045 trials=1; descriptive turnover + predeclared 6-tier cost sensitivity + breakeven interpolation only, 0 new parameters, 0 search, 0 selection on grid; legs/rebalance inherited 945/949/955 via 981, panel 942 ext; historical ~15000 param sets selection bias unchanged")
    print("NOTE1045 c is roundtrip on entry notional (not per side); turnover avgNAV denominator includes NAV growth so it understates early-window turnover vs initial NAV, aux NAV-relative turnover is the cost-drag-relevant quantity; sell notional pre-cost, terminal forced exits counted as sells; combo internal scaling k reset monthly is bookkeeping approximation of sleeve resizing, rebalance double=2*tau*val_pre; breakeven outside 0..1.5% grid is log-linear extrapolation UNVERIFIED, median-curve breakeven is not per-seed breakeven; Dec2026 partial to 12-11, 2026-12-09..11 isST placeholder False/amount NaN unverified (942); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed c unverified; W4 auction-band fill unverified; pseudo-OOS (legs selected knowing 2021-2026 outcomes); combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders, no pass claim.")
    print("DONE1045")

if __name__ == "__main__":
    main()
