#!/usr/bin/env python3
"""1473 accepted-panic one-sided offset-ratio per-cost registry (ex-post, NOT tradable).

Reuses 1468 exactly: helper981 engine + helper942 panel, main order
W4>panic>cold, chronological single-ticket, no preempt/no queue.
Question: 1468 found the back-segment (2024-26) one-sided drop-head effect
offsets 0.7007 (k=1) / 0.6077 (k=2) of the front-segment (2021-23) effect,
identical at 0.25%/0.5%/1% cost. Register per cost tier the composition of
that offset ratio |back_effect|/|front_effect|: per segment pooled N, removed
pooled copies rn, uncut mean M, removed-head weighted mean Rbar, excess
Rbar-M, factor rn/(N-rn) (front_effect=+factor_f*excess_f,
back_effect=-factor_b*excess_b), head identity, plus the contribution-view
(denominator-fixed) offset ratio which is NOT cost-invariant, as contrast.
No parameter scan, no rule change, no threshold. Realised ex-post description
only, never an attainable return, no causal claim. Paper only, offline.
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
print("CONV1473 ex-post descriptive only not-tradable; fixed 1468 main order W4>panic>cold; accepted-side one-sided OFFSET-RATIO per-cost registry: back_offset_share_of_front=|back_effect|/|front_effect| (1468: k1 0.7007 / k2 0.6077, same at 3 costs), composition per cost = segment N, removed copies rn, uncut mean M, removed-head wtd mean Rbar, excess Rbar-M, factor rn/(N-rn), front_effect=+factor_f*excess_f, back_effect=-factor_b*excess_b; contrib-view (denominator-fixed) offset ratio as non-invariant contrast; "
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
print(f"EW1473 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f}")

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
print("ASSERT1473 trade lists identical across 3 cost tiers, all seeds/legs")
pan0 = [(t[0], t[1], t[2]) for t in pools[0.005]["panic"][0]]
print(f"ASSERT1473 panic_candidates={len(pan0)} deterministic_all_seeds="
      f"{all([(t[0],t[1],t[2]) for t in pools[0.005]['panic'][sd]]==pan0 for sd in range(30))} "
      f"distinct_entry_days={len(set(t[0] for t in pan0))} "
      + " ".join(f"yr{y}={sum(1 for t in pan0 if yr_of[t[0]]==y)}" for y in range(2021, 2027)))
_en_days=sorted(set(t[0] for t in pan0))
_wk=set(pd.Timestamp(p.days[d]).strftime("%G-%V") for d in _en_days)
print(f"WEEKS1473 panic_cand_entry_days={len(_en_days)} distinct_iso_weeks={len(_wk)}")
cands_by_seed = [candidates({leg: pools[0.005][leg][sd] for leg in LEGS}) for sd in range(30)]
print("POOL1473 candidates_per_seed_med " + " ".join(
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
    print(f"MAIN1473 W4>panic>cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={np.median(F['seg21-23']):.4f} "
          f"seg24-26={np.median(F['seg24-26']):.4f} "
          + " ".join(f"yr{y}={np.median(F[f'yr{y}']):.4f}" for y in range(2021, 2027))
          + f" acc_med={np.median([len(x) for x in accs]):.1f} skip_med={np.median([len(x) for x in skips]):.1f} "
          f"held_days_med={np.median(held):.1f}/{T}")
    if cost == 0.005:
        rolls = [float(np.median(F[f"roll{y0}-{y0+1}"])) for y0 in range(2021, 2026)]
        wt, wte = weekly_t(eqs, ew)
        print(f"ROLL1473 cost=0.500% " + " ".join(f"roll{y0}-{y0+1}={r:.4f}" for y0, r in zip(range(2021, 2026), rolls))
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
    print(f"CONTRAST1473 {label} cand_med={cand_med:.1f} acc_med={np.median([len(g) for g in acc]):.1f} "
          f"blocked_cold_med={np.median([len(g) for g in bc]):.1f} blocked_other_med={np.median([len(g) for g in bo]):.1f} "
          f"blocked_cold_pooled[{agg(pb)}] acc_pooled[{agg(pa)}] blocked_other_pooled[{agg(po)}] "
          f"diff_mean_blocked_minus_acc={diff:+.4f} diff_med={dmed:+.4f} {sd_txt}")
    # distinct candidates ever in each fate across seeds (key en,i); overlap = fate flips by seed
    ka = set((c["en"], c["i"]) for g in acc for c in g)
    kb = set((c["en"], c["i"]) for g in bc for c in g)
    ko = set((c["en"], c["i"]) for g in bo for c in g)
    print(f"DISTINCT1473 {label} distinct_cand={len(ka|kb|ko)} ever_acc={len(ka)} ever_blocked_cold={len(kb)} "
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
    print(f"COST1473 cost={cost:.3%} blocked_cold_mean={np.mean(pb):+.4f} acc_mean={np.mean(pa):+.4f} "
          f"blocked_other_mean={np.mean(po):+.4f} diff_blocked_minus_acc={np.mean(pb)-np.mean(pa):+.4f}")
for y in range(2021, 2027):
    acc, bc, bo = groups(year=y)
    cells = []
    for cost in eng.COSTS:
        pa = [net(c, cost) for g in acc for c in g]; pb = [net(c, cost) for g in bc for c in g]
        cells.append(f"cost{cost:.3%}:blocked={np.mean(pb):+.4f},acc={np.mean(pa):+.4f}" if pa and pb
                     else f"cost{cost:.3%}:blocked={'na' if not pb else f'{np.mean(pb):+.4f}'},acc={np.mean(pa):+.4f}" if pa
                     else f"cost{cost:.3%}:na")
    print(f"COST_YR1473 yr{y} " + " ".join(cells))


# ---- 1473: accepted-side segment mean yearly composition (0.5% pooled) ----
def pooled_nets(group_list):
    return [net(c, 0.005) for g in group_list for c in g]
seg_stats = {}; signed_contribs = []
for label, yrs, sign in (("seg2021-23", (2021,2022,2023), -1.0), ("seg2024-26", (2024,2025,2026), +1.0)):
    acc_s, bc_s, bo_s = groups(yrs=yrs)
    pa_s, pb_s = pooled_nets(acc_s), pooled_nets(bc_s)
    mean_s = float(np.mean(pa_s))
    seg_stats[label] = (float(np.mean(pb_s)), mean_s, float(np.mean(pb_s)-mean_s), len(pb_s), len(pa_s))
    ka_s = set((c["en"], c["i"]) for g in acc_s for c in g)
    print(f"ACCSEG1473 {label} acc_n_pool={len(pa_s)} acc_med_per_seed={np.median([len(g) for g in acc_s]):.1f} "
          f"distinct_ever_acc={len(ka_s)} acc_mean={mean_s:+.4f} acc_med={np.median(pa_s):+.4f} "
          f"win={np.mean(np.array(pa_s)>0):.3f} sd={np.std(pa_s, ddof=1):.4f}")
    contribs = []; yr_means = []
    for y in yrs:
        acc_y, bc_y, bo_y = groups(year=y)
        pa_y = pooled_nets(acc_y)
        w = len(pa_y)/len(pa_s); m = float(np.mean(pa_y)); contrib = w*m
        contribs.append(contrib); yr_means.append(m); signed_contribs.append(sign*contrib)
        ka_y = set((c["en"], c["i"]) for g in acc_y for c in g)
        print(f"ACCYR1473 {label} yr{y} acc_n_pool={len(pa_y)} acc_med_per_seed={np.median([len(g) for g in acc_y]):.1f} "
              f"distinct_ever_acc={len(ka_y)} w_in_seg={w:.4f} mean_acc={m:+.4f} med_acc={np.median(pa_y):+.4f} "
              f"win={np.mean(np.array(pa_y)>0):.3f} sd={np.std(pa_y, ddof=1) if len(pa_y)>1 else 0.0:.4f} "
              f"contrib_to_seg_mean={contrib:+.4f} contrib_to_seg_delta={sign*contrib:+.4f}")
    print(f"ACCSEG_SUM1473 {label} sum_contribs={sum(contribs):+.4f} seg_acc_mean={mean_s:+.4f} "
          f"assert_match={abs(sum(contribs)-mean_s)<1e-12} equal_year_weight_mean={np.mean(yr_means):+.4f} "
          f"pooled_minus_equal_year={mean_s-np.mean(yr_means):+.4f}")
    for y in yrs:
        rest = tuple(yy for yy in yrs if yy != y)
        acc_r, bc_r, bo_r = groups(yrs=rest)
        pa_r = pooled_nets(acc_r)
        print(f"ACCLOYO1473 {label} drop_yr{y} acc_mean_rest={np.mean(pa_r):+.4f} acc_n_pool_rest={len(pa_r)}")
b1, a1, d1, nb1, na1 = seg_stats["seg2021-23"]; b2, a2, d2, nb2, na2 = seg_stats["seg2024-26"]
delta = a2 - a1
print(f"ACCDELTA1473 acc_mean_seg21-23={a1:+.4f} acc_mean_seg24-26={a2:+.4f} delta={delta:+.4f} "
      f"sum_signed_yr_contribs={sum(signed_contribs):+.4f} assert_match={abs(sum(signed_contribs)-delta)<1e-12} "
      f"(signed: 2024-26 contribs minus 2021-23 contribs; years disjoint across segments, no within-year split)")
flip = d2 - d1
print(f"FLIP1473 diff_seg21-23={d1:+.4f} diff_seg24-26={d2:+.4f} flip={flip:+.4f} "
      f"blocked_level_change={b2-b1:+.4f} (from {b1:+.4f} to {b2:+.4f}) acc_level_change={delta:+.4f} "
      f"contrib_acc_side={-delta:+.4f} share_of_flip={-delta/flip:.4f} (1448 anchor)")

# distinct ever-accepted candidates: concentration of segment mean
for label, yrs in (("seg2021-23", (2021,2022,2023)), ("seg2024-26", (2024,2025,2026))):
    acc_s, bc_s, bo_s = groups(yrs=yrs)
    n_pool = sum(len(g) for g in acc_s); mean_s = seg_stats[label][1]
    trades = {}
    for g in acc_s:
        for c in g:
            k = (c["en"], c["i"])
            if k not in trades: trades[k] = dict(en=c["en"], x=c["x"], net=net(c, 0.005), n_seeds=0)
            trades[k]["n_seeds"] += 1
    rows = sorted(trades.values(), key=lambda t: -(t["n_seeds"]*t["net"]/n_pool))
    pos = sum(t["n_seeds"]*t["net"]/n_pool for t in rows if t["net"] > 0)
    neg = sum(t["n_seeds"]*t["net"]/n_pool for t in rows if t["net"] <= 0)
    print(f"ACCCONC1473 {label} distinct_ever_acc={len(rows)} acc_n_pool={n_pool} seg_acc_mean={mean_s:+.4f} "
          f"sum_pos_contribs={pos:+.4f} sum_neg_contribs={neg:+.4f} assert_match={abs(pos+neg-mean_s)<1e-12} "
          f"top1_contrib={rows[0]['n_seeds']*rows[0]['net']/n_pool:+.4f} top2_contrib_sum={sum(t['n_seeds']*t['net']/n_pool for t in rows[:2]):+.4f}")
    for t in rows:
        print(f"ACCTRADE1473 {label} yr{yr_of[t['en']]} entry={p.days[t['en']]} exit={p.days[t['x']]} "
              f"net05={t['net']:+.4f} n_seeds_acc={t['n_seeds']} contrib_to_seg_mean={t['n_seeds']*t['net']/n_pool:+.4f}")


# ---- 1473: yearly head concentration (top1/top2 distinct accepted trades) ----
def _share(x, den):
    return x/den if den not in (0, 0.0) else float('nan')
for y in range(2021, 2027):
    seg_label = "seg2021-23" if y <= 2023 else "seg2024-26"
    sign = -1.0 if y <= 2023 else +1.0
    acc_y, bc_y, bo_y = groups(year=y)
    n_pool = sum(len(g) for g in acc_y)
    trades = {}
    for g in acc_y:
        for c in g:
            k = (c["en"], c["i"])
            if k not in trades: trades[k] = dict(en=c["en"], x=c["x"], net=net(c, 0.005), n_seeds=0)
            trades[k]["n_seeds"] += 1
    for t in trades.values():
        t["contrib"] = t["n_seeds"]*t["net"]/n_pool
    rows = sorted(trades.values(), key=lambda t: -t["contrib"])          # signed desc
    rows_abs = sorted(trades.values(), key=lambda t: -abs(t["contrib"]))
    mean_y = float(np.mean(pooled_nets(acc_y)))
    pos = sum(t["contrib"] for t in rows if t["contrib"] > 0)
    neg = sum(t["contrib"] for t in rows if t["contrib"] <= 0)
    gross = sum(abs(t["contrib"]) for t in rows)
    top1 = rows[0]["contrib"]; top2 = sum(t["contrib"] for t in rows[:2])
    atop1 = abs(rows_abs[0]["contrib"]); atop2 = sum(abs(t["contrib"]) for t in rows_abs[:2])
    bot1 = rows[-1]["contrib"]
    total = sum(t["n_seeds"]*t["net"] for t in rows)
    drops = []
    for k in (1, 2):
        rest_n = n_pool - sum(t["n_seeds"] for t in rows[:k])
        rest_mean = (total - sum(t["n_seeds"]*t["net"] for t in rows[:k]))/rest_n if rest_n > 0 else float('nan')
        drops.append(f"drop_top{k}_mean_rest={rest_mean:+.4f}(n_rest={rest_n})")
    # 1453 collapse-composition对照: this year's contribution to segment mean / signed to delta
    acc_s, _, _ = groups(yrs=(2021,2022,2023) if y <= 2023 else (2024,2025,2026))
    n_seg = sum(len(g) for g in acc_s)
    contrib_seg = (n_pool/n_seg)*mean_y
    print(f"HEADYR1473 yr{y} {seg_label} distinct_ever_acc={len(rows)} acc_n_pool={n_pool} "
          f"acc_med_per_seed={np.median([len(g) for g in acc_y]):.1f} mean_acc={mean_y:+.4f} "
          f"pos_contrib_sum={pos:+.4f} neg_contrib_sum={neg:+.4f} gross_abs_contrib={gross:.4f} "
          f"assert_match={abs(pos+neg-mean_y)<1e-12} "
          f"top1_contrib={top1:+.4f} top1_share_of_mean={_share(top1,mean_y):.4f} "
          f"top1_share_of_pos={_share(top1,pos):.4f} top1_share_of_gross={_share(top1,gross):.4f} "
          f"top2_contrib_sum={top2:+.4f} top2_share_of_mean={_share(top2,mean_y):.4f} "
          f"top2_share_of_pos={_share(top2,pos):.4f} top2_share_of_gross={_share(top2,gross):.4f} "
          f"abs_top1_share_of_gross={_share(atop1,gross):.4f} abs_top2_share_of_gross={_share(atop2,gross):.4f} "
          f"bottom1_contrib={bot1:+.4f} bottom1_share_of_gross={_share(bot1,gross):.4f} "
          + " ".join(drops)
          + f" contrib_to_seg_mean1453={contrib_seg:+.4f} contrib_to_seg_delta1453={sign*contrib_seg:+.4f}")
    for rank, t in enumerate(rows, 1):
        print(f"HEADTRADE1473 yr{y} rank_signed={rank} entry={p.days[t['en']]} exit={p.days[t['x']]} "
              f"net05={t['net']:+.4f} n_seeds_acc={t['n_seeds']} contrib_to_yr_mean={t['contrib']:+.4f} "
              f"share_of_mean={_share(t['contrib'],mean_y):.4f} share_of_pos={_share(t['contrib'],pos):.4f} "
              f"share_of_gross={_share(t['contrib'],gross):.4f}")


# ---- 1473: drop-head segment means/delta (primary: per-segment signed top k) ----
def _seg_trades(yrs, cost=0.005):
    acc_s, _, _ = groups(yrs=yrs)
    trades = {}
    for g in acc_s:
        for c in g:
            k = (c["en"], c["i"])
            if k not in trades: trades[k] = dict(en=c["en"], x=c["x"], net=net(c, cost), n_seeds=0)
            trades[k]["n_seeds"] += 1
    return list(trades.values()), sum(len(g) for g in acc_s)

def _drop(yrs, cost=0.005, mode="signed"):
    trades, N = _seg_trades(yrs, cost)
    total = sum(t["n_seeds"]*t["net"] for t in trades); mean = total/N
    if mode == "signed": rows = sorted(trades, key=lambda t: -(t["n_seeds"]*t["net"]/N))
    else: rows = sorted(trades, key=lambda t: -abs(t["n_seeds"]*t["net"]/N))
    out = {0: dict(mean=mean, n=N, removed=[], contrib_removed=0.0, contrib_view=mean)}
    for k in (1, 2):
        rem = rows[:k]; rn = sum(t["n_seeds"] for t in rem); rs = sum(t["n_seeds"]*t["net"] for t in rem)
        out[k] = dict(mean=(total-rs)/(N-rn), n=N-rn, removed=rem,
                      contrib_removed=rs/N, contrib_view=mean-rs/N)
    return mean, N, rows, out

for mode in ("signed", "abs"):
    for cost in eng.COSTS:
        if mode == "abs" and cost != 0.005: continue
        seg_out = {}
        for label, yrs in (("seg2021-23", (2021,2022,2023)), ("seg2024-26", (2024,2025,2026))):
            mean, N, rows, out = _drop(yrs, cost, mode); seg_out[label] = out
            heads = ";".join(f"{p.days[t['en']]}(yr{yr_of[t['en']]},net={t['net']:+.4f},n_seeds={t['n_seeds']},contrib={t['n_seeds']*t['net']/N:+.4f})" for t in rows[:2])
            print(f"DROPSEG1473 mode={mode} cost={cost:.3%} {label} distinct={len(rows)} n_pool={N} "
                  f"mean_uncut={mean:+.4f} drop1_mean_rest={out[1]['mean']:+.4f}(n_rest={out[1]['n']},contrib_removed={out[1]['contrib_removed']:+.4f},contrib_view_mean={out[1]['contrib_view']:+.4f}) "
                  f"drop2_mean_rest={out[2]['mean']:+.4f}(n_rest={out[2]['n']},contrib_removed={out[2]['contrib_removed']:+.4f},contrib_view_mean={out[2]['contrib_view']:+.4f}) heads_top2={heads}")
        d = {k: seg_out["seg2024-26"][k]["mean"]-seg_out["seg2021-23"][k]["mean"] for k in (0,1,2)}
        dc = {k: seg_out["seg2024-26"][k]["contrib_view"]-seg_out["seg2021-23"][k]["contrib_view"] for k in (0,1,2)}
        print(f"DROPDELTA1473 mode={mode} cost={cost:.3%} delta_uncut={d[0]:+.4f} delta_drop1={d[1]:+.4f} delta_drop2={d[2]:+.4f} "
              f"delta_change_drop1_vs_uncut={d[1]-d[0]:+.4f} delta_change_drop2_vs_uncut={d[2]-d[0]:+.4f} "
              f"abs_delta_shrink_share_drop1={(abs(d[0])-abs(d[1]))/abs(d[0]):.4f} abs_delta_shrink_share_drop2={(abs(d[0])-abs(d[2]))/abs(d[0]):.4f} "
              f"delta_ratio_drop1={d[1]/d[0]:.4f} delta_ratio_drop2={d[2]/d[0]:.4f} "
              f"contrib_view_delta_uncut={dc[0]:+.4f} contrib_view_delta_drop1={dc[1]:+.4f} contrib_view_delta_drop2={dc[2]:+.4f}")
        if mode == "signed":
            # 1473 one-sided decomposition: drop signed top-k in only one segment vs symmetric both
            f, bk = seg_out["seg2021-23"], seg_out["seg2024-26"]
            for k in (1, 2):
                only_f = bk[0]["mean"]-f[k]["mean"]          # drop front head only
                only_b = bk[k]["mean"]-f[0]["mean"]          # drop back head only
                eff_f, eff_b, eff_both = only_f-d[0], only_b-d[0], d[k]-d[0]
                assert abs((eff_f+eff_b)-eff_both) < 1e-12, "one-sided effects must sum to symmetric effect"
                cv_f = bk[0]["contrib_view"]-f[k]["contrib_view"]
                cv_b = bk[k]["contrib_view"]-f[0]["contrib_view"]
                print(f"ONESIDE1473 cost={cost:.3%} k={k} delta_uncut={d[0]:+.4f} "
                      f"front_only[seg21-23_mean_rest={f[k]['mean']:+.4f}(n_rest={f[k]['n']}) seg24-26_mean_uncut={bk[0]['mean']:+.4f}(n={bk[0]['n']}) delta={only_f:+.4f} effect_vs_uncut={eff_f:+.4f} abs_shrink_share={(abs(d[0])-abs(only_f))/abs(d[0]):+.4f} delta_ratio={only_f/d[0]:.4f}] "
                      f"back_only[seg21-23_mean_uncut={f[0]['mean']:+.4f}(n={f[0]['n']}) seg24-26_mean_rest={bk[k]['mean']:+.4f}(n_rest={bk[k]['n']}) delta={only_b:+.4f} effect_vs_uncut={eff_b:+.4f} abs_shrink_share={(abs(d[0])-abs(only_b))/abs(d[0]):+.4f} delta_ratio={only_b/d[0]:.4f}] "
                      f"both_symmetric1463[delta={d[k]:+.4f} effect_vs_uncut={eff_both:+.4f} abs_shrink_share={(abs(d[0])-abs(d[k]))/abs(d[0]):+.4f} delta_ratio={d[k]/d[0]:.4f}] "
                      f"decomp[front_effect+back_effect={eff_f+eff_b:+.4f} assert_eq_both_effect=True back_offset_share_of_front={abs(eff_b)/abs(eff_f):.4f} front_effect_share_of_both={eff_f/eff_both:+.4f} back_effect_share_of_both={eff_b/eff_both:+.4f}] "
                      f"contrib_view[front_only_delta={cv_f:+.4f} back_only_delta={cv_b:+.4f} both_delta={dc[k]:+.4f} uncut_delta={dc[0]:+.4f}]")

# ---- 1473: offset-ratio composition per cost tier (vs 1468 ONESIDE) ----
# Algebra: net=r-cost, so uncut mean M and removed-head wtd mean Rbar both shift
# by exactly -cost; excess Rbar-M, rn, N are cost-free (head identity checked
# per tier below) => front/back effects and their ratio are exactly invariant.
# Contrib view instead removes contrib=rn*Rbar/N with denominator fixed, so its
# offset ratio contrib_b/contrib_f moves with cost (rn/N differs by segment).
_offset_rows = {}
for cost in eng.COSTS:
    _seg = {}
    for _lab, _yrs in (("front2021-23", (2021,2022,2023)), ("back2024-26", (2024,2025,2026))):
        _mean, _N, _rows, _out = _drop(_yrs, cost, "signed")
        _seg[_lab] = (_mean, _N, _rows, _out)
    for k in (1, 2):
        _comp = {}
        for _lab in ("front2021-23", "back2024-26"):
            _mean, _N, _rows, _out = _seg[_lab]
            _rem = _rows[:k]
            _rn = sum(t["n_seeds"] for t in _rem)
            _rbar = sum(t["n_seeds"]*t["net"] for t in _rem)/_rn
            _excess = _rbar - _mean
            _factor = _rn/(_N-_rn)
            _heads = ";".join(f"{p.days[t['en']]}(net={t['net']:+.4f},n_seeds={t['n_seeds']})" for t in _rem)
            _comp[_lab] = dict(N=_N, rn=_rn, mean=_mean, rbar=_rbar, excess=_excess,
                               factor=_factor, heads=_heads,
                               contrib_removed=_out[k]["contrib_removed"],
                               rn_over_N=_rn/_N)
        _f, _bk = _comp["front2021-23"], _comp["back2024-26"]
        _eff_f = _f["factor"]*_f["excess"]
        _eff_b = -_bk["factor"]*_bk["excess"]
        # cross-check against ONESIDE delta arithmetic recomputed from _drop means
        _d0 = _seg["back2024-26"][0] - _seg["front2021-23"][0]
        _eff_f_chk = (_seg["back2024-26"][3][0]["mean"]-_seg["front2021-23"][3][k]["mean"]) - _d0
        _eff_b_chk = (_seg["back2024-26"][3][k]["mean"]-_seg["front2021-23"][3][0]["mean"]) - _d0
        assert abs(_eff_f-_eff_f_chk) < 1e-12 and abs(_eff_b-_eff_b_chk) < 1e-12
        _offset = abs(_eff_b)/abs(_eff_f)
        _offset_cv = _bk["contrib_removed"]/_f["contrib_removed"]
        _offset_rows.setdefault(k, []).append(
            dict(cost=cost, eff_f=_eff_f, eff_b=_eff_b, offset=_offset, offset_cv=_offset_cv,
                 excess_f=_f["excess"], excess_b=_bk["excess"],
                 heads_f=_f["heads"].split("(")[0], heads_b=_bk["heads"].split("(")[0],
                 head_ids_f=tuple(p.days[t["en"]] for t in _seg["front2021-23"][2][:k]),
                 head_ids_b=tuple(p.days[t["en"]] for t in _seg["back2024-26"][2][:k])))
        print(f"OFFSET1473 cost={cost:.3%} k={k} "
              f"front[N={_f['N']} rn={_f['rn']} M={_f['mean']:+.4f} M_plus_cost={_f['mean']+cost:+.4f} "
              f"Rbar={_f['rbar']:+.4f} Rbar_plus_cost={_f['rbar']+cost:+.4f} excess_Rbar_minus_M={_f['excess']:+.4f} "
              f"factor_rn_over_Nminus_rn={_f['factor']:.4f} effect={_eff_f:+.4f} heads={_f['heads']}] "
              f"back[N={_bk['N']} rn={_bk['rn']} M={_bk['mean']:+.4f} M_plus_cost={_bk['mean']+cost:+.4f} "
              f"Rbar={_bk['rbar']:+.4f} Rbar_plus_cost={_bk['rbar']+cost:+.4f} excess_Rbar_minus_M={_bk['excess']:+.4f} "
              f"factor_rn_over_Nminus_rn={_bk['factor']:.4f} effect={_eff_b:+.4f} heads={_bk['heads']}] "
              f"both_effect={_eff_f+_eff_b:+.4f} offset_ratio_abs_back_over_abs_front={_offset:.4f} "
              f"factor_ratio_back_over_front={_bk['factor']/_f['factor']:.4f} "
              f"excess_ratio_back_over_front={_bk['excess']/_f['excess']:.4f} "
              f"assert_factor_x_excess_ratio_eq_offset={abs((_bk['factor']/_f['factor'])*(_bk['excess']/_f['excess'])-_offset)<1e-12} "
              f"contrib_view[front_contrib_removed={_f['contrib_removed']:+.4f}(rn_over_N={_f['rn_over_N']:.4f}) "
              f"back_contrib_removed={_bk['contrib_removed']:+.4f}(rn_over_N={_bk['rn_over_N']:.4f}) "
              f"offset_ratio_cv={_offset_cv:.4f}]")
for k in (1, 2):
    _rs = _offset_rows[k]
    def _spread(key): return max(r[key] for r in _rs)-min(r[key] for r in _rs)
    print(f"OFFSETINV1473 k={k} costs=0.250%/0.500%/1.000% "
          f"offset_ratio_by_cost={','.join(f'{r['offset']:.4f}' for r in _rs)} spread={_spread('offset'):.2e} "
          f"front_effect_spread={_spread('eff_f'):.2e} back_effect_spread={_spread('eff_b'):.2e} "
          f"excess_front_spread={_spread('excess_f'):.2e} excess_back_spread={_spread('excess_b'):.2e} "
          f"head_identity_front_same_all_costs={len(set(r['head_ids_f'] for r in _rs))==1} "
          f"head_identity_back_same_all_costs={len(set(r['head_ids_b'] for r in _rs))==1} "
          f"offset_ratio_cv_by_cost={','.join(f'{r['offset_cv']:.4f}' for r in _rs)} cv_spread={_spread('offset_cv'):.4f} "
          f"(main offset exactly cost-invariant: M and Rbar both shift -cost, excess/rn/N fixed; "
          f"contrib-view offset not invariant, do not mix)")

# variant: remove signed top1 of EACH year inside segment (3 distinct trades/segment), 0.5%
_seg_year_out = {}
for label, yrs in (("seg2021-23", (2021,2022,2023)), ("seg2024-26", (2024,2025,2026))):
    trades, N = _seg_trades(yrs, 0.005); total = sum(t["n_seeds"]*t["net"] for t in trades); mean = total/N
    rem = []
    for y in yrs:
        yt = [t for t in trades if yr_of[t["en"]] == y]
        rem.append(max(yt, key=lambda t: t["n_seeds"]*t["net"]))
    rn = sum(t["n_seeds"] for t in rem); rs = sum(t["n_seeds"]*t["net"] for t in rem)
    rest = (total-rs)/(N-rn); _seg_year_out[label] = rest
    heads = ";".join(f"{p.days[t['en']]}(yr{yr_of[t['en']]},net={t['net']:+.4f},n_seeds={t['n_seeds']})" for t in rem)
    print(f"DROPYEAR1473 {label} mean_uncut={mean:+.4f} drop_year_top1_each_mean_rest={rest:+.4f}(n_rest={N-rn},removed_distinct=3) heads={heads}")
print(f"DROPYEARDELTA1473 delta_uncut={a2-a1:+.4f} delta_drop_year_top1_each={_seg_year_out['seg2024-26']-_seg_year_out['seg2021-23']:+.4f}")

# reconciliation anchors vs 1438/1433/1443
acc, bc, bo = groups()
print(f"RECON1473 blocked_cold_med={np.median([len(g) for g in bc]):.1f} pooled_mean05={np.mean([net(c,0.005) for g in bc for c in g]):+.4f} "
      f"acc_med={np.median([len(g) for g in acc]):.1f} acc_pooled_mean05={np.mean([net(c,0.005) for g in acc for c in g]):+.4f} "
      f"(1438 anchors: blocked 60.0/+0.0185, acc 18.0/+0.0322)")
print("TRIALS1473 cells=1 fixed main order x 3 costs x 30 seeds, descriptive accepted-side one-sided offset-ratio per-cost registry only (composition of 1468 back_offset_share_of_front 0.7007/0.6077 at 3 cost tiers vs 1468 ONESIDE); "
      "no rule change, no parameter scan, no new strategy cell")
print("NOTE1473 ex-post description NOT tradable, no rule/threshold/filter set: offset ratio is exact accounting on realised outcomes (head identity known only ex-post, dropping only one segment head is not an attainable strategy); cost-invariance of the main offset ratio is an algebraic identity (net=r-cost shifts M and Rbar equally, excess/rn/N/head identity fixed at these 3 tiers), not evidence of robustness to real frictions beyond the flat cost; contrib-view offset ratio moves with cost and must not be mixed with the main ratio; front/back effects sum exactly to symmetric effect by construction (segments disjoint); share-of-mean is signed and unstable when year mean <=0/near zero (read pos/gross shares instead); segment years are disjoint so delta has no within-year level-vs-weight split; pooled n repeats "
      "120 deterministic panic candidates over 30 seeds (fate varies with cold/W4 randomness), not independent samples; "
      "per-seed diffs share the same market path, no significance claim; blocked candidates overlap and could not all "
      "be taken; panic candidates = 3-slot leg taken trades only (in-leg crowded-out signals absent); legs pseudo-OOS "
      "selected on 2021-2026; 2026-12-09..11 isST placeholder unverified; delisted final-crash/dividend/"
      "slippage-beyond-cost/W4 auction fill unverified. Paper only, no orders.")
print("DONE1473")
