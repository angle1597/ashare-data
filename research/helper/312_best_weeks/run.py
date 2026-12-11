#!/usr/bin/env python3
"""Item 312: 62 best-10-weeks / best-trades concentration audit.
Question: is 62's terminal value carried by a few single stocks?
Method (engine identical to item 62/292 arm A: 8 slots, hold 10d, T signal/T+1 close buy,
gate-closed cash, cold 3 conditions, point-in-time isST, costs 0.25/0.5/1% round-trip):
 - 30 seeds (cold-pick rng seed=0..29). Per seed, rank trades by net return.
 - Remove best K trades (K=1,3,5,10): that slot holds CASH over that trade's window,
   no refill, all other picks/schedule unchanged. Terminal + drawdown recomputed exactly
   by reconstructing each slot's daily equity from its trade list (validated vs engine curve).
 - Concentration = (log fin - log fin_removedK) / log fin, per seed, distribution over 30 seeds.
 - Best 10 weeks: ISO-week log returns of the equity curve; per-seed best-10 share of total
   log return + seed-mean weekly series best-10 list; representative seed (0.5% terminal
   closest to median) best-10 weeks with every trade EXITING in those weeks listed.
   Note weekly equity return is mark-to-market; exiting trades are the realised part only.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (daily_bs-derived, point-in-time isST).
Trials: 1 rule, no parameter search; K in {1,3,5,10} is a sensitivity, not a search.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter, defaultdict

W = os.path.expanduser("~/workspace/18w-work")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)     # sealed limit-up: cannot buy at close
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)    # sealed limit-down: cannot sell
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")
gate_open = int(above[S:E].sum()); gate_closed = (E-S)-gate_open
print(f"GATE days in entry window: open={gate_open} closed={gate_closed} closed_share={gate_closed/(E-S):.3f}")
cn = np.array([int(mask[t].sum()) for t in range(S,E)])
print(f"FUNNEL cold candidates/day med={np.median(cn):.0f} mean={cn.mean():.2f} zero_days={int((cn==0).sum())}")

COSTS = (0.0025, 0.005, 0.01)

def run(K=8, Hd=10, costs=COSTS, nsim=30, start=S, end=E):
    """62 arm A only. Trades recorded with slot: (ent, ex, sym_idx, gross_r, slot)."""
    cold = [None]*T
    for t in range(start, end):
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cold[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; all_trades = []; occ = np.zeros((nsim, end-start+1))
    for k in range(nsim):
        rngc = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = []
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+r-np.array(costs)); hold[j] = -1; tl.append((ent[j], t, i, r, j))
            if t < end and above[t] and cold[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cold[t] if i not in held]
                    pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0); occ[k, t-start] = sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        curves.append(eq); all_trades.append(tl)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), trades=all_trades,
                occ=occ, start=start, end=end)

def reconstruct(trades, cost, remove_ids, start, end, K=8):
    """Daily equity with removed trades replaced by cash in-slot (no refill)."""
    L_ = end-start+1; eq = np.zeros(L_)
    by_slot = defaultdict(list)
    for tid, tr in enumerate(trades): by_slot[tr[4]].append((tid, tr))
    for j in range(K):
        val = np.full(L_, 1.0/K); cap = 1.0/K; cur = 0  # cur = index into val already filled
        for tid, (en, ex, i, r, _j) in sorted(by_slot.get(j, []), key=lambda x: x[1][0]):
            a, b = en-start, ex-start
            val[cur:a] = cap
            if tid in remove_ids:
                val[a:b] = cap
            else:
                val[a:b] = cap * P[en:ex, i]/P[en, i]
                cap = cap*(1+r-cost)
            val[b] = cap; cur = b
        val[cur:] = cap
        eq += val
    return eq

def dist(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return (f"med={np.median(x):.3f} p10={np.percentile(x,10):.3f} p90={np.percentile(x,90):.3f} "
            f"min={x.min():.3f} max={x.max():.3f} n={len(x)}")

def audit(o, label):
    """Removal audit for one run dict; returns dict of arrays keyed (ci,K)."""
    out = {}
    for ci, cost in enumerate(COSTS):
        fin = o['fin'][:, ci]
        print(f"{label} cost {cost*100:g}% fin {dist(fin)} mdd_med={np.median(o['mdd'][:,ci]):.3f} "
              f"ntr_med={np.median(o['ntr']):.0f}")
        for Kk in (1, 3, 5, 10):
            rem_fin = np.zeros(30); rem_mdd = np.zeros(30); share = np.zeros(30)
            for k in range(30):
                tl = o['trades'][k]
                order = np.argsort([-tr[3] for tr in tl])  # gross rank = net rank (cost const)
                rm = set(int(x) for x in order[:Kk])
                eq = reconstruct(tl, cost, rm, o['start'], o['end'])
                rem_fin[k] = eq[-1]
                pk = np.maximum.accumulate(eq); rem_mdd[k] = (eq/pk-1).min()
                share[k] = (np.log(fin[k])-np.log(rem_fin[k]))/np.log(fin[k]) if fin[k] > 1 else np.nan
            out[(ci, Kk)] = dict(rem_fin=rem_fin, rem_mdd=rem_mdd, share=share)
            print(f"{label} cost {cost*100:g}% remove_best{Kk} fin {dist(rem_fin)} "
                  f"mdd_med={np.median(rem_mdd):.3f} log_share {dist(share)} "
                  f"ratio_med={np.median(rem_fin/fin):.3f} share_seeds_rem>1={np.mean(rem_fin>1):.3f}")
    return out

A = run()
# validate reconstruction against engine curve (0.5%, seed 0, remove none)
eq0 = reconstruct(A['trades'][0], 0.005, set(), S, E)
print(f"VALIDATE reconstruct vs engine curve seed0 0.5%: max_abs_diff={np.abs(eq0-A['curves'][0,:,1]).max():.2e}")
print(f"FULL occ_mean={A['occ'].mean():.2f}")
aud = audit(A, "FULL")

# per-seed best-trade magnitudes (0.5% net)
for rank in (1, 3, 10):
    vals = []
    for k in range(30):
        rr = sorted([tr[3]-0.005 for tr in A['trades'][k]], reverse=True)
        vals.append(rr[rank-1])
    print(f"BEST_TRADE rank{rank} net0.5% across seeds {dist(vals)}")
# pooled top-10 trades (30 seeds pooled, duplicates across seeds possible, not independent)
pool = [(tr[3]-0.005, k, tr) for k in range(30) for tr in A['trades'][k]]
pool.sort(reverse=True)
print(f"POOLED trades n={len(pool)} mean_net0.5%={np.mean([x[0] for x in pool]):.4f} "
      f"med={np.median([x[0] for x in pool]):.4f} win={np.mean([x[0]>0 for x in pool]):.3f}")
for rnet, k, (en, ex, i, r, j) in pool[:10]:
    print(f"POOLED_TOP seed={k} sym={syms[i]} entry={days[en]} exit={days[ex]} gross={r:.4f} net0.5%={rnet:.4f} slot={j}")
# how often the same symbol is a seed's best-3 member
cnt = Counter()
for k in range(30):
    top3 = sorted(A['trades'][k], key=lambda tr: -tr[3])[:3]
    for en, ex, i, r, j in top3: cnt[syms[i]] += 1
print(f"BEST3 symbol recurrence: distinct_syms={len(cnt)} of 90 slots; most_common={cnt.most_common(8)}")

# ---- weekly analysis (0.5%) ----
dd = np.array(days[S:E+1])
def weekly_from_curves(curves_ci):
    """curves_ci: seeds x days equity -> (week_keys, weeks x seeds log rets)"""
    lr = np.diff(np.log(curves_ci), axis=1); out = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        out[key] = out.get(key, 0) + lr[:, i]
    keys = sorted(out)
    return keys, np.array([out[k] for k in keys])
keys, wa = weekly_from_curves(A['curves'][:, :, 1])
# removed-best3 curves 0.5%
rem_curves = np.array([reconstruct(A['trades'][k], 0.005,
                        set(int(x) for x in np.argsort([-tr[3] for tr in A['trades'][k]])[:3]), S, E)
                       for k in range(30)])
_, wr = weekly_from_curves(rem_curves)
wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk[key] = wk.get(key, 0)+mret[S+1+i]
br = np.array([wk[k] for k in keys])
print(f"WEEKS n={len(keys)}")
for tag, diff in (("62 vs EQW bench", wa.mean(1)-br), ("62_remBest3 vs EQW bench", wr.mean(1)-br),
                  ("62_remBest3 vs 62", wr.mean(1)-wa.mean(1))):
    t, p = stats.ttest_1samp(diff, 0)
    print(f"WEEKLY {tag}: n={len(diff)} mean_weekly_diff={diff.mean():.5f} t={t:.2f} p={p:.4f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
# best-10-weeks share per seed + seed-mean
for tag, wmat in (("62", wa), ("62_remBest3", wr)):
    shares = []
    for k in range(30):
        tot = wmat[:, k].sum(); top10 = np.sort(wmat[:, k])[-10:].sum()
        shares.append(top10/tot if tot > 0 else np.nan)
    print(f"BEST10WEEKS share of total log {tag} per-seed {dist(shares)}")
    sm = wmat.mean(1)
    print(f"BEST10WEEKS share seed-mean series {tag}: top10_log={np.sort(sm)[-10:].sum():.4f} "
          f"total_log={sm.sum():.4f} share={np.sort(sm)[-10:].sum()/sm.sum():.3f} "
          f"top1_share={sm.max()/sm.sum():.3f} worst10_log={np.sort(sm)[:10].sum():.4f}")
# seed-mean best-10 weeks list + pooled exiting trades in those weeks
sm = wa.mean(1); best_idx = np.argsort(sm)[-10:][::-1]
week_of_day = {}
for i, x in enumerate(dd):
    week_of_day[i] = dt.date.fromisoformat(x).isocalendar()[:2]
for rank, wi in enumerate(best_idx, 1):
    key = keys[wi]
    wdays = [dd[i] for i in range(len(dd)) if week_of_day[i] == key]
    exits = [(tr[3]-0.005, k, tr) for k in range(30) for tr in A['trades'][k]
             if week_of_day[tr[1]-S] == key]
    exits.sort(reverse=True)
    print(f"BESTWEEK rank{rank} {key[0]}-W{key[1]:02d} days={wdays[0]}..{wdays[-1]} "
          f"seedmean_log={sm[wi]:.4f} seedmean_pct={np.exp(sm[wi])-1:.4f} "
          f"seed_med_log={np.median(wa[wi]):.4f} bench_log={br[wi]:.4f} "
          f"pooled_exits={len(exits)} exit_net_mean={np.mean([e[0] for e in exits]) if exits else float('nan'):.4f} "
          f"exit_net_med={np.median([e[0] for e in exits]) if exits else float('nan'):.4f}")
    for rnet, k, (en, ex, i, r, j) in exits[:3]:
        print(f"  BESTWEEK_TOPEXIT seed={k} sym={syms[i]} entry={days[en]} exit={days[ex]} net0.5%={rnet:.4f}")

# representative seed: 0.5% terminal closest to median
fin05 = A['fin'][:, 1]; rep = int(np.argmin(np.abs(fin05-np.median(fin05))))
print(f"REP_SEED seed={rep} fin0.5%={fin05[rep]:.3f} (median {np.median(fin05):.3f}) ntr={len(A['trades'][rep])}")
rep_top10 = sorted(A['trades'][rep], key=lambda tr: -tr[3])[:10]
for rank, (en, ex, i, r, j) in enumerate(rep_top10, 1):
    print(f"REP_BESTTRADE rank{rank} sym={syms[i]} entry={days[en]} exit={days[ex]} gross={r:.4f} net0.5%={r-0.005:.4f} slot={j}")
rep_w = wa[:, rep]; rep_best = np.argsort(rep_w)[-10:][::-1]
for rank, wi in enumerate(rep_best, 1):
    key = keys[wi]
    wdays = [dd[i] for i in range(len(dd)) if week_of_day[i] == key]
    exits = sorted([tr for tr in A['trades'][rep] if week_of_day[tr[1]-S] == key],
                   key=lambda tr: -tr[3])
    print(f"REP_BESTWEEK rank{rank} {key[0]}-W{key[1]:02d} days={wdays[0]}..{wdays[-1]} "
          f"log={rep_w[wi]:.4f} pct={np.exp(rep_w[wi])-1:.4f} bench_log={br[wi]:.4f} n_exits={len(exits)}")
    for en, ex, i, r, j in exits:
        print(f"  REP_EXIT sym={syms[i]} entry={days[en]} exit={days[ex]} gross={r:.4f} net0.5%={r-0.005:.4f} slot={j}")

# yearly (continuous, 0.5%) original vs remBest3
for tag, curves in (("62", A['curves'][:, :, 1]), ("62_remBest3", rem_curves)):
    yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        i0 = max(idx[0]-1, 0)
        rr = curves[:, idx[-1]]/curves[:, i0]-1 if y > 2021 else curves[:, idx[-1]]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")

# two segments standalone + removal inside segment
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    o = run(start=s0, end=e0)
    audit(o, f"SEGMENT {seg}")

print("NOTE: removal = cash in-slot, no refill, other picks unchanged (schedule held fixed); "
      "weekly return is mark-to-market, exiting trades are realised part only; "
      "pooled trades overlap / repeat across seeds, not independent; close-fill slippage 未核实.")
