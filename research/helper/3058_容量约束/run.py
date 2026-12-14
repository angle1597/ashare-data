#!/usr/bin/env python3
"""3058 冷门池v2 容量约束一格 (paper only, pre-registered single cell).

Frozen definition (reuse 3053/3037 engine): cold v2 D lag1, main-board prefixes,
listed>=120d, price>=3, PIT daily isST excluded, no |daily ret|>25% in prior 60d,
candidate = 20d return pct>0.6 + 20d mean amount (C*V) pct<=0.2 + drawdown-from-
60d-high pct<=0.2; T signal, T+1 close buy (recheck eligibility/traded/not sealed
limit-up), 8 equal slots, hold 10 trading days, sell at close (sealed limit-down/
suspension deferred), |R|>25% counted as 0, fixed round-trip cost per slot.
Window 2021-01-04..2026-11-30, 30 seeds (0-29).

THE ONE CELL: fixed nominal slot size = 100,000 yuan (as in 3053 PART size=100000).
Entry participation = 100000 / AMT_YUAN[entry_day, stock], AMT_YUAN = C*V*100
(V in lots, verified in 3053). Candidate is SKIPPED (removed from the pickable
pool that day, slot filled from remaining candidates if any) when participation
> 5%, i.e. entry-day amount < 2,000,000 yuan. No other threshold/size is tried.
Baseline = identical engine/seeds without the capacity filter (paired control).
Note: nominal fixed 100k ignores NAV compounding of slot capital (limitation,
flagged in report; dynamic-size variant is a different cell, NOT run here).
formal_pass=0.
"""
import numpy as np, hashlib

W = '/home/hatch/workspace'
SLOT_YUAN = 100000.0
PART_MAX = 0.05

for p in (f'{W}/18w-work/data/cache_full5_v2.npz', f'{W}/18w-work/bs_aligned_v2.npz'):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    print(f"MANIFEST file={p} sha256={h.hexdigest()}")
print(f"MANIFEST cell slot_yuan={SLOT_YUAN:.0f} part_max={PART_MAX} skip_if_entry_part>part_max "
      f"(amt_yuan<{SLOT_YUAN/PART_MAX:.0f}) seeds=0-29 costs=0.0025/0.005/0.01 trials=1_cell+paired_baseline")

d = np.load(f'{W}/18w-work/data/cache_full5_v2.npz', allow_pickle=True)
bs = np.load(f'{W}/18w-work/bs_aligned_v2.npz', allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
print("AMT_YUAN=C*V*100 (V=lots, verified 3053); participation=SLOT_YUAN/AMT_YUAN on entry day")

main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
AMT_YUAN = np.where(traded, Cf*np.nan_to_num(V)*100.0, np.nan)
PART = SLOT_YUAN / AMT_YUAN          # entry participation at fixed 100k slot
cap_ok = np.isfinite(PART) & (PART <= PART_MAX)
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
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")

cand = {}
for t in range(s, e):
    mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
    ii = np.where(mm)[0]
    if len(ii): cand[t] = ii
cn = [int(mask[t].sum()) for t in range(s, e)]
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} "
      f"zero_days={sum(c==0 for c in cn)}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in range(s,e)]):.0f}")

# --- candidate-level skip accounting (deterministic, seed-independent) ---
tot = skip = 0; days_with_skip = days_all_skipped = 0
by_year = {}
for t, ii in cand.items():
    y = int(days[t][:4]); a = by_year.setdefault(y, [0, 0])
    k = int(np.sum(~cap_ok[t, ii]))
    tot += len(ii); skip += k; a[0] += len(ii); a[1] += k
    if k: days_with_skip += 1
    if k == len(ii): days_all_skipped += 1
print(f"SKIP candidate_instances total={tot} skipped={skip} skip_rate={skip/tot if tot else float('nan'):.6f} "
      f"days_with_candidates={len(cand)} days_with_skip={days_with_skip} days_all_candidates_skipped={days_all_skipped}")
for y in sorted(by_year):
    a, k = by_year[y]
    print(f"SKIPYEAR {y} candidate_instances={a} skipped={k} skip_rate={k/a if a else float('nan'):.6f}")
cand_part = np.array([PART[t, i] for t, ii in cand.items() for i in ii])
cand_amt = np.array([AMT_YUAN[t, i] for t, ii in cand.items() for i in ii])
q = np.percentile(cand_part, [50, 90, 99, 100])
print(f"CANDPART n={len(cand_part)} med={q[0]:.6f} p90={q[1]:.6f} p99={q[2]:.6f} max={q[3]:.6f} "
      f"share>5%={np.mean(cand_part>PART_MAX):.6f} amt_yuan_min={cand_amt.min():.0f} amt_yuan_p1={np.percentile(cand_amt,1):.0f}")

def run(seed, cost, constrained):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e - s + 1); trades = []
    for t in range(s, e + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P[t, i]/P[ent[j], i] - 1; cap[j] *= (1 + r - cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r))
        if t < e and t in cand:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cand[t] if i not in held and (cap_ok[t, i] if constrained else True)]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t - s] = v.sum()
    return eq, trades

def maxdd(eq):
    peak = np.maximum.accumulate(eq); return float(np.min(eq/peak - 1))

seeds = list(range(30))
res = {}
for constrained in (False, True):
    lab = 'CONSTRAINED' if constrained else 'BASELINE'
    for cost in (0.0025, 0.005, 0.01):
        terms, dds, ntr, all_tr = [], [], [], []
        for sd in seeds:
            eq, tr = run(sd, cost, constrained)
            terms.append(eq[-1]); dds.append(maxdd(eq)); ntr.append(len(tr))
            if cost == 0.005: all_tr.append(tr)
        terms = np.array(terms)
        res[(constrained, cost)] = (terms, all_tr)
        print(f"{lab} COST {cost:.4f} med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
              f"p90={np.percentile(terms,90):.4f} min={terms.min():.4f} max={terms.max():.4f} "
              f"dd_med={np.median(dds):.4f} trades_med={np.median(ntr):.0f} trades_min={min(ntr)} trades_max={max(ntr)}")

# paired seed-by-seed difference at 0.5% (same seeds; note RNG pool-size divergence)
b = res[(False, 0.005)][0]; c = res[(True, 0.005)][0]; diff = c - b
print(f"PAIRED cost=0.0050 diff_med={np.median(diff):+.4f} diff_mean={diff.mean():+.4f} "
      f"diff_min={diff.min():+.4f} diff_max={diff.max():+.4f} seeds_constrained_gt_baseline={int(np.sum(diff>0))}/30 "
      f"seeds_equal={int(np.sum(diff==0))}/30 ratio_med={np.median(c)/np.median(b):.4f}")

# would-be violations among baseline actually-picked trades; realised part under constraint
for constrained, lab in ((False, 'BASELINE'), (True, 'CONSTRAINED')):
    trs = res[(constrained, 0.005)][1]
    part = np.array([PART[t0, i] for tr in trs for (t0, t1, i, r) in tr])
    amt = np.array([AMT_YUAN[t0, i] for tr in trs for (t0, t1, i, r) in tr])
    print(f"TRADEPART {lab} n_pooled={len(part)} part_med={np.median(part):.6f} part_p90={np.percentile(part,90):.6f} "
          f"part_p99={np.percentile(part,99):.6f} part_max={part.max():.6f} violations_gt5pct={int(np.sum(part>PART_MAX))} "
          f"violation_rate={np.mean(part>PART_MAX):.6f} entry_amt_yuan_min={amt.min():.0f} entry_amt_yuan_med={np.median(amt):.0f}")
    # trades per entry-year (median over seeds)
    years = sorted(set(int(days[t0][:4]) for tr in trs for (t0, t1, i, r) in tr))
    print(f"TRADEYEAR {lab} " + " ".join(
        f"{y}={np.median([sum(1 for (t0,t1,i,r) in tr if int(days[t0][:4])==y) for tr in trs]):.0f}" for y in years))

print("NOTE any terminal diff vs baseline includes RNG re-draw from shrunken pick pool; "
      "removed-trade effect is bounded by baseline violation count above")
print("TRIALS configs=1 pre-registered cell (slot=100000 yuan, part>5% skip) + paired baseline; no size/threshold scan")
print("formal_pass=0")
