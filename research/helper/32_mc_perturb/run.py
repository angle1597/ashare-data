#!/usr/bin/env python3
"""32: Monte-Carlo parameter perturbation of cold-pool D+gate lag1 (62 final).
PRE-REGISTERED before running (2026-12-11): perturb ALL thresholds/params of the
rule independently, uniform x U[0.8,1.2], 500 draws, perturb_seed=20261232 fixed:
  a  r20 top-frac        0.40 -> [0.32,0.48]
  b  amt20 pct cap       0.20 -> [0.16,0.24]
  c  off60 pct cap       0.20 -> [0.16,0.24]
  gate_w bench MA window 20   -> round(20*u) in 16..24
  Hd hold days           10   -> round(10*u) in 8..12
  K  slots               8    -> round(8*u)  in 6..10
  price_floor            3.0  -> [2.4,3.6]
  nhist_min              120  -> round(120*u) in 96..144
  bad_absret (61d excl)  0.25 -> [0.20,0.30]  (applied as max|R|61d<=thr)
  seal_thr limit up/down 0.095-> [0.076,0.114] (luS entry block / dnS exit defer)
Fixed (not thresholds, NOT perturbed, declared): feature windows r20/amt20/off60,
lag=1 (T signal, T+1 close buy = T+1-executable), costs 0.25/0.5/1% round-trip.
Percentile ranks r20p/amtp/offp computed once on base eligibility universe
(price>=3, nhist>=120, bad60==0 at 0.25); perturbed price/nhist/bad applied as
extra candidate+entry filters on top of those ranks (declared approximation).
Each config: median terminal over sim seeds 0..9 (same seeds every config);
baseline also run with seeds 0..29 to align 62's 2.535x.
Verdict rule fixed ex ante: PLATEAU if perturbed median(0.5%)>=2.0 AND p10>=1.346
(bench) AND baseline percentile within perturbed dist <=90; FRAGILE/OVERFIT if
perturbed median<1.346 OR baseline pct>95 OR share>=2x <25%; else OBSERVE.
All 500 reported (perturb.csv), no peak picking. Engine = 62_deep/run.py formulas
(slot cap *= 1+r-cost, entry-day elig/traded/not-sealed-limit-up recheck, exit
defer on limit-down/suspension), re-implemented seed-parallel; baseline check
must reproduce 2.535 (30 seeds) before perturbation results are read.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (real isST).
Window 2021-01-04..2026-11-30. Paper only, no orders.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}", flush=True)

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
# max |R| over trailing 61d (for perturbed bad threshold)
from numpy.lib.stride_tricks import sliding_window_view as sw
absR = np.abs(R)
maxabs61 = np.full_like(C, np.nan)
maxabs61[60:] = np.max(sw(absR, 61, axis=0), axis=2)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig_base_nopf = main & traded & (~ISST) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig = elig_base_nopf & (nhist >= 120) & (Cf >= 3) & (bad60 == 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
def gate_above(w):
    ma = pd.Series(lvl).rolling(w).mean().values
    return lvl > ma
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
split = max(i for i, x in enumerate(days) if x <= "2023-12-29")  # early end
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days, yrs={(e-s)/243:.2f}) split_early_end {days[split]}", flush=True)
elig_win = elig[s:e+1].sum(1)
print(f"FUNNEL base elig/day mean {elig_win.mean():.1f} med {np.median(elig_win):.0f} | window_days {e-s+1}", flush=True)

COSTS = np.array([0.0025, 0.005, 0.01])
def run_cfg(a=0.4, b=0.2, c=0.2, gate_w=20, Hd=10, K=8, price=3.0, nh=120,
            badthr=0.25, seal=0.095, nsim=10, random_ctrl=False):
    """Returns dict: fin[nsim,3], mdd[nsim,3], ntr[nsim], early/late fin (0.5%, from
    same curves: early=curve@2023-12-29, late=fin/early), yearly med (0.5%),
    median curve (0.5%), cand/day stats, gate share."""
    luS = traded & (R >= seal) & (Cf >= Hf*0.999)
    dnS = traded & (R <= -seal) & (Cf <= Lf*1.001)
    elig_p = elig_base_nopf & (nhist >= nh) & (Cf >= price) & (maxabs61 <= badthr)
    if random_ctrl:
        mask = elig_p
    else:
        mask = elig_p & (r20p > 1-a) & (amtp <= b) & (offp <= c)
    okday = gate_above(gate_w)
    cands = [None]*T; cand_counts = []
    for t in range(s, e):
        cand_counts.append(int(mask[t].sum()))
        if not okday[t]: continue
        mm = mask[t-1] & traded[t] & ~luS[t] & elig_p[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    cand_counts = np.array(cand_counts)
    rngs = [np.random.default_rng(k) for k in range(nsim)]
    cap = np.full((nsim, K, 3), 1.0/K)
    hold = np.full((nsim, K), -1, dtype=int); ent = np.zeros((nsim, K), dtype=int)
    exd = np.zeros((nsim, K), dtype=int); ntr = np.zeros(nsim, dtype=int)
    nd = e-s+1
    curves = np.zeros((nsim, nd, 3))
    for t in range(s, e+1):
        # exits
        due = (hold >= 0) & (t >= exd)
        if due.any():
            ii = np.where(due)
            stocks = hold[ii]
            can = (traded[t, stocks] & ~dnS[t, stocks]) | (t == e)
            jj = (ii[0][can], ii[1][can]); st = stocks[can]
            if len(st):
                r = P[t, st]/P[ent[jj], st]-1
                cap[jj] *= (1 + r[:, None] - COSTS[None, :])
                hold[jj] = -1; ntr += np.bincount(jj[0], minlength=nsim)
        # entries (per-seed rng, same call order as 62 engine)
        if t < e and cands[t] is not None:
            cl_all = cands[t]
            for k in range(nsim):
                free = np.where(hold[k] < 0)[0]
                if len(free) == 0: continue
                held = set(hold[k][hold[k] >= 0].tolist())
                cl = [i for i in cl_all if i not in held]
                if not cl: continue
                pick = list(rngs[k].choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[k, j] = int(i); ent[k, j] = t; exd[k, j] = t+Hd
        v = cap.copy()
        act = hold >= 0
        if act.any():
            ii = np.where(act); st = hold[ii]
            v[ii] = cap[ii]*(1 + (P[t, st]/P[ent[ii], st]-1)[:, None])
        curves[:, t-s, :] = v.sum(1)
    fin = curves[:, -1, :]
    pk = np.maximum.accumulate(curves, axis=1)
    mdd = (curves/pk-1).min(axis=1)
    early_curve = curves[:, split-s, 1]
    late_curve = fin[:, 1]/early_curve
    dd = np.array(days[s:e+1]); yearly = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = curves[:, i1, 1]/curves[:, i0, 1]-1 if y > 2021 else curves[:, i1, 1]-1
        yearly[y] = round(float(np.median(rr)), 3)
    return dict(fin=fin, mdd=mdd, ntr=ntr, early=early_curve, late=late_curve,
                yearly=yearly, med_curve=np.median(curves[:, :, 1], axis=0),
                cand_day_mean=float(cand_counts.mean()), cand_day_med=float(np.median(cand_counts)),
                zero_cand_days=int((cand_counts == 0).sum()),
                gate_share=float(okday[s:e+1].mean()))

def summ(o, ci=1):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3),
                mdd_med=round(float(np.median(o["mdd"][:, ci])), 3),
                ntr=int(np.median(o["ntr"])))

def bench_stats():
    lv = np.cumprod(1+mret[s+1:e+1]); pk = np.maximum.accumulate(lv)
    dd = np.array(days[s:e+1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        v = lv[idx[-1]]; by[y] = round(float(v/prev-1), 3); prev = v
    i_split = split-s  # bench early: cumprod up to split
    lv_early = float(np.prod(1+mret[s+1:split+1])); lv_late = float(lv[-1]/lv_early)
    return dict(fin=round(float(lv[-1]), 3), mdd=round(float((lv/pk-1).min()), 3),
                by_year=by, early=round(lv_early, 3), late=round(lv_late, 3))

def weekly_excess_t(med_curve):
    dd = np.array(days[s:e+1])
    lr = np.diff(np.log(med_curve)); br = mret[s+1:e+1]
    wk_a, wk_b = {}, {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]
        wk_a[key] = wk_a.get(key, 0.0)+lr[i]; wk_b[key] = wk_b.get(key, 0.0)+br[i]
    keys = sorted(wk_a)
    a_ = np.array([wk_a[k] for k in keys]); b_ = np.array([wk_b[k] for k in keys])
    t_, p_ = stats.ttest_rel(a_, b_)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a_-b_)), 4),
                t=round(float(t_), 2), p=round(float(p_), 4))

# ---------- baseline alignment ----------
base30 = run_cfg(nsim=30)
B30 = {f"cost{c}": summ(base30, ci) for ci, c in enumerate(COSTS)}
print(f"BASE30 D+gate lag1 (seeds0-29): {B30} early_med {np.median(base30['early']):.3f} late_med {np.median(base30['late']):.3f} yearly05 {base30['yearly']} cand/day mean {base30['cand_day_mean']:.2f} med {base30['cand_day_med']:.0f} zero {base30['zero_cand_days']} gate_share {base30['gate_share']:.3f}", flush=True)
print(f"BASE30 weekly t vs bench: {weekly_excess_t(base30['med_curve'])}", flush=True)
base10 = run_cfg(nsim=10)
B10 = {f"cost{c}": summ(base10, ci) for ci, c in enumerate(COSTS)}
print(f"BASE10 (seeds0-9, perturbation-comparable): {B10} early_med {np.median(base10['early']):.3f} late_med {np.median(base10['late']):.3f}", flush=True)
BENCH = bench_stats()
print(f"BENCH main-board EQW: {BENCH}", flush=True)
rc = run_cfg(nsim=30, random_ctrl=True)
RC = {f"cost{c}": summ(rc, ci) for ci, c in enumerate(COSTS)}
print(f"RANDOM-CONTROL gated (seeds0-29): {RC} weekly_vs_bench {weekly_excess_t(rc['med_curve'])}", flush=True)
print("INHERITED-62deep rolling-OOS (not rerun here): reselected cum 1.728 vs fixed-base 2.008 (2024-26, grid108/yr)", flush=True)
print("TRIALS: this item 500 perturbed configs x10 seeds + baseline30/10 + random30; no parameter search/selection. Inherited selection: prior ~15000-set search + 25/26/27/28 scans (perturbation does not remove that bias).", flush=True)

# ---------- 500 perturbations ----------
rng = np.random.default_rng(20261232)
rows = []
for it in range(500):
    u = rng.uniform(0.8, 1.2, size=10)
    cfg = dict(a=0.4*u[0], b=0.2*u[1], c=0.2*u[2], gate_w=int(round(20*u[3])),
               Hd=int(round(10*u[4])), K=int(round(8*u[5])), price=3.0*u[6],
               nh=int(round(120*u[7])), badthr=0.25*u[8], seal=0.095*u[9])
    o = run_cfg(**cfg, nsim=10)
    med = [float(np.median(o["fin"][:, ci])) for ci in range(3)]
    rows.append(dict(it=it, **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in cfg.items()},
                     fin025=med[0], fin05=med[1], fin10=med[2],
                     p10_05=float(np.percentile(o["fin"][:, 1], 10)),
                     p90_05=float(np.percentile(o["fin"][:, 1], 90)),
                     mdd05=float(np.median(o["mdd"][:, 1])), ntr=int(np.median(o["ntr"])),
                     early=float(np.median(o["early"])), late=float(np.median(o["late"])),
                     cand_day=o["cand_day_mean"], zero_days=o["zero_cand_days"],
                     gate_share=o["gate_share"],
                     wk_t=weekly_excess_t(o["med_curve"])["t"]))
    if (it+1) % 100 == 0:
        print(f"PROGRESS {it+1}/500 fin05 running median {np.median([r['fin05'] for r in rows]):.3f}", flush=True)
df = pd.DataFrame(rows)
df.to_csv(f"{OUT}/perturb.csv", index=False)

def dist(col):
    v = df[col].values
    return {f"p{int(q)}": round(float(np.percentile(v, q)), 3) for q in (5, 10, 25, 50, 75, 90, 95)} | \
           dict(mean=round(float(v.mean()), 3), min=round(float(v.min()), 3), max=round(float(v.max()), 3))
RES = {}
for col in ("fin025", "fin05", "fin10", "early", "late", "mdd05", "ntr", "cand_day", "wk_t"):
    RES[col] = dist(col)
    print(f"DIST {col}: {RES[col]}", flush=True)
base_med05 = B10["cost0.005"]["med"]
shares = dict(
    share_fin05_ge2=round(float((df.fin05 >= 2).mean()), 3),
    share_fin05_ge_bench=round(float((df.fin05 >= BENCH["fin"]).mean()), 3),
    share_fin05_ge1=round(float((df.fin05 >= 1).mean()), 3),
    share_fin10_ge1=round(float((df.fin10 >= 1).mean()), 3),
    share_both_segments_gt1=round(float(((df.early > 1) & (df.late > 1)).mean()), 3),
    share_early_gt1=round(float((df.early > 1).mean()), 3),
    share_late_gt1=round(float((df.late > 1).mean()), 3),
    share_mdd_lt_m25=round(float((df.mdd05 < -0.25).mean()), 3),
    share_wk_t_gt2=round(float((df.wk_t > 2).mean()), 3),
    baseline_pct_in_dist=round(float((df.fin05 < base_med05).mean()*100), 1),
    baseline10_med05=base_med05)
print(f"SHARES: {shares}", flush=True)
# parameter sensitivity: Spearman vs log fin05
sens = {}
for col in ("a", "b", "c", "gate_w", "Hd", "K", "price", "nh", "badthr", "seal"):
    rho, p_ = stats.spearmanr(df[col], np.log(df.fin05))
    sens[col] = dict(rho=round(float(rho), 3), p=round(float(p_), 4))
print(f"SENSITIVITY spearman(param, log fin05): {sens}", flush=True)
# marginal medians by tercile of the three signal thresholds (descriptive)
for col in ("a", "b", "c", "Hd", "gate_w"):
    qs = df[col].quantile([1/3, 2/3]).values
    lo = df[df[col] <= qs[0]].fin05.median(); hi = df[df[col] > qs[1]].fin05.median()
    print(f"TERCILE {col}: low_med_fin05 {lo:.3f} high_med_fin05 {hi:.3f} cuts {qs.round(3).tolist()}", flush=True)
med05 = RES["fin05"]["p50"]; p10_05 = RES["fin05"]["p10"]
if med05 >= 2.0 and p10_05 >= BENCH["fin"] and shares["baseline_pct_in_dist"] <= 90:
    verdict = "PLATEAU"
elif med05 < BENCH["fin"] or shares["baseline_pct_in_dist"] > 95 or shares["share_fin05_ge2"] < 0.25:
    verdict = "FRAGILE/OVERFIT"
else:
    verdict = "OBSERVE"
print(f"VERDICT ex-ante rule: {verdict} (perturbed median05 {med05}, p10 {p10_05}, bench {BENCH['fin']}, baseline_pct {shares['baseline_pct_in_dist']}, share>=2 {shares['share_fin05_ge2']})", flush=True)
print(f"WORST5 fin05:\n{df.nsmallest(5, 'fin05').to_string(index=False)}", flush=True)
print(f"BEST5 fin05 (report only, NOT adopted):\n{df.nlargest(5, 'fin05').to_string(index=False)}", flush=True)

json.dump(dict(base30=B30, base10=B10, bench=BENCH, random=RC, dist=RES, shares=shares,
               sensitivity=sens, verdict=verdict,
               meta=dict(perturb_seed=20261232, n_perturb=500, sim_seeds="0..9 per config, baseline also 0..29",
                         window="2021-01-04..2026-11-30",
                         note="feature windows/lag fixed; ranks on base elig universe; early/late from same curves (not restart segments)")),
          open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("SAVED perturb.csv + results.json", flush=True)
