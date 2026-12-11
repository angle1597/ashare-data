#!/usr/bin/env python3
"""293: 62 candidate ranking-factor ablation.

Finding first (code audit): 62-deep run.py (helper-62deep/62_deep/run.py,
reusing 10_cold_v2 + 62_cold_final engine) has NO ranking inside the candidate
pool. Pool = filter only: r20p>0.6 (20d return top40%), amtp<=0.2 (20d mean
amount bottom20%), offp<=0.2 (off 60d high deepest20%), then line ~144:
  pick = rng.choice(cl, len(free), replace=False)
i.e. uniform random among candidates, seeds 0..29. So there is no ranking
factor to ablate. Per task instruction this script instead tests
"add ranking vs random": deterministic ranking by each of the three existing
filter factors (signal-day t-1 percentiles), their composite, and the three
reverse rankings as falsification, everything else frozen (8 slots, hold 10d,
gate MA20, lag1 entry close, costs 0.25/0.5/1% round-trip per slot).
Random baseline must reproduce 62: 0.5% med 2.535 p10 2.185 mdd -0.216.
Ranked variants are deterministic (1 path; p10=p90=med by construction).
Also candidate-level tercile forward returns per factor (day-clustered t).
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (real isST).
Window 2021-01-04..2026-11-30.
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
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days, yrs={(E-S)/243:.2f})")
print("CODE-AUDIT 62 ranking: NONE; pool filter r20p>0.6 & amtp<=0.2 & offp<=0.2, "
      "then rng.choice uniform random (62_deep/run.py pick line). Ablation inverted to add-ranking vs random.")

# candidate lists per entry day (gate on entry day, signal t-1, recheck elig, not sealed LU)
CANDS = [None]*T
for t in range(S, E):
    if not above[t]: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): CANDS[t] = idx
ncand = [len(c) for c in CANDS[S:E] if c is not None]
print(f"CANDIDATES entry-days={len(ncand)} per-day med={np.median(ncand):.0f} mean={np.mean(ncand):.2f} max={max(ncand)}")

COSTS = (0.0025, 0.005, 0.01); K, HD = 8, 10
# ranking score at signal day t-1, ascending = pick first; None = random
SCORES = {
    "random62": None,
    "rank_amt_coldest": lambda t, idx: amtp[t-1, idx],
    "rank_off_deepest": lambda t, idx: offp[t-1, idx],
    "rank_r20_strongest": lambda t, idx: -r20p[t-1, idx],
    "rank_composite": lambda t, idx: amtp[t-1, idx] + offp[t-1, idx] + (1-r20p[t-1, idx]),
    "rev_amt_hottest": lambda t, idx: -amtp[t-1, idx],
    "rev_off_shallowest": lambda t, idx: -offp[t-1, idx],
    "rev_r20_weakest": lambda t, idx: r20p[t-1, idx],
}

def run(variant, s0=S, e0=E, nsim=30):
    score = SCORES[variant]
    if score is not None: nsim = 1
    fin = np.zeros((nsim, 3)); mdd = np.zeros((nsim, 3)); ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, 3), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, 3)); tl = 0
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + r - np.array(COSTS)); hold[j] = -1; tl += 1
            if t < e0 and CANDS[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in CANDS[t] if i not in held]
                    if len(cl) > len(free):
                        if score is None:
                            pick = list(rng.choice(cl, len(free), replace=False))
                        else:
                            sc = score(t, np.array(cl))
                            pick = [cl[i] for i in np.argsort(sc, kind="stable")[:len(free)]]
                    else:
                        pick = cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+HD
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0:
                    v[j] = cap[j]*(P[t, hold[j]]/P[ent[j], hold[j]])
            eq[t-s0] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq/pk-1).min(0); ntr[k] = tl; curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), s=s0, e=e0)

def summ(o, ci=1):
    f, md = o["fin"][:, ci], o["mdd"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(md):.3f} ntr_med={int(np.median(o['ntr']))}")

def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"]+1]); out = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if len(idx) == 0: continue
        i0, i1 = max(idx[0]-1, 0), idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        out[y] = round(float(np.median(rr)), 3)
    return out

def weekly(curve, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(curve)); wk = {}
    for i, ds in enumerate(dd[1:]):
        key = dt.date.fromisoformat(ds).isocalendar()[:2]
        wk[key] = wk.get(key, 0.0)+lr[i]
    return np.array([wk[k] for k in sorted(wk)])

def wt(a_curve, b_curve, s0=S, e0=E):
    a, b = weekly(a_curve, s0, e0), weekly(b_curve, s0, e0)
    t, p = stats.ttest_rel(a, b)
    return f"nwk={len(a)} mean_wk_excess={np.mean(a-b):.4f} t={t:.2f} p={p:.4f}"

# bench
blv = np.cumprod(1+mret[S+1:E+1]); bpk = np.maximum.accumulate(blv)
print(f"BENCH main-EQW fin={blv[-1]:.3f} mdd={(blv/bpk-1).min():.3f}")
bench_curve = np.concatenate([[1.0], blv])

def idx_of(date, last=False):
    if last: return max(i for i, x in enumerate(days) if x <= date)
    return days.index(next(x for x in days if x >= date))
SEG = {"2021-23": (S, idx_of("2023-12-29", True)), "2024-26": (idx_of("2024-01-02"), E)}

results = {}
for var in SCORES:
    o = run(var); results[var] = o
    med_curve = np.median(o["curves"][:, :, 1], axis=0)
    print(f"VAR {var} cost0.25%: {summ(o,0)} | cost0.5%: {summ(o,1)} | cost1%: {summ(o,2)}")
    for seg, (a, b) in SEG.items():
        print(f"VAR {var} seg {seg} cost0.5%: {summ(run(var,a,b),1)}")
    print(f"VAR {var} yearly0.5%med: {yearly(o,1)}")
    print(f"VAR {var} weekly-t vs bench: {wt(med_curve, bench_curve)}")

base = results["random62"]; base_med_curve = np.median(base["curves"][:, :, 1], axis=0)
for var in SCORES:
    if var == "random62": continue
    c = np.median(results[var]["curves"][:, :, 1], axis=0)
    print(f"DIFF {var} minus random62: dmed0.5%={np.median(results[var]['fin'][:,1])-np.median(base['fin'][:,1]):+.3f} "
          f"weekly-t vs random-median-curve: {wt(c, base_med_curve)}")

# candidate-level terciles: forward 10d gross return, factor rank within entry-day pool
print("TERCILE candidate fwd10d gross (entry close to +10d close, gate days, pool>=3):")
for name, arr, sign in (("amtp_coldest", amtp, 1), ("offp_deepest", offp, 1), ("r20p_strongest", r20p, -1)):
    top, bot, diffs, n = [], [], [], 0
    for t in range(S, E-10):
        if CANDS[t] is None or len(CANDS[t]) < 3: continue
        idx = CANDS[t]; sc = sign*arr[t-1, idx]  # ascending = preferred
        fwd = P[t+10, idx]/P[t, idx]-1
        order = np.argsort(sc, kind="stable"); q = max(1, len(idx)//3)
        tp, bt = fwd[order[:q]], fwd[order[-q:]]
        top.extend(tp); bot.extend(bt); diffs.append(tp.mean()-bt.mean()); n += len(idx)
    diffs = np.array(diffs); tstat = diffs.mean()/(diffs.std(ddof=1)/np.sqrt(len(diffs)))
    print(f"TERCILE {name}: cand_obs={n} days={len(diffs)} top_mean={np.mean(top):.4f} bot_mean={np.mean(bot):.4f} "
          f"day_diff_mean={diffs.mean():.4f} day_clustered_t={tstat:.2f}")

# rolling OOS: train 3y pick best of 5 non-reverse variants (0.5% med), test next year
print("ROLLING-OOS train3y->test1y (standalone windows, 0.5%):")
cum_sel, cum_comp, cum_rand = 1.0, 1.0, 1.0
for ty in (2024, 2025, 2026):
    tr = (idx_of(f"{ty-3}-01-01"), idx_of(f"{ty-1}-12-31", True))
    te = (idx_of(f"{ty}-01-01"), idx_of(f"{ty}-12-31", True) if ty < 2026 else E)
    train = {v: float(np.median(run(v, *tr)["fin"][:, 1])) for v in list(SCORES)[:5]}
    best = max(train, key=train.get)
    test = {v: float(np.median(run(v, *te)["fin"][:, 1])) for v in (best, "rank_composite", "random62")}
    cum_sel *= test[best]; cum_comp *= test["rank_composite"]; cum_rand *= test["random62"]
    print(f"OOS test{ty}: train={ {k: round(v,3) for k,v in train.items()} } pick={best} "
          f"test_pick={test[best]:.3f} test_composite={test['rank_composite']:.3f} test_random={test['random62']:.3f}")
print(f"OOS cumulative 2024-26: reselected={cum_sel:.3f} fixed_composite={cum_comp:.3f} random62={cum_rand:.3f}")
print(f"TRIALS variants_tried={len(SCORES)} (1 random + 4 ranking + 3 reverse falsification); no other params searched")
