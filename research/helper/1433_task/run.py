#!/usr/bin/env python3
"""1433 cold-leg occupancy opportunity-cost registry (ex-post description, NOT tradable).

Reuses 1423 engine/shadow exactly: helper981 engine + helper942 panel,
main order W4>panic>cold, chronological single-ticket, no preempt/no queue,
priority same-entry-day only, close-entry allowed on exit day, W4 open-entry not.
No cold-rule change, no parameter scan. This item only attributes, within that
fixed shadow, (a) accepted cold trades' occupancy days, (b) candidates skipped
while a cold position occupied the account (blocker attribution), by leg/year,
with ex-post net means. Blocked candidates overlap each other and mostly could
not all have been taken; their means are descriptive, never an attainable return.
Net per candidate = engine convention: cold/panic r-cost; w4 f*(r-cost).
Blocker = the accepted trade occupying at candidate entry moment in scan order
(same-day: earlier-sorted accepted trade; W4 on exit day: the exiting trade).
Paper only, no orders, offline."""
import os, warnings
warnings.filterwarnings('ignore')
import importlib.util
from collections import Counter, defaultdict
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location("eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
ext = os.path.expanduser("~/workspace/helper942")
p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = p.days[a:b+1]; T = b - a + 1
ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
yr_of = {a+k: int(dates[k][:4]) for k in range(T)}
by = eng.w4_events(p, a, b)
LEGS = ("cold", "w4", "panic"); MAIN = ("w4", "panic", "cold")
print(f"PANEL {p.days[0]}..{p.days[-1]} T={len(p.days)} N={len(p.syms)}")
print(f"WINDOW {dates[0]}..{dates[-1]} ndays={T} w4_signal_days={len(by)}")
print("CONV1433 ex-post descriptive only not-tradable; fixed 1423 main order W4>panic>cold; "
      "no cold-rule change no param scan; blocker=occupying accepted trade at entry moment in scan order; "
      "net cold/panic r-cost, w4 f*(r-cost); blocked candidates overlap, means not attainable")

def candidates(trades_by_leg):
    out = []
    for leg in LEGS:
        for seq, tr in enumerate(trades_by_leg[leg]):
            en, x, i, r = tr[0], tr[1], tr[2], tr[3]
            if leg == "cold": r_chk = p.P[x, i]/p.P[en, i]-1; f = 1.0
            elif leg == "panic": r_chk = p.Cf[x, i]/p.Cf[en, i]-1; f = 1.0
            else: f = tr[5]; r_chk = p.Cf[x, i]/tr[6]-1
            assert abs(r_chk-r) < 1e-9, (leg, tr, r_chk)
            out.append(dict(leg=leg, en=en, x=x, i=i, r=float(r), f=float(f), seq=seq))
    return out

def net(c, cost):
    return c["f"]*(c["r"]-cost) if c["leg"] == "w4" else c["r"]-cost

def shadow_attr(cands, cost):
    """1423 shadow + blocker attribution. Returns eq, accepted, skipped(with blocker leg)."""
    rank = {leg: k for k, leg in enumerate(MAIN)}
    cs = sorted(cands, key=lambda c: (c["en"], rank[c["leg"]], c["seq"]))
    eq = np.ones(T); nav = 1.0; cur = None; cursor = -1
    acc, skip = [], []
    for c in cs:
        free = cur is None or c["en"] > cur["x"] or (c["en"] == cur["x"] and c["leg"] in ("cold", "panic"))
        if not free:
            skip.append((c, cur["leg"])); continue
        acc.append(c); en, x, i = c["en"]-a, c["x"]-a, c["i"]
        if cursor+1 <= en-1: eq[cursor+1:en] = nav
        for t in range(en, x):
            tt = t+a
            if c["leg"] == "cold": eq[t] = nav*p.P[tt, i]/p.P[c["en"], i]
            elif c["leg"] == "panic": eq[t] = nav*p.Cf[tt, i]/p.Cf[c["en"], i]
            else: eq[t] = nav*(1+c["f"]*(p.Cf[tt, i]/p.Cf[c["en"], i]*0+ (p.Cf[tt,i]/ (p.Cf[c["x"],i]/(1+c["r"])) -1)))
        nav = nav*(1+net(c, cost)); eq[x] = nav; cursor = x; cur = c
    if cursor+1 < T: eq[cursor+1:] = nav
    return eq, acc, skip

# NOTE w4 MTM above: px recovered as Cf[x]/(1+r); identical to 1423 px form.

def factors(eqs):
    rets = eqs[:, 1:]/eqs[:, :-1]-1; out = {}
    for nm, m in (("seg21-23", ret_yrs <= 2023), ("seg24-26", ret_yrs >= 2024)):
        out[nm] = np.prod(1+rets[:, m], axis=1)
    for y in range(2021, 2027): out[f"yr{y}"] = np.prod(1+rets[:, ret_yrs == y], axis=1)
    for y0 in range(2021, 2026): out[f"roll{y0}-{y0+1}"] = np.prod(1+rets[:, (ret_yrs >= y0) & (ret_yrs <= y0+1)], axis=1)
    return out

def weekly_t(eqs, ew):
    def wl(eq): return pd.Series(np.log(np.maximum(eq, 1e-12)), index=pd.to_datetime(dates)).resample('W-FRI').last().diff().dropna()
    ew_w = wl(ew); ts, te = [], []
    for eq in eqs:
        lw = wl(eq); ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
        d = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        dv = (d.iloc[:, 0]-d.iloc[:, 1]).values
        te.append(dv.mean()/(dv.std(ddof=1)/np.sqrt(len(dv))))
    return float(np.median(ts)), float(np.median(te))

ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])])
print(f"EW1433 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f}")

# candidate pools (cost-independent selection; verify like 1423)
pools = {}
for cost in eng.COSTS:
    leg_tr = {leg: [] for leg in LEGS}
    for sd in range(30):
        leg_tr["cold"].append(eng.run_cold(p, a, b, cost, sd)[1])
        leg_tr["w4"].append(eng.run_w4(p, a, b, cost, sd, by)[1])
        leg_tr["panic"].append(eng.run_panic(p, a, b, cost, 0)[1])
    pools[cost] = leg_tr
for leg in LEGS:
    for sd in range(30):
        base = [(t[0], t[1], t[2]) for t in pools[eng.COSTS[0]][leg][sd]]
        for cost in eng.COSTS[1:]:
            assert [(t[0], t[1], t[2]) for t in pools[cost][leg][sd]] == base
print("ASSERT1433 trade lists identical across 3 cost tiers, all seeds/legs")
cands_by_seed = [candidates({leg: pools[0.005][leg][sd] for leg in LEGS}) for sd in range(30)]
print("POOL1433 candidates_per_seed_med " + " ".join(
    f"{leg}={np.median([sum(1 for c in cs if c['leg']==leg) for cs in cands_by_seed]):.1f}" for leg in LEGS)
    + f" total_med={np.median([len(cs) for cs in cands_by_seed]):.1f}")

# main shadow per cost (P2) + attribution at each cost for net means
res = {}
for cost in eng.COSTS:
    eqs, accs, skips = [], [], []
    for sd in range(30):
        eq, acc, skip = shadow_attr(cands_by_seed[sd], cost)
        eqs.append(eq); accs.append(acc); skips.append(skip)
    eqs = np.array(eqs); F = factors(eqs); res[cost] = (eqs, accs, skips)
    tm, t10, t90 = eng.stats(eqs[:, -1]); dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs])
    held = [sum(c["x"]-c["en"]+1 for c in acc) for acc in accs]
    print(f"MAIN1433 W4>panic>cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={np.median(F['seg21-23']):.4f} "
          f"seg24-26={np.median(F['seg24-26']):.4f} "
          + " ".join(f"yr{y}={np.median(F[f'yr{y}']):.4f}" for y in range(2021, 2027))
          + f" acc_med={np.median([len(x) for x in accs]):.1f} skip_med={np.median([len(x) for x in skips]):.1f} "
          f"held_days_med={np.median(held):.1f}/{T}")
    if cost == 0.005:
        rolls = [float(np.median(F[f"roll{y0}-{y0+1}"])) for y0 in range(2021, 2026)]
        wt, wte = weekly_t(eqs, ew)
        print(f"ROLL1433 cost=0.500% " + " ".join(f"roll{y0}-{y0+1}={r:.4f}" for y0, r in zip(range(2021, 2026), rolls))
              + f" weekly_t_self_med={wt:.2f} vsEW_t_med={wte:.2f} (pseudo-OOS descriptive)")

def agg(vals):
    v = np.array(vals, dtype=float)
    return f"n={len(v)} mean={v.mean():+.4f} med={np.median(v):+.4f} win={np.mean(v>0):.3f}" if len(v) else "n=0"

# ---- 1428 reconciliation: accepted vs skipped ex-post net, pooled & per-seed-median ----
for cost in eng.COSTS:
    _, accs, skips = res[cost]
    acc_pool = [net(c, cost) for acc in accs for c in acc]
    skip_pool = [net(c, cost) for sk in skips for c, _ in sk]
    acc_seedmean = [np.mean([net(c, cost) for c in acc]) for acc in accs]
    skip_seedmean = [np.mean([net(c, cost) for c, _ in sk]) for sk in skips]
    print(f"RECON1433 cost={cost:.3%} acc_per_seed_med={np.median([len(x) for x in accs]):.1f} "
          f"skip_per_seed_med={np.median([len(x) for x in skips]):.1f} "
          f"skip_share_med={np.median([len(skips[s])/(len(accs[s])+len(skips[s])) for s in range(30)]):.4f} "
          f"acc_net_pooled[{agg(acc_pool)}] skip_net_pooled[{agg(skip_pool)}] "
          f"acc_net_seedmean_med={np.median(acc_seedmean):+.4f} skip_net_seedmean_med={np.median(skip_seedmean):+.4f}")

# ---- cold occupancy (cost-independent) ----
_, accs, skips = res[0.005]
cold_acc = [[c for c in acc if c["leg"] == "cold"] for acc in accs]
occ_days = [sum(c["x"]-c["en"]+1 for c in ca) for ca in cold_acc]
held_days = [sum(c["x"]-c["en"]+1 for c in acc) for acc in accs]
dur = [c["x"]-c["en"]+1 for ca in cold_acc for c in ca]
dur_counter = Counter(dur)
print(f"COLD_OCC1433 cold_acc_med={np.median([len(x) for x in cold_acc]):.1f} "
      f"occ_days_med={np.median(occ_days):.1f} occ_share_window_med={np.median(np.array(occ_days)/T):.4f} "
      f"occ_share_held_med={np.median(np.array(occ_days)/np.array(held_days)):.4f} "
      f"dur_days_pooled mean={np.mean(dur):.2f} med={np.median(dur):.1f} p10={np.percentile(dur,10):.1f} p90={np.percentile(dur,90):.1f} "
      f"min={min(dur)} max={max(dur)}")
print("COLD_DUR1433 pooled_across_seeds " + " ".join(f"{d}d:{dur_counter[d]}" for d in sorted(dur_counter)))
for leg in LEGS:
    la = [[c for c in acc if c["leg"] == leg] for acc in accs]
    od = [sum(c["x"]-c["en"]+1 for c in x) for x in la]
    dd = [c["x"]-c["en"]+1 for x in la for c in x]
    print(f"LEG_OCC1433 {leg} acc_med={np.median([len(x) for x in la]):.1f} occ_days_med={np.median(od):.1f} "
          f"occ_share_held_med={np.median(np.array(od)/np.array(held_days)):.4f} dur_mean_pooled={np.mean(dd):.2f}")
# occupancy days by calendar year (median across seeds)
for y in range(2021, 2027):
    per_seed = []
    for ca in cold_acc:
        s = 0
        for c in ca:
            s += sum(1 for t in range(c["en"], c["x"]+1) if yr_of[t] == y)
        per_seed.append(s)
    print(f"COLD_OCC_YR1433 yr{y} occ_days_med={np.median(per_seed):.1f}")

# ---- blocked attribution: by blocker x blocked leg (0.5% nets; counts cost-independent) ----
for blocker in LEGS:
    for leg in LEGS:
        per_seed_n = [sum(1 for c, bl in sk if bl == blocker and c["leg"] == leg) for sk in skips]
        pooled = [net(c, 0.005) for sk in skips for c, bl in sk if bl == blocker and c["leg"] == leg]
        print(f"BLOCK1433 blocker={blocker} blocked={leg} n_per_seed_med={np.median(per_seed_n):.1f} pooled_net[{agg(pooled)}]")
# cold-blocked totals + non-cold (w4+panic) focus, per-seed medians and pooled
for label, legs in (("all", LEGS), ("w4+panic", ("w4", "panic")), ("w4", ("w4",)), ("panic", ("panic",)), ("cold", ("cold",))):
    per_seed_n = [sum(1 for c, bl in sk if bl == "cold" and c["leg"] in legs) for sk in skips]
    pooled = [net(c, 0.005) for sk in skips for c, bl in sk if bl == "cold" and c["leg"] in legs]
    per_cold = [n/len(cold_acc[s]) if cold_acc[s] else np.nan for s, n in enumerate(per_seed_n)]
    per10 = [n/(occ_days[s]/10) if occ_days[s] else np.nan for s, n in enumerate(per_seed_n)]
    print(f"COLD_BLOCK1433 blocked={label} n_per_seed_med={np.median(per_seed_n):.1f} "
          f"per_cold_trade_med={np.median(per_cold):.2f} per_10occ_days_med={np.median(per10):.2f} pooled_net[{agg(pooled)}]")
# cold accepted own net vs cold-blocked
print(f"COLD_ACC_NET1433 cost=0.500% pooled[{agg([net(c,0.005) for ca in cold_acc for c in ca])}] "
      f"seedmean_med={np.median([np.mean([net(c,0.005) for c in ca]) for ca in cold_acc]):+.4f}")
for cost in (0.0025, 0.01):
    pooled = [net(c, cost) for sk in skips for c, bl in sk if bl == "cold" and c["leg"] in ("w4", "panic")]
    print(f"COLD_BLOCK_COST1433 cost={cost:.3%} blocked=w4+panic pooled_net[{agg(pooled)}]")

# ---- cold-blocked by entry year x leg ----
for y in range(2021, 2027):
    parts = []
    for leg in LEGS:
        per_seed_n = [sum(1 for c, bl in sk if bl == "cold" and c["leg"] == leg and yr_of[c["en"]] == y) for sk in skips]
        pooled = [net(c, 0.005) for sk in skips for c, bl in sk if bl == "cold" and c["leg"] == leg and yr_of[c["en"]] == y]
        parts.append(f"{leg}:n_med={np.median(per_seed_n):.1f},mean={np.mean(pooled):+.4f}" if pooled else f"{leg}:n_med=0.0,mean=na")
    tot_seed = [sum(1 for c, bl in sk if bl == "cold" and yr_of[c["en"]] == y) for sk in skips]
    tot_pool = [net(c, 0.005) for sk in skips for c, bl in sk if bl == "cold" and yr_of[c["en"]] == y]
    print(f"COLD_BLOCK_YR1433 yr{y} total_n_med={np.median(tot_seed):.1f} total_pooled_mean={np.mean(tot_pool):+.4f} " + " ".join(parts))
# segments for cold-blocked w4+panic
for label, yrs in (("2021-23", (2021, 2022, 2023)), ("2024-26", (2024, 2025, 2026))):
    per_seed_n = [sum(1 for c, bl in sk if bl == "cold" and c["leg"] in ("w4", "panic") and yr_of[c["en"]] in yrs) for sk in skips]
    pooled = [net(c, 0.005) for sk in skips for c, bl in sk if bl == "cold" and c["leg"] in ("w4", "panic") and yr_of[c["en"]] in yrs]
    print(f"COLD_BLOCK_SEG1433 seg{label} blocked=w4+panic n_per_seed_med={np.median(per_seed_n):.1f} pooled_net[{agg(pooled)}]")

print("TRIALS1433 cells=1 fixed main order x 3 costs x 30 seeds, descriptive attribution only; "
      "no rule change, no parameter scan, no new strategy cell")
print("NOTE1433 ex-post description NOT tradable: blocked means use realised returns, blocked candidates overlap "
      "and could not all be taken, candidate pool = multi-slot legs' taken trades only (in-leg crowded-out signals absent), "
      "legs pseudo-OOS selected on 2021-2026, 2026-12-09..11 isST placeholder unverified, "
      "delisted final-crash/dividend/slippage-beyond-cost/W4 auction fill unverified. Paper only, no orders.")
print("DONE1433")
