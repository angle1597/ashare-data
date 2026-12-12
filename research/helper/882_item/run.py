#!/usr/bin/env python3
"""882: 879 B-batch - yearly cells for 363 and 438, original engines, no param change.

Yearly definition (fixed here, same as original two-segment definition):
independent start each calendar year (363: run_port start=first trading day
>=Jan1 [2021: 2021-01-04], end=last <=Dec31 [2026: <=2026-11-30, incomplete
year], seeds 0..29, forced exit at year end as in segment runs; 438: entry
days filtered to that year, simulate() fresh with seed 438001, NSIM=5000).
Engines copied from research/helper/363_paper_candidates/run.py and
research/helper/438_alt_threshold/run.py; anchors (full + two segments)
recomputed and compared to original output.txt values. Paper only.
"""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
EXP = {"cache_full5_v2.npz": "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605",
       "bs_aligned_v2.npz": "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"}
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    print(f"MANIFEST {f} sha256={h} match_original={h == EXP[os.path.basename(f)]}")
    assert h == EXP[os.path.basename(f)], "data SHA differs from 363/438 originals"
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)

# ================= 363 engine (verbatim logic) =================
print("== 363 yearly (62 baseline, seeds 0..29, 8 slots, hold 10d) ==")
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    import warnings; warnings.filterwarnings("ignore", category=RuntimeWarning)
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig363 = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
pr, pa, po = pct(r20, elig363), pct(amt20, elig363), pct(off60, elig363)
mask = (elig363 & (pr > 0.6)) & (elig363 & (pa <= 0.2)) & (elig363 & (po <= 0.2))
P = np.cumprod(1+Rc, axis=0)
mm = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, mm[t]].mean() if mm[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
exec_t = traded & ~luS & elig363
cand62 = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & exec_t[t])[0]
    if len(idx): cand62[t] = idx
print(f"363 FUNNEL cand62_gateopen={sum(len(cand62[t]) for t in range(S,E) if above[t] and cand62[t] is not None)} "
      f"cand62_alldays={sum(len(c) for c in cand62 if c is not None)} (orig 5654/8223)")

def run_port(cand, gate, seeds, start=S, end=E, equity=False, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)) if equity else None; tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - costs); tl += 1; hold[j] = -1
            if t < end and gate[t] and cand[t] is not None and len(cand[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            if equity:
                v = cap.copy()
                for j in range(K):
                    if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
                eq[t-start] = v.sum(0)
        if equity:
            fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0); curves.append(eq)
        else:
            fin[si] = cap.sum(0)
        ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves) if equity else None, occ=occ)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

base = run_port(cand62, above, range(30), equity=True)
for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
    print(f"363 ANCHOR FULL cost={c}: {summ(base, ci)} occ_mean={base['occ'].mean():.2f}")
print("363 ANCHOR_ORIG FULL 0.25% med=3.119 p10=2.680 p90=3.620 mdd_med=-0.193 ntr_med=675 | "
      "0.5% med=2.535 p10=2.185 p90=2.947 mdd_med=-0.216 | 1% med=1.676 p10=1.453 p90=1.960 mdd_med=-0.286")
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    o = run_port(cand62, above, range(30), start=s0, end=e0, equity=True)
    print(f"363 ANCHOR SEGMENT {seg} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])))
print("363 ANCHOR_ORIG SEGMENT 2021-23 0.5% med=1.175 p10=1.102 p90=1.277 mdd_med=-0.163 ntr_med=330 | "
      "2024-26 0.5% med=2.247 p10=1.841 p90=2.561 mdd_med=-0.207 ntr_med=344")
for y in range(2021, 2027):
    a = "2021-01-04" if y == 2021 else f"{y}-01-01"
    b = "2026-11-30" if y == 2026 else f"{y}-12-31"
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    o = run_port(cand62, above, range(30), start=s0, end=e0, equity=True)
    gate_days = int(above[s0:e0].sum()); cand_n = sum(len(cand62[t]) for t in range(s0, e0) if above[t] and cand62[t] is not None)
    print(f"363 YEAR {y} {days[s0]}..{days[e0]} gate_open_days={gate_days}/{e0-s0} cand_gateopen={cand_n} standalone: "
          + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"]))
          + (" (2026 incomplete year to 2026-11-30)" if y == 2026 else ""))

# ================= 438 engine (verbatim logic) =================
print("== 438 yearly (W4 three arms, NSIM=5000, seed=438001) ==")
NSIM = 5000; COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU_EX = np.zeros_like(valid)
rate = np.where(ISST[1:], 0.05, 0.10)
lim = np.floor(Cf[:-1]*(1+rate)*100+0.5)/100.0
LU_EX[1:] = valid[1:] & np.isfinite(Cf[:-1]) & (C[1:] >= lim-1e-9)
ARMS = {"A95": valid & (R >= 0.095), "A99": valid & (R >= 0.099), "EXACT": LU_EX}
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
def build(LU):
    stages = dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"], 0); sig = {}
    for t in range(max(2, s0), e0):
        a = LU[t-1]; stages["lu_prev"] += int(a.sum())
        a = a & ~LU[t-2]; stages["no_lu_prev2"] += int(a.sum())
        a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3); stages["main_valid_nonST_price3"] += int(a.sum())
        a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5); stages["rp60_le05"] += int(a.sum())
        cand = np.where(a)[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
            stages["open_band_9697"] += int(len(keep))
            if len(keep): sig[t] = keep.astype(int)
    return sig, stages
def prep(sig):
    out = {}
    for en, idx in sig.items():
        idx = np.asarray(idx, dtype=int); x = np.full(len(idx), en+1, dtype=int)
        for _ in range(T):
            xc = np.minimum(x, T-1)
            badx = (x < T) & (~np.isfinite(C[xc, idx]) | (valid[xc, idx] & (R[xc, idx] <= -0.095)))
            if not badx.any(): break
            x = np.where(badx, x+1, x)
        ok = (x < T) & np.isfinite(C[np.minimum(x, T-1), idx]) & (x > en); xc = np.minimum(x, T-1)
        r = np.where(ok, C[xc, idx]/O[en, idx]-1, 0.0); p = O[en, idx]
        sh = np.where(np.isfinite(p) & (p > 0), (10000.0//(np.where(p > 0, p, np.nan)*100))*100, 0)
        f = np.where(sh > 0, sh*p/10000.0, 0.0); out[en] = (x, r, f, ok)
    return out
def simulate(sig, prep_, entry_days):
    rng = np.random.default_rng(438001); n = NSIM; free = np.full(n, s0, dtype=int)
    logterm = np.zeros((n, 3)); eq = np.ones((n, 3)); peak = np.ones((n, 3)); mdd = np.zeros((n, 3)); ntr = np.zeros(n, dtype=int)
    for en in entry_days:
        idx = sig.get(en, [])
        if len(idx) == 0: continue
        x, r, f, ok = prep_[en]; j = rng.integers(len(idx), size=n)
        active = (en >= free) & ok[j]
        if not active.any(): continue
        free = np.where(active, x[j]+1, free); rec = active & (f[j] > 0)
        if rec.any():
            fac = np.where(rec[:, None], 1+f[j][:, None]*(r[j][:, None]-COSTS[None, :]), 1.0)
            logterm += np.log(fac); eq *= fac; peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1); ntr += rec
    return dict(term=np.exp(logterm), mdd=mdd, ntr=ntr)
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def evstat(v):
    v = np.asarray(v, float); n = len(v)
    if n == 0: return "n=0"
    return f"n={n} mean={v.mean():+.4f} net05={v.mean()-0.005:+.4f} med={np.median(v):+.4f} win={np.mean(v>0):.3f}"
ORIG438 = {"A95": "signals=247 fin0.5% med=3.6591 seg21-23 med=2.6111 seg24-26 med=1.4070",
           "A99": "signals=229 fin0.5% med=2.5790 seg21-23 med=2.3312 seg24-26 med=1.1058",
           "EXACT": "signals=220 fin0.5% med=2.7787 seg21-23 med=2.1554 seg24-26 med=1.2944"}
for lab, LU in ARMS.items():
    sig, stages = build(LU); pr_ = prep(sig)
    ev = {}
    for en, idx in sig.items():
        x, r, f, ok = pr_[en]
        for k, i in enumerate(idx):
            if ok[k]: ev[(en, int(i))] = float(r[k])
    res = simulate(sig, pr_, sorted(sig))
    print(f"438 ANCHOR {lab} signals={sum(len(v) for v in sig.values())} days={len(sig)} ntr_med={np.median(res['ntr']):.0f} "
          + " ".join(f"fin{CLAB[ci]} {q3(res['term'][:,ci])}" for ci in range(3))
          + f" MDDmed05={np.median(res['mdd'][:,1]):.4f} share>1_05={np.mean(res['term'][:,1]>1):.3f}")
    for seg, yset in (("2021-23", {2021,2022,2023}), ("2024-26", {2024,2025,2026})):
        ed = [t for t in sorted(sig) if yrs[t] in yset]
        o = simulate(sig, pr_, ed)
        print(f"438 ANCHOR SEGMENT {lab} {seg} independent signals={sum(len(sig[t]) for t in ed)} days={len(ed)} ntr_med={np.median(o['ntr']):.0f} "
              + " ".join(f"fin{CLAB[ci]} {q3(o['term'][:,ci])}" for ci in range(3))
              + f" MDDmed05={np.median(o['mdd'][:,1]):.4f} share>1_05={np.mean(o['term'][:,1]>1):.3f}")
    print(f"438 ANCHOR_ORIG {lab} {ORIG438[lab]}")
    for y in range(2021, 2027):
        ed = [t for t in sorted(sig) if yrs[t] == y]
        o = simulate(sig, pr_, ed)
        print(f"438 YEAR {lab} {y} independent signals={sum(len(sig[t]) for t in ed)} days={len(ed)} ntr_med={np.median(o['ntr']):.0f} "
              + " ".join(f"fin{CLAB[ci]} {q3(o['term'][:,ci])}" for ci in range(3))
              + f" MDDmed05={np.median(o['mdd'][:,1]):.4f} share>1_05={np.mean(o['term'][:,1]>1):.3f} "
              + f"EVENT {evstat([v for (t,i),v in ev.items() if yrs[t]==y])}"
              + (" (2026 incomplete year, entry<=2026-11-27)" if y == 2026 else ""))
print(f"DONE trials=0 new params (yearly aggregation only, original params/seeds) elapsed={time.time()-t0:.1f}s paper only")
