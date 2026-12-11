#!/usr/bin/env python3
"""Item 294: 62 fill-availability / buy-price slippage stress grid.

62 canonical (item 62/243/289): T signal, T+1 CLOSE buy, gate=entry-day
main-board EQW above 20d MA, 8 slots, hold 10d, sell close (defer sealed
limit-down/halt). Main arm therefore stresses the canonical fill:
buy = close*(1+slip), slip in {0,0.3,0.5,1}% single-sided buy deterioration.
Literal arm requested in TODO wording ("worse than open"): buy=open*(1+slip)
with gate lagged one day (above[t-1], executable at open; item 243
open_gate_lag convention, incl. its entry-day elig recheck) and open-limit-up
excluded. Open arm is a different entry rule, NOT 62 itself.
Round-trip cost {0.25,0.5,1}% is separate and stacks: per trade slot factor
= (P_exit/P_entry_close)/(q*(1+slip)) - cost, q=1 (close) or open/close.
So slip s approx adds s to round-trip cost (exact: cost' = cost+(1+r)*s/(1+s)
for q=1). Universe: main-board prefixes, point-in-time isST excluded,
incl. delisted, listed>=120d, price>=3, no |R|>25% prior 60d; cold
r20p>0.6, amtp<=0.2, offp<=0.2. Seeds 0..29. No parameter search:
2 arms x 4 slips x 3 costs = 24 pre-fixed cells + controls.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
(daily_bs.parquet is the source panel behind bs_aligned_v2 isST alignment).
"""
import os, datetime as dt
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
print(f"PREFIX main_board={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy(); Of = O.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    Of[t] = np.where(np.isfinite(Of[t]), Of[t], Cf[t])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
open_ret = np.zeros_like(C); open_ret[1:] = Of[1:]/Cf[:-1]-1
open_lu = traded & np.isfinite(O) & (open_ret >= 0.095)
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
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open={int(above[S:E].sum())}/{E-S}")

SLIPS = (0.0, 0.003, 0.005, 0.01)
COSTS = (0.0025, 0.005, 0.01)

def cands(arm, pool, start, end):
    out = {}
    for t in range(start, end):
        if arm == "close":
            if not above[t]: continue
            keep = pool[t-1] & traded[t] & elig[t] & ~luS[t]
            idx = np.where(keep)[0]
            if len(idx): out[t] = [(int(i), 1.0) for i in idx]
        else:  # open, gate lagged (executable), 243 convention
            if not above[t-1]: continue
            keep = pool[t-1] & traded[t] & elig[t] & ~open_lu[t] & np.isfinite(O[t])
            idx = np.where(keep)[0]
            if len(idx): out[t] = [(int(i), float(Of[t, i]/Cf[t, i])) for i in idx]
    return out

def run(cand, start=S, end=E, nsim=30, K=8, Hd=10):
    """cap dims (K, nslip, ncost); entry factor q*(1+slip) per slot."""
    ns, nc = len(SLIPS), len(COSTS)
    slip_f = 1.0 + np.array(SLIPS)[:, None]          # (ns,1)
    cost_a = np.array(COSTS)[None, :]                # (1,nc)
    fin = np.zeros((nsim, ns, nc)); mdd = np.zeros_like(fin); ntr = np.zeros(nsim)
    curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, ns, nc), 1.0/K); hold = [-1]*K; entP = [1.0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, ns, nc)); ntl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (P[t, i]/entP[j])/slip_f - cost_a
                    hold[j] = -1; ntl += 1
            if t < end and t in cand:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [(i, q) for i, q in cand[t] if i not in held]
                    pick = [cl[x] for x in rng.choice(len(cl), len(free), replace=False)] if len(cl) > len(free) else cl
                    for j, (i, q) in zip(free, pick):
                        hold[j] = i; entP[j] = P[t, i]*q; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(P[t, hold[j]]/entP[j])/slip_f
            eq[t-start] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), start=start, end=end)

def cell(o, si, ci):
    f = o["fin"][:, si, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,si,ci]):.4f}")

def weekly_t(curves_si_ci, start=S, end=E):
    cur = curves_si_ci  # (nsim, ndays)
    med = np.median(cur, axis=0)
    dd = days[start:end+1]
    lr = np.diff(np.log(np.maximum(med, 1e-12))); br = mret[start+1:end+1]
    wk = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
    a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
    t, p = stats.ttest_rel(a, b)
    return f"n={len(a)} mean_excess={np.mean(a-b):.4f} t={t:.2f} p={p:.4f}"

def yearly(curves_si_ci, start=S, end=E):
    dd = np.array(days[start:end+1]); out = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if len(idx) == 0: continue
        i0 = max(idx[0]-1, 0)
        rr = curves_si_ci[:, idx[-1]]/curves_si_ci[:, i0]-1 if y > 2021 else curves_si_ci[:, idx[-1]]-1
        out[y] = (round(float(np.median(rr)), 4), round(float(np.percentile(rr, 10)), 4))
    return out

results = {}
for arm in ("close", "open"):
    cand = cands(arm, mask, S, E)
    o = run(cand); results[arm] = o
    print(f"\nARM {arm} cand_days={len(cand)} cand_total={sum(len(v) for v in cand.values())} ntr_med={int(np.median(o['ntr']))}")
    for si, s in enumerate(SLIPS):
        for ci, c in enumerate(COSTS):
            print(f"GRID arm={arm} slip={s:.3%} cost={c:.2%} {cell(o,si,ci)}")
    for si, s in enumerate(SLIPS):
        print(f"WEEKLY arm={arm} slip={s:.3%} cost=0.50% {weekly_t(o['curves'][:,:,1][:, :, ] if False else o['curves'][:, :, si, 1])}")
        print(f"YEARLY arm={arm} slip={s:.3%} cost=0.50% med/p10 {yearly(o['curves'][:, :, si, 1])}")
    # segments standalone, cost 0.5%, all slips
    for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
        s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
        oo = run(cands(arm, mask, s0, e0), start=s0, end=e0)
        for si, s in enumerate(SLIPS):
            print(f"SEGMENT arm={arm} {seg} slip={s:.3%} cost=0.50% {cell(oo,si,1)} ntr_med={int(np.median(oo['ntr']))}")

# controls: main-board EQW + random same-shape (close arm, gated), slip grid at 0.5%
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"\nBENCH main-board EQW fin={lv[-1]:.4f} mdd={(lv/pk-1).min():.4f}")
rand = run(cands("close", elig, S, E))
for si, s in enumerate(SLIPS):
    print(f"RANDOM close slip={s:.3%} cost=0.50% {cell(rand,si,1)} ntr_med={int(np.median(rand['ntr']))}")
    print(f"SELECTION close slip={s:.3%} cost=0.50% sel_med_minus_rand_med={np.median(results['close']['fin'][:,si,1])-np.median(rand['fin'][:,si,1]):.4f}")
# decay vs slip=0 (close, 0.5%) and effective stacked friction
base = np.median(results["close"]["fin"][:, 0, 1])
for si, s in enumerate(SLIPS):
    med = np.median(results["close"]["fin"][:, si, 1])
    print(f"DECAY close slip={s:.3%} cost=0.50% med={med:.4f} ratio_vs_slip0={med/base:.4f} "
          f"approx_stacked_roundtrip={0.005+s:.3%} (exact per-trade cost'=cost+(1+r)*s/(1+s))")
# fixed-param yearly standalone (NOT rolling OOS), close slip 0 / 0.5% / 1%
for si in (0, 2, 3):
    fy = {}
    for y in (2023, 2024, 2025, 2026):
        s0 = days.index(next(x for x in days if x >= f"{y}-01-01"))
        e0 = max(i for i, x in enumerate(days) if x <= ("2026-11-30" if y == 2026 else f"{y}-12-31"))
        fy[y] = round(float(np.median(run(cands("close", mask, s0, e0), start=s0, end=e0)["fin"][:, si, 1])), 4)
    print(f"FIXED-PARAM yearly close slip={SLIPS[si]:.3%} cost=0.50% {fy} cum={np.prod(list(fy.values())):.4f} (params full-sample, NOT OOS)")
print("\nTRIALS pre-fixed cells=24 (2 arms x 4 slips x 3 costs) + segments/yearly/controls; no search, no selection")
