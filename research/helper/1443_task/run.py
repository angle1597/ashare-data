#!/usr/bin/env python3
"""1443 blocked-by-cold panic vs accepted panic registry (ex-post, NOT tradable).

Reuses 1438/1433 exactly: helper981 engine + helper942 panel, main order
W4>panic>cold, chronological single-ticket, no preempt/no queue, priority
same-entry-day only, close-entry allowed on exit day, W4 open-entry not.
Panic candidate = 3-slot panic leg taken trade (entry close d+1 after
nDN[d]>=50, hold 10d); fate in the single-ticket shadow: accepted, blocked
by cold (the 1438 60), or blocked by panic/W4. Contrast = yearly/segment/
overall pooled net means (0.5% primary, 3 cost tiers), per-seed mean-diff
distribution, and distinct-candidate ever-blocked/ever-accepted counts
(pooled n repeats the same 120 deterministic candidates over 30 seeds whose
cold/W4 fate varies). No parameter scan, no rule change. Realised ex-post
description only, never an attainable return. Paper only, offline.
"""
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
yr_of = {a+k: int(dates[k][:4]) for k in range(T)}
by = eng.w4_events(p, a, b)
LEGS = ("cold", "w4", "panic"); MAIN = ("w4", "panic", "cold")
print(f"PANEL {p.days[0]}..{p.days[-1]} T={len(p.days)} N={len(p.syms)}")
print(f"WINDOW {dates[0]}..{dates[-1]} ndays={T} w4_signal_days={len(by)}")
print("CONV1443 ex-post descriptive only not-tradable; fixed 1423/1433/1438 main order W4>panic>cold; "
      "panic cand entry close d+1 after nDN[d]>=50 hold10; fate=accepted/blocked_cold/blocked_other(panic+w4); "
      "net panic r-cost; counts per-seed med, nets pooled over 30 seeds (same 120 deterministic cands repeated); "
      "no param scan no rule change")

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
            else: eq[t] = nav*(1+c["f"]*(p.Cf[tt,i]/(p.Cf[c["x"],i]/(1+c["r"]))-1))
        nav = nav*(1+net(c, cost)); eq[x] = nav; cursor = x; cur = c
    if cursor+1 < T: eq[cursor+1:] = nav
    return eq, acc, skip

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
print(f"EW1443 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f}")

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
print("ASSERT1443 trade lists identical across 3 cost tiers, all seeds/legs")
pan0 = [(t[0], t[1], t[2]) for t in pools[0.005]["panic"][0]]
print(f"ASSERT1443 panic_candidates={len(pan0)} deterministic_all_seeds="
      f"{all([(t[0],t[1],t[2]) for t in pools[0.005]['panic'][sd]]==pan0 for sd in range(30))} "
      f"distinct_entry_days={len(set(t[0] for t in pan0))} "
      + " ".join(f"yr{y}={sum(1 for t in pan0 if yr_of[t[0]]==y)}" for y in range(2021, 2027)))
_en_days=sorted(set(t[0] for t in pan0))
_wk=set(pd.Timestamp(p.days[d]).strftime("%G-%V") for d in _en_days)
print(f"WEEKS1443 panic_cand_entry_days={len(_en_days)} distinct_iso_weeks={len(_wk)}")
cands_by_seed = [candidates({leg: pools[0.005][leg][sd] for leg in LEGS}) for sd in range(30)]
print("POOL1443 candidates_per_seed_med " + " ".join(
    f"{leg}={np.median([sum(1 for c in cs if c['leg']==leg) for cs in cands_by_seed]):.1f}" for leg in LEGS)
    + f" total_med={np.median([len(cs) for cs in cands_by_seed]):.1f}")

res = {}
for cost in eng.COSTS:
    eqs, accs, skips = [], [], []
    for sd in range(30):
        eq, acc, skip = shadow_attr(cands_by_seed[sd], cost)
        eqs.append(eq); accs.append(acc); skips.append(skip)
    eqs = np.array(eqs); F = factors(eqs); res[cost] = (eqs, accs, skips)
    tm, t10, t90 = eng.stats(eqs[:, -1]); dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs])
    held = [sum(c["x"]-c["en"]+1 for c in acc) for acc in accs]
    print(f"MAIN1443 W4>panic>cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={np.median(F['seg21-23']):.4f} "
          f"seg24-26={np.median(F['seg24-26']):.4f} "
          + " ".join(f"yr{y}={np.median(F[f'yr{y}']):.4f}" for y in range(2021, 2027))
          + f" acc_med={np.median([len(x) for x in accs]):.1f} skip_med={np.median([len(x) for x in skips]):.1f} "
          f"held_days_med={np.median(held):.1f}/{T}")
    if cost == 0.005:
        rolls = [float(np.median(F[f"roll{y0}-{y0+1}"])) for y0 in range(2021, 2026)]
        wt, wte = weekly_t(eqs, ew)
        print(f"ROLL1443 cost=0.500% " + " ".join(f"roll{y0}-{y0+1}={r:.4f}" for y0, r in zip(range(2021, 2026), rolls))
              + f" weekly_t_self_med={wt:.2f} vsEW_t_med={wte:.2f} (pseudo-OOS descriptive)")

_, accs, skips = res[0.005]

def agg(vals):
    v = np.array(vals, dtype=float)
    if not len(v): return "n=0"
    sd = v.std(ddof=1) if len(v) > 1 else 0.0
    return f"n={len(v)} mean={v.mean():+.4f} med={np.median(v):+.4f} win={np.mean(v>0):.3f} sd={sd:.4f}"

def groups(year=None, yrs=None):
    def iny(c):
        y = yr_of[c["en"]]
        return (year is None or y == year) and (yrs is None or y in yrs)
    acc = [[c for c in accs[s] if c["leg"] == "panic" and iny(c)] for s in range(30)]
    bc = [[c for c, bl in skips[s] if c["leg"] == "panic" and bl == "cold" and iny(c)] for s in range(30)]
    bo = [[c for c, bl in skips[s] if c["leg"] == "panic" and bl != "cold" and iny(c)] for s in range(30)]
    return acc, bc, bo

def contrast(label, year=None, yrs=None):
    acc, bc, bo = groups(year, yrs)
    cand_med = np.median([len(acc[s])+len(bc[s])+len(bo[s]) for s in range(30)])
    pa = [net(c, 0.005) for g in acc for c in g]
    pb = [net(c, 0.005) for g in bc for c in g]
    po = [net(c, 0.005) for g in bo for c in g]
    diff = (np.mean(pb)-np.mean(pa)) if pa and pb else float('nan')
    dmed = (np.median(pb)-np.median(pa)) if pa and pb else float('nan')
    seed_d = [np.mean([net(c,0.005) for c in bc[s]])-np.mean([net(c,0.005) for c in acc[s]])
              for s in range(30) if acc[s] and bc[s]]
    sd_txt = (f"seed_diff_n={len(seed_d)} seed_diff_med={np.median(seed_d):+.4f} "
              f"seed_diff_p10={np.percentile(seed_d,10):+.4f} p90={np.percentile(seed_d,90):+.4f} "
              f"share_seed_diff_pos={np.mean(np.array(seed_d)>0):.3f}") if seed_d else "seed_diff_n=0"
    print(f"CONTRAST1443 {label} cand_med={cand_med:.1f} acc_med={np.median([len(g) for g in acc]):.1f} "
          f"blocked_cold_med={np.median([len(g) for g in bc]):.1f} blocked_other_med={np.median([len(g) for g in bo]):.1f} "
          f"blocked_cold_pooled[{agg(pb)}] acc_pooled[{agg(pa)}] blocked_other_pooled[{agg(po)}] "
          f"diff_mean_blocked_minus_acc={diff:+.4f} diff_med={dmed:+.4f} {sd_txt}")
    # distinct candidates ever in each fate across seeds (key en,i); overlap = fate flips by seed
    ka = set((c["en"], c["i"]) for g in acc for c in g)
    kb = set((c["en"], c["i"]) for g in bc for c in g)
    ko = set((c["en"], c["i"]) for g in bo for c in g)
    print(f"DISTINCT1443 {label} distinct_cand={len(ka|kb|ko)} ever_acc={len(ka)} ever_blocked_cold={len(kb)} "
          f"ever_blocked_other={len(ko)} both_acc_and_blocked_cold={len(ka&kb)} "
          f"acc_entry_days_distinct={len(set(k[0] for k in ka))} blocked_cold_entry_days_distinct={len(set(k[0] for k in kb))}")
    return pa, pb

contrast("ALL")
for y in range(2021, 2027):
    contrast(f"yr{y}", year=y)
contrast("seg2021-23", yrs=(2021, 2022, 2023))
contrast("seg2024-26", yrs=(2024, 2025, 2026))

# three cost tiers: both groups shift by same cost, diff invariant (printed to verify)
for cost in eng.COSTS:
    acc, bc, bo = groups()
    pa = [net(c, cost) for g in acc for c in g]; pb = [net(c, cost) for g in bc for c in g]
    po = [net(c, cost) for g in bo for c in g]
    print(f"COST1443 cost={cost:.3%} blocked_cold_mean={np.mean(pb):+.4f} acc_mean={np.mean(pa):+.4f} "
          f"blocked_other_mean={np.mean(po):+.4f} diff_blocked_minus_acc={np.mean(pb)-np.mean(pa):+.4f}")
for y in range(2021, 2027):
    acc, bc, bo = groups(year=y)
    cells = []
    for cost in eng.COSTS:
        pa = [net(c, cost) for g in acc for c in g]; pb = [net(c, cost) for g in bc for c in g]
        cells.append(f"cost{cost:.3%}:blocked={np.mean(pb):+.4f},acc={np.mean(pa):+.4f}" if pa and pb
                     else f"cost{cost:.3%}:blocked={'na' if not pb else f'{np.mean(pb):+.4f}'},acc={np.mean(pa):+.4f}" if pa
                     else f"cost{cost:.3%}:na")
    print(f"COST_YR1443 yr{y} " + " ".join(cells))

# reconciliation anchors vs 1438/1433
acc, bc, bo = groups()
print(f"RECON1443 blocked_cold_med={np.median([len(g) for g in bc]):.1f} pooled_mean05={np.mean([net(c,0.005) for g in bc for c in g]):+.4f} "
      f"acc_med={np.median([len(g) for g in acc]):.1f} acc_pooled_mean05={np.mean([net(c,0.005) for g in acc for c in g]):+.4f} "
      f"(1438 anchors: blocked 60.0/+0.0185, acc 18.0/+0.0322)")
print("TRIALS1443 cells=1 fixed main order x 3 costs x 30 seeds, descriptive contrast registry only; "
      "no rule change, no parameter scan, no new strategy cell")
print("NOTE1443 ex-post description NOT tradable: blocked/accepted means use realised outcomes; pooled n repeats "
      "120 deterministic panic candidates over 30 seeds (fate varies with cold/W4 randomness), not independent samples; "
      "per-seed diffs share the same market path, no significance claim; blocked candidates overlap and could not all "
      "be taken; panic candidates = 3-slot leg taken trades only (in-leg crowded-out signals absent); legs pseudo-OOS "
      "selected on 2021-2026; 2026-12-09..11 isST placeholder unverified; delisted final-crash/dividend/"
      "slippage-beyond-cost/W4 auction fill unverified. Paper only, no orders.")
print("DONE1443")
