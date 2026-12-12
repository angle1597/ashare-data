#!/usr/bin/env python3
"""1114 three-leg combo capital capacity: per-stock position cap =
frac (5%/10%) x prior-20-trading-day mean amount (bs amt, CNY), over an
initial-AUM grid (capacity grid, declared, not parameter search).
Engine ~/workspace/helper981/run.py (legs 945/949/955 frozen, combo sleeve
1/3 monthly rebalance prior close, drift, net tau*c, 30 paired seeds cold s
+ W4 s + panic deterministic). Panel ~/workspace/helper942 ext to
2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN,
unverified). Window 2021-01-04..2026-12-11.
Method (declared once, approximation): trade selection/dates/gross returns
identical to unlimited run (trades captured with slot id; unlimited
reconstruction asserted == engine equity curves). Per trade, target CNY =
(AUM/3)*slot_cap_units (cold/panic, slot fully invested originally) or
(AUM/3)*cap*f (W4, f=1wan lot fraction inherited); cap CNY =
frac*mean(amt[ent-20:ent]) over finite amt>0 days (strictly prior 20
trading days); fill u=min(1,cap/target); unfilled part stays cash in the
slot; slot evolves cap*=1+u*(r-cost) (W4: 1+f*u*(r-cost)), daily MTM
scaled by u likewise; cost charged on filled part only. AUM = initial
combo capital, leg base AUM/3 growing with leg equity (profits
reinvested); monthly sleeve-rebalance transfers NOT fed back into leg
sizing base (approximation). No selection change, no price-impact
simulation, no exit-side cap, no lot rounding beyond inherited W4 f.
Capacity readout thresholds declared: combo terminal-median retention
vs unlimited same cost >=0.95/0.90/0.80 (descriptive, grid only).
trials=1, zero new strategy parameters. Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
LEGS = ("cold", "w4", "panic")
AUMS = [1e6, 3e6, 5e6, 1e7, 3e7, 5e7, 1e8, 3e8]
FRACS = [0.05, 0.10]

# slot-recording copies of eng.run_cold / eng.run_panic (logic verbatim,
# only trade tuple gains slot j); asserted equal to engine curves below.
def run_cold_slots(p, a, b, cost, seed):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]), j, 0)); hold[j] = -1
        if t < b and p.above[t - 1]:
            cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum()
    for j in range(K):
        if hold[j] >= 0:  # open at b: MTM, no exit cost in engine eq
            trades.append((ent[j], b, hold[j], float(p.P[b, hold[j]] / p.P[ent[j], hold[j]] - 1), float(entcap[j]), j, 1))
    return eq, trades

def run_panic_slots(p, a, b, cost, seed=0):
    rng = np.random.default_rng(seed); K = 3
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i] / p.Cf[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]), j, 0)); hold[j] = -1
        if t < b and t - 1 >= 0 and p.nDN[t - 1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                pool = [i for i in eng.panic_picks(p, t - 1) if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                        and i not in {h for h in hold if h >= 0}]
                for j, i in zip(free, pool[:len(free)]):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.Cf[t, hold[j]] / p.Cf[ent[j], hold[j]]
        eq[t - a] = v.sum()
    for j in range(K):
        if hold[j] >= 0:
            trades.append((ent[j], b, hold[j], float(p.Cf[b, hold[j]] / p.Cf[ent[j], hold[j]] - 1), float(entcap[j]), j, 1))
    return eq, trades

def simulate(p, leg, trades, a, b, amt20p, amt20n, aum, frac, cost, collect=False):
    """Rebuild leg equity from fixed trades with position cap. frac=None
    or aum=None -> unlimited (u=1). Returns eq, fill records."""
    eq = np.zeros(b - a + 1); rec = []
    if leg == "w4":
        slots = [(1.0, sorted(trades))]
    else:
        K = 8 if leg == "cold" else 3
        slots = [(1.0 / K, sorted([t for t in trades if t[5] == j])) for j in range(K)]
    for cap0, trs in slots:
        cap = cap0; cursor = a
        for tr in trs:
            en, x, i, r = tr[0], tr[1], tr[2], tr[3]
            assert en >= cursor, (leg, en, cursor)
            if en > cursor: eq[cursor - a:en - a] += cap
            f = tr[5] if leg == "w4" else 1.0
            amt20 = amt20p[en, i]
            if aum is None or f == 0:
                u = 1.0; target = np.nan; capcny = np.inf
            else:
                target = (aum / 3.0) * cap * f
                capcny = frac * amt20 if np.isfinite(amt20) else 0.0
                u = min(1.0, capcny / target) if target > 0 else 0.0
            if collect:
                rec.append((u, target, capcny, amt20, amt20n[en, i], f))
            if x > en:
                if leg == "cold": ratio = p.P[en:x, i] / p.P[en, i]
                elif leg == "panic": ratio = p.Cf[en:x, i] / p.Cf[en, i]
                else: ratio = p.Cf[en:x, i] / tr[6]
                eq[en - a:x - a] += cap * (1 + f * u * (ratio - 1))
            open_end = (leg != 'w4' and len(tr) > 6 and tr[6] == 1)
            cap = cap * (1 + f * u * (r if open_end else r - cost)); cursor = x
        if cursor <= b: eq[cursor - a:] += cap
    return eq, rec

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1114 legs=945/949/955 frozen via 981; eq sleeve1/3 monthly rebalance prior close drift net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False, amt NaN unverified); capacity: target=(AUM/3)*slot_units (W4 x f), cap=frac*prior20d mean amt (finite>0, strictly prior), u=min(1,cap/target), unfilled cash in slot, cap*=1+u*(r-cost) (W4 f*u), cost on filled only; AUM initial, leg base AUM/3 grows with leg eq, rebalance transfers not in sizing base; selection/dates/gross r fixed, no impact model, no exit cap; grid AUM=1/3/5/10/30/50/100/300M CNY x frac=5/10% declared capacity grid not search")
    # ---- amount field verification ----
    for dt in ("2021-01-04", "2024-06-03", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"):
        t = p.di[dt]; amt = p.AMT[t]
        m = np.isfinite(amt) & (amt > 0) & np.isfinite(p.C[t]) & (p.V[t] > 0)
        ratio = np.median(amt[m] / (p.C[t][m] * p.V[t][m])) if m.any() else float('nan')
        print(f"AMT1114 {dt} amt_finite_pos={int(m.sum())}/{p.N} amt_med_cny={np.nanmedian(amt) if np.isfinite(amt).any() else float('nan'):.0f} ratio_amt_over_CxV_med={ratio:.2f} (V in hands => ratio~100 if amt in CNY)")
    # prior-20d mean amount (strictly before entry day)
    ok = np.isfinite(p.AMT) & (p.AMT > 0)
    cs = np.vstack([np.zeros((1, p.N)), np.cumsum(np.where(ok, p.AMT, 0.0), axis=0)])
    cn = np.vstack([np.zeros((1, p.N)), np.cumsum(ok.astype(float), axis=0)])
    amt20p = np.full_like(p.AMT, np.nan); amt20n = np.zeros_like(p.AMT)
    lo = np.maximum(np.arange(p.T) - 20, 0)
    ssum = cs[np.arange(p.T)] - cs[lo]; scnt = cn[np.arange(p.T)] - cn[lo]
    amt20n = scnt; amt20p = np.where(scnt > 0, ssum / np.maximum(scnt, 1), np.nan)

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1114 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")

    # ---- capture trades once (selection cost-independent; slot copies) ----
    trades = {}; eng_eq05 = {}
    for leg in LEGS:
        seeds = range(30) if leg in ("cold", "w4") else [0]
        trades[leg] = []; eng_eq05[leg] = []
        for sd in seeds:
            if leg == "cold": eq, tr = run_cold_slots(p, a, b, 0.005, sd)
            elif leg == "panic": eq, tr = run_panic_slots(p, a, b, 0.005, sd)
            else: eq, tr = eng.run_w4(p, a, b, 0.005, sd, by)
            trades[leg].append(tr); eng_eq05[leg].append(eq)
        eng_eq05[leg] = np.array(eng_eq05[leg])
        ntr = [len(t) for t in trades[leg]]
        a20 = np.array([amt20p[t[0], t[2]] for sd in range(len(trades[leg])) for t in trades[leg][sd]])
        n20 = np.array([amt20n[t[0], t[2]] for sd in range(len(trades[leg])) for t in trades[leg][sd]])
        print(f"TRADES1114 {leg} nseeds={len(ntr)} ntr_seed0={ntr[0]} ntr_med={np.median(ntr):.0f} amt20prior_med_cny={np.nanmedian(a20):.0f} amt20prior_p10={np.nanpercentile(a20,10):.0f} amt20prior_p90={np.nanpercentile(a20,90):.0f} amt20_nan={int(np.isnan(a20).sum())} amt20_days_lt20_share={float((n20<20).mean()):.4f} amt20_days_min={n20.min():.0f}")
    # slot copies == engine (seed0 cold/panic), reconstruction unlimited == engine (all seeds, 0.5%)
    eq_c0, _ = eng.run_cold(p, a, b, 0.005, 0)
    assert np.max(np.abs(eq_c0 - eng_eq05["cold"][0])) < 1e-12
    eq_p0, _, _ = eng.run_panic(p, a, b, 0.005, 0)
    assert np.max(np.abs(eq_p0 - eng_eq05["panic"][0])) < 1e-12
    for leg in LEGS:
        for sd in range(len(trades[leg])):
            eqr, _ = simulate(p, leg, trades[leg][sd], a, b, amt20p, amt20n, None, None, 0.005)
            assert np.max(np.abs(eqr - eng_eq05[leg][sd])) < 1e-9, (leg, sd)
    print("ASSERT1114 slot-copy cold/panic seed0 == engine curves; unlimited reconstruction from fixed trades == engine equity all legs/seeds at 0.5% (maxdiff<1e-9)")

    # ---- unlimited P2 reconciliation, 3 cost tiers ----
    expected = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    unlim_term = {}
    for cost in eng.COSTS:
        legs = {}
        for leg in LEGS:
            eqs = np.array([simulate(p, leg, trades[leg][sd], a, b, amt20p, amt20n, None, None, cost)[0]
                            for sd in range(len(trades[leg]))])
            legs[leg] = eqs
            tm, t10, t90 = eng.stats(eqs[:, -1])
            print(f"LEG1114 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in eqs])[0]:.4f}")
        eqs_net = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:] / legs["cold"][sd][:-1] - 1,
                           legs["w4"][sd][1:] / legs["w4"][sd][:-1] - 1,
                           legs["panic"][0][1:] / legs["panic"][0][:-1] - 1])
            eqs_net.append(eng.combine(lr, dates, "eq", cost)[0])
        eqs_net = np.array(eqs_net); unlim_term[cost] = float(np.median(eqs_net[:, -1]))
        assert abs(unlim_term[cost] - expected[cost]) < 5e-5, (cost, unlim_term[cost])
        dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs_net])
        print(f"COMBO1114 unlim eq3net cost={cost:.3%} term_med={unlim_term[cost]:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in LEGS: eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1114 unlimited combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981/1106 P2 (4dp)")

    # ---- random control, 0.5% unlimited (engine rand variants) ----
    rlegs = {}
    for leg in LEGS:
        eqs = []
        for sd in range(30):
            if leg == "cold": eq, _ = eng.run_cold(p, a, b, 0.005, sd, rand=True)
            elif leg == "w4": eq, _ = eng.run_w4(p, a, b, 0.005, sd, by, rand=True)
            else: eq, _, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True)
            eqs.append(eq)
        rlegs[leg] = np.array(eqs)
        tm, t10, t90 = eng.stats(rlegs[leg][:, -1])
        print(f"RAND1114 {leg} cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={eng.stats([eng.mdd(e) for e in rlegs[leg]])[0]:.4f}")
    reqs = []
    for sd in range(30):
        lr = np.array([rlegs[leg][sd][1:] / rlegs[leg][sd][:-1] - 1 for leg in LEGS])
        reqs.append(eng.combine(lr, dates, "eq", 0.005)[0])
    reqs = np.array(reqs)
    print(f"RAND1114 combo cost=0.500% term_med={np.median(reqs[:,-1]):.4f} p10={np.percentile(reqs[:,-1],10):.4f} p90={np.percentile(reqs[:,-1],90):.4f} mdd_med={eng.stats([eng.mdd(e) for e in reqs])[0]:.4f}")
    eng.summarize("randcombo cost=0.500%", reqs, dates, ret_yrs, ew_w)
    # combo vs random weekly diff t (paired seeds, unlimited 0.5%)
    legs05 = {leg: np.array([simulate(p, leg, trades[leg][sd], a, b, amt20p, amt20n, None, None, 0.005)[0]
                             for sd in range(len(trades[leg]))]) for leg in LEGS}
    ceqs = []
    for sd in range(30):
        lr = np.array([legs05["cold"][sd][1:] / legs05["cold"][sd][:-1] - 1,
                       legs05["w4"][sd][1:] / legs05["w4"][sd][:-1] - 1,
                       legs05["panic"][0][1:] / legs05["panic"][0][:-1] - 1])
        ceqs.append(eng.combine(lr, dates, "eq", 0.005)[0])
    ceqs = np.array(ceqs); ts = []
    for sd in range(30):
        df = pd.concat([eng.weekly_log(ceqs[sd], dates), eng.weekly_log(reqs[sd], dates)], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        ts.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    print(f"RAND1114 combo_vs_rand_weekly_diff_t_med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f}")

    # ---- capacity grid ----
    cap_results = {}  # (frac,aum,cost) -> combo term med
    for frac in FRACS:
        for aum in AUMS:
            for cost in eng.COSTS:
                legs = {}; fills = {}
                for leg in LEGS:
                    eqs = []; rec_all = []
                    for sd in range(len(trades[leg])):
                        eq, rec = simulate(p, leg, trades[leg][sd], a, b, amt20p, amt20n,
                                           aum, frac, cost, collect=(cost == 0.005))
                        eqs.append(eq); rec_all += rec
                    legs[leg] = np.array(eqs); fills[leg] = rec_all
                eqs_net = []
                for sd in range(30):
                    lr = np.array([legs["cold"][sd][1:] / legs["cold"][sd][:-1] - 1,
                                   legs["w4"][sd][1:] / legs["w4"][sd][:-1] - 1,
                                   legs["panic"][0][1:] / legs["panic"][0][:-1] - 1])
                    eqs_net.append(eng.combine(lr, dates, "eq", cost)[0])
                eqs_net = np.array(eqs_net)
                tm = float(np.median(eqs_net[:, -1])); cap_results[(frac, aum, cost)] = tm
                leg_tm = " ".join(f"{leg}_term_med={np.median(legs[leg][:,-1]):.4f}" for leg in LEGS)
                print(f"CAP1114 frac={frac:.2f} aum_cny={aum:.0f} cost={cost:.3%} combo_term_med={tm:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={eng.stats([eng.mdd(e) for e in eqs_net])[0]:.4f} retention_vs_unlim={tm/unlim_term[cost]:.4f} {leg_tm}")
                if cost == 0.005:
                    eng.summarize(f"cap frac={frac:.2f} aum={aum:.0f} cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
                    for leg in LEGS:
                        rec = [r for r in fills[leg] if r[5] > 0]
                        u = np.array([r[0] for r in rec]); tg = np.array([r[1] for r in rec])
                        cp = np.array([r[2] for r in rec]); a20 = np.array([r[3] for r in rec])
                        print(f"FILL1114 frac={frac:.2f} aum_cny={aum:.0f} {leg} ntrades_pooled={len(rec)} capped_share={float((u<0.999).mean()):.4f} u_med={np.median(u):.4f} u_mean={u.mean():.4f} u_p10={np.percentile(u,10):.4f} target_med_cny={np.median(tg):.0f} cap_med_cny={np.median(cp):.0f} amt20prior_med_cny={np.nanmedian(a20):.0f}")
    for frac in FRACS:
        for thr in (0.95, 0.90, 0.80):
            ok_aums = [aum for aum in AUMS if cap_results[(frac, aum, 0.005)] / unlim_term[0.005] >= thr]
            print(f"CAPACITY1114 frac={frac:.2f} cost=0.500% retention>={thr:.2f} largest_grid_aum_cny={max(ok_aums) if ok_aums else 0:.0f} retentions=" +
                  "/".join(f"{aum/1e6:.0f}M:{cap_results[(frac,aum,0.005)]/unlim_term[0.005]:.4f}" for aum in AUMS))
    print("TRIALS1114 trials=1; capacity grid (8 AUM x 2 frac x 3 cost) declared, 0 strategy parameters searched, selection fixed from unlimited run; legs/rebalance inherited 945/949/955 via 981, panel 942 ext")
    print("NOTE1114 approximation: fixed selection/dates/gross returns, no price impact, no exit-side cap, unfilled cash idle in slot, cost on filled part only, leg sizing base AUM/3 growing with leg equity without rebalance transfers, W4 f (1wan lot) inherited so W4 target share <1 for high-price names, amt20 prior-20d finite-day mean (12-09..11 amt NaN unverified, entries then use <20 finite days, share reported); retention thresholds descriptive grid readouts not tradable capacity guarantee; pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1114")

if __name__ == "__main__":
    main()
