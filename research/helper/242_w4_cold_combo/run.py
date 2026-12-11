#!/usr/bin/env python3
"""Item 242: W4 x cold-pool-62 return correlation, same-day candidate overlap,
50/50 equal-weight combo drawdown (cost 0.5% primary; 0.25/1% also).

Cold62 engine verbatim from helper-236 (D+gate lag1, 8 slots, hold 10d,
T signal T+1 close buy, r20 top40% & amt20 lowest20% & off60 deepest20%
within eligible, main-EQW>20dMA gate on entry day, real isST, price>=3).
W4 engine verbatim from 116_deep (prev-day LU>=9.5%, day before not, rp60<=0.5,
main, point-in-time non-ST, price>=3; entry open in [0.96,0.97]*prevclose;
exit en+1 close, defer missing/limit-down; single stock, 1w, 100-share lot,
two-pass, 30 seeds). Selection cost-independent for W4; cold simulated per cost
in one pass (3 cost columns share picks).

Combo primary: daily-rebalanced 50/50 (daily simple return = mean of legs),
seed k of cold paired with seed k of W4, 30 pairs. Sensitivity: buy-and-hold
halves (0.5*cold_curve+0.5*W4_curve, no rebalance).
W4 daily curve: MTM during hold ((1-f)+f*C[t]/O[en]) * pre-entry equity,
realised 1+f*(r-cost) at exit day; cash otherwise. Cold curve: daily MTM
from 236 engine. Window 2021-01-04..2026-11-30 both legs.
Trials: 1 combo weight (50/50, as tasked) x 30 seed pairs x 3 costs; no search.
"""
import os, datetime as dt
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

def combo_curves(cold_cur, w4_cur_list, mode="rebal"):
    out = []
    for k in range(30):
        a, b = cold_cur[k], w4_cur_list[k]
        if mode == "bh":
            out.append(0.5*a+0.5*b)
        else:
            ra = np.empty_like(a); rb = np.empty_like(b)
            ra[0] = a[0]-1; rb[0] = b[0]-1
            ra[1:] = a[1:]/a[:-1]-1; rb[1:] = b[1:]/b[:-1]-1
            out.append(np.cumprod(1+0.5*ra+0.5*rb))
    return np.array(out)

for ci, cost in enumerate(COSTS):
    cc = cold["curves"][:, :, ci]
    wc = [w4_curve(w4tr[k], s0, e0, cost) for k in range(30)]
    print(f"cost{cost}: cold={stats_curve(cc)}")
    print(f"cost{cost}: W4={stats_curve(np.array(wc))}")
    print(f"cost{cost}: combo_rebal50/50={stats_curve(combo_curves(cc, wc))}")
    print(f"cost{cost}: combo_buyhold_halves={stats_curve(combo_curves(cc, wc, 'bh'))}")

# segments + yearly (0.5%): factor within segment from full curves
cc = cold["curves"][:, :, 1]; wc = np.array([w4_curve(w4tr[k], s0, e0, 0.005) for k in range(30)])
combo = combo_curves(cc, list(wc)); combo_bh = combo_curves(cc, list(wc), "bh")
dts = days[s0:e0+1]
def seg_factor(curves, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    i0, i1 = idx[0], idx[-1]
    base = curves[:, i0-1] if i0 > 0 else np.ones(len(curves))
    f = curves[:, i1]/base
    pk = np.maximum.accumulate(curves[:, max(i0-1,0):i1+1], 1)
    mdd = (curves[:, max(i0-1,0):i1+1]/pk-1).min(1)
    return round(float(np.median(f)),3), round(float(np.percentile(f,10)),3), round(float(np.median(mdd)),4)
for name, cur in [("cold", cc), ("W4", wc), ("combo", combo), ("combo_bh", combo_bh)]:
    print(f"SEG {name} 2021-23 med/p10/mdd={seg_factor(cur,2021,2023)} 2024-26={seg_factor(cur,2024,2026)}")
    print(f"YEARLY {name} " + " ".join(f"{y}={seg_factor(cur,y,y)[0]}" for y in range(2021,2027)))

# ---- correlation (0.5%) ----
def rets(curves):
    r = np.empty_like(curves); r[:, 0] = curves[:, 0]-1; r[:, 1:] = curves[:, 1:]/curves[:, :-1]-1
    return r
rc, rw = rets(cc), rets(wc)
w4_active = np.array([any(tr["en"] <= s0+t <= tr["ex"] for tr in w4tr[k]) for k in range(30) for t in range(e0-s0+1)]).reshape(30, -1)
cold_active_frac = float(np.mean(np.abs(rc) > 0))
cors_all, cors_act = [], []
for k in range(30):
    cors_all.append(np.corrcoef(rc[k], rw[k])[0, 1])
    a = w4_active[k]
    cors_act.append(np.corrcoef(rc[k][a], rw[k][a])[0, 1])
print(f"CORR daily all-days: median={np.median(cors_all):.4f} p10={np.percentile(cors_all,10):.4f} p90={np.percentile(cors_all,90):.4f} n_days={rc.shape[1]}")
print(f"CORR daily W4-invested-days only: median={np.median(cors_act):.4f} p10={np.percentile(cors_act,10):.4f} p90={np.percentile(cors_act,90):.4f} "
      f"W4 invested day frac median={np.median(w4_active.mean(1)):.3f} cold nonzero-ret frac={cold_active_frac:.3f}")
# weekly / monthly log-return correlation, median-seed curves + per-seed median
def agg_corr(period):
    keys = []
    for x in dts:
        keys.append(dt.date.fromisoformat(x).isocalendar()[:2] if period == "wk" else x[:7])
    uk = sorted(set(keys)); pos = {k: i for i, k in enumerate(uk)}
    idx = np.array([pos[k] for k in keys])
    def agg(r):
        lr = np.log1p(r); out = np.zeros((30, len(uk)))
        for k in range(30): np.add.at(out[k], idx, lr[k])
        return out
    A, B = agg(rc), agg(rw)
    cs = [np.corrcoef(A[k], B[k])[0, 1] for k in range(30)]
    return len(uk), float(np.median(cs)), float(np.percentile(cs,10)), float(np.percentile(cs,90))
for per in ("wk", "mo"):
    n, md, p10, p90 = agg_corr(per)
    print(f"CORR {per}: n_periods={n} median={md:.4f} p10={p10:.4f} p90={p90:.4f}")
# downside co-movement: cold worst-decile days, W4 mean return
wd = []
for k in range(30):
    thr = np.percentile(rc[k], 10); sel = rc[k] <= thr
    wd.append((rw[k][sel].mean(), rw[k].mean(), (rw[k][sel] < 0).mean()))
wd = np.array(wd)
print(f"CORR downside: cold worst-decile days W4 mean ret median={np.median(wd[:,0]):.5f} vs all-days {np.median(wd[:,1]):.5f}; "
      f"W4 negative share on those days median={np.median(wd[:,2]):.3f}")

# ---- same-day candidate overlap ----
cold_cand = {t: set(int(i) for i in cold["cands"][t]) for t in range(s0, e0) if cold["cands"][t] is not None}
w4_cand = {t: set(w4_sig[t]) for t in w4_sig if s0 <= t < e0}
w4_pre = {t: set(int(i) for i in w4_cand_pre[t]) for t in w4_cand_pre if s0 <= t < e0}
def overlap(A, B, label):
    days_both = sorted(set(A) & set(B))
    inter = sum(len(A[t] & B[t]) for t in days_both)
    union = sum(len(A[t] | B[t]) for t in days_both)
    na = sum(len(A[t]) for t in days_both); nb = sum(len(B[t]) for t in days_both)
    print(f"OVERLAP {label}: days_both_nonempty={len(days_both)} inter_stockdays={inter} "
          f"inter/union={inter/union if union else 0:.5f} inter/A_on_bothdays={inter/na if na else 0:.5f} "
          f"inter/B_on_bothdays={inter/nb if nb else 0:.5f} A_total_alldays={sum(len(v) for v in A.values())} "
          f"B_total_alldays={sum(len(v) for v in B.values())} inter/A_total={inter/sum(len(v) for v in A.values()):.5f} "
          f"inter/B_total={inter/sum(len(v) for v in B.values()):.5f}")
    return days_both, inter
overlap(cold_cand, w4_cand, "cold_entry_cands vs W4_entry_cands(post-open-filter)")
overlap(cold_cand, w4_pre, "cold_entry_cands vs W4_signal_cands(pre-open-filter)")
# traded-pick overlap (median seed pair k=median combo seed)
med_k = int(np.argsort(combo[:, -1])[15])
cold_picks = set(cold["picks"][med_k]); w4_picks = set((t["en"], t["i"]) for t in w4tr[med_k])
print(f"OVERLAP traded picks seed{med_k}: cold_picks={len(cold_picks)} W4_picks={len(w4_picks)} same_day_same_stock={len(cold_picks & w4_picks)}")
same_stock_any = len(set(i for _, i in cold_picks) & set(i for _, i in w4_picks))
print(f"OVERLAP traded distinct stocks seed{med_k}: cold={len(set(i for _,i in cold_picks))} W4={len(set(i for _,i in w4_picks))} common={same_stock_any}")

# ---- weekly t vs benchmark & random combo (0.5%) ----
bench_r = mret[s0:e0+1].copy()
print(f"BENCH mainEQW terminal={np.prod(1+bench_r):.3f} mdd={float((np.cumprod(1+bench_r)/np.maximum.accumulate(np.cumprod(1+bench_r))-1).min()):.4f} (daily mret, no cost)")
def weekly_log(r):
    wk = {}
    for i, x in enumerate(dts):
        k = dt.date.fromisoformat(x).isocalendar()[:2]
        wk[k] = wk.get(k, 0.0) + np.log1p(r[i])
    return wk
def paired_t(r_a, r_b):
    A, B = weekly_log(r_a), weekly_log(r_b); ks = sorted(set(A) & set(B))
    diff = np.array([A[k]-B[k] for k in ks]); tt, pp = stats.ttest_1samp(diff, 0)
    return len(ks), float(diff.mean()), float(tt), float(pp)
rcombo = rets(combo)
med_curve_r = rcombo[med_k]
n, md, tt, pp = paired_t(med_curve_r, bench_r)
print(f"WEEKLY combo(median seed{med_k}) vs mainEQW: weeks={n} mean_log_excess={md:.4f} t={tt:.2f} p={pp:.4f}")
n, md, tt, pp = paired_t(med_curve_r, np.zeros_like(bench_r))
print(f"WEEKLY combo vs zero: weeks={n} mean_log={md:.4f} t={tt:.2f} p={pp:.4f}")
# random control combo: cold random (mask=elig) + W4 random picks on signal days
cold_rand = cold_run(elig, elig)
rsig = w4_random_sig(s0, e0)
w4r_tr = [w4_trades(s0, e0, 1000+k, sig=rsig) for k in range(30)]
for ci, cost in enumerate(COSTS):
    crc = cold_rand["curves"][:, :, ci]
    wrc = [w4_curve(w4r_tr[k], s0, e0, cost) for k in range(30)]
    print(f"RANDOM cost{cost}: cold_rand={stats_curve(crc)} W4_rand={stats_curve(np.array(wrc))} combo_rand={stats_curve(combo_curves(crc, wrc))}")
rand_combo = combo_curves(cold_rand["curves"][:, :, 1],
                          [w4_curve(w4r_tr[k], s0, e0, 0.005) for k in range(30)])
n, md, tt, pp = paired_t(med_curve_r, rets(rand_combo)[med_k])
print(f"WEEKLY combo vs random-combo(same seed idx): weeks={n} mean_log_diff={md:.4f} t={tt:.2f} p={pp:.4f}")
print(f"SELECTION combo 0.5% med diff vs random combo: {np.median(combo[:,-1])-np.median(rand_combo[:,-1]):.3f}")

# ---- rolling fixed-param yearly standalone 2023-2026 (0.5%) ----
cum = 1.0; parts = {}
for y in range(2023, 2027):
    end = "2026-11-30" if y == 2026 else f"{y}-12-31"
    cy = cold_run(mask, elig, start=f"{y}-01-01", end=end)
    sy, ey = cy["s"], cy["e"]
    wy = [w4_curve(w4_trades(sy, ey, k), sy, ey, 0.005) for k in range(30)]
    combo_y = combo_curves(cy["curves"][:, :, 1], wy)
    st = stats_curve(combo_y); parts[y] = st; cum *= st["med"]
    print(f"ROLLING {y}: combo={st} cold_med={stats_curve(cy['curves'][:,:,1])['med']} W4_med={stats_curve(np.array(wy))['med']}")
print(f"ROLLING cum_product_of_medians 2023-2026={cum:.3f}")
print("DONE")
