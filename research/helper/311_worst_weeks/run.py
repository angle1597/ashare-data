#!/usr/bin/env python3
"""Item 311: worst-10-weeks trade-by-trade review of strategy 62.
Engine identical to helper-292 arm A (gate-closed cash): main board, point-in-time
isST, T signal / T+1 close buy, hold 10d, 8 slots, cold = r20 pct>0.6 & amt20
pct<=0.2 & off60 pct<=0.2, gate = main-board EQW level above 20d MA.
Path: of 30 seeds (0..29) pick the seed whose 0.5%-cost final value is closest
to the 30-seed median (seed-median path, fixed before inspecting weeks).
Weeks: ISO calendar weeks on the 0.5% equity curve; worst 10 by weekly return.
Excludability: fixed checklist using ONLY info visible at/before entry close
(signal day = entry-1 for percentiles; entry-day close/return known at buy).
Thresholds are generic discipline values, NOT tuned on these weeks; base rates
over ALL trades of the path are printed so post-hoc exclusion cost is visible.
Earnings: not in engine cache (fin_bs.parquet unreadable, no pyarrow) -> 未核实.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
meta = pd.read_csv(f"{W}/data/meta.csv")
name = {r.code.replace(".", ""): r.name for r in meta.itertuples()}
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
pr20, pamt, poff = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = elig & (pr20 > 0.6) & (pamt <= 0.2) & (poff <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")

# extra pre-entry features
vol20 = rsum(np.nan_to_num(V), 20)/20
st60 = rsum(ISST, 60)          # ST days in prior 60 (incl today)
dn5 = rsum(dnS, 5)             # sealed limit-downs in prior 5 (incl today)

def run(seed, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
    rng = np.random.default_rng(seed)
    cap = np.full((K, len(costs)), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    eq = np.zeros((E-S+1, len(costs))); tl = []; occ = np.zeros(E-S+1)
    for t in range(S, E+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == E):
                r = P[t, i]/P[ent[j], i]-1
                cap[j] *= (1+r-np.array(costs)); hold[j] = -1
                tl.append(dict(ent=ent[j], ex=t, i=i, r=r, slot=j))
        if t < E and above[t]:
            cands = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
            free = [j for j in range(K) if hold[j] < 0]
            if free and len(cands):
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-S] = v.sum(0); occ[t-S] = sum(1 for h in hold if h >= 0)
    return eq, tl, occ

runs = [run(k) for k in range(30)]
fin = np.array([r[0][-1] for r in runs])          # 30 x 3 costs
for ci, c in enumerate(("0.25%", "0.5%", "1%")):
    f = fin[:, ci]
    print(f"FULL62 cost {c}: med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f}")
med05 = np.median(fin[:, 1]); seed = int(np.argmin(np.abs(fin[:, 1]-med05)))
eq, trades, occ = runs[seed]
print(f"SEED-MEDIAN PATH seed={seed} fin0.5%={fin[seed,1]:.3f} (30-seed med {med05:.3f}) "
      f"fin0.25%={fin[seed,0]:.3f} fin1%={fin[seed,2]:.3f} ntrades={len(trades)}")
pk = np.maximum.accumulate(eq[:, 1]); print(f"PATH mdd0.5%={(eq[:,1]/pk-1).min():.3f} occ_mean={occ.mean():.2f}")

def flags(tr):
    """Checklist from info visible at entry close. Signal day = ent-1."""
    t, i = tr["ent"], tr["i"]; s = t-1; f = []
    if Cf[t, i] < 5: f.append(f"低价{Cf[t,i]:.2f}<5")
    if pamt[s, i] <= 0.05: f.append(f"极冷amt分位{pamt[s,i]:.3f}<=0.05")
    if off60[s, i] <= -0.40: f.append(f"深回撤off60={off60[s,i]:.2f}<=-0.40")
    if r20[s, i] > 0.15: f.append(f"追高r20={r20[s,i]:.2f}>0.15")
    if vol20[s, i] > 0 and V[s, i]/vol20[s, i] > 2.5: f.append(f"放量{V[s,i]/vol20[s,i]:.1f}x>2.5")
    if dn5[s, i] > 0: f.append(f"近5日封跌停{int(dn5[s,i])}次")
    if st60[s, i] > 0: f.append(f"近60日ST{int(st60[s,i])}日")
    if R[t, i] <= -0.05: f.append(f"入场日跌{R[t,i]:.2%}<=-5%")
    return f

# base rates over all trades (anti post-hoc): flag count vs outcome
allf = [flags(tr) for tr in trades]; net = np.array([tr["r"]-0.005 for tr in trades])
for lo, hi, lab in ((0, 0, "0面旗"), (1, 1, "1面旗"), (2, 99, ">=2面旗")):
    sel = np.array([lo <= len(f) <= hi for f in allf])
    print(f"BASE {lab}: n={sel.sum()} share={sel.mean():.3f} net0.5% mean={net[sel].mean():.4f} "
          f"med={np.median(net[sel]):.4f} win={np.mean(net[sel]>0):.3f}")
print(f"BASE all: n={len(net)} net0.5% mean={net.mean():.4f} med={np.median(net):.4f} win={np.mean(net>0):.3f}")

# ISO weeks on 0.5% equity
dd = days[S:E+1]; wk = {}
for idx, x in enumerate(dd):
    wk.setdefault(dt.date.fromisoformat(x).isocalendar()[:2], []).append(idx)
weeks = []
for key in sorted(wk):
    idx = wk[key]; i0 = idx[0]-1
    base = eq[i0, 1] if i0 >= 0 else 1.0
    wr = eq[idx[-1], 1]/base-1
    bench = np.prod(1+mret[S+idx[0]:S+idx[-1]+1])-1 if i0 >= 0 else np.nan
    weeks.append((wr, key, idx, bench))
weeks.sort(key=lambda z: z[0])
print(f"WEEKS n={len(weeks)} worst10_ret={[round(w[0],4) for w in weeks[:10]]}")

for rank, (wr, key, idx, bench) in enumerate(weeks[:10], 1):
    t0, t1 = S+idx[0], S+idx[-1]
    gate_open = int(above[t0:t1+1].sum())
    held = [tr for tr in trades if tr["ent"] <= t1 and tr["ex"] >= t0]
    entered = [tr for tr in trades if t0 <= tr["ent"] <= t1]
    print(f"\nWORST#{rank} {key[0]}-W{key[1]:02d} {dd[idx[0]]}..{dd[idx[-1]]} week_ret0.5%={wr:.4f} "
          f"benchEQW={bench:.4f} gate_open_days={gate_open}/{len(idx)} occ_mean={occ[idx].mean():.1f} "
          f"held={len(held)} entered={len(entered)}")
    for tr in sorted(held, key=lambda z: z["ent"]):
        t, i, s = tr["ent"], tr["i"], tr["ent"]-1
        a, b = max(t, t0), min(tr["ex"], t1)
        seg = P[b, i]/P[max(a-1, t-1) if a > t else t, i]-1 if b >= a else 0.0
        f = flags(tr)
        verdict = "可排除(>=2旗)" if len(f) >= 2 else ("弱信号(1旗)" if f else "不可排除(0旗)")
        print(f"  {syms[i]} {name.get(syms[i],'?')} ent={days[t]} ex={days[tr['ex']]} "
              f"trade_net0.5%={tr['r']-0.005:.4f} week_seg={seg:.4f} price_ent={Cf[t,i]:.2f} "
              f"amt20={amt20[s,i]/100:.0f}万 amt_pct={pamt[s,i]:.3f} r20={r20[s,i]:.3f} off60={off60[s,i]:.3f} "
              f"ST_ent={bool(ISST[t,i])} ST60={int(st60[s,i])} 财报=未核实 flags={f} verdict={verdict}")
# summary over worst-week held trades (unique trades)
uniq = {}
for wr, key, idx, bench in weeks[:10]:
    t0, t1 = S+idx[0], S+idx[-1]
    for tr in trades:
        if tr["ent"] <= t1 and tr["ex"] >= t0:
            uniq[(tr["ent"], tr["i"])] = tr
uf = [flags(tr) for tr in uniq.values()]
print(f"\nSUMMARY worst10 unique held trades={len(uniq)} "
      f"0旗={sum(len(f)==0 for f in uf)} 1旗={sum(len(f)==1 for f in uf)} >=2旗={sum(len(f)>=2 for f in uf)}")
losers = [tr for tr in uniq.values() if tr["r"]-0.005 < 0]
lf = [flags(tr) for tr in losers]
print(f"SUMMARY of those, net losers={len(losers)} 0旗={sum(len(f)==0 for f in lf)} "
      f"1旗={sum(len(f)==1 for f in lf)} >=2旗={sum(len(f)>=2 for f in lf)}")
print("NOTE: week_seg is price change over the holding clipped to the week (approx contribution, "
      "excl. slot capital weight/cost timing). 财报未核实: fin_bs.parquet not readable in sandbox (no pyarrow), "
      "not in engine cache. Close-fill slippage 未核实. Paper only.")
