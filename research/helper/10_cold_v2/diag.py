#!/usr/bin/env python3
"""Diagnostic: D lag0/lag1 on v2 with OLD convention (nsim=200, single master rng seed 7,
mimicking old final.py/core.run) to check whether the 30-sim headline medians are stable.
Also re-runs D lag0/lag1 on OLD data (cache_full5.npz + bs_aligned.npz, proxy st_cnt<3)
with the same 30-sim per-sim seeds, to verify the engine reproduces the old report
(2.59/2.45) before attributing the move to v2 data.
"""
import numpy as np, pandas as pd, datetime as dt, os

W = os.path.expanduser("~/workspace/18w-work")

def build(cache, bsfile, use_real_st):
    d = np.load(cache, allow_pickle=True)
    O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
    days = [str(x)[:10] for x in d["days"]]
    syms = [str(s) for s in d["syms"]]
    T, N = C.shape
    bs = np.load(bsfile, allow_pickle=True)
    assert list(bs["days"]) == days and list(bs["syms"]) == syms
    ISST = bs["isST"].astype(bool)
    main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
    traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
    Cf = C.copy()
    for t in range(1, T):
        Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
    R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
    bad = np.abs(R) > 0.25
    Rc = np.where(bad, 0.0, R)
    Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
    luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
    dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
    lu = traded & (R >= 0.095)
    st5 = traded & (np.abs(R) >= 0.048) & (np.abs(R) <= 0.052) & (((R > 0) & (Cf >= Hf * 0.999)) | ((R < 0) & (Cf <= Lf * 1.001)))
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
    st_cnt = rsum(st5, 250); bad60 = rsum(bad, 61)
    AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)
    amt20 = rsum(AMT, 20) / 20
    r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
    from numpy.lib.stride_tricks import sliding_window_view as sw
    hi60 = np.full_like(C, np.nan)
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = Cf / hi60 - 1
    nhist = np.cumsum(traded, 0)
    base = main & traded & (nhist >= 120) & (Cf >= 3) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
    elig = base & (~ISST) if use_real_st else base & (st_cnt < 3)
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
        return P
    mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
    P = np.cumprod(1 + Rc, axis=0)
    return dict(days=days, syms=syms, T=T, traded=traded, luS=luS, dnS=dnS, elig=elig, mask=mask, P=P)

def run(F, K=8, Hd=10, lag=0, costs=(0.0025, 0.005, 0.01), nsim=30, master_seed=None):
    days = F["days"]; T = F["T"]; traded = F["traded"]; luS = F["luS"]; dnS = F["dnS"]
    elig = F["elig"]; mask = F["mask"]; P = F["P"]
    s = days.index(next(x for x in days if x >= "2021-01-04"))
    e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
    cands = [None] * T
    for t in range(s, e):
        mm = mask[t - lag] & traded[t] & ~luS[t]
        if lag: mm = mm & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs)
    fin = np.zeros((nsim, nc))
    rng_master = np.random.default_rng(master_seed) if master_seed is not None else None
    for k in range(nsim):
        rng = rng_master if rng_master is not None else np.random.default_rng(k)
        cap = np.full((K, nc), 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
        eq = np.zeros((e - s + 1, nc))
        for t in range(s, e + 1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i] / P[ent[j], i] - 1
                    cap[j] *= (1 + r - np.array(costs)); hold[j] = -1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j] * P[t, i] / P[ent[j], i]
            eq[t - s] = v.sum(0)
        fin[k] = eq[-1]
    return fin

# 1) v2, old convention: nsim=200, master seed 7
Fv2 = build(f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", True)
for lag in (0, 1):
    fin = run(Fv2, lag=lag, nsim=200, master_seed=7)
    print(f"DIAG v2 D lag{lag} nsim=200 master-seed7: 0.25% med {np.median(fin[:,0]):.3f} | 0.5% med {np.median(fin[:,1]):.3f} p10 {np.percentile(fin[:,1],10):.3f} p90 {np.percentile(fin[:,1],90):.3f} | 1% med {np.median(fin[:,2]):.3f}", flush=True)
# 2) old data, 30-sim per-sim seeds: engine reproduction check vs old report 2.59/2.45
Fold = build(f"{W}/data/cache_full5.npz", f"{W}/bs_aligned.npz", False)
for lag in (0, 1):
    fin = run(Fold, lag=lag, nsim=30)
    print(f"DIAG OLD-data D lag{lag} nsim=30 per-sim seeds (old report 200-sim: lag0 2.59 lag1 2.45): 0.5% med {np.median(fin[:,1]):.3f} p10 {np.percentile(fin[:,1],10):.3f} p90 {np.percentile(fin[:,1],90):.3f}", flush=True)
