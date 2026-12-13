#!/usr/bin/env python3
"""1428 skip attribution under 1423 main order W4>panic>cold ONLY (RESEARCH, not paper).

Reuses 1423 candidate generation + chronological single-ticket occupancy verbatim
(engine ~/workspace/helper981/run.py, panel ~/workspace/helper942 ext,
2021-01-04..2026-12-11, 30 paired seeds cold s + w4 s, panic deterministic).
No permutation rescan, no parameter tuning: 1 order x 3 costs for reproduction,
attribution at main cost 0.5% (0.25/1% only as mean-shift sensitivity).
Each skipped candidate is registered with its blocker (occupying accepted trade):
blocker leg, reason (same-entry-day contention / mid-hold arrival / exit-day
W4 open blocked), remaining block days. Ex-post net per candidate = engine
convention cold/panic r-cost, w4 f*(r-cost) (f=10k-lot fraction, cash drag).
EX-POST DESCRIPTIVE ONLY: skipped trades overlapped each other and the blocker;
their net means/sums are NOT a tradable portfolio return and cannot be added
to the shadow NAV. Candidate pool = multi-slot legs' taken trades only;
in-leg crowded-out signals absent (1423 limit). Random control: same shadow
main order over engine rand=True legs (seeds 10000+s), descriptive control only.
Offline local npz. Paper only, no orders."""
import os, warnings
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
LEGS = ("cold", "w4", "panic"); MAIN = ("w4", "panic", "cold"); COST = 0.005
print(f"WINDOW {dates[0]}..{dates[-1]} ndays={T} w4_signal_days={len(by)}")
print("CONV1428 main-order-only W4>panic>cold; chronological no-preempt no-queue; priority same-entry-day only; "
      "close-entry allowed on exit day, W4 open-entry not; ex-post net cold/panic r-cost, w4 f*(r-cost); "
      "attribution cost=0.500%; skipped net = EX-POST descriptive, overlapping, NOT tradable, NOT additive to NAV")

def candidates(trades_by_leg):
    out = []
    for leg in LEGS:
        for seq, tr in enumerate(trades_by_leg[leg]):
            en, x, i, r = tr[0], tr[1], tr[2], tr[3]
            if leg == "cold": r_chk = p.P[x, i] / p.P[en, i] - 1; f, px = 1.0, None
            elif leg == "panic": r_chk = p.Cf[x, i] / p.Cf[en, i] - 1; f, px = 1.0, None
            else: f, px = tr[5], tr[6]; r_chk = p.Cf[x, i] / px - 1
            assert abs(r_chk - r) < 1e-9, (leg, tr, r_chk)
            out.append(dict(leg=leg, en=en, x=x, i=i, r=float(r), f=float(f), px=px, seq=seq,
                            yr=int(dates[en-a][:4])))
    return out

def net(c, cost=COST):
    return c["f"] * (c["r"] - cost) if c["leg"] == "w4" else c["r"] - cost

def shadow(cands, cost):
    """1423 occupancy verbatim + blocker registry. Returns eq, accepted, skipped."""
    rank = {leg: k for k, leg in enumerate(MAIN)}
    cs = sorted(cands, key=lambda c: (c["en"], rank[c["leg"]], c["seq"]))
    eq = np.ones(T); nav = 1.0; cursor = -1; blocker = None
    acc, skip = [], []
    for c in cs:
        cur_exit = blocker["x"] if blocker else -10**9
        free = c["en"] > cur_exit or (c["en"] == cur_exit and c["leg"] in ("cold", "panic"))
        if not free:
            s = dict(c); s["blocker_leg"] = blocker["leg"]; s["blocker_en"] = blocker["en"]
            s["blocker_x"] = blocker["x"]; s["remain"] = blocker["x"] - c["en"]
            s["reason"] = ("same_day_contention" if blocker["en"] == c["en"]
                           else "exit_day_open_blocked" if c["en"] == blocker["x"] else "midhold_arrival")
            skip.append(s); continue
        acc.append(c); en, x, i = c["en"] - a, c["x"] - a, c["i"]
        if cursor + 1 <= en - 1: eq[cursor+1:en] = nav
        for t in range(en, x):
            tt = t + a
            if c["leg"] == "cold": eq[t] = nav * p.P[tt, i] / p.P[c["en"], i]
            elif c["leg"] == "panic": eq[t] = nav * p.Cf[tt, i] / p.Cf[c["en"], i]
            else: eq[t] = nav * (1 + c["f"] * (p.Cf[tt, i] / c["px"] - 1))
        nav = nav * (1 + net(c, cost)); eq[x] = nav; cursor = x; blocker = c
    if cursor + 1 < T: eq[cursor+1:] = nav
    return eq, acc, skip

def factors(eqs):
    rets = eqs[:, 1:] / eqs[:, :-1] - 1; out = {}
    for nm, m in (("seg21-23", ret_yrs <= 2023), ("seg24-26", ret_yrs >= 2024)):
        out[nm] = np.prod(1 + rets[:, m], axis=1)
    for y in range(2021, 2027): out[f"yr{y}"] = np.prod(1 + rets[:, ret_yrs == y], axis=1)
    for y0 in range(2021, 2026):
        out[f"roll{y0}-{y0+1}"] = np.prod(1 + rets[:, (ret_yrs >= y0) & (ret_yrs <= y0+1)], axis=1)
    return out

def weekly_t(eqs, ref):
    def wl(eq):
        return pd.Series(np.log(np.maximum(eq, 1e-12)), index=pd.to_datetime(dates)).resample('W-FRI').last().diff().dropna()
    rw = wl(ref); ts, te = [], []
    for eq in eqs:
        lw = wl(eq)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, rw], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    return float(np.median(ts)), float(np.median(te)), len(rw)

# ---- candidate pools (cost-independent selection, as asserted in 1423) ----
pools, rand_pools = [], []
for sd in range(30):
    _, tc = eng.run_cold(p, a, b, COST, sd)
    _, tw = eng.run_w4(p, a, b, COST, sd, by)
    _, tp, _ = eng.run_panic(p, a, b, COST, 0)
    pools.append(candidates({"cold": tc, "w4": tw, "panic": tp}))
    _, rc = eng.run_cold(p, a, b, COST, 10000 + sd, rand=True)
    _, rw = eng.run_w4(p, a, b, COST, 10000 + sd, by, rand=True)
    _, rp, _ = eng.run_panic(p, a, b, COST, 10000 + sd, rand=True)
    rand_pools.append(candidates({"cold": rc, "w4": rw, "panic": rp}))

ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
print(f"EW1428 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f}")

# ---- main cell reproduction, 3 costs ----
main_eqs = {}
for cost in eng.COSTS:
    eqs = np.array([shadow(pools[sd], cost)[0] for sd in range(30)])
    main_eqs[cost] = eqs; F = factors(eqs)
    tm, t10, t90 = eng.stats(eqs[:, -1]); dm = eng.stats([eng.mdd(e) for e in eqs])[0]
    print(f"MAIN1428 w4>panic>cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
          f"seg21-23={np.median(F['seg21-23']):.4f} seg24-26={np.median(F['seg24-26']):.4f} "
          + " ".join(f"yr{y}={np.median(F[f'yr{y}']):.4f}" for y in range(2021, 2027)))
F = factors(main_eqs[COST])
rolls = [float(np.median(F[f"roll{y0}-{y0+1}"])) for y0 in range(2021, 2026)]
wt, wte, nweeks = weekly_t(main_eqs[COST], ew)
print("ROLL1428 cost=0.500% " + " ".join(f"roll{y0}-{y0+1}={r:.4f}" for y0, r in zip(range(2021, 2026), rolls))
      + f" weekly_t_self_med={wt:.2f} vsEW_t_med={wte:.2f} n_weeks={nweeks}")
assert abs(np.median(main_eqs[COST][:, -1]) - 1.7665) < 5e-4, "main cell must reproduce 1423"
print("ASSERT1428 main 0.5% term_med reproduces 1423 (1.7665)")

# random control through same shadow
reqs = np.array([shadow(rand_pools[sd], COST)[0] for sd in range(30)])
tm, t10, t90 = eng.stats(reqs[:, -1]); dm = eng.stats([eng.mdd(e) for e in reqs])[0]
# paired weekly diff main vs random (same seed index)
def wl(eq):
    return pd.Series(np.log(np.maximum(eq, 1e-12)), index=pd.to_datetime(dates)).resample('W-FRI').last().diff().dropna()
dts = []
for sd in range(30):
    df = pd.concat([wl(main_eqs[COST][sd]), wl(reqs[sd])], axis=1, join='inner').dropna()
    d = (df.iloc[:, 0] - df.iloc[:, 1]).values
    dts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
print(f"RAND1428 same-shadow rand-legs cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
      f"main_vs_rand_weekly_t_med={np.median(dts):.2f} (descriptive control, seeds 10000+s)")

# ---- attribution at 0.5% ----
ACC, SKIP = [], []
for sd in range(30):
    _, acc, skip = shadow(pools[sd], COST); ACC.append(acc); SKIP.append(skip)

def iso_weeks(rows):
    return len({pd.Timestamp(dates[c["en"]-a]).strftime("%G-%V") for c in rows})
print(f"FUNNEL1428 per-seed median: candidates={np.median([len(pools[s]) for s in range(30)]):.1f} "
      f"accepted={np.median([len(ACC[s]) for s in range(30)]):.1f} skipped={np.median([len(SKIP[s]) for s in range(30)]):.1f} "
      f"acc_entry_weeks={np.median([iso_weeks(ACC[s]) for s in range(30)]):.1f} "
      f"skip_entry_weeks={np.median([iso_weeks(SKIP[s]) for s in range(30)]):.1f} "
      f"held_days={np.median([sum(c['x']-c['en']+1 for c in ACC[s]) for s in range(30)]):.1f}/{T}")

def group(per_seed_rows, key):
    """per-seed group stats -> median across seeds. Returns {key: dict}."""
    keys = sorted({key(c) for rows in per_seed_rows for c in rows}, key=str)
    out = {}
    for k in keys:
        ns, means, meds, wins, sums, gross = [], [], [], [], [], []
        for rows in per_seed_rows:
            v = [net(c) for c in rows if key(c) == k]; g = [c["r"] for c in rows if key(c) == k]
            ns.append(len(v))
            if v:
                means.append(np.mean(v)); meds.append(np.median(v))
                wins.append(np.mean(np.array(v) > 0)); sums.append(np.sum(v)); gross.append(np.mean(g))
        out[k] = dict(n=float(np.median(ns)), mean=float(np.median(means)) if means else np.nan,
                      med=float(np.median(meds)) if meds else np.nan,
                      win=float(np.median(wins)) if wins else np.nan,
                      ssum=float(np.median(sums)) if sums else np.nan,
                      gross=float(np.median(gross)) if gross else np.nan, seeds=len(means))
    return out

def show(tag, g):
    for k, v in g.items():
        print(f"{tag} {k} n_med={v['n']:.1f} exost_net_mean_med={v['mean']:+.4%} net_med={v['med']:+.4%} "
              f"win={v['win']:.3f} arith_sum_med={v['ssum']:+.4f} gross_r_mean_med={v['gross']:+.4%} seeds_with={v['seeds']}/30")

show("SKIP_BY_LEG1428", group(SKIP, lambda c: c["leg"]))
show("ACC_BY_LEG1428", group(ACC, lambda c: c["leg"]))
show("POOL_BY_LEG1428", group([ACC[s] + SKIP[s] for s in range(30)], lambda c: c["leg"]))
show("SKIP_ALL1428", group(SKIP, lambda c: "all"))
show("ACC_ALL1428", group(ACC, lambda c: "all"))
# skip rate by leg
for leg in LEGS:
    rates = [sum(c["leg"] == leg for c in SKIP[s]) / max(1, sum(c["leg"] == leg for c in pools[s])) for s in range(30)]
    print(f"SKIPRATE1428 {leg} rate_med={np.median(rates):.3f}")
show("SKIP_BY_YEAR1428", group(SKIP, lambda c: c["yr"]))
show("ACC_BY_YEAR1428", group(ACC, lambda c: c["yr"]))
show("SKIP_LEG_YEAR1428", group(SKIP, lambda c: f"{c['leg']}_{c['yr']}"))
show("SKIP_BY_BLOCKER1428", group(SKIP, lambda c: c["blocker_leg"]))
show("SKIP_MATRIX1428", group(SKIP, lambda c: f"{c['leg']}_blockedby_{c['blocker_leg']}"))
show("SKIP_BY_REASON1428", group(SKIP, lambda c: c["reason"]))
show("SKIP_REASON_LEG1428", group(SKIP, lambda c: f"{c['reason']}_{c['leg']}"))

# cost sensitivity of skipped mean by leg (mean shift only; occupancy cost-independent)
for cost in eng.COSTS:
    parts = []
    for leg in LEGS:
        ms = [np.mean([net(c, cost) for c in SKIP[s] if c["leg"] == leg]) for s in range(30)]
        parts.append(f"{leg}={np.median(ms):+.4%}")
    print(f"SKIPCOST1428 cost={cost:.3%} skip_net_mean_med " + " ".join(parts))

# occupancy conflict registry: blocker-side
for leg in LEGS:
    held = [sum(c["x"] - c["en"] + 1 for c in ACC[s] if c["leg"] == leg) for s in range(30)]
    caused = [sum(c["blocker_leg"] == leg for c in SKIP[s]) for s in range(30)]
    nacc = [sum(c["leg"] == leg for c in ACC[s]) for s in range(30)]
    per100 = [100 * caused[s] / held[s] if held[s] else np.nan for s in range(30)]
    pertrade = [caused[s] / nacc[s] if nacc[s] else np.nan for s in range(30)]
    dur = [np.median([c["x"] - c["en"] + 1 for c in ACC[s] if c["leg"] == leg]) if nacc[s] else np.nan for s in range(30)]
    print(f"BLOCKER1428 {leg} held_days_med={np.median(held):.1f} share_of_held={np.median(held)/np.median([sum(c['x']-c['en']+1 for c in ACC[s]) for s in range(30)]):.3f} "
          f"skips_caused_med={np.median(caused):.1f} skips_per_blocker_trade_med={np.median(pertrade):.2f} "
          f"skips_per_100_held_days_med={np.median(per100):.2f} hold_dur_med_days={np.median(dur):.1f}")
for leg in LEGS:
    rem = [np.median([c["remain"] for c in SKIP[s] if c["leg"] == leg]) for s in range(30)]
    fmean = [np.mean([c["f"] for c in SKIP[s] if c["leg"] == leg]) for s in range(30)]
    print(f"SKIPDETAIL1428 {leg} remain_block_days_med={np.median(rem):.1f} mean_f={np.median(fmean):.3f}")
# positive/negative split of skipped ex-post net (registry, overlapping)
for leg in LEGS + ("all",):
    pos, neg, npos = [], [], []
    for s in range(30):
        v = np.array([net(c) for c in SKIP[s] if leg == "all" or c["leg"] == leg])
        pos.append(v[v > 0].sum()); neg.append(v[v <= 0].sum()); npos.append((v > 0).sum())
    print(f"SKIPSPLIT1428 {leg} n_pos_med={np.median(npos):.1f} sum_pos_med={np.median(pos):+.4f} sum_neg_med={np.median(neg):+.4f}")
# segment split of skipped
show("SKIP_SEG1428", group(SKIP, lambda c: "2021-23" if c["yr"] <= 2023 else "2024-26"))
show("ACC_SEG1428", group(ACC, lambda c: "2021-23" if c["yr"] <= 2023 else "2024-26"))

print("TRIALS1428 orders=1 (1423 main only, no rescan) x costs=3 reproduction + attribution@0.5% x 30 seeds; "
      "random control 30 seeds descriptive; zero new parameters, no tuning on skipped means")
print("NOTE1428 EX-POST descriptive only: skipped net means/sums overlap each other and blocker, NOT tradable, "
      "NOT additive to NAV, no preemption/queue variant run; pool=multi-slot taken trades only, in-leg crowded-out "
      "signals absent; panic deterministic (same 120 candidates every seed, medians not 30 independent draws); "
      "w4 net f-scaled (cash drag) so cross-leg net means not like-for-like, gross_r given; legs pseudo-OOS, "
      "rotation unregistered, 2026-12-09..11 isST placeholder unverified, delisted final-crash/dividend/"
      "slippage-beyond-cost/W4 auction fill unverified. Research only, never paper record. Paper only, no orders.")
print("DONE1428")
