#!/usr/bin/env python3
"""Item 328: W4 + 62 combo, capital 50/50 and 70/30 (title order: W4/62),
net-value curves and drawdowns. Engines verbatim from helper-272 (which is
242: cold62 = D+gate lag1 8 slots hold10; W4 = prev-day LU, rp60<=0.5,
next-day open in [0.96,0.97]*prevclose buy, next close sell, 1w lot).
Constructions (frozen before run): (a) daily-rebalanced target weights,
(b) initial-split buy-and-hold drift. Primary weights W4/62 = 50/50, 70/30;
neighbour sensitivity 30/70 (reverse) for plateau/ambiguity check only.
Costs 0.25/0.5/1% roundtrip per leg trade, deducted at exit inside leg
engines; combo-level rebalancing friction NOT deducted (unverified).
30 seed pairs (seed k cold x seed k W4). Trials: 3 weights x 2 constructions
x 3 costs = 18 combo curves sets, of which tasked primary = 2x2x3=12;
no weight search, no optimum picking.
Window 2021-01-04..2026-11-30. Paper only.
"""
import os, datetime as dt, hashlib
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"main-board {int(main.sum())}/{N}")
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# ---- W4 arrays (116_deep verbatim口径) ----
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2)
L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
# 116 loops t>=60 with window t-59..t; replicate: shift so rp60[t] uses that window
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60b)/(H60b-L60b)
w4_cand_pre = {}   # entry day t -> idx array before open filter
w4_sig = {}        # entry day t -> list idx after open filter
for t in range(2, T):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand):
        w4_cand_pre[t] = cand
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): w4_sig[t] = [int(i) for i in keep]
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(s, e, seed, sig=None):
    """116 two-pass single-stock; entries in [s,e). Returns trade list."""
    sig = w4_sig if sig is None else sig
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(sig):
        if en < s or en >= e or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1)))
        free2 = x+1
    return taken
def w4_curve(trades, s, e, cost):
    """Daily MTM equity over days[s..e] inclusive, start 1.0 at s-1 close equiv:
    curve[0] is value at day s. Trades entered before s not included."""
    eq = np.ones(e-s+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s <= t["en"] < e]
    for t in range(s, e+1):
        while ti < len(trades) and trades[ti]["ex"] < t:
            ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s] = cur; ti += 1
            else:
                eq[t-s] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else:
            eq[t-s] = cur
    return eq
def w4_random_sig(s, e):
    pool = {}
    for t in range(max(s,1), e):
        U = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]
        pool[t] = [int(i) for i in U]
    return {t: pool[t] for t in w4_sig if s <= t < e}

# ---- cold62 engine (236 verbatim, +pick recording) ----
def cold_run(mask_, elig_, K=8, Hd=10, lag=1, costs=(0.0025,0.005,0.01),
             start="2021-01-04", end="2026-11-30", nsim=30, seed0=0):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t-lag] & traded[t] & elig_[t] & ~luS[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); curves = []; ntr = np.zeros(nsim); allpicks = []
    for k in range(nsim):
        rng = np.random.default_rng(seed0+k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0; picks = []
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; picks.append((t, int(i)))
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        curves.append(eq); ntr[k] = ntl; allpicks.append(picks)
    return dict(curves=np.array(curves), ntr=ntr, s=s, e=e, cands=cands, picks=allpicks)

COSTS = (0.0025, 0.005, 0.01)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
cold = cold_run(mask, elig)
assert cold["s"] == s0 and cold["e"] == e0
w4tr = [w4_trades(s0, e0, k) for k in range(30)]
print(f"window {days[s0]}..{days[e0]} days={e0-s0+1}")
print(f"cold trades median={int(np.median(cold['ntr']))}  W4 trades median={int(np.median([len(t) for t in w4tr]))} "
      f"W4 signals total={sum(len(v) for t,v in w4_sig.items() if s0<=t<e0)} signal_days={sum(1 for t in w4_sig if s0<=t<e0)}")

def stats_curve(curves):
    """curves (nsim, ndays) starting value day0 (not 1.0-normalised at day-1):
    terminal = last / 1.0 since both engines start equity 1.0 before s.
    Cold eq[s] already includes day-s MTM from entries at s (entry at close s,
    so eq[s]=1 if entered that day); W4 eq[s] MTM. Terminal as-is."""
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1)
    mdd = (curves/pk-1).min(1)
    return dict(med=round(float(np.median(fin)),3), p10=round(float(np.percentile(fin,10)),3),
                p90=round(float(np.percentile(fin,90)),3),
                mdd_med=round(float(np.median(mdd)),4),
                mdd_worst=round(float(mdd.min()),4))

# ---- 328 manifest / funnel ----
for fp in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256(open(fp, "rb").read()).hexdigest()
    print(f"INPUT {fp} sha256={h} bytes={os.path.getsize(fp)}")
print(f"FUNNEL panel={T}x{N} main={int(main.sum())} elig_mean_per_day={elig[s0:e0].sum(1).mean():.1f} "
      f"cold_mask_mean_per_day={mask[s0:e0].sum(1).mean():.1f} "
      f"cold_cand_days={sum(1 for t in range(s0,e0) if cold['cands'][t] is not None)} "
      f"W4_signals={sum(len(v) for t,v in w4_sig.items() if s0<=t<e0)} "
      f"W4_signal_days={sum(1 for t in w4_sig if s0<=t<e0)}")
print("TRIALS weights(W4/62)=50/50,70/30 primary +30/70 neighbour; constructions=daily_rebal,buyhold_drift; costs=0.25/0.5/1%; seeds=30 pairs; no search")

def rets(curves):
    r = np.empty_like(curves); r[:,0] = curves[:,0]-1; r[:,1:] = curves[:,1:]/curves[:,:-1]-1; return r

def combo_curves(cold_cur, w4_cur, w_w4, mode):
    """w_w4 = W4 capital weight; cold weight = 1-w_w4. Seed-paired."""
    if mode == "bh":
        return (1-w_w4)*cold_cur + w_w4*w4_cur
    rc, rw = rets(cold_cur), rets(w4_cur)
    return np.cumprod(1+(1-w_w4)*rc+w_w4*rw, axis=1)

dts = days[s0:e0+1]
dd = days[s0+1:e0+1]                      # return days for weekly t
bench_r = mret[s0+1:e0+1]
bench_eq = np.cumprod(1+mret[s0:e0+1])
def weekly(r):
    lr = np.log1p(r); out = {}
    for k, x in enumerate(dd):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        out[key] = out.get(key, 0.0)+lr[k]
    return np.array([out[k] for k in sorted(out)])
wb = weekly(bench_r)
print(f"BENCH mainEQW term={bench_eq[-1]:.3f} mdd={(bench_eq/np.maximum.accumulate(bench_eq)-1).min():.4f} weeks={len(wb)}")

def seg_year(curves):
    """Continuous-curve slices: factor medians 2021-23 / 2024-26 and yearly."""
    idx = {y: [i for i,x in enumerate(dts) if int(x[:4])==y] for y in range(2021,2027)}
    def fac(i0, i1):
        base = curves[:, i0-1] if i0 > 0 else np.ones(len(curves))
        return curves[:, i1]/base
    s1 = fac(idx[2021][0], idx[2023][-1]); s2 = fac(idx[2024][0], idx[2026][-1])
    yrs = {y: fac(idx[y][0], idx[y][-1]) for y in range(2021,2027)}
    return s1, s2, yrs, idx

WEIGHTS = [(0.5, "50/50"), (0.7, "70/30"), (0.3, "30/70-neighbour")]
results = {}
for ci, cost in enumerate(COSTS):
    cc = cold["curves"][:, :, ci]
    wc = np.array([w4_curve(w4tr[k], s0, e0, cost) for k in range(30)])
    print(f"LEG cost={cost} cold62={stats_curve(cc)}")
    print(f"LEG cost={cost} W4={stats_curve(wc)}")
    for w_w4, wname in WEIGHTS:
        for mode in ("rebal", "bh"):
            cur = combo_curves(cc, wc, w_w4, mode)
            results[(cost, wname, mode)] = cur
            st = stats_curve(cur)
            s1, s2, yrs, _ = seg_year(cur)
            vol = float(np.median(np.std(rets(cur)[:,1:], axis=1, ddof=1)*np.sqrt(252)))
            # weekly t on seed-mean daily returns (314 convention)
            wk = weekly(rets(cur)[:,1:].mean(0))
            t_b, p_b = stats.ttest_1samp(wk-wb, 0); t_0, p_0 = stats.ttest_1samp(wk, 0)
            print(f"COMBO cost={cost} W4/62={wname} {mode} term_med={st['med']} p10={st['p10']} p90={st['p90']} "
                  f"mdd_med={st['mdd_med']} mdd_worst={st['mdd_worst']} vol_ann_med={vol:.3f} "
                  f"seg21-23_med={np.median(s1):.3f}(p10 {np.percentile(s1,10):.3f}) "
                  f"seg24-26_med={np.median(s2):.3f}(p10 {np.percentile(s2,10):.3f}) "
                  f"weekly_t_vs_bench={t_b:.2f} p={p_b:.4f} weekly_t_vs0={t_0:.2f} p={p_0:.4f}")
            print(f"YEARLY cost={cost} W4/62={wname} {mode} " +
                  " ".join(f"{y}={np.median(yrs[y]):.3f}" for y in range(2021,2027)))

# recheck vs 272 headline (50/50 rebal & bh, 0.5%)
chk = dict(combo=stats_curve(results[(0.005,"50/50","rebal")])["med"],
           combo_bh=stats_curve(results[(0.005,"50/50","bh")])["med"],
           combo_mdd=stats_curve(results[(0.005,"50/50","rebal")])["mdd_med"])
print("RECHECK328 vs272", chk, "expect combo3.348 bh3.154 mdd-0.1902")
assert chk == dict(combo=3.348, combo_bh=3.154, combo_mdd=-0.1902), chk

# paired seed comparisons at 0.5% (rebal): 70/30 vs 50/50 vs legs; bh drift weights
cc = cold["curves"][:, :, 1]; wc = np.array([w4_curve(w4tr[k], s0, e0, 0.005) for k in range(30)])
for mode in ("rebal", "bh"):
    a = results[(0.005,"70/30",mode)][:,-1]; b = results[(0.005,"50/50",mode)][:,-1]
    print(f"PAIRED005 {mode} 70/30>50/50 share={np.mean(a>b):.3f} med_diff={np.median(a-b):.3f} "
          f"70/30>W4 share={np.mean(a>wc[:,-1]):.3f} 50/50>W4 share={np.mean(b>wc[:,-1]):.3f} "
          f"70/30>62 share={np.mean(a>cc[:,-1]):.3f}")
    for wname in ("50/50","70/30"):
        cur = results[(0.005,wname,mode)]
        med_k = int(np.argsort(cur[:,-1])[15]); curve = cur[med_k]
        dd_ = curve/np.maximum.accumulate(curve)-1; trough = int(np.argmin(dd_))
        peak = int(np.argmax(curve[:trough+1]))
        print(f"MDDSPAN005 {wname} {mode} median_seed{med_k} mdd={dd_[trough]:.4f} "
              f"peak={dts[peak]}({curve[peak]:.3f}) trough={dts[trough]}({curve[trough]:.3f}) term={curve[-1]:.3f}")
# buy-and-hold effective W4 weight drift (0.5%, median seed pair endpoints/means)
for w_w4, wname in WEIGHTS[:2]:
    eff = (w_w4*wc)/(w_w4*wc+(1-w_w4)*cc)
    print(f"DRIFT005 {wname} bh eff_W4_weight start={w_w4:.2f} mean_med={np.median(eff.mean(1)):.3f} "
          f"end_med={np.median(eff[:,-1]):.3f} end_p10={np.percentile(eff[:,-1],10):.3f} end_p90={np.percentile(eff[:,-1],90):.3f}")
# endpoint equity path (year-end medians, 0.5% rebal) = net-value curve summary
for wname in ("50/50","70/30","30/70-neighbour"):
    cur = results[(0.005,wname,"rebal")]
    ends = []
    for y in range(2021,2027):
        i1 = max(i for i,x in enumerate(dts) if int(x[:4])==y)
        ends.append(f"{y}={np.median(cur[:,i1]):.3f}")
    print(f"NAVPATH005 {wname} rebal yearend_med " + " ".join(ends))
print("DONE")
