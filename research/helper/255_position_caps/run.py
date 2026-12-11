#!/usr/bin/env python3
"""Item 255: position caps on cold-pool rule 62 (D+gate lag1).
Grid: single-name cap w in {5%,10%,20%} x max simultaneous holdings Kmax in {5,10,20},
plus baseline 62 (8 slots x 12.5%).

SIZING ASSUMPTION (caps are upper bounds, a sizing rule must be stated):
  Primary "pool" accounting: each new position is sized AT the single-name cap,
  alloc = w * equity (marked at entry-day close, after that day's exits),
  subject to (a) holdings < Kmax and (b) cash >= alloc (full-size only, no partial).
  Cash earns 0. No trimming/rebalancing: a position may drift above w after entry.
  Cells with w*Kmax=1 (5%x20, 10%x10, 20%x5) are sizing-unambiguous; off-diagonal
  cells depend on this assumption (e.g. 20%x20 is cash-limited to ~5 full positions;
  under an equal-weight 1/Kmax sizing it would instead size 5% -- not run, flagged).
  Cash drag is explicit: uninvested cash (candidate shortage, Kmax, or cash<alloc)
  sits at 0 return; avg cash% / avg invested% reported per cell.
Baseline bridge: "slot" accounting exactly as helper-236 (K=8 slots, each starts
  1/8 of initial capital, compounds independently, no cross-slot cash reuse)
  must reproduce 62 terminal 2.535 @0.5%; "pool" baseline w=12.5%,Kmax=8 shows the
  accounting difference (positions sized on current equity, exit proceeds reusable).
Engine otherwise identical to helper-236/62: T signal, T+1 close buy (entry-day
  recheck eligibility/traded/not limit-up-sealed, gate open), hold 10d close sell,
  limit-down-sealed/suspended exit delayed, r20 top40% & amt20 lowest20% &
  off60 deepest20% within eligible pool, main-board, price>=3, real daily isST
  excluded, listed>=120d, roundtrip cost deducted at exit.
Trials: 9 grid cells + pool baseline + slot baseline = 11 configs x 30 seeds;
  full window x 3 costs (0.25/0.5/1%), segments 2021-23/2024-26 @0.5% only.
  No parameter search; grid fixed by task. Seeds 0-29 paired across configs
  Candidate priority order each day is seeded by (seed, day) only, identical across
  pool configs, so cell deltas are paired (fills differ, priority does not).
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
for f in ["data/cache_full5_v2.npz", "bs_aligned_v2.npz"]:
    print(f"dep {f}: exists={os.path.exists(os.path.join(W, f))}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"main-board syms {int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
        & (amt20 > 0) & main & (Cf >= 3) & (~ISST))

def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
cand_per_day = mask[s0:e0+1].sum(1)
print(f"FUNNEL window_days={e0-s0+1} elig_mean={elig[s0:e0+1].sum(1).mean():.1f} "
      f"cand_mean={cand_per_day.mean():.2f} cand_median={np.median(cand_per_day):.0f} "
      f"zero_cand_days={int((cand_per_day==0).sum())} gate_open_frac={above[s0:e0+1].mean():.3f}")

def candidates(mask_, start, end, lag=1):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = {}
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-lag] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    return s, e, cands

def run_pool(w, Kmax, cost, start="2021-01-04", end="2026-11-30", nsim=30,
             mask_=None, curve=False, collect_amt=False):
    """Cash-pool accounting: alloc=w*equity at entry, cash>=alloc, holdings<Kmax."""
    if mask_ is None: mask_ = mask
    s, e, cands = candidates(mask_, start, end)
    fin = np.zeros(nsim); mdd = np.zeros(nsim); ntr = np.zeros(nsim)
    avg_cash = np.zeros(nsim); avg_hold = np.zeros(nsim); max_hold = np.zeros(nsim)
    frac_at_kmax = np.zeros(nsim); cash_block_days = np.zeros(nsim)
    slot_block_days = np.zeros(nsim); max_single_w = np.zeros(nsim)
    curves = []; amts = []
    for k in range(nsim):
        cash = 1.0; pos = []  # [sym, entry_t, alloc, exit_t]
        eq = np.zeros(e-s+1); cashpct = np.zeros(e-s+1); nhold = np.zeros(e-s+1)
        ntl = 0; cbd = 0; sbd = 0; msw = 0.0
        for t in range(s, e+1):
            keep = []
            for (i, ent, alloc, exd) in pos:
                if t >= exd and ((traded[t, i] and not dnS[t, i]) or t == e):
                    cash += alloc * (P[t, i]/P[ent, i] - cost); ntl += 1
                else:
                    keep.append([i, ent, alloc, exd])
            pos = keep
            if t < e and t in cands:
                held = {p[0] for p in pos}
                cl = [i for i in cands[t] if i not in held]
                if cl and len(pos) >= Kmax:
                    sbd += 1
                elif cl:
                    equity = cash + sum(a*P[t, i]/P[ent, i] for i, ent, a, _ in pos)
                    alloc = w * equity
                    prng = np.random.default_rng([k, t])
                    order = [cl[i] for i in prng.permutation(len(cl))] if len(cl) > 1 else cl
                    blocked = False
                    for i in order:
                        if len(pos) >= Kmax: break
                        if cash < alloc:
                            blocked = True; break
                        cash -= alloc; pos.append([int(i), t, alloc, t+10])
                        if collect_amt: amts.append(amt20[t, i])
                    if blocked: cbd += 1
            vals = [a*P[t, i]/P[ent, i] for i, ent, a, _ in pos]
            equity = cash + sum(vals)
            eq[t-s] = equity; cashpct[t-s] = cash/equity if equity > 0 else 1.0
            nhold[t-s] = len(pos)
            if vals and equity > 0: msw = max(msw, max(vals)/equity)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq)
        mdd[k] = (eq/pk-1).min(); ntr[k] = ntl
        avg_cash[k] = cashpct.mean(); avg_hold[k] = nhold.mean()
        max_hold[k] = nhold.max(); frac_at_kmax[k] = (nhold >= Kmax).mean()
        cash_block_days[k] = cbd; slot_block_days[k] = sbd; max_single_w[k] = msw
        if curve: curves.append(eq)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, avg_cash=avg_cash, avg_hold=avg_hold,
               max_hold=max_hold, frac_at_kmax=frac_at_kmax,
               cash_block_days=cash_block_days, slot_block_days=slot_block_days,
               max_single_w=max_single_w, s=s, e=e, amts=np.array(amts))
    if curve: out["curves"] = np.array(curves)
    return out

def run_slot(K, w_slot, cost, start="2021-01-04", end="2026-11-30", nsim=30,
             mask_=None, curve=False):
    """Helper-236 slot accounting: K slots each start w_slot, idle cash 1-K*w_slot."""
    if mask_ is None: mask_ = mask
    s, e, cands = candidates(mask_, start, end)
    idle = max(0.0, 1.0 - K*w_slot)
    fin = np.zeros(nsim); mdd = np.zeros(nsim); ntr = np.zeros(nsim)
    avg_cash = np.zeros(nsim); avg_hold = np.zeros(nsim); max_hold = np.zeros(nsim)
    curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full(K, w_slot); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros(e-s+1); cashpct = np.zeros(e-s+1); nhold = np.zeros(e-s+1); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                    cap[j] *= (P[t, i]/P[ent[j], i] - cost); hold[j] = -1; ntl += 1
            if t < e and t in cands:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+10
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = idle + v.sum()
            cashpct[t-s] = (idle + sum(cap[j] for j in range(K) if hold[j] < 0))/eq[t-s]
            nhold[t-s] = sum(1 for j in range(K) if hold[j] >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq)
        mdd[k] = (eq/pk-1).min(); ntr[k] = ntl
        avg_cash[k] = cashpct.mean(); avg_hold[k] = nhold.mean(); max_hold[k] = nhold.max()
        if curve: curves.append(eq)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, avg_cash=avg_cash, avg_hold=avg_hold,
               max_hold=max_hold, s=s, e=e)
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o):
    f, md = o["fin"], o["mdd"]
    r = dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
             p90=round(float(np.percentile(f, 90)), 3),
             mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])),
             avg_cash_pct=round(float(np.median(o["avg_cash"]))*100, 1),
             avg_hold=round(float(np.median(o["avg_hold"])), 2),
             max_hold_med=int(np.median(o["max_hold"])))
    if "frac_at_kmax" in o:
        r.update(frac_days_at_kmax=round(float(np.median(o["frac_at_kmax"])), 3),
                 cash_block_days_med=int(np.median(o["cash_block_days"])),
                 slot_block_days_med=int(np.median(o["slot_block_days"])),
                 max_single_w_med=round(float(np.median(o["max_single_w"])), 3))
    return r

COSTS = (0.0025, 0.005, 0.01)
CONFIGS = [("pool_w5_K5", 0.05, 5), ("pool_w5_K10", 0.05, 10), ("pool_w5_K20", 0.05, 20),
           ("pool_w10_K5", 0.10, 5), ("pool_w10_K10", 0.10, 10), ("pool_w10_K20", 0.10, 20),
           ("pool_w20_K5", 0.20, 5), ("pool_w20_K10", 0.20, 10), ("pool_w20_K20", 0.20, 20),
           ("pool_baseline_w12.5_K8", 0.125, 8)]
results = {}
for name, w, K in CONFIGS:
    o05 = run_pool(w, K, 0.005, collect_amt=(name == "pool_baseline_w12.5_K8"))
    r = dict(w=w, Kmax=K, max_invested_if_full=round(min(1.0, w*K), 3),
             costs={f"cost{c}": summ(run_pool(w, K, c)) if c != 0.005 else summ(o05)
                    for c in COSTS},
             seg2021_23=summ(run_pool(w, K, 0.005, end="2023-12-29")),
             seg2024_26=summ(run_pool(w, K, 0.005, start="2024-01-02")))
    results[name] = r
    print(f"CONFIG {name}: {r}", flush=True)
    if name == "pool_baseline_w12.5_K8" and len(o05["amts"]):
        a = o05["amts"]
        print(f"CAPACITY entered amt20 (Cf*V units, yuan if V in shares -- unit 未核实): "
              f"n={len(a)} median={np.median(a):.3e} p25={np.percentile(a,25):.3e} "
              f"p75={np.percentile(a,75):.3e}")

# slot baseline bridge (must reproduce helper-236 / 62: 2.535 @0.5%)
slot = {c: run_slot(8, 0.125, c, curve=(c == 0.005)) for c in COSTS}
r = dict(w=0.125, Kmax=8, accounting="slot",
         costs={f"cost{c}": summ(slot[c]) for c in COSTS},
         seg2021_23=summ(run_slot(8, 0.125, 0.005, end="2023-12-29")),
         seg2024_26=summ(run_slot(8, 0.125, 0.005, start="2024-01-02")))
results["slot_baseline_62"] = r
print(f"CONFIG slot_baseline_62: {r}", flush=True)

bm = results["slot_baseline_62"]["costs"]["cost0.005"]
pm = results["pool_baseline_w12.5_K8"]["costs"]["cost0.005"]
for name, r in results.items():
    c = r["costs"]["cost0.005"]
    print(f"DELTA_vs_slot62 {name}: med {c['med']} ({c['med']-bm['med']:+.3f}) "
          f"p10 {c['p10']} ({c['p10']-bm['p10']:+.3f}) mdd {c['mdd_med']} "
          f"({c['mdd_med']-bm['mdd_med']:+.3f}) avg_cash% {c['avg_cash_pct']} "
          f"avg_hold {c['avg_hold']} ntr {c['ntr']}")
print(f"BRIDGE pool_baseline vs slot_baseline @0.5%: med {pm['med']} vs {bm['med']} "
      f"({pm['med']-bm['med']:+.3f}) mdd {pm['mdd_med']} vs {bm['mdd_med']}")

# P2 extras on slot baseline: yearly, weekly t, benchmark, random control, rolling
cur = slot[0.005]["curves"]; dts = np.array(days[slot[0.005]["s"]:slot[0.005]["e"]+1]); yr = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dts])[0]; i0 = max(idx[0]-1, 0); i1 = idx[-1]
    rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
    yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
print(f"BASELINE yearly_0.5% med/p10: {yr}")
lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[slot[0.005]["s"]+1:slot[0.005]["e"]+1]; wk = {}
for i, dd in enumerate(dts[1:]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]
    wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
keys = sorted(wk); a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
tt, pp = stats.ttest_rel(a, b)
print(f"BASELINE weekly t vs mainEQW: n_weeks={len(keys)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")
bench = float(lvl[e0]/lvl[s0-1])
bpk = np.maximum.accumulate(lvl[s0:e0+1]); bmdd = float((lvl[s0:e0+1]/bpk-1).min())
print(f"BENCH mainEQW terminal(2021-01-04..2026-11-30, from prev close)={bench:.3f} mdd={bmdd:.3f} "
      f"alt lvl[e]/lvl[s]={lvl[e0]/lvl[s0]:.3f}")
rc = {c: summ(run_slot(8, 0.125, c, mask_=elig)) for c in COSTS}
print(f"RANDOM control gated slot8: {rc}")
print(f"SELECTION contribution 0.5% med diff: {bm['med']-rc[0.005]['med']:.3f}")
cum = 1.0; parts = {}
for y in range(2023, 2027):
    sy = summ(run_slot(8, 0.125, 0.005, start=f"{y}-01-01",
                       end=f"{y}-12-31" if y < 2026 else "2026-11-30"))
    parts[y] = sy; cum *= sy["med"]
print(f"ROLLING fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")
print("TRIALS: 11 configs (9 grid + pool baseline + slot baseline) x 30 seeds; "
      "full window 3 costs, segments 0.5% only; grid fixed by task, no parameter search")
