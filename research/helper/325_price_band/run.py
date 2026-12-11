#!/usr/bin/env python3
"""Item 325: robustness of strategy 62 after excluding near-boundary 3-4 CNY stocks.
62 = cold picks (r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2) + gate (main-board
EQW level above 20d MA on entry day), 8 slots, T signal / T+1 close buy, hold 10d
close sell (sealed limit-down/suspension defer), costs 0.25/0.5/1% round-trip.
Engine/data identical to items 292/310 (cache_full5_v2 + bs_aligned_v2 PIT isST).
Price = Cf (cache close, forward-filled; same series the >=3 floor uses in 62).

FROZEN arms (no search, 3 arms x 30 seeds, seed=k paired as in 292/310):
  base_ge3        : eligibility floor Cf>=3 (original 62), percentiles within that universe.
  ge4_universe    : floor raised to Cf>=4 in eligibility (signal day AND entry day),
                    percentiles recomputed within the >=4 universe. MAIN robustness arm.
  ge4_entryonly   : base signal/percentiles unchanged; candidates with entry-day Cf<4
                    dropped at entry only. Sensitivity isolating pool-shrink vs re-ranking.
Diagnostics: funnel counts per arm; baseline filled-trade entry-price bands
[3,4)/[4,5)/[5,inf) share + gross 10d return; cold-pool candidate price-band shares.
"""
import os, datetime as dt, hashlib
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
for f in ("data/cache_full5_v2.npz", "bs_aligned_v2.npz"):
    h = hashlib.sha256(open(f"{W}/{f}", "rb").read()).hexdigest()
    print(f"INPUT {f} sha256={h}")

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
base_elig_no_price = main & traded & (nhist >= 120) & (~ISST) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
def make_mask(floor):
    el = base_elig_no_price & (Cf >= floor)
    mk = el & (pct(r20, el) > 0.6) & (pct(amt20, el) <= 0.2) & (pct(off60, el) <= 0.2)
    return el, mk
elig3, mask3 = make_mask(3.0)
elig4, mask4 = make_mask(4.0)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open_entry_days={int(above[S:E].sum())}/{(E-S)}")
# funnel (signal days S-1..E-1 window approx: use S..E)
for tag, el, mk in (("ge3", elig3, mask3), ("ge4", elig4, mask4)):
    print(f"FUNNEL {tag}: elig_per_day_med={np.median(el[S:E].sum(1)):.0f} "
          f"cold_signal_per_day_med={np.median(mk[S:E].sum(1)):.0f} "
          f"cold_signal_total={int(mk[S:E].sum())} elig_total={int(el[S:E].sum())}")
band34 = base_elig_no_price & (Cf >= 3) & (Cf < 4)
print(f"FUNNEL band34_in_elig3: per_day_med={np.median(band34[S:E].sum(1)):.0f} "
      f"share_of_elig3={band34[S:E].sum()/elig3[S:E].sum():.4f}")

def run(mask, elig, entry_floor=None, K=8, Hd=10, costs=(0.0025,0.005,0.01),
        nsim=30, start=S, end=E, collect_trades=False):
    cold = [None]*T
    for t in range(start, end):
        ok = mask[t-1] & traded[t] & ~luS[t] & elig[t]
        if entry_floor is not None: ok = ok & (Cf[t] >= entry_floor)
        idx = np.where(ok)[0]
        if len(idx): cold[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; occ = np.zeros((nsim, end-start+1)); trades = []
    pool_sizes = [len(cold[t]) if (above[t] and cold[t] is not None) else 0 for t in range(start, end)]
    for k in range(nsim):
        rngc = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+r-np.array(costs)); hold[j] = -1; tl += 1
                    if collect_trades: trades.append((ent[j], i, Cf[ent[j], i], r))
            if t < end and above[t] and cold[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cold[t] if i not in held]
                    pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0); occ[k, t-start] = sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = tl
        curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ,
                trades=trades, pool=np.array(pool_sizes))

def summ(o, ci=1):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)),3), p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),
                mdd_med=round(float(np.median(o["mdd"][:,ci])),3), ntr=int(np.median(o["ntr"])))

ARMS = [("base_ge3", mask3, elig3, None),
        ("ge4_universe", mask4, elig4, None),
        ("ge4_entryonly", mask3, elig3, 4.0)]
res = {}
for tag, mk, el, ef in ARMS:
    o = run(mk, el, ef, collect_trades=(tag == "base_ge3")); res[tag] = o
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} "
          f"occ_mean={o['occ'].mean():.2f} pool_gateopen_med={np.median(o['pool'][o['pool']>0]):.0f} "
          f"pool_gateopen_total_cand_days={int(o['pool'].sum())}", flush=True)

base = res["base_ge3"]
# baseline trade price-band diagnostic (pooled 30 seeds, overlapping, not independent)
tr = np.array([(p, r) for _, _, p, r in base["trades"]])
print(f"BASE_TRADES pooled n={len(tr)}")
for lo, hi, lab in ((3,4,"[3,4)"),(4,5,"[4,5)"),(5,np.inf,"[5,inf)")):
    sel = tr[(tr[:,0] >= lo) & (tr[:,0] < hi)]
    if len(sel):
        print(f"BASE_TRADE_BAND {lab}: n={len(sel)} share={len(sel)/len(tr):.4f} "
              f"gross_mean={sel[:,1].mean():.4f} gross_med={np.median(sel[:,1]):.4f} win={np.mean(sel[:,1]>0):.4f}")
# cold-pool candidate price bands (gate-open entry days, base pool)
cand_prices = []
for t in range(S, E):
    if above[t]:
        idx = np.where(mask3[t-1] & traded[t] & ~luS[t] & elig3[t])[0]
        cand_prices.extend(Cf[t, idx].tolist())
cp = np.array(cand_prices)
print(f"POOL base gate-open cand-days n={len(cp)} share_[3,4)={np.mean((cp>=3)&(cp<4)):.4f} "
      f"share_[4,5)={np.mean((cp>=4)&(cp<5)):.4f} share_>=5={np.mean(cp>=5):.4f} med_price={np.median(cp):.2f}")

for tag, *_ in ARMS[1:]:
    o = res[tag]
    for ci, cl in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
        dd_ = o['fin'][:,ci]-base['fin'][:,ci]
        print(f"PAIRED {tag}-base cost {cl}: diff_med={np.median(dd_):.3f} "
              f"ratio_med={np.median(o['fin'][:,ci]/base['fin'][:,ci]):.3f} "
              f"share_seeds_above_base={np.mean(dd_>0):.3f}")

dd = np.array(days[S:E+1])
for tag, *_ in ARMS:
    cur = res[tag]['curves'][:,:,1]; yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        i0 = max(idx[0]-1, 0); rr = cur[:,idx[-1]]/cur[:,i0]-1 if y > 2021 else cur[:,idx[-1]]-1
        yr[y] = (round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")

for seg, a, b in (("2021-23","2021-01-04","2023-12-29"), ("2024-26","2024-01-02","2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    for tag, mk, el, ef in ARMS:
        o = run(mk, el, ef, start=s0, end=e0)
        print(f"SEGMENT {seg} {tag} standalone 0.5%: {summ(o,1)} occ_mean={o['occ'].mean():.2f}", flush=True)

def weekly(o, ci=1):
    cur = o['curves'][:,:,ci]; out = {}
    lr = np.diff(np.log(cur), axis=1)
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        out[key] = out.get(key, 0)+lr[:, i]
    return np.array([out[k] for k in sorted(out)])
wb = weekly(base); wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk[key] = wk.get(key, 0)+mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
for tag, *_ in ARMS:
    w = weekly(res[tag])
    t1, p1 = stats.ttest_1samp(w.mean(1)-br, 0)
    line = f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
    if tag != "base_ge3":
        t2, p2 = stats.ttest_1samp(w.mean(1)-wb.mean(1), 0)
        line += f" | vs base: mean_diff={np.mean(w.mean(1)-wb.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
    print(line)
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print("NOTE: price=Cf cache close (same series as 62 floor; raw unadjusted price 未核实); "
      "pooled trades overlap seeds, not independent; weekly t overlaps 10d holds; "
      "close-fill slippage 未核实; 3 arms frozen, no parameter search.")
