#!/usr/bin/env python3
"""2018: 62 cold-pool rule (D+gate lag1) delist/long-NaN zero accounting vs original.

Rule reproduced from helper 62 report/run.py (62_cold_final): 8 slots, daily,
hold 10d, signal mask r20p>0.6 & amtp<=0.2 & offp<=0.2 on eligible pool
(main board, traded, nhist>=120, price>=3, non-ST point-in-time, no |ret|>25%
in 60d), entry T+1 close if main-board EQW above 20d MA on entry day,
not limit-up-sealed, eligible on entry day; exit at entry+10 close, defer if
limit-down-sealed/suspended. 30 seeds, costs 0.25/0.5/1%.

Original accounting flaw: Cf forward-filled, R=0 on NaN, P=cumprod(1+Rc);
a stock that stops trading during hold is exited only at segment end e
(forced, `or t==e`) at its frozen last price; late entries still held at e
are marked at frozen price. Delisting loss beyond last print never booked.

Zero variants (paired: identical picks/slot occupancy/rng, only accounting):
- delist20 (headline): held stock not traded at exit/end, never trades again
  in panel after e, and gap e-last_traded>=20 trading days -> value 0
  (marking zero from last_traded+20). Sensitivities gap>=1, >=60.
- longnan60 / longnan20: a run of >=60 (resp. 20) consecutive non-traded
  days during hold (even if it later resumes) -> value 0 from trigger day.
Zero trade: slot capital *= 0 (no extra cost beyond -100%).
Note delist classification uses post-e panel (ex-post accounting correction);
for full/2024-26 e=2026-11-30 panel ends 2026-12-08, follow-up is short,
hence the gap>=20 requirement in headline.
"""
import os
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# non-traded run length ending at t; last traded day in panel
runlen = np.zeros((T, N), dtype=np.int32)
for t in range(T):
    runlen[t] = np.where(traded[t], 0, (runlen[t-1]+1 if t else 1))
last_traded = np.full(N, -1)
for i in range(N):
    idx = np.where(traded[:, i])[0]
    if len(idx): last_traded[i] = idx[-1]

def trigger(mode, thr, i, ent, exit_t, e):
    """Return trigger day (value zero from then) or None. exit_t may be e (mark)."""
    if mode == "orig": return None
    if mode == "delist":
        lt = last_traded[i]
        # not traded at end of hold, never resumes after e, gap at e >= thr
        if lt < exit_t and lt <= e and e - lt >= thr and not traded[e+1:, i].any():
            return min(lt + thr, e)
        return None
    if mode == "longnan":
        seg = runlen[ent:exit_t+1, i]
        hit = np.where(seg >= thr)[0]
        return ent + int(hit[0]) if len(hit) else None
    raise ValueError(mode)

def run(mode="orig", thr=20, K=8, Hd=10, lag=1, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask[t-lag] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    nzero = np.zeros(nsim); zero_syms = set(); examples = []; diags=[]
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0; counted = set()
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    trg = trigger(mode, thr, i, ent[j], t, e)
                    if trg is not None:
                        cap[j] = 0.0
                        if (j, ent[j], i) not in counted:
                            counted.add((j, ent[j], i)); zero_syms.add(syms[i])
                            if len(examples) < 15 and k == 0:
                                examples.append((syms[i], days[ent[j]], days[t],
                                                 days[last_traded[i]] if last_traded[i] >= 0 else None,
                                                 int(runlen[t, i])))
                    else:
                        r = P[t, i]/P[ent[j], i]-1
                        cap[j] *= (1+r-np.array(costs))
                    if k == 0:
                        diags.append((syms[i], days[ent[j]], days[t], t-exd[j],
                                      int(runlen[ent[j]:t+1, i].max()),
                                      bool(traded[t, i]), int(last_traded[i]-t)))
                    hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0:
                    trg = trigger(mode, thr, i, ent[j], e, e) if mode == "delist" else \
                          trigger(mode, thr, i, ent[j], t, e)
                    if trg is not None and t >= trg:
                        v[j] = 0.0
                        if t == e and (j, ent[j], i) not in counted:
                            counted.add((j, ent[j], i)); zero_syms.add(syms[i])
                    else:
                        v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0)
        ntr[k] = ntl; nzero[k] = len(counted)
    return dict(fin=fin, mdd=mdd, ntr=ntr, nzero=nzero, zero_syms=sorted(zero_syms),
                examples=examples, diags=diags, s=s, e=e)

def summ(o, ci=1):
    f = o["fin"][:, ci]
    return (f"med {np.median(f):.3f} p10 {np.percentile(f,10):.3f} p90 {np.percentile(f,90):.3f} "
            f"mdd_med {np.median(o['mdd'][:,ci]):.3f} ntr_med {int(np.median(o['ntr']))} "
            f"nzero_med {np.median(o['nzero']):.0f} nzero_max {int(o['nzero'].max())}")

SEGS = [("full 2021-01-04..2026-11-30", {}),
        ("2021-23", dict(end="2023-12-29")),
        ("2024-26", dict(start="2024-01-02"))]
MODES = [("orig", 0), ("delist", 20), ("delist", 1), ("delist", 60),
         ("longnan", 60), ("longnan", 20), ("longnan", 10)]
res = {}
for seg, kw in SEGS:
    print(f"\n=== {seg} (0.5% cost unless noted) ===")
    for mode, thr in MODES:
        o = run(mode, thr, **kw); res[(seg, mode, thr)] = o
        name = mode if mode == "orig" else f"{mode}{thr}"
        print(f"{name:12s} {summ(o)}  zero_syms_allseeds {len(o['zero_syms'])} {o['zero_syms'][:12]}")
        if mode in ("orig", "delist") and thr in (0, 20):
            for ci, c in enumerate((0.0025, 0.005, 0.01)):
                print(f"             cost {c}: med {np.median(o['fin'][:,ci]):.3f} p10 {np.percentile(o['fin'][:,ci],10):.3f}")
    o0, o1 = res[(seg, "orig", 0)], res[(seg, "delist", 20)]
    print(f"DIFF delist20-orig med {np.median(o1['fin'][:,1])-np.median(o0['fin'][:,1]):+.3f} "
          f"paired med diff {np.median(o1['fin'][:,1]-o0['fin'][:,1]):+.3f} "
          f"seeds affected {int((o1['nzero']>0).sum())}/30")
    if o1["examples"]:
        print("examples seed0 (sym entry exit last_traded runlen_at_exit):", o1["examples"])

for seg, kw in SEGS:
    dg = res[(seg, "orig", 0)]["diags"]
    gaps = np.array([x[4] for x in dg]); delays = np.array([x[3] for x in dg])
    print(f"DIAG {seg} seed0 trades {len(dg)} max_gap_in_hold max {gaps.max()} "
          f"gap>=5 {(gaps>=5).sum()} gap>=10 {(gaps>=10).sum()} gap>=20 {(gaps>=20).sum()} "
          f"exit_delay>0 {(delays>0).sum()} delay_max {delays.max()} "
          f"exit_not_traded {sum(1 for x in dg if not x[5])} "
          f"last_traded_within_60d_after_exit {sum(1 for x in dg if 0 <= x[6] <= 60)}")
    print("  worst gaps:", sorted(dg, key=lambda x: -x[4])[:5])
# pool exposure: signal-day candidates whose last trade is within 60d after signal
s0 = days.index("2021-01-04"); e0 = max(i for i,x in enumerate(days) if x <= "2026-11-30")
cand_days = [(t, i) for t in range(s0, e0) for i in np.where(mask[t])[0]]
for h in (10, 20, 60, 250):
    n = sum(1 for t, i in cand_days if t <= last_traded[i] <= t+h and last_traded[i] < T-1)
    print(f"POOL candidate stock-days {len(cand_days)} last_trade within {h}d after signal (and before panel end): {n}")
# funnel: how many main-board stocks stop trading long before panel end
for thr in (20, 60, 250):
    n = int(((main) & (T-1-last_traded >= thr)).sum())
    print(f"FUNNEL main-board syms with no trade in last {thr} panel days: {n}/{int(main.sum())}")
print("DONE")
