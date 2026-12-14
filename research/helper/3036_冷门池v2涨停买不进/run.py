#!/usr/bin/env python3
"""3036 冷门池v2 涨停买不进比例与替补规则 (paper only, local only).

Definition/engine reused from 3035 (version D lag1):
 main-board prefixes, listed>=120d, price>=3, PIT isST excluded,
 no |daily ret|>25% in prior 60d, r20/off60 finite, amt20>0;
 candidate = r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2
 (cross-sectional (rank+0.5)/n among eligible, skip day if eligible<300);
 T signal, T+1 close buy (recheck elig/traded/not sealed limit-up),
 8 slots equal, hold 10 trading days, sell close (sealed limit-down/
 suspended defer), |R|>25% counted 0, cost fixed round-trip fraction.
 Sealed limit-up luS: traded & R>=9.5% & close>=high*0.999 (3035 def).

Substitution-rule design (this item, stated ex ante, all three reported):
 Intended picks are drawn first: random order of the entry-day pool
 A = mask[t-1] & elig[t] & traded[t]  (INCLUDES sealed limit-up names),
 intended = first min(free_slots, |A|) in that random order.
  - no_sub  不替补: buy intended non-LU only; LU intended dropped,
    slot stays cash that day (may fill with fresh candidates later days).
  - defer1  顺延一日: buy intended non-LU; LU intended reserves its slot,
    retried next trading day close iff elig/traded/not-LU/not-held,
    hold 10d from actual entry; still blocked -> dropped, slot released
    for fresh picks that same day. Only one deferral day.
  - next_sub 次选替补: continue down the same random order past LU names
    until free slots filled with non-LU or pool exhausted. In distribution
    this equals the 3035 baseline (random pick among non-LU pool); RNG
    stream differs, so terminal need not match 3035 seed-by-seed.
Window 2021-01-04..2026-11-30, entry days t in [s,e), 30 seeds, cost 0.5%.
formal_pass=0 by task; no pass claim, five lines not judged in this item.
"""
import numpy as np, math, datetime
from collections import defaultdict

W = '/home/hatch/workspace'
d = np.load(f'{W}/18w-work/data/cache_full5_v2.npz', allow_pickle=True)
bs = np.load(f'{W}/18w-work/bs_aligned_v2.npz', allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} (no extension needed; window ends 2026-11-30)")

main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P[t, ii] = (o + 0.5)/len(ii)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1 + Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1} entry_days={e-s} (entries t in [s,e))")

# ---------- candidate-event funnel: signal mask[t-1], entry day t ----------
tot = lu_all = lu_elig = pool = pool_nonlu = not_traded = traded_notelig = 0
days_cand = days_lu = 0
per_year = defaultdict(lambda: [0, 0, 0, 0])  # tot, lu_all, lu_elig, pool
lu_events, nonlu_events = [], []  # (t,i) otherwise-eligible pool events
for t in range(s, e):
    ii = np.where(mask[t-1])[0]
    if len(ii) == 0: continue
    days_cand += 1
    lu = luS[t, ii]; el = elig[t, ii]; tr = traded[t, ii]
    tot += len(ii); lu_all += int(lu.sum()); lu_elig += int((lu & el).sum())
    pool += int(el.sum()); pool_nonlu += int((el & ~lu).sum())
    not_traded += int((~tr).sum()); traded_notelig += int((tr & ~el).sum())
    if lu.any(): days_lu += 1
    y = days[t][:4]
    per_year[y][0] += len(ii); per_year[y][1] += int(lu.sum())
    per_year[y][2] += int((lu & el).sum()); per_year[y][3] += int(el.sum())
    for i in ii[el & lu]: lu_events.append((t, int(i)))
    for i in ii[el & ~lu]: nonlu_events.append((t, int(i)))
print(f"FUNNEL signal_cand_events={tot} entry_days_with_cand={days_cand}/{e-s} "
      f"cand_per_entryday_mean={tot/(e-s):.2f}")
print(f"BLOCKED sealed_LU_all={lu_all} share_of_signal_cand={lu_all/tot:.4f} "
      f"sealed_LU_otherwise_elig={lu_elig} share_of_signal_cand={lu_elig/tot:.4f}")
print(f"POOL elig_traded_events={pool} LU_share_of_pool={lu_elig/pool:.4f} "
      f"nonLU_pool={pool_nonlu} not_traded={not_traded} traded_not_elig={traded_notelig}")
print(f"DAYS with>=1_LU_cand={days_lu} share_of_cand_days={days_lu/days_cand:.4f} "
      f"share_of_entry_days={days_lu/(e-s):.4f}")
for y in sorted(per_year):
    a, b, c, dd = per_year[y]
    print(f"YEAR_FUNNEL {y} signal_cand={a} LU_all={b} ({b/a:.4f}) LU_elig={c} pool={dd} LU_share_pool={c/dd:.4f}")

# event-level forward diagnostic (overlapping, fixed 10d mark, no exit deferral)
def fwd(events, lag):
    out = []
    for t, i in events:
        t0 = t + lag
        if t0 + 10 <= e: out.append(P[t0+10, i]/P[t0, i] - 1)
    return np.array(out)
for name, ev, lag in [('LU_hypothetical_buy_t_INFEASIBLE', lu_events, 0),
                      ('LU_deferred_buy_t+1_if_buyable', [(t, i) for t, i in lu_events
                        if t+1 < e and elig[t+1, i] and not luS[t+1, i]], 1),
                      ('nonLU_pool_buy_t', nonlu_events, 0)]:
    a = fwd(ev, lag)
    print(f"EVENT_FWD {name} n_events={len(ev)} n_fwd10={len(a)} gross_mean={a.mean():+.4f} "
          f"gross_med={np.median(a):+.4f} net_mean@0.5%={a.mean()-0.005:+.4f} win_net={(a>0.005).mean():.4f}")
n_defer_buyable = sum(1 for t, i in lu_events if t+1 < e and elig[t+1, i] and not luS[t+1, i])
n_defer_still_lu = sum(1 for t, i in lu_events if t+1 < e and luS[t+1, i])
print(f"DEFER_EVENT_LEVEL LU_elig={len(lu_events)} buyable_next_day={n_defer_buyable} "
      f"({n_defer_buyable/len(lu_events):.4f}) still_LU_next_day={n_defer_still_lu} "
      f"({n_defer_still_lu/len(lu_events):.4f}) other_inelig_or_window_end={len(lu_events)-n_defer_buyable-n_defer_still_lu}")

# ---------- portfolio engine, three rules ----------
def run(rule, seed, cost, s_, e_):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int)
    exd = np.zeros(K, int); etype = ['']*K
    reserved = {}  # slot -> stock, defer1 only, due next day
    eq = np.zeros(e_-s_+1); trades = []
    cnt = defaultdict(int)
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = P[t, i]/P[ent[j], i] - 1; cap[j] *= (1 + r - cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r - cost, etype[j])); etype[j] = ''
        if t < e_:
            if rule == 'defer1' and reserved:
                held = set(h for h in hold if h >= 0)
                for j, i in list(reserved.items()):
                    del reserved[j]
                    if elig[t, i] and traded[t, i] and not luS[t, i] and i not in held:
                        hold[j] = i; ent[j] = t; exd[j] = t + Hd; etype[j] = 'deferred'
                        held.add(i); cnt['defer_filled'] += 1; cnt['entries'] += 1
                    else:
                        cnt['defer_failed'] += 1
                        cnt['defer_failed_still_lu' if luS[t, i] else 'defer_failed_other'] += 1
            free = [j for j in range(K) if hold[j] < 0 and j not in reserved]
            if free:
                held = set(h for h in hold if h >= 0)
                pool_i = np.where(mask[t-1] & elig[t] & traded[t])[0]
                pool_i = [int(i) for i in pool_i if i not in held]
                if pool_i:
                    order = [pool_i[k] for k in rng.permutation(len(pool_i))]
                    intended = order[:len(free)]
                    cnt['intended'] += len(intended)
                    cnt['intended_lu'] += sum(1 for i in intended if luS[t, i])
                    if rule == 'next_sub':
                        buys = []
                        for pos, i in enumerate(order):
                            if len(buys) >= len(free): break
                            if luS[t, i]: continue
                            buys.append((i, 'fresh' if pos < len(intended) else 'substitute'))
                        cnt['substitute_fills'] += sum(1 for _, ty in buys if ty == 'substitute')
                        cnt['pool_exhausted_shortfall'] += len(free) - len(buys)
                    else:
                        buys = [(i, 'fresh') for i in intended if not luS[t, i]]
                        blocked = [i for i in intended if luS[t, i]]
                        cnt['blocked_dropped' if rule == 'no_sub' else 'blocked_queued'] += len(blocked)
                    slots = list(free)
                    for i, ty in buys:
                        j = slots.pop(0)
                        hold[j] = i; ent[j] = t; exd[j] = t + Hd; etype[j] = ty
                        cnt['entries'] += 1
                    if rule == 'defer1':
                        for i in blocked:
                            if t + 1 < e_ and slots:
                                reserved[slots.pop(0)] = i
                            else:
                                cnt['defer_window_end_dropped'] += 1
            cnt['idle_slot_days'] += int(sum(1 for j in range(K) if hold[j] < 0))
            cnt['reserved_slot_days'] += len(reserved)
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    cnt['open_at_end'] = int(sum(1 for j in range(K) if hold[j] >= 0))
    return eq, trades, cnt

def stats(rule, seeds, cost, s_, e_):
    terms, dds, cnts, all_trades, curves = [], [], [], [], []
    for sd in seeds:
        eq, tr, cnt = run(rule, sd, cost, s_, e_)
        terms.append(eq[-1]); cnts.append(cnt); all_trades += tr; curves.append(eq)
        peak = np.maximum.accumulate(eq); dds.append(np.min(eq/peak - 1))
    terms, dds = np.array(terms), np.array(dds)
    keys = sorted(set().union(*[set(c) for c in cnts]))
    med_cnt = {k: float(np.median([c.get(k, 0) for c in cnts])) for k in keys}
    return dict(rule=rule, med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd_med=float(np.median(dds)),
                dd_p10=float(np.percentile(dds, 10)), terms=terms, dds=dds,
                med_cnt=med_cnt, cnts=cnts, trades=all_trades,
                curve=np.median(curves, axis=0))

seeds = list(range(30)); COST = 0.005
RULES = [('no_sub', '不替补'), ('defer1', '顺延一日'), ('next_sub', '次选替补')]
res = {}
for rule, zh in RULES:
    # completed-trade count per seed needs trades; recompute inside stats is pooled,
    # so track via entries/open instead and report pooled completed separately.
    r = stats(rule, seeds, COST, s, e); res[rule] = r
    mc = r['med_cnt']
    tot_int = sum(c.get('intended', 0) for c in r['cnts'])
    tot_blk = sum(c.get('intended_lu', 0) for c in r['cnts'])
    print(f"RULE {rule} {zh} terminal_med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} "
          f"dd_med={r['dd_med']:.4f} dd_p10={r['dd_p10']:.4f} entries_med={mc.get('entries',0):.0f} "
          f"intended_med={mc.get('intended',0):.0f} intended_LU_blocked_med={mc.get('intended_lu',0):.0f} "
          f"blocked_share_pooled={tot_blk/tot_int:.4f} idle_slot_days_med={mc.get('idle_slot_days',0):.0f} "
          f"open_at_end_med={mc.get('open_at_end',0):.0f} completed_trades_pooled30={len(r['trades'])}")
    extra = {k: mc[k] for k in mc if k not in
              ('entries','intended','intended_lu','idle_slot_days','open_at_end')}
    print(f"RULE_EXTRA {rule} " + " ".join(f"{k}_med={v:.0f}" for k, v in sorted(extra.items())))
    by_type = defaultdict(list)
    for tr in r['trades']: by_type[tr[5]].append(tr[4])
    for ty in sorted(by_type):
        a = np.array(by_type[ty])
        print(f"TRADE_TYPE {rule} {ty} pooled_n={len(a)} net_mean={a.mean():+.4f} "
              f"net_med={np.median(a):+.4f} win={(a>0).mean():.4f}")

base = res['no_sub']
for rule, zh in RULES[1:]:
    r = res[rule]
    dterm = r['terms'] - base['terms']; ddd = r['dds'] - base['dds']
    print(f"PAIRED_VS_NO_SUB {rule} {zh} terminal_diff_med={np.median(dterm):+.4f} "
          f"terminal_ratio_med={np.median(r['terms']/base['terms']):.4f} "
          f"seeds_better={(dterm>0).sum()}/30 dd_diff_med={np.median(ddd):+.4f} "
          f"seeds_dd_better={(ddd>0).sum()}/30")
dterm = res['next_sub']['terms'] - res['defer1']['terms']
print(f"PAIRED next_sub_minus_defer1 terminal_diff_med={np.median(dterm):+.4f} "
      f"seeds_next_better={(dterm>0).sum()}/30 (reported, not a selection)")

# segments + years per rule (independent reruns, same 0.5%/30 seeds)
def seg(rule, a, b):
    ss = days.index(next(x for x in days if x >= a))
    ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(rule, seeds, COST, ss, ee)
for rule, zh in RULES:
    g1 = seg(rule, '2021-01-04', '2023-12-31'); g2 = seg(rule, '2024-01-01', '2026-11-30')
    print(f"SEG {rule} 2021-23 med={g1['med']:.4f} dd_med={g1['dd_med']:.4f} | "
          f"2024-26 med={g2['med']:.4f} dd_med={g2['dd_med']:.4f}")
    ys = []; ymed = {}
    for y in range(2021, 2027):
        r = seg(rule, f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30')
        ys.append(f"{y}:{r['med']:.4f}/{r['dd_med']:.4f}"); ymed[y] = r['med']
    print(f"YEARS {rule} med/dd_med " + " ".join(ys))
    print(f"ROLL {rule} fixed-param yearly cum2023-26={np.prod([ymed[y] for y in range(2023,2027)]):.4f} "
          f"(independent yearly reruns; reselection-grid OOS not rerun)")

# cost sensitivity per rule (diagnostic; main comparison stays 0.5%)
for rule, zh in RULES:
    cs = []
    for cost in (0.0025, 0.005, 0.01):
        r = res[rule] if cost == COST else stats(rule, seeds, cost, s, e)
        cs.append(f"{cost:.4f}:med={r['med']:.4f}/dd_med={r['dd_med']:.4f}")
    print(f"COSTS {rule} " + " ".join(cs))

# benchmark main-board EW (3035 engine口径, no cost) + weekly paired t per rule
ew_mask = main & traded & (ISST < 0.5)
ew_daily = np.array([Rc[t, ew_mask[t]].mean() if ew_mask[t].sum() > 300 else 0.0 for t in range(T)])
ew_curve = np.cumprod(1 + ew_daily)
print(f"BENCH main EW terminal={ew_curve[e]/ew_curve[s-1]:.4f} (no cost)")
def weekly(curve, ss, ee):
    wk = {}
    for t in range(ss, ee+1):
        key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]
        wk[key] = curve[t-ss] if len(curve) == ee-ss+1 else curve[t]
    vals = np.array([wk[k] for k in sorted(wk)])
    return np.diff(np.log(vals))
w_bench = weekly(ew_curve/ew_curve[s-1], s, e)
for rule, zh in RULES:
    w = weekly(res[rule]['curve'], s, e)
    m = min(len(w), len(w_bench)); diff = w[:m] - w_bench[:m]
    tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m))
    print(f"WEEKLY {rule} n={m} excess_mean={diff.mean():+.5f} t={tstat:.4f} "
          f"p~{math.erfc(abs(tstat)/math.sqrt(2)):.4f} (median curve vs EW)")
print("NOTE next_sub distribution-equivalent to 3035 baseline (3035 med 2.3811 @0.5%); "
      "RNG stream differs, exact match not expected. All three rules reported; none selected as optimal.")
print("TRIALS configs=1 frozen definition + 3 substitution rules stated ex ante; no threshold scan, no rule selection")
print("formal_pass=0")
