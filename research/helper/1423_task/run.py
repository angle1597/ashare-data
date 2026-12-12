#!/usr/bin/env python3
"""1423 three-leg single-ticket rotation shadow account (RESEARCH ONLY, not paper record).

Engine: ~/workspace/helper981/run.py (Panel helper942 ext, 2021-01-04..2026-12-11).
Trade tuples confirmed from engine source:
  cold  (ent, exit, sym_idx, gross_r, ent_cap)          entry close, exit close, r=P[exit]/P[ent]-1
  panic (ent, exit, sym_idx, gross_r, ent_cap)          entry close, exit close, r=Cf[exit]/Cf[ent]-1
  w4    (ent, exit, sym_idx, gross_r, cap_b, f, px)    entry open px, exit close, r=Cf[exit]/px-1,
                                                        engine net factor 1+f*(r-cost), f=10k lot fraction
Shadow rule (declared before running this item; post-hoc vs leg history, NOT pre-registered):
  chronological scan of the three legs' trade lists (paired seeds cold s + w4 s, panic deterministic);
  at most ONE position at a time; a candidate is accepted only if the account is free at its entry
  moment; occupied -> skipped forever (no queue, NO preemption; preemption variant not run).
  Priority only breaks same-entry-day contention. Main order W4 > panic > cold, reasons:
  W4 holds ~1 day and its open-band entry is perishable that morning (rarest, shortest);
  panic is event-rare (LD>=50 days) with 10d hold; cold signals recur on many gate days
  with 10d hold, hence most replaceable. All 6 permutations x 3 costs = 18 cells reported.
  Timing: exits are at close; cold/panic entries are at close, so a close-entry on the exit day
  is allowed (sell then buy same close); a W4 open-entry on the exit day is NOT (capital busy).
  Within-leg same-day tie-break: original trade-list order (cold/panic slot order as emitted).
  Net per trade = engine convention: cold/panic factor 1+r-cost; w4 factor 1+f*(r-cost).
  Daily MTM shadow NAV built from panel prices (cold P ratio, panic Cf ratio, w4 1+f*(Cf/px-1)),
  cost deducted at exit; idle days flat. MDD/segments/years from this daily curve.
Limits: candidate pool = trades the multi-slot legs actually took (cold 8 slots/panic 3 slots/W4
  1 pick); signals crowded out inside a leg never enter the pool, so this is a trade-list shadow,
  not a signal-level single-ticket strategy. Legs were selected knowing 2021-2026 outcomes
  (pseudo-OOS); rotation itself unregistered -> even a passing cell is NOT a formal candidate
  and never enters paper record. Offline, local npz only. Paper only, no orders."""
import os, itertools, warnings
warnings.filterwarnings('ignore')
import importlib.util
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location("eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
ext = os.path.expanduser("~/workspace/helper942")
p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = p.days[a:b+1]; T = b - a + 1
ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
by = eng.w4_events(p, a, b)
LEGS = ("cold", "w4", "panic")
print(f"WINDOW {dates[0]}..{dates[-1]} ndays={T} w4_signal_days={len(by)}")
print("CONV1423 shadow research-only not-paper; chronological no-preempt no-queue; priority same-entry-day only; "
      "main W4>panic>cold (perishable 1d > rare-event 10d > recurrent 10d); 6perms x 3costs=18 cells x 30 paired seeds; "
      "close-entry allowed on exit day, W4 open-entry not; net cold/panic 1+r-cost, w4 1+f*(r-cost) engine convention; "
      "daily MTM NAV, cost at exit")

def candidates(trades_by_leg):
    """Flatten leg trade lists to candidate dicts; verify gross r against panel."""
    out = []
    for leg in LEGS:
        for seq, tr in enumerate(trades_by_leg[leg]):
            en, x, i, r = tr[0], tr[1], tr[2], tr[3]
            if leg == "cold": r_chk = p.P[x, i] / p.P[en, i] - 1; f, px = 1.0, None
            elif leg == "panic": r_chk = p.Cf[x, i] / p.Cf[en, i] - 1; f, px = 1.0, None
            else: f, px = tr[5], tr[6]; r_chk = p.Cf[x, i] / px - 1
            assert abs(r_chk - r) < 1e-9, (leg, tr, r_chk)
            out.append(dict(leg=leg, en=en, x=x, i=i, r=float(r), f=float(f), px=px, seq=seq))
    return out

def shadow(cands, order, cost):
    rank = {leg: k for k, leg in enumerate(order)}
    cs = sorted(cands, key=lambda c: (c["en"], rank[c["leg"]], c["seq"]))
    eq = np.ones(T); nav = 1.0; cur_exit = -10**9; cursor = -1
    acc = {leg: 0 for leg in LEGS}; skip = {leg: 0 for leg in LEGS}; held_days = 0
    for c in cs:
        free = c["en"] > cur_exit or (c["en"] == cur_exit and c["leg"] in ("cold", "panic"))
        if not free:
            skip[c["leg"]] += 1; continue
        acc[c["leg"]] += 1; en, x, i = c["en"] - a, c["x"] - a, c["i"]
        if cursor + 1 <= en - 1: eq[cursor+1:en] = nav
        for t in range(en, x):
            tt = t + a
            if c["leg"] == "cold": eq[t] = nav * p.P[tt, i] / p.P[c["en"], i]
            elif c["leg"] == "panic": eq[t] = nav * p.Cf[tt, i] / p.Cf[c["en"], i]
            else: eq[t] = nav * (1 + c["f"] * (p.Cf[tt, i] / c["px"] - 1))
        nav = nav * (1 + c["f"] * (c["r"] - cost)) if c["leg"] == "w4" else nav * (1 + c["r"] - cost)
        eq[x] = nav; cursor = x; cur_exit = c["x"]; held_days += x - en + 1
    if cursor + 1 < T: eq[cursor+1:] = nav
    return eq, acc, skip, held_days

def factors(eqs):
    """eqs (S,T) -> dict of per-seed factors: segments, years, rolling 2y."""
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    out = {}
    for nm, m in (("seg21-23", ret_yrs <= 2023), ("seg24-26", ret_yrs >= 2024)):
        out[nm] = np.prod(1 + rets[:, m], axis=1)
    for y in range(2021, 2027):
        out[f"yr{y}"] = np.prod(1 + rets[:, ret_yrs == y], axis=1)
    for y0 in range(2021, 2026):
        out[f"roll{y0}-{y0+1}"] = np.prod(1 + rets[:, (ret_yrs >= y0) & (ret_yrs <= y0+1)], axis=1)
    return out

def weekly_t(eqs, ew):
    def wl(eq):
        return pd.Series(np.log(np.maximum(eq, 1e-12)), index=pd.to_datetime(dates)).resample('W-FRI').last().diff().dropna()
    ew_w = wl(ew); ts, te = [], []
    for eq in eqs:
        lw = wl(eq)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    return float(np.median(ts)), float(np.median(te))

ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
print(f"EW1423 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f}")

# ---- legs + combo per cost (comparison + candidate pools) ----
store = {}
for cost in eng.COSTS:
    leg_eq = {leg: [] for leg in LEGS}; leg_tr = {leg: [] for leg in LEGS}
    for sd in range(30):
        ec, tc = eng.run_cold(p, a, b, cost, sd)
        ew4, tw = eng.run_w4(p, a, b, cost, sd, by)
        ep, tp, _ = eng.run_panic(p, a, b, cost, 0)
        leg_eq["cold"].append(ec); leg_eq["w4"].append(ew4); leg_eq["panic"].append(ep)
        leg_tr["cold"].append(tc); leg_tr["w4"].append(tw); leg_tr["panic"].append(tp)
    leg_eq = {leg: np.array(v) for leg, v in leg_eq.items()}
    combo = []
    for sd in range(30):
        lr = np.array([leg_eq[leg][sd][1:] / leg_eq[leg][sd][:-1] - 1 for leg in ("cold", "w4", "panic")])
        combo.append(eng.combine(lr, dates, "eq", cost)[0])
    combo = np.array(combo); store[cost] = (leg_eq, leg_tr, combo)
    for nm, eqs in [("combo1410", combo)] + [(leg, leg_eq[leg]) for leg in LEGS]:
        tm, t10, t90 = eng.stats(eqs[:, -1]); dm = eng.stats([eng.mdd(e) for e in eqs])[0]
        print(f"REF1423 {nm} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f}")
    if cost == 0.005:
        for nm, eqs in [("combo1410", combo)] + [(leg, leg_eq[leg]) for leg in LEGS]:
            F = factors(eqs)
            print(f"REFSEG1423 {nm} cost=0.500% seg21-23={np.median(F['seg21-23']):.4f} seg24-26={np.median(F['seg24-26']):.4f} "
                  + " ".join(f"yr{y}={np.median(F[f'yr{y}']):.4f}" for y in range(2021, 2027))
                  + " " + " ".join(f"roll{y0}-{y0+1}={np.median(F[f'roll{y0}-{y0+1}']):.4f}" for y0 in range(2021, 2026)))
        ntr = {leg: [len(leg_tr[leg][sd]) for sd in range(30)] for leg in LEGS}
        print("POOL1423 candidates_per_seed_med " + " ".join(f"{leg}={np.median(ntr[leg]):.1f}" for leg in LEGS)
              + f" total_med={np.median([sum(ntr[leg][sd] for leg in LEGS) for sd in range(30)]):.1f}"
              + " seed0 " + " ".join(f"{leg}={ntr[leg][0]}" for leg in LEGS))
# trade identity across costs (selection must not depend on cost tier)
for leg in LEGS:
    for sd in range(30):
        base = [(t[0], t[1], t[2]) for t in store[eng.COSTS[0]][1][leg][sd]]
        for cost in eng.COSTS[1:]:
            assert [(t[0], t[1], t[2]) for t in store[cost][1][leg][sd]] == base, (leg, sd, cost)
print("ASSERT1423 trade lists (entry/exit/sym) identical across 3 cost tiers, all seeds/legs")

# ---- 18 shadow cells ----
MAIN = ("w4", "panic", "cold")
perms = [MAIN] + [q for q in itertools.permutations(LEGS) if q != MAIN]
cands_by_seed = []
for sd in range(30):
    cands_by_seed.append(candidates({leg: store[0.005][1][leg][sd] for leg in LEGS}))
for order in perms:
    tag = ">".join(order) + ("_MAIN" if order == MAIN else "")
    for cost in eng.COSTS:
        eqs, accs, skips, held = [], [], [], []
        for sd in range(30):
            eq, acc, skip, hd = shadow(cands_by_seed[sd], order, cost)
            eqs.append(eq); accs.append(acc); skips.append(skip); held.append(hd)
        eqs = np.array(eqs); F = factors(eqs)
        tm, t10, t90 = eng.stats(eqs[:, -1]); dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs])
        acc_med = {leg: float(np.median([x[leg] for x in accs])) for leg in LEGS}
        skip_med = {leg: float(np.median([x[leg] for x in skips])) for leg in LEGS}
        print(f"SHADOW1423 {tag} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"seg21-23={np.median(F['seg21-23']):.4f} seg24-26={np.median(F['seg24-26']):.4f} "
              + " ".join(f"yr{y}={np.median(F[f'yr{y}']):.4f}" for y in range(2021, 2027))
              + f" acc_med={sum(acc_med.values()):.1f}(cold{acc_med['cold']:.1f}/w4{acc_med['w4']:.1f}/panic{acc_med['panic']:.1f}) "
              f"skip_med={sum(skip_med.values()):.1f}(cold{skip_med['cold']:.1f}/w4{skip_med['w4']:.1f}/panic{skip_med['panic']:.1f}) "
              f"held_days_med={np.median(held):.1f}/{T}")
        if cost == 0.005:
            rolls = [float(np.median(F[f"roll{y0}-{y0+1}"])) for y0 in range(2021, 2026)]
            wt, wte = weekly_t(eqs, ew)
            gate = (tm >= 2.0) and (np.median(F['seg21-23']) > 1) and (np.median(F['seg24-26']) > 1) and all(r > 1 for r in rolls)
            print(f"ROLL1423 {tag} cost=0.500% " + " ".join(f"roll{y0}-{y0+1}={r:.4f}" for y0, r in zip(range(2021, 2026), rolls))
                  + f" weekly_t_self_med={wt:.2f} vsEW_t_med={wte:.2f} gate_term>=2_seg_both>1_roll_all>1={'PASS' if gate else 'FAIL'}"
                  + " (descriptive pseudo-OOS; PASS does not promote, unregistered rotation)")

print("TRIALS1423 cells=18 (6 perms x 3 costs) x 30 seeds; preemption variant NOT run (would be +18 cells); "
      "main order declared in-item before running but post-hoc vs known leg history; permutation choice has ex-post character, all 6 reported")
print("NOTE1423 RESEARCH shadow only, never paper record, even if a cell passes the numeric gate (single-ticket rotation unregistered, "
      "legs pseudo-OOS selected on 2021-2026, candidate pool = multi-slot legs' taken trades only, in-leg crowded-out signals absent, "
      "within-leg same-day pick = list order, W4 net carries 10k-lot fraction f cash drag per engine, 2026-12-09..11 isST placeholder unverified, "
      "delisted final-crash/dividend/slippage-beyond-cost/W4 auction fill unverified). Paper only, no orders.")
print("DONE1423")
