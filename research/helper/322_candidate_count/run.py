#!/usr/bin/env python3
"""Item 322: 62 candidate-count extremes - empty vs full rules.
Question: on weeks/days when the 62 cold pool is too small or too large,
does staying empty / concentrating to full exposure / throttling / splitting
change terminal value vs base 62?
62 = cold pool (r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2), T signal,
T+1 close buy (entry-day recheck elig/traded/not sealed limit-up, gate:
main-board EQW above 20d MA), hold 10 trading days close sell (sealed
limit-down/suspension defer), 8 slots weight 1/8, empty slots cash.
n_cand = entry-day pool size after recheck, excluding currently held names,
on gate-open days. Thresholds fixed a priori as round numbers (few <2/<4,
many >=12) before seeing arm outcomes. Arms (7 + 1 anchor, x3 costs, 30 seeds):
 BASE          partial fill, rest cash (common permutation stream)
 BASE_EXACT    original item-292/295 rng.choice stream (anchor, must =2.535)
 FEW_SKIP2     n_cand<2: no entry that day (stay empty)
 FEW_SKIP4     n_cand<4: no entry that day
 FEW_CONC      picks<free slots: free-slot capital spread equally over picks
               (full exposure of free capital, fewer names; exit proceeds
               credited back equally to funding slots)
 MANY_THROTTLE n_cand>=12: fill only ceil(free/2) slots
 MANY_SPLIT    n_cand>=12: each free slot split into 2 half positions
               (more names, same exposure; needs 2*free candidates else base)
 COMBO         FEW_SKIP4 + MANY_SPLIT
All non-anchor arms share a per-day random permutation stream (seed 0..29)
so picks are nested across arms given same state. Costs 0.25/0.5/1% round-trip.
Main board, point-in-time isST, incl. delisted, listed>=120d, price>=3,
no |R|>25% in 60d. Data cache_full5_v2.npz + bs_aligned_v2.npz.
Trials: 7 rules x 3 costs pre-fixed, no parameter search. Paper only.
"""
import os, datetime as dt, math
import numpy as np, pandas as pd
from scipy import stats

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
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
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
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")
print(f"GATE open={int(above[S:E].sum())} closed={int((~above[S:E]).sum())}")

# entry-day pool (before held-exclusion) for funnel / week classification
pool = {}
for t in range(S, E):
    pool[t] = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
gate_days = [t for t in range(S, E) if above[t]]
nc = np.array([len(pool[t]) for t in gate_days])
print(f"FUNNEL gate-open entry pool n_cand: days={len(gate_days)} med={np.median(nc):.0f} mean={nc.mean():.2f} "
      f"p10={np.percentile(nc,10):.0f} p90={np.percentile(nc,90):.0f} max={nc.max()} "
      f"zero={int((nc==0).sum())} lt2={int((nc<2).sum())} lt4={int((nc<4).sum())} ge12={int((nc>=12).sum())} "
      f"shares lt2={np.mean(nc<2):.3f} lt4={np.mean(nc<4):.3f} ge12={np.mean(nc>=12):.3f}")
# weeks by mean n_cand on gate-open days
wk_pool = {}
for t in gate_days:
    k = dt.date.fromisoformat(days[t]).isocalendar()[:2]
    wk_pool.setdefault(k, []).append(len(pool[t]))
wk_mean = {k: float(np.mean(v)) for k, v in wk_pool.items()}
all_weeks = sorted({dt.date.fromisoformat(x).isocalendar()[:2] for x in days[S:E+1]})
for lo, hi, tag in ((0,2,'few<2'),(2,4,'2-4'),(4,8,'4-8'),(8,12,'8-12'),(12,1e9,'many>=12')):
    ks = [k for k, v in wk_mean.items() if lo <= v < hi]
    print(f"WEEKCLASS {tag}: weeks={len(ks)} share_of_gate_weeks={len(ks)/max(len(wk_mean),1):.3f}")
print(f"WEEKCLASS gate_weeks={len(wk_mean)} all_weeks={len(all_weeks)} weeks_no_gate_day={len(all_weeks)-len(wk_mean)}")

ARMS = ("BASE","BASE_EXACT","FEW_SKIP2","FEW_SKIP4","FEW_CONC","MANY_THROTTLE","MANY_SPLIT","COMBO")
K = 8; Hd = 10; COSTS = (0.0025, 0.005, 0.01)

def run(arm, nsim=30, start=S, end=E):
    nc_ = len(COSTS); fin = np.zeros((nsim, nc_)); mdd = np.zeros((nsim, nc_))
    ntr = np.zeros(nsim); curves = []; all_trades = []
    expo = np.zeros(nsim); npos = np.zeros(nsim); stats_c = np.zeros((nsim, 4))  # skip_days, conc_days, throttle_days, split_days
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cash = np.full((K, nc_), 1.0/K)          # free capital per slot per cost track
        pos = []  # dict: i, ent, exd, fund=[(slot, amount_vec)], n_cand
        eq = np.zeros((end-start+1, nc_)); tl = []
        expo_days = 0.0; npos_days = 0.0
        for t in range(start, end+1):
            # exits
            still = []
            for p in pos:
                i = p['i']
                if t >= p['exd'] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[p['ent'], i] - 1
                    for j, amt in p['fund']:
                        cash[j] += amt * (1 + r - np.array(COSTS))
                    tl.append((p['ent'], t, i, r, p['n_cand']))
                else:
                    still.append(p)
            pos = still
            # entries
            if t < end and above[t]:
                held = {p['i'] for p in pos}
                # a slot is free if it funds no open position
                busy = {j for p in pos for j, _ in p['fund']}
                free = [j for j in range(K) if j not in busy]
                cl = [int(i) for i in pool.get(t, []) if int(i) not in held] if start == S else \
                     [int(i) for i in np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0] if int(i) not in held]
                n_cand = len(cl)
                if free and n_cand:
                    skip = (arm == "FEW_SKIP2" and n_cand < 2) or (arm in ("FEW_SKIP4","COMBO") and n_cand < 4)
                    if skip:
                        stats_c[k, 0] += 1
                    else:
                        if arm == "BASE_EXACT":
                            pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                            order = [int(x) for x in pick]
                        else:
                            order = [int(x) for x in rng.permutation(cl)]
                        if arm == "MANY_THROTTLE" and n_cand >= 12:
                            use = free[:math.ceil(len(free)/2)]; stats_c[k, 2] += 1
                            picks = order[:len(use)]
                            for j, i in zip(use, picks):
                                amt = cash[j].copy(); cash[j] = 0
                                pos.append(dict(i=i, ent=t, exd=t+Hd, fund=[(j, amt)], n_cand=n_cand))
                        elif arm in ("MANY_SPLIT","COMBO") and n_cand >= 12 and n_cand >= 2*len(free):
                            stats_c[k, 3] += 1
                            picks = order[:2*len(free)]
                            for s_, j in enumerate(free):
                                for i in picks[2*s_:2*s_+2]:
                                    amt = cash[j].copy()/2
                                    pos.append(dict(i=i, ent=t, exd=t+Hd, fund=[(j, amt)], n_cand=n_cand))
                                cash[j] = 0
                        elif arm == "FEW_CONC" and n_cand < len(free):
                            stats_c[k, 1] += 1
                            picks = order[:n_cand]
                            for i in picks:
                                fund = []
                                for j in free:
                                    amt = cash[j].copy()/len(picks); fund.append((j, amt))
                                pos.append(dict(i=i, ent=t, exd=t+Hd, fund=fund, n_cand=n_cand))
                            for j in free: cash[j] = 0
                        else:
                            picks = order[:len(free)]
                            for j, i in zip(free, picks):
                                amt = cash[j].copy(); cash[j] = 0
                                pos.append(dict(i=i, ent=t, exd=t+Hd, fund=[(j, amt)], n_cand=n_cand))
            v = cash.sum(0).copy(); pv = np.zeros(nc_)
            for p in pos:
                val = sum(amt for _, amt in p['fund']) * P[t, p['i']]/P[p['ent'], p['i']]
                v += val; pv += val
            eq[t-start] = v
            expo_days += float(pv[1]/v[1]) if v[1] > 0 else 0
            npos_days += len(pos)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0)
        ntr[k] = len(tl); curves.append(eq); all_trades.append(tl)
        expo[k] = expo_days/(end-start+1); npos[k] = npos_days/(end-start+1)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), trades=all_trades,
                expo=expo, npos=npos, stats=stats_c, start=start, end=end)

def summ(o, ci=1):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f}")

res = {}
for arm in ARMS:
    o = run(arm); res[arm] = o
    for ci, c in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
        print(f"FULL {arm} cost={c} {summ(o,ci)} ntr_med={np.median(o['ntr']):.0f} "
              f"expo_mean={o['expo'].mean():.3f} npos_mean={o['npos'].mean():.2f} "
              f"skip_d={np.median(o['stats'][:,0]):.0f} conc_d={np.median(o['stats'][:,1]):.0f} "
              f"thr_d={np.median(o['stats'][:,2]):.0f} split_d={np.median(o['stats'][:,3]):.0f}", flush=True)

for arm in ARMS:
    if arm == "BASE": continue
    d = res[arm]['fin'][:,1] - res['BASE']['fin'][:,1]
    ratio = res[arm]['fin'][:,1]/res['BASE']['fin'][:,1]
    print(f"PAIRED {arm} minus BASE (same seed,0.5%): diff_med={np.median(d):.3f} ratio_med={np.median(ratio):.3f} "
          f"share_above={np.mean(d>0):.3f}")

# base trades by entry n_cand bucket (pooled seeds, descriptive)
for lo, hi, tag in ((0,2,'<2'),(2,4,'2-3'),(4,8,'4-7'),(8,12,'8-11'),(12,10**9,'>=12')):
    rr = np.array([x[3]-0.005 for tl in res['BASE']['trades'] for x in tl if lo <= x[4] < hi])
    if len(rr):
        print(f"TRADES_BY_NCAND {tag}: pooled_n={len(rr)} share={len(rr)/sum(len(tl) for tl in res['BASE']['trades']):.3f} "
              f"net0.5 mean={rr.mean():.4f} med={np.median(rr):.4f} win={np.mean(rr>0):.3f}")

dd = np.array(days[S:E+1])
def weekly(o, ci=1):
    cur = o['curves'][:,:,ci]; out = {}
    lr = np.diff(np.log(np.maximum(cur,1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        out[key] = out.get(key, 0) + lr[:, i]
    return out
wk_b = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk_b[key] = wk_b.get(key, 0) + mret[S+1+i]
keys = sorted(wk_b); br = np.array([wk_b[k] for k in keys])
wb = weekly(res['BASE']); wbase = np.array([wb[k] for k in keys]).mean(1)
# base weekly return by candidate-supply week class
for lo, hi, tag in ((0,2,'few<2'),(2,4,'2-4'),(4,8,'4-8'),(8,12,'8-12'),(12,1e9,'many>=12')):
    idx = [i for i, k in enumerate(keys) if k in wk_mean and lo <= wk_mean[k] < hi]
    if idx:
        print(f"WEEKRET_BASE {tag}: weeks={len(idx)} mean_logret={wbase[idx].mean():.5f} bench={br[idx].mean():.5f} "
              f"diff={wbase[idx].mean()-br[idx].mean():.5f}")
for arm in ARMS:
    w = np.array([weekly(res[arm])[k] for k in keys]).mean(1)
    for tag, diff in ((f"{arm} vs EQW", w-br), (f"{arm} vs BASE", w-wbase)):
        if arm == "BASE" and tag.endswith("vs BASE"): continue
        t_, p_ = stats.ttest_1samp(diff, 0)
        print(f"WEEKLY {tag}: n={len(diff)} mean_diff={diff.mean():.5f} t={t_:.2f} p={p_:.4f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")

for arm in ARMS:
    cur = res[arm]['curves'][:,:,1]; yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        i0 = max(idx[0]-1, 0); rr = cur[:, idx[-1]]/cur[:, i0]-1 if y > 2021 else cur[:, idx[-1]]-1
        yr[y] = (round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    print(f"YEARLY {arm} 0.5% med/p10: {yr}")

def seg_run(arm, a, b):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    return run(arm, start=s0, end=e0)
for seg, a, b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    for arm in ARMS:
        print(f"SEGMENT {seg} {arm} standalone 0.5%: {summ(seg_run(arm,a,b),1)}", flush=True)

print("NOTE: thresholds round-number pre-fixed, 7 rules x3 costs, no search; pooled trades repeat seeds (not independent); "
      "weekly t seed-mean, 10d overlap => optimistic; close-fill slippage 未核实; FEW_CONC raises single-name weight "
      "(capacity/slippage at larger weight 未核实); paper only, no orders.")
