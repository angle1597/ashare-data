#!/usr/bin/env python3
"""1438 cold-occupancy x panic-trigger-day overlap registry (ex-post, NOT tradable).

Reuses 1433/1423 exactly: helper981 engine + helper942 panel, main order
W4>panic>cold, chronological single-ticket, no preempt/no queue, priority
same-entry-day only, close-entry allowed on exit day, W4 open-entry not.
Panic trigger day d := p.nDN[d]>=50 (LD count, non-ST valid; engine run_panic
checks nDN[t-1]>=50 and enters at close of t=d+1, 3 slots hold10). Primary
trigger set = trigger days inside window [a,b]; candidate-linked trigger of a
panic candidate = en-1. Cold occupancy day set = union of [en,x] over accepted
cold trades per seed (same-day switch day counted once); 1433 sum-of-durations
(1012d) also printed for reconciliation. Blocked panic = panic candidate
skipped while blocker leg occupied (1433 attribution). No parameter scan, no
rule change. Overlap/blocked means are realised ex-post description, never an
attainable return. Paper only, no orders, offline."""
import os, warnings
warnings.filterwarnings('ignore')
import importlib.util
from collections import Counter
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
trig = [t for t in range(a, b+1) if p.nDN[t] >= 50]
trig_set = set(trig)
print(f"PANEL {p.days[0]}..{p.days[-1]} T={len(p.days)} N={len(p.syms)}")
print(f"WINDOW {dates[0]}..{dates[-1]} ndays={T} w4_signal_days={len(by)}")
print("CONV1438 ex-post descriptive only not-tradable; fixed 1423 main order W4>panic>cold; "
      "panic trigger day d: nDN[d]>=50, candidate entry close d+1; cold occupancy=union[en,x] accepted cold "
      "(1433 duration-sum also printed); blocker=occupying accepted trade at entry moment; "
      "net cold/panic r-cost, w4 f*(r-cost); no param scan no rule change")
print(f"TRIG1438 trigger_days_in_window={len(trig)} share_window={len(trig)/T:.4f} "
      f"first={p.days[trig[0]] if trig else 'na'} last={p.days[trig[-1]] if trig else 'na'} "
      + " ".join(f"yr{y}={sum(1 for t in trig if yr_of[t]==y)}" for y in range(2021, 2027))
      + f" seg21-23={sum(1 for t in trig if yr_of[t]<=2023)} seg24-26={sum(1 for t in trig if yr_of[t]>=2024)}")
print("TRIGDAYS1438 " + ",".join(p.days[t] for t in trig))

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
            else: eq[t] = nav*(1+c["f"]*(p.Cf[tt,i]/ (p.Cf[c["x"],i]/(1+c["r"])) -1))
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
print(f"EW1438 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f}")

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
print("ASSERT1438 trade lists identical across 3 cost tiers, all seeds/legs")
# panic deterministic across seeds?
pan0 = [(t[0], t[1], t[2]) for t in pools[0.005]["panic"][0]]
print(f"ASSERT1438 panic_candidates={len(pan0)} deterministic_all_seeds="
      f"{all([(t[0],t[1],t[2]) for t in pools[0.005]['panic'][sd]]==pan0 for sd in range(30))} "
      f"distinct_entry_days={len(set(t[0] for t in pan0))} "
      + " ".join(f"yr{y}={sum(1 for t in pan0 if yr_of[t[0]]==y)}" for y in range(2021, 2027)))
cands_by_seed = [candidates({leg: pools[0.005][leg][sd] for leg in LEGS}) for sd in range(30)]
print("POOL1438 candidates_per_seed_med " + " ".join(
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
    print(f"MAIN1438 W4>panic>cold cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={np.median(F['seg21-23']):.4f} "
          f"seg24-26={np.median(F['seg24-26']):.4f} "
          + " ".join(f"yr{y}={np.median(F[f'yr{y}']):.4f}" for y in range(2021, 2027))
          + f" acc_med={np.median([len(x) for x in accs]):.1f} skip_med={np.median([len(x) for x in skips]):.1f} "
          f"held_days_med={np.median(held):.1f}/{T}")
    if cost == 0.005:
        rolls = [float(np.median(F[f"roll{y0}-{y0+1}"])) for y0 in range(2021, 2026)]
        wt, wte = weekly_t(eqs, ew)
        print(f"ROLL1438 cost=0.500% " + " ".join(f"roll{y0}-{y0+1}={r:.4f}" for y0, r in zip(range(2021, 2026), rolls))
              + f" weekly_t_self_med={wt:.2f} vsEW_t_med={wte:.2f} (pseudo-OOS descriptive)")

def agg(vals):
    v = np.array(vals, dtype=float)
    return f"n={len(v)} mean={v.mean():+.4f} med={np.median(v):+.4f} win={np.mean(v>0):.3f}" if len(v) else "n=0"

_, accs, skips = res[0.005]
cold_acc = [[c for c in acc if c["leg"] == "cold"] for acc in accs]
cold_union = []
for ca in cold_acc:
    s = set()
    for c in ca: s.update(range(c["en"], c["x"]+1))
    cold_union.append(s)
occ_sum = [sum(c["x"]-c["en"]+1 for c in ca) for ca in cold_acc]
occ_union = [len(s) for s in cold_union]
trig_in_cold = [len(trig_set & s) for s in cold_union]
print(f"OVERLAP1438 cold_acc_med={np.median([len(x) for x in cold_acc]):.1f} "
      f"occ_duration_sum_med={np.median(occ_sum):.1f} occ_union_days_med={np.median(occ_union):.1f} "
      f"union_share_window_med={np.median(np.array(occ_union)/T):.4f} "
      f"trig_total={len(trig)} trig_in_cold_med={np.median(trig_in_cold):.1f} "
      f"trig_in_cold_p10={np.percentile(trig_in_cold,10):.1f} p90={np.percentile(trig_in_cold,90):.1f} "
      f"share_of_cold_days_that_are_trig_med={np.median([trig_in_cold[s]/occ_union[s] for s in range(30)]):.4f} "
      f"share_of_trig_in_cold_med={np.median([trig_in_cold[s]/len(trig) for s in range(30)]):.4f} "
      f"trig_rate_noncold_med={np.median([(len(trig)-trig_in_cold[s])/(T-occ_union[s]) for s in range(30)]):.4f} "
      f"trig_rate_all={len(trig)/T:.4f}")
# funnel: trigger -> candidate next day -> fate
cand_by_en = Counter(t[0] for t in pan0)
trig_with_cand = [t for t in trig if cand_by_en.get(t+1, 0) > 0]
print(f"FUNNEL1438 trig_days={len(trig)} trig_with_panic_cand_nextday={len(trig_with_cand)} "
      f"trig_no_cand={len(trig)-len(trig_with_cand)} cand_per_trig_dist="
      + ",".join(f"{k}:{v}" for k, v in sorted(Counter(cand_by_en.get(t+1,0) for t in trig).items()))
      + f" panic_cands={len(pan0)} cand_trigger_in_window={sum(1 for t in pan0 if (t[0]-1) in trig_set)} "
      f"cand_trigger_before_window={sum(1 for t in pan0 if t[0]-1<a)}")
for label, tset in (("with_cand", set(trig_with_cand)), ("no_cand", trig_set-set(trig_with_cand))):
    per = [len(tset & s) for s in cold_union]
    print(f"OVERLAP_SPLIT1438 trig_{label} total={len(tset)} in_cold_med={np.median(per):.1f} "
          f"share_in_cold_med={np.median([per[s]/len(tset) for s in range(30)]):.4f}" if tset else
          f"OVERLAP_SPLIT1438 trig_{label} total=0")
# entry-day overlap: panic candidate entry days (distinct) in cold union
en_days = sorted(set(t[0] for t in pan0))
per = [sum(1 for d in en_days if d in s) for s in cold_union]
print(f"ENTRY1438 panic_cand_entry_days={len(en_days)} entry_days_in_cold_union_med={np.median(per):.1f} "
      f"share_med={np.median([per[s]/len(en_days) for s in range(30)]):.4f} "
      f"(note blocked entry is strictly inside cold interval; entry==cold exit day is allowed)")

# yearly overlap
for y in range(2021, 2027):
    trig_y = [t for t in trig if yr_of[t] == y]
    cold_y = [sum(1 for d in s if yr_of[d] == y) for s in cold_union]
    in_y = [sum(1 for t in trig_y if t in s) for s in cold_union]
    nd_y = sum(1 for d in range(a, b+1) if yr_of[d] == y)
    print(f"OVERLAP_YR1438 yr{y} ndays={nd_y} trig={len(trig_y)} cold_union_med={np.median(cold_y):.1f} "
          f"cold_share_med={np.median([cold_y[s]/nd_y for s in range(30)]):.4f} "
          f"trig_in_cold_med={np.median(in_y):.1f} "
          f"share_of_cold_that_are_trig_med={np.median([in_y[s]/cold_y[s] if cold_y[s] else 0 for s in range(30)]):.4f} "
          f"share_of_trig_in_cold_med={np.median([in_y[s]/len(trig_y) if trig_y else 0 for s in range(30)]):.4f}")
for label, yrs in (("2021-23", (2021,2022,2023)), ("2024-26", (2024,2025,2026))):
    trig_s = [t for t in trig if yr_of[t] in yrs]
    cold_s = [sum(1 for d in s if yr_of[d] in yrs) for s in cold_union]
    in_s = [sum(1 for t in trig_s if t in s) for s in cold_union]
    print(f"OVERLAP_SEG1438 seg{label} trig={len(trig_s)} cold_union_med={np.median(cold_s):.1f} "
          f"trig_in_cold_med={np.median(in_s):.1f} "
          f"share_of_cold_that_are_trig_med={np.median([in_s[s]/cold_s[s] for s in range(30)]):.4f} "
          f"share_of_trig_in_cold_med={np.median([in_s[s]/len(trig_s) for s in range(30)]):.4f}")

# blocked panic composition overall + yearly (counts per-seed med, nets pooled 0.5%)
def fate_counts(year=None):
    def iny(c): return year is None or yr_of[c["en"]] == year
    tot = [sum(1 for c in [x for x in cands_by_seed[s] if x["leg"]=="panic"] if iny(c)) for s in range(30)]
    acc = [sum(1 for c in accs[s] if c["leg"]=="panic" and iny(c)) for s in range(30)]
    bc = [sum(1 for c, bl in skips[s] if c["leg"]=="panic" and bl=="cold" and iny(c)) for s in range(30)]
    bp = [sum(1 for c, bl in skips[s] if c["leg"]=="panic" and bl=="panic" and iny(c)) for s in range(30)]
    bw = [sum(1 for c, bl in skips[s] if c["leg"]=="panic" and bl=="w4" and iny(c)) for s in range(30)]
    return tot, acc, bc, bp, bw

tot, acc, bc, bp, bw = fate_counts()
print(f"PANIC_FATE1438 cand_med={np.median(tot):.1f} acc_med={np.median(acc):.1f} blocked_cold_med={np.median(bc):.1f} "
      f"blocked_panic_med={np.median(bp):.1f} blocked_w4_med={np.median(bw):.1f} "
      f"blocked_cold_share_cand_med={np.median([bc[s]/tot[s] for s in range(30)]):.4f} "
      f"blocked_cold_share_skipped_panic_med={np.median([bc[s]/(bc[s]+bp[s]+bw[s]) if bc[s]+bp[s]+bw[s] else 0 for s in range(30)]):.4f}")
for cost in eng.COSTS:
    pooled = [net(c, cost) for sk in skips for c, bl in sk if bl == "cold" and c["leg"] == "panic"]
    print(f"BLOCKED_PANIC_NET1438 cost={cost:.3%} pooled[{agg(pooled)}]")
print(f"ACC_PANIC_NET1438 cost=0.500% pooled[{agg([net(c,0.005) for acc_ in accs for c in acc_ if c['leg']=='panic'])}] "
      f"blocked_other_net_pooled[{agg([net(c,0.005) for sk in skips for c,bl in sk if c['leg']=='panic' and bl!='cold'])}] "
      f"cold_acc_net_pooled[{agg([net(c,0.005) for ca in cold_acc for c in ca])}]")
for y in range(2021, 2027):
    tot, acc, bc, bp, bw = fate_counts(y)
    pooled_bc = [net(c, 0.005) for sk in skips for c, bl in sk if bl=="cold" and c["leg"]=="panic" and yr_of[c["en"]]==y]
    pooled_acc = [net(c, 0.005) for acc_ in accs for c in acc_ if c["leg"]=="panic" and yr_of[c["en"]]==y]
    trig_y = sum(1 for t in trig if yr_of[t] == y)
    print(f"PANIC_FATE_YR1438 yr{y} trig_days={trig_y} cand_med={np.median(tot):.1f} acc_med={np.median(acc):.1f} "
          f"blocked_cold_med={np.median(bc):.1f} blocked_panic_med={np.median(bp):.1f} blocked_w4_med={np.median(bw):.1f} "
          f"blocked_cold_share_cand_med={np.median([bc[s]/tot[s] if tot[s] else 0 for s in range(30)]):.4f} "
          f"blocked_cold_pooled_net[{agg(pooled_bc)}] acc_panic_pooled_net[{agg(pooled_acc)}]")
for label, yrs in (("2021-23", (2021,2022,2023)), ("2024-26", (2024,2025,2026))):
    bc = [sum(1 for c, bl in skips[s] if c["leg"]=="panic" and bl=="cold" and yr_of[c["en"]] in yrs) for s in range(30)]
    tot = [sum(1 for c in cands_by_seed[s] if c["leg"]=="panic" and yr_of[c["en"]] in yrs) for s in range(30)]
    pooled = [net(c,0.005) for sk in skips for c,bl in sk if bl=="cold" and c["leg"]=="panic" and yr_of[c["en"]] in yrs]
    print(f"PANIC_FATE_SEG1438 seg{label} cand_med={np.median(tot):.1f} blocked_cold_med={np.median(bc):.1f} "
          f"share_med={np.median([bc[s]/tot[s] for s in range(30)]):.4f} blocked_cold_pooled_net[{agg(pooled)}]")

bc_days = [len(set(c["en"] for c, bl in skips[s] if c["leg"]=="panic" and bl=="cold")) for s in range(30)]
bc_n = [sum(1 for c, bl in skips[s] if c["leg"]=="panic" and bl=="cold") for s in range(30)]
acc_en_in_cold = [sum(1 for c in accs[s] if c["leg"]=="panic" and c["en"] in cold_union[s]) for s in range(30)]
print(f"DETAIL1438 blocked_cold_entry_days_med={np.median(bc_days):.1f} blocked_cold_n_min={min(bc_n)} max={max(bc_n)} "
      f"acc_panic_entry_in_cold_union_med={np.median(acc_en_in_cold):.1f} "
      f"trig_in_cold_min={min(trig_in_cold)} max={max(trig_in_cold)} "
      f"occ_sum_minus_union_med={np.median(np.array(occ_sum)-np.array(occ_union)):.1f}")
print("TRIALS1438 cells=1 fixed main order x 3 costs x 30 seeds, descriptive overlap registry only; "
      "no rule change, no parameter scan, no new strategy cell")
print("NOTE1438 ex-post description NOT tradable: trigger/occupancy overlap and blocked means use realised "
      "outcomes; panic candidates = 3-slot leg taken trades only (trigger days with full slots produce no candidate, "
      "in-leg crowded-out signals absent); blocked candidates overlap and could not all be taken; legs pseudo-OOS "
      "selected on 2021-2026; 2026-12-09..11 isST placeholder unverified; delisted final-crash/dividend/"
      "slippage-beyond-cost/W4 auction fill unverified. Paper only, no orders.")
print("DONE1438")
