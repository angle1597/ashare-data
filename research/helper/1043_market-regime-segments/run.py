#!/usr/bin/env python3
"""1043 market-regime segments: bull/bear/range performance of three legs + combo + EW.
Descriptive only, trials=1, no timing rule, no pass claim.
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen legs,
zero new leg parameters): cold_A 8 slots hold10 lag1 close (gate t-1 EW>MA20);
W4 prev-day LU, no LU t-2, rp60<=0.5, open/prevclose in [0.96,0.97] buy open,
sell next close (LD defer), single ticket 1wan lot; panic LD>=50, 3 slots hold10
t+1 close. Sleeve 1/3 monthly rebalance prior close, drift, net tau*c (949).
Panel 942 ext 2021-01-04..2026-12-11 (12-09..11 isST placeholder False,
amount/turnover NaN, unverified). 30 paired seeds, panic deterministic, costs
0.25/0.5/1%, main 0.5%.
REGIME DEFINITION DECLARED A PRIORI, FIXED, NOT SEARCHED (one definition only):
EW index = cumprod(1+p.mret) over full panel from 2020-09-28 (main-board EW daily
mean return, engine definition); MA20/MA60 = rolling means of EW level.
For a return day t: LAG1 label (primary, uses only data through t-1 close):
  bull  if lvl[t-1]>MA60[t-1] and MA20[t-1]>MA60[t-1]
  bear  if lvl[t-1]<MA60[t-1] and MA20[t-1]<MA60[t-1]
  range otherwise (incl. equality / disagreement).
SAMEDAY label (descriptive only, contemporaneous, NOT tradable): same rule at t.
No threshold/window variants tried. Per regime x series: ndays/share, factor=
prod(1+daily ret) over regime days (median 30 seeds), ann=factor^(252/ndays)-1,
daily mean/winrate(r>0)/winrate_nonzero/nonzero share/ann vol (median per seed),
log contribution=log(regime factor), log share vs total log (per seed median).
Product of 3 regime factors == terminal factor per seed (asserted).
Offline, local npz only. Paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
REGIMES = ("bull", "bear", "range")
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def regime_labels(lvl, ma20, ma60, idx):
    """idx: global panel indices at which to evaluate the rule -> array of labels."""
    out = []
    for t in idx:
        if not (np.isfinite(ma60[t]) and np.isfinite(ma20[t])):
            out.append("range"); continue
        if lvl[t] > ma60[t] and ma20[t] > ma60[t]: out.append("bull")
        elif lvl[t] < ma60[t] and ma20[t] < ma60[t]: out.append("bear")
        else: out.append("range")
    return np.array(out)

def regime_stats(name, eqs, labels):
    """eqs (S,T) -> per regime dict of per-seed arrays; prints one line per regime."""
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    total_log = np.log(eqs[:, -1])
    res = {}
    for rg in REGIMES:
        m = labels == rg; n = int(m.sum()); r = rets[:, m]
        fac = np.prod(1 + r, axis=1); lg = np.log(fac)
        ann = fac ** (252.0 / n) - 1
        dmean = r.mean(axis=1); win = (r > 0).mean(axis=1)
        nz = (r != 0).mean(axis=1)
        winnz = np.array([ (r[k][r[k] != 0] > 0).mean() if (r[k] != 0).any() else np.nan for k in range(len(r))])
        vol = r.std(axis=1, ddof=1) * np.sqrt(252)
        share = lg / total_log
        res[rg] = dict(n=n, fac=fac, lg=lg)
        print(f"REG1043 {name} {rg} ndays={n} share={n/len(labels):.4f} factor_med={np.median(fac):.4f} "
              f"factor_p10={np.percentile(fac,10):.4f} factor_p90={np.percentile(fac,90):.4f} "
              f"ann_med={np.median(ann):.4f} log_med={np.median(lg):.4f} logshare_med={np.median(share):.4f} "
              f"daily_mean_med={np.median(dmean):.6f} win_med={np.median(win):.4f} win_nonzero_med={np.nanmedian(winnz):.4f} "
              f"nonzero_med={np.median(nz):.4f} annvol_med={np.median(vol):.4f}")
    prod = res["bull"]["fac"] * res["bear"]["fac"] * res["range"]["fac"]
    assert np.max(np.abs(prod - eqs[:, -1])) < 1e-9, name
    print(f"REGPROD1043 {name} prod3regimes_med={np.median(prod):.4f} terminal_med={np.median(eqs[:,-1]):.4f} "
          f"logsum_med={np.median(sum(res[r]['lg'] for r in REGIMES)):.4f} total_log_med={np.median(total_log):.4f}")
    return res

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} nret={len(ret_dates)} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1043 regime declared a priori, ONE definition, thresholds fixed not searched: EW lvl=cumprod(1+mret) full panel from 2020-09-28, MA20/MA60 rolling; bull lvl>MA60 & MA20>MA60, bear lvl<MA60 & MA20<MA60, else range; LAG1 label at t-1 close (primary, info available before return day t), SAMEDAY label at t close (descriptive/contemporaneous only, not tradable); factor=prod(1+daily ret) over regime return-days, ann=factor^(252/ndays)-1, win=r>0 share, logshare=log(regime factor)/log(terminal) per seed; descriptive only, no timing rule, no pass claim")
    # EW index over full panel (for MA warm-up) and window curve
    lvl_full = np.cumprod(1 + p.mret)
    ma20 = pd.Series(lvl_full).rolling(20).mean().values
    ma60 = pd.Series(lvl_full).rolling(60).mean().values
    assert np.isfinite(ma60[a]) and np.isfinite(ma20[a]), "MA60 not ready at window start"
    print(f"EWIDX1043 panel_start={p.days[0]} ma60_ready_from={p.days[int(np.argmax(np.isfinite(ma60)))]} lvl_at_{dates[0]}={lvl_full[a]:.4f} ma20={ma20[a]:.4f} ma60={ma60[a]:.4f}")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1043 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    # labels aligned to return days: return day global index a+1..b
    ret_global = np.arange(a+1, b+1)
    lab_lag = regime_labels(lvl_full, ma20, ma60, ret_global - 1)
    lab_same = regime_labels(lvl_full, ma20, ma60, ret_global)
    for nm, lab in (("lag1", lab_lag), ("sameday", lab_same)):
        cnts = {rg: int((lab == rg).sum()) for rg in REGIMES}
        trans = int((lab[1:] != lab[:-1]).sum())
        # spell lengths
        spells = {rg: [] for rg in REGIMES}; cur, ln = lab[0], 1
        for x in lab[1:]:
            if x == cur: ln += 1
            else: spells[cur].append(ln); cur, ln = x, 1
        spells[cur].append(ln)
        print(f"LABELS1043 {nm} " + " ".join(f"{rg}={cnts[rg]}({cnts[rg]/len(lab):.4f})" for rg in REGIMES)
              + f" transitions={trans} spells=" + ",".join(f"{rg}:{len(spells[rg])}spells_mean{np.mean(spells[rg]):.1f}d_max{max(spells[rg])}d" for rg in REGIMES))
        for y in range(2021, 2027):
            m = ret_yrs == y
            print(f"LABELYEAR1043 {nm} {y} ndays={int(m.sum())} " + " ".join(f"{rg}={int((lab[m]==rg).sum())}" for rg in REGIMES))
    agree = float((lab_lag == lab_same).mean())
    print(f"LABELAGREE1043 lag1_vs_sameday_agree={agree:.4f} ndiff={int((lab_lag!=lab_same).sum())}")
    store = {}
    for cost in COSTS:
        legs = {}; ntr0 = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]; eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = run_panic(p, a, b, cost, sd)
                eqs.append(eq)
                if sd == 0: ntr0[leg] = len(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = stats(legs[leg][:, -1])
            print(f"LEG1043 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net)
        print(f"COMBO1043 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    # baseline reconciliation (task-given)
    legs, eqs_net = store[0.005]
    base = dict(combo=float(np.median(eqs_net[:, -1])), cold=float(np.median(legs["cold"][:, -1])),
                w4=float(np.median(legs["w4"][:, -1])), panic=float(legs["panic"][0, -1]), ew=float(ew[-1]))
    exp = dict(combo=2.6656, cold=1.9978, w4=3.4146, panic=2.2082, ew=1.3572)
    for k in exp: assert abs(base[k] - exp[k]) < 5e-5, (k, base[k], exp[k])
    print("ASSERT1043 baseline cost=0.500% " + " ".join(f"{k}={base[k]:.4f}(exp{exp[k]:.4f})" for k in exp) + " all match 4dp")
    series = {"combo": eqs_net, "cold": legs["cold"], "w4": legs["w4"],
              "panic": legs["panic"], "ew": ew[None, :]}
    print("=== LAG1 label (primary, t-1 info), cost=0.500% ===")
    lag_res = {nm: regime_stats(f"lag1 {nm}", eqs, lab_lag) for nm, eqs in series.items()}
    print("=== SAMEDAY label (descriptive contemporaneous), cost=0.500% ===")
    same_res = {nm: regime_stats(f"sameday {nm}", eqs, lab_same) for nm, eqs in series.items()}
    # excess vs EW within regime (log diff, median per seed; EW deterministic)
    for nm, res in (("lag1", lag_res), ("sameday", same_res)):
        for sname in ("combo", "cold", "w4", "panic"):
            parts = []
            for rg in REGIMES:
                d = res[sname][rg]["lg"] - res["ew"][rg]["lg"][0]
                parts.append(f"{rg}_logexcess_med={np.median(d):.4f}")
            print(f"EXCESS1043 {nm} {sname}_vs_ew " + " ".join(parts))
    # cost tiers: lag1 regime factor medians only
    for cost in COSTS:
        legs_c, combo_c = store[cost]
        for sname, eqs in (("combo", combo_c), ("cold", legs_c["cold"]), ("w4", legs_c["w4"]), ("panic", legs_c["panic"])):
            rets = eqs[:, 1:] / eqs[:, :-1] - 1
            parts = []
            for rg in REGIMES:
                fac = np.prod(1 + rets[:, lab_lag == rg], axis=1)
                parts.append(f"{rg}_factor_med={np.median(fac):.4f}")
            print(f"TIER1043 lag1 cost={cost:.3%} {sname} " + " ".join(parts))
    # regime-conditional exposure proxies: share of days leg actually moving (nonzero) already in REG lines;
    # panic trigger days by lag1 regime of trigger day+1 return label
    trig = np.where(p.nDN[a:b] >= 50)[0]  # trigger day offset in window; entry return days start next day
    lab_of_trig = []
    for t in trig:
        # return-day index of t+1 (entry day) in ret array = t (ret_dates[t]=dates[t+1])
        if t < len(lab_lag): lab_of_trig.append(lab_lag[t])
    from collections import Counter
    print(f"PANICTRIG1043 n_triggers={len(trig)} by_lag1_regime_of_entry_day={dict(Counter(lab_of_trig))}")
    print("TRIALS1043 trials=1; ONE regime definition declared a priori (EW lvl vs MA60 & MA20 vs MA60, fixed, no window/threshold search, no variants), lag1+sameday are the same definition at two timings, descriptive segmentation only, no timing rule, no pass claim; legs/rebalance inherited 945/949/955 via 981, panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE1043 lag1 label uses t-1 close info only (no lookahead in label) but legs were selected knowing full-sample outcomes, so regime split is in-sample description, not OOS evidence; sameday label is contemporaneous with the return (mechanically flatters bull/bear separation for EW itself), descriptive only; cold leg gate already uses EW>MA20 at t-1 so its regime pattern is partly mechanical; regime factor annualization assumes regime days compound back-to-back (not a tradable calendar return, gaps/costs of switching not counted); medians across seeds not additive across legs; 2026-12-09..11 isST placeholder False/amount NaN unverified (942); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c convention unverified; three sleeves conflict single-stock decision, research only. Paper only, no orders.")
    print("DONE1043")

if __name__ == "__main__":
    main()
