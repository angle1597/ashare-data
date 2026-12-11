"""B-lane H-B2' (cold absolute-threshold) + H-B5 (panic+steady combo, real isST).
Own implementation; rules transcribed from reports (panic report SS2/SS3, cold report R6).
"""
import json, os
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
D = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (D[k].astype(float) for k in ("O", "C", "H", "L", "V"))
days = np.array([str(x)[:10] for x in D["days"]])
syms = np.array([str(s) for s in D["syms"]])
B = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
isST = B["isST"].astype(bool)
AMT = B["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.full_like(C, np.nan); R[1:] = Cf[1:] / Cf[:-1] - 1
bad = np.abs(R) > 0.25
valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095); LD = valid & (R <= -0.095)
yrs = np.array([int(d[:4]) for d in days])
s1 = next(i for i, d in enumerate(days) if d >= "2021-01-04")
e1 = max(i for i, d in enumerate(days) if d <= "2026-11-30")
nDN = (LD & ~isST & valid).sum(1)
panic_days = set(t for t in range(s1, e1) if nDN[t] >= 50)

def seg(vals, yy):
    vals = np.array(vals, float); yy = np.array(yy)
    out = {}
    for name, m in (("all", np.ones(len(vals), bool)), ("21-23", yy <= 2023), ("24-26", yy >= 2024)):
        v = vals[m]; v = v[np.isfinite(v)]
        out[name] = dict(n=int(len(v)), mean=float(np.mean(v)) if len(v) else None,
                         median=float(np.median(v)) if len(v) else None,
                         win=float(np.mean(v > 0)) if len(v) else None)
    return out

def exit_close(e, i, hold):
    x = e + hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

# ---- shared features ----
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
r60 = np.full_like(C, np.nan); r60[60:] = Cf[60:] / Cf[:-60] - 1
hi60 = np.full_like(C, np.nan)
from numpy.lib.stride_tricks import sliding_window_view as swv
hi60[59:] = np.nanmax(swv(np.where(np.isfinite(H), H, Cf), 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
csA = np.cumsum(np.where(valid, AMT, 0.0), axis=0); cnA = np.cumsum(valid.astype(float), axis=0)
amt20 = np.full_like(C, np.nan); amt120 = np.full_like(C, np.nan)
amt20[20:] = (csA[20:] - csA[:-20]) / np.maximum(cnA[20:] - cnA[:-20], 1)
amt120[120:] = (csA[120:] - csA[:-120]) / np.maximum(cnA[120:] - cnA[:-120], 1)
csV = np.cumsum(np.where(valid, V, 0.0), axis=0)
V5 = np.full_like(C, np.nan); V60 = np.full_like(C, np.nan)
V5[5:] = (csV[5:] - csV[:-5]) / np.maximum(cnA[5:] - cnA[:-5], 1)
V60[60:] = (csV[60:] - csV[:-60]) / np.maximum(cnA[60:] - cnA[:-60], 1)
vr = V5 / V60
nhist = np.cumsum(valid.astype(float), axis=0)
bad20 = np.cumsum(bad.astype(float), axis=0); bad20c = bad20.copy(); bad20c[20:] = bad20[20:] - bad20[:-20]
# 60d max single-day return (raw R, nan-> -inf) and 60d LU count
Rfill = np.where(np.isfinite(R), R, -np.inf)
max60 = np.full_like(C, -np.inf)
max60[59:] = np.max(swv(Rfill, 60, axis=0), axis=2)
lu60 = np.cumsum(LU.astype(float), axis=0); lu60c = lu60.copy(); lu60c[60:] = lu60[60:] - lu60[:-60]

def qrank_day(X, mask):
    out = np.full(N, np.nan); idx = np.where(mask & np.isfinite(X))[0]
    if len(idx): out[idx] = (np.argsort(np.argsort(X[idx])) + 0.5) / len(idx)
    return out

res = {}

# ================= H-B2' event layer =================
cold_sig, cold_bench, cold_yr, overlap_n, overlap_tot = [], [], [], 0, 0
bench_cache = {}
def bench_close(e, hold):
    if (e, hold) not in bench_cache:
        m = main & valid[e] & ~isST[e] & (Cf[e] >= 3)
        idx = np.where(m)[0]; x = e + hold
        bench_cache[(e, hold)] = float(np.nanmean(C[x, idx] / C[e, idx] - 1)) if len(idx) and x < T else np.nan
    return bench_cache[(e, hold)]

for t in range(max(s1, 130), e1 - 12):
    e = t + 1
    elig = main & valid[t] & (nhist[t] >= 120)
    # R6 cross-section pool (for overlap diagnostic only)
    r20p = qrank_day(r20[t], elig); amtp = qrank_day(amt20[t], elig); offp = qrank_day(off60[t], elig)
    r6 = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
    m = (main & valid[t] & ~isST[t] & (Cf[t] >= 3) & (nhist[t] >= 120)
         & (r20[t] <= -0.25) & (off60[t] <= -0.25) & (amt20[t] <= 0.7 * amt120[t])
         & (bad20c[t] == 0) & ~LU[t])
    idx = np.where(m)[0]
    if len(idx) == 0: continue
    b = bench_close(e, 10)
    if not np.isfinite(b): continue
    overlap_tot += len(idx); overlap_n += int((r6[idx]).sum())
    for i in idx:
        if not np.isfinite(C[e, i]) or R[e, i] >= 0.095: continue
        x = exit_close(e, i, 10)
        if x is None: continue
        cold_sig.append(C[x, i] / C[e, i] - 1); cold_bench.append(b); cold_yr.append(yrs[t])
cold_sig = np.array(cold_sig); cold_exc = cold_sig - np.array(cold_bench)
for cost in (0.0025, 0.005):
    res[f"H-B2_event_cost{cost}"] = dict(n=int(len(cold_sig)), gross=seg(cold_sig, cold_yr),
        excess=seg(cold_exc, cold_yr), net_mean=float(np.mean(cold_sig - cost)) if len(cold_sig) else None,
        overlap_with_R6=dict(n=int(overlap_tot), overlap=int(overlap_n),
                             share=float(overlap_n / overlap_tot) if overlap_tot else None))

# ================= H-B2' portfolio: 2 slots, lag1 close buy, hold 10d =================
def run_slots(cand_by_day, K, hold, costs, nsim=30, seed=0, exit_fn=None):
    """cand_by_day: dict day->np.array candidate indices (signal day t; buy at t+1 close).
    exit_fn(i, entry_day) -> exit day (default entry+hold). Returns fin/mdd per cost."""
    rng = np.random.default_rng(seed)
    fin = np.zeros((nsim, len(costs))); mdd = np.zeros((nsim, len(costs)))
    curves = []
    for k in range(nsim):
        cap = np.full((K, len(costs)), 1.0 / K); hold_i = [-1] * K; ent = [0] * K; exd = [0] * K
        eq = np.zeros((e1 - s1 + 1, len(costs)))
        for t in range(s1, e1 + 1):
            for j in range(K):
                i = hold_i[j]
                if i >= 0 and t >= exd[j]:
                    if (valid[t, i] and R[t, i] > -0.095) or t == e1:
                        x = t
                        r = C[x, i] / C[ent[j], i] - 1
                        cap[j] *= (1 + r - np.array(costs)); hold_i[j] = -1
            if t < e1 and t in cand_by_day:
                free = [j for j in range(K) if hold_i[j] < 0]
                if free:
                    held = set(h for h in hold_i if h >= 0)
                    cl = [i for i in cand_by_day[t] if i not in held and np.isfinite(C[t + 1, i]) and R[t + 1, i] < 0.095]
                    if cl:
                        pick = list(rng.choice(cl, size=min(len(free), len(cl)), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick):
                            hold_i[j] = int(i); ent[j] = t + 1
                            exd[j] = exit_fn(i, t + 1) if exit_fn else t + 1 + hold
            v = cap.copy()
            for j in range(K):
                i = hold_i[j]
                if i >= 0: v[j] = cap[j] * Cf[t, i] / C[ent[j], i]
            eq[t - s1] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0)
        if k == 0: curves.append(eq)
    # segments: value at year ends
    return fin, mdd

cand_cold = {}
for t in range(max(s1, 130), e1 - 12):
    m = (main & valid[t] & ~isST[t] & (Cf[t] >= 3) & (nhist[t] >= 120)
         & (r20[t] <= -0.25) & (off60[t] <= -0.25) & (amt20[t] <= 0.7 * amt120[t])
         & (bad20c[t] == 0) & ~LU[t])
    idx = np.where(m)[0]
    if len(idx): cand_cold[t] = idx
for K in (2,):
    fin, mdd = run_slots(cand_cold, K, 10, (0.0025, 0.005), nsim=30)
    for ci, cost in enumerate((0.0025, 0.005)):
        res[f"H-B2_portfolio_K{K}_cost{cost}"] = dict(
            fin_median=float(np.median(fin[:, ci])), fin_p10=float(np.percentile(fin[:, ci], 10)),
            fin_p90=float(np.percentile(fin[:, ci], 90)), mdd_median=float(np.median(mdd[:, ci])))

# ================= H-B5: steady + panic combo, real isST =================
# steady signals per day (signal day t, buy t+1 close)
steady_cand = {}
for t in range(max(s1, 60), e1):
    elig = main & valid[t] & ~isST[t] & (Cf[t] >= 3) & np.isfinite(r60[t]) & np.isfinite(amt20[t])
    amtp = qrank_day(amt20[t], elig)
    m = elig & (r60[t] >= 0.30) & (lu60c[t] == 0) & (max60[t] < 0.07) & (amtp <= 1 / 3)
    idx = np.where(m)[0]
    if len(idx): steady_cand[t] = idx
# panic picks per panic day: r20vr rank-sum (q20+qv), buy t+1 close, hold 10d
panic_pick = {}
for t in sorted(panic_days):
    U = main & valid[t] & ~isST[t] & (Cf[t] >= 3) & np.isfinite(r20[t]) & np.isfinite(vr[t])
    q20 = qrank_day(r20[t], U); qv = qrank_day(vr[t], U)
    score = np.where(U, q20 + qv, np.inf)
    order = np.argsort(score)
    panic_pick[t] = [int(i) for i in order if np.isfinite(score[i])]

_exit_cache = {}
def steady_exit_day(i, entry):
    """first LU day after entry, then first non-LU close after it; cap 120d."""
    key = (int(i), int(entry))
    if key in _exit_cache: return _exit_cache[key]
    lu_day = None
    for x in range(entry, min(entry + 120, T)):
        if LU[x, i]:
            lu_day = x; break
    if lu_day is None:
        out = min(entry + 120, e1)
    else:
        out = min(entry + 120, e1)
        for x in range(lu_day + 1, min(entry + 120, T) + 1):
            if x > e1: out = e1; break
            if not LU[x, i] and np.isfinite(C[x, i]): out = x; break
    _exit_cache[key] = out
    return out

def run_combo(K, cost, nsim=20, seed=0, use_panic=True):
    rng = np.random.default_rng(seed)
    fins, mdds, yearly = [], [], []
    for k in range(nsim):
        cap = np.full(K, 1.0 / K); hold_i = [-1] * K; ent = [0] * K; exd = [0] * K; kind = [""] * K
        eq = np.zeros(e1 - s1 + 1)
        panic_hold_until = -1
        for t in range(s1, e1 + 1):
            # sells (steady exit rule evaluated daily; panic fixed exit)
            for j in range(K):
                i = hold_i[j]
                if i < 0: continue
                if kind[j] == "panic":
                    if t >= exd[j] and ((valid[t, i] and R[t, i] > -0.095) or t == e1):
                        cap[j] *= (1 + C[t, i] / C[ent[j], i] - 1 - cost); hold_i[j] = -1
                else:
                    xd = steady_exit_day(i, ent[j])
                    if t >= xd and ((valid[t, i] and R[t, i] > -0.095) or t == e1):
                        cap[j] *= (1 + C[t, i] / C[ent[j], i] - 1 - cost); hold_i[j] = -1
            # panic switch (B: next-day confirm): panic day t -> act at t+1 close
            if use_panic and t - 1 in panic_days:
                pt = t - 1
                # sell all steady at t close
                for j in range(K):
                    i = hold_i[j]
                    if i >= 0 and kind[j] == "steady" and ((valid[t, i] and R[t, i] > -0.095) or t == e1):
                        cap[j] *= (1 + C[t, i] / C[ent[j], i] - 1 - cost); hold_i[j] = -1
                # buy panic picks into free slots (at t close = entry t)
                free = [j for j in range(K) if hold_i[j] < 0]
                picks = [i for i in panic_pick.get(pt, []) if np.isfinite(C[t, i]) and R[t, i] < 0.095][:len(free)]
                for j, i in zip(free, picks):
                    hold_i[j] = int(i); ent[j] = t; exd[j] = t + 10; kind[j] = "panic"
            # fill free slots from steady pool (signal day t-1 -> buy t close), skip while panic holding? (panic report: during panic hold, only empty slots take panic; steady refill after panic exit)
            if t < e1:
                free = [j for j in range(K) if hold_i[j] < 0]
                if free and (t - 1) in steady_cand:
                    held = set(h for h in hold_i if h >= 0)
                    cl = [i for i in steady_cand[t - 1] if i not in held and np.isfinite(C[t, i]) and R[t, i] < 0.095]
                    if cl:
                        pick = list(rng.choice(cl, size=min(len(free), len(cl)), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick):
                            hold_i[j] = int(i); ent[j] = t; exd[j] = steady_exit_day(int(i), t); kind[j] = "steady"
            v = cap.copy()
            for j in range(K):
                i = hold_i[j]
                if i >= 0: v[j] = cap[j] * Cf[t, i] / C[ent[j], i]
            eq[t - s1] = v.sum()
        fins.append(eq[-1]); pk = np.maximum.accumulate(eq); mdds.append((eq / pk - 1).min())
        # segments & years
        segv = {}
        for a, b, nm in ((s1, next(i for i, d in enumerate(days) if d >= "2024-01-01"), "21-23"),
                         (next(i for i, d in enumerate(days) if d >= "2024-01-01"), e1, "24-26")):
            segv[nm] = float(eq[b - s1] / eq[a - s1]) if eq[a - s1] > 0 else None
        yr = {}
        for y in range(2021, 2027):
            ys = [i for i, d in enumerate(days) if d.startswith(str(y))]
            ys = [i for i in ys if s1 <= i <= e1]
            if len(ys) >= 2: yr[str(y)] = float(eq[ys[-1] - s1] / eq[ys[0] - s1])
        yearly.append((segv, yr))
    seg_med = {nm: float(np.median([y[0][nm] for y in yearly])) for nm in ("21-23", "24-26")}
    yr_med = {y: float(np.median([yy[1].get(y, np.nan) for yy in yearly])) for y in ("2021", "2022", "2023", "2024", "2025", "2026")}
    return dict(fin_median=float(np.median(fins)), fin_p10=float(np.percentile(fins, 10)),
                fin_p90=float(np.percentile(fins, 90)), mdd_median=float(np.median(mdds)),
                seg_median=seg_med, year_median=yr_med)

for K in (2, 3):
    for use_panic, tag in ((True, "combo_B"), (False, "steady_only")):
        for cost in (0.0025, 0.005, 0.01):
            r = run_combo(K, cost, nsim=30, use_panic=use_panic)
            res[f"H-B5_K{K}_{tag}_cost{cost}"] = r
            print(f"HB5 K{K} {tag} cost{cost}: {r}", flush=True)

json.dump(res, open(f"{OUT}/results_hb5_v2.json", "w"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
