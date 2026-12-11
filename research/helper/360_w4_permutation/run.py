#!/usr/bin/env python3
"""360: permutation test per gate of W4 + Holm correction.

MANIFEST (frozen before run):
- Data ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz
  (SHA256 printed). Engine/universe = helper-344 (W4, 100wan, 100-share lots):
  main board incl delisted, PIT isST excluded, price>=3, |R|>25% invalid.
- W4 gates (entry day t): A LU[t-1] (R>=9.5%); B not LU[t-2];
  C rp60[t-1]<=0.5 (60d close position in H/L range, finite);
  D low open O[t]/Cf[t-1] in [0.96,0.97].
  Base (not a tested gate): main & valid[t-1] & ~isST[t-1] & Cf[t-1]>=3
  & finite O[t] & finite rp60[t-1]. Candidate = base & A&B&C&D (expect 247/186d).
- Entry t open buy, exit en+1 close (limit-down/missing defer), free=x+1,
  single position full ticket=eq(0.5% track)*1,000,000, lot-rounded, T+1.
  Pick 1 random among day's candidates (seed). Costs 0.25/0.5/1% round trip.
- Permutation (334 design): one gate at a time, others untouched. Each day
  pool = base & other-3-gates, k = # in pool passing tested gate (=observed
  candidate count that day); draw k uniformly w/o replacement from pool.
  Daily candidate count, day effects, other gates exactly preserved.
  B=999 per gate. Statistic = median final value over picking seeds 0,1,2
  (same seeds obs & perm). One-sided p=(1+#{perm>=obs})/(B+1).
  Holm across 4 primary portfolio p at 0.5% cost.
- Auxiliary signal stat from same shuffles: mean gross return (entry open ->
  exit close w/ defer) over ALL candidates that permutation, same p formula.
- Baseline 30 seeds for P2 (segments/yearly/weekly/EW). Trials: 4 gates x
  B=999, 1 design, no parameter search. Paper only.
"""
import os, math, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t_start = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for p in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""): h.update(b)
    print(f"INPUT {p} bytes={os.path.getsize(p)} sha256={h.hexdigest()}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
didx = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(1)/np.maximum(cnt, 1), 0.0); ew_r[0] = 0.0
COSTS = np.array([0.0025, 0.005, 0.01])
t0, t1 = didx["2021-01-04"], didx["2026-11-30"]

def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

# gate matrices indexed by entry day t (rows <2 unused)
A = np.zeros((T, N), bool); Bg = np.zeros((T, N), bool)
Cg = np.zeros((T, N), bool); Dg = np.zeros((T, N), bool); BASE = np.zeros((T, N), bool)
A[2:] = LU[1:-1]; Bg[2:] = ~LU[:-2]
Cg[1:] = np.isfinite(rp60[:-1]) & (rp60[:-1] <= 0.5)
with np.errstate(invalid="ignore", divide="ignore"):
    opr = O[1:]/Cf[:-1]
Dg[1:] = np.isfinite(O[1:]) & (opr >= 0.96) & (opr <= 0.97)
BASE[1:] = (main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3)
            & np.isfinite(O[1:]) & np.isfinite(rp60[:-1]))
GATES = [("A_LU_tminus1", A), ("B_noLU_tminus2", Bg), ("C_rp60_le0.5", Cg), ("D_lowopen_0.96-0.97", Dg)]
CAND = BASE & A & Bg & Cg & Dg
sig_obs = {t: [int(i) for i in np.where(CAND[t])[0]] for t in range(t0, t1) if CAND[t].any()}
pre_total = sum(int((LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                     & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)).sum())
                for t in range(t0, t1))
print(f"FUNNEL window {days[t0]}..{days[t1]} main_syms={int(main.sum())}/{N} "
      f"preopen_pool_cand_days={pre_total} signals={sum(len(v) for v in sig_obs.values())} "
      f"signal_days={len(sig_obs)} (344: preopen 13001 signals 247/186)")
for nm, G in GATES:
    base_n = int(BASE[t0:t1].sum()); pas = int((BASE[t0:t1] & G[t0:t1]).sum())
    print(f"FUNNEL {nm}: pass_in_base={pas}/{base_n} share={pas/base_n:.4f}")

# gross exit return per (entry day, stock), nan if no exit
GRET = np.full((T, N), np.nan)
for t in range(t0, t1):
    x = t+1
    ok = np.isfinite(O[t]) & np.isfinite(C[x]) & ~(valid[x] & (R[x] <= -0.095))
    GRET[t, ok] = C[x, ok]/O[t, ok]-1
    bad = np.where(np.isfinite(O[t]) & ~ok)[0]
    for i in bad:
        xx = exit_day(t, int(i))
        if xx is not None and xx > t: GRET[t, i] = C[xx, i]/O[t, i]-1

def run_port(sig, seeds, start=t0, end=t1):
    fin = []; mdds = []; ntrs = []; all_trades = []
    for sd in seeds:
        rng = np.random.default_rng(sd)
        eq = np.ones(3); peak = np.ones(3); mdd = np.zeros(3)
        free = start; trades = []
        for en in sorted(sig):
            if en < start or en >= end or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx))
            ticket = float(eq[1]*1000000)
            sh = int(ticket//(O[en, i]*100))*100
            if sh <= 0: continue
            x = exit_day(en, i)
            if x is None or x <= en: continue
            f = sh*O[en, i]/ticket
            r = float(C[x, i]/O[en, i]-1)
            eq = eq*(1+f*(r-COSTS)); peak = np.maximum(peak, eq)
            mdd = np.minimum(mdd, eq/peak-1)
            trades.append(dict(en=en, entry=days[en], yr=int(days[en][:4]), f=float(f), r=r))
            free = x+1
        fin.append(eq); mdds.append(mdd); ntrs.append(len(trades)); all_trades.append(trades)
    return dict(fin=np.array(fin), mdd=np.array(mdds), ntr=np.array(ntrs), trades=all_trades)

def summ(o, ci):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 4), p10=round(float(np.percentile(f, 10)), 4),
                p90=round(float(np.percentile(f, 90)), 4),
                mdd_med=round(float(np.median(o["mdd"][:, ci])), 4),
                ntr_med=int(np.median(o["ntr"])))

base = run_port(sig_obs, range(30))
for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
    print(f"BASELINE_W4 cost={c}: {summ(base, ci)} (344 base_100wan med 4.811/3.2831/1.5246)")
obs3 = np.median(run_port(sig_obs, range(3))["fin"], axis=0)
print(f"OBS_STAT median_seeds0-2 fin: 0.25%={obs3[0]:.4f} 0.5%={obs3[1]:.4f} 1%={obs3[2]:.4f}")
obs_cand = np.concatenate([GRET[t, sig_obs[t]] for t in sig_obs])
obs_cand = obs_cand[np.isfinite(obs_cand)]
obs_cand_mean = float(obs_cand.mean())
print(f"OBS_CAND gross_exit_mean={obs_cand_mean:.4f} median={np.median(obs_cand):.4f} "
      f"win={np.mean(obs_cand>0):.4f} n_cand={len(obs_cand)}")
print(f"EW main-board no cost {days[t0]}..{days[t1]} fin={float(np.prod(1+ew_r[t0:t1])):.4f} (344: 1.3009)")

# segments / yearly / weekly baseline (344 method)
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = didx[next(x for x in days if x >= a)]; e0 = max(i for i, x in enumerate(days) if x <= b)
    o = run_port(sig_obs, range(30), start=s0, end=e0)
    print(f"SEGMENT {seg} baseline standalone 0.5%: {summ(o,1)}")
yr = {}
for y in range(2021, 2027):
    vals = []
    for trades in base["trades"]:
        v = 1.0
        for tr in trades:
            if tr["yr"] == y: v *= 1+tr["f"]*(tr["r"]-0.005)
        vals.append(v)
    yr[y] = (round(float(np.median(vals)), 4), round(float(np.percentile(vals, 10)), 4))
print(f"YEARLY baseline 0.5% factor med/p10: {yr}")
ew_wk = {}
for t in range(t0, t1):
    y, m, dd_ = map(int, days[t].split("-")); k = dt.date(y, m, dd_).isocalendar()[:2]
    ew_wk[k] = ew_wk.get(k, 0.0)+math.log1p(ew_r[t])
allweeks = sorted(ew_wk); ew_vec = np.array([ew_wk[k] for k in allweeks])
per = []
for trades in base["trades"]:
    w = {}
    for tr in trades:
        y, m, dd_ = map(int, tr["entry"].split("-")); k = dt.date(y, m, dd_).isocalendar()[:2]
        w[k] = w.get(k, 0.0)+math.log(max(1e-12, 1+tr["f"]*(tr["r"]-0.005)))
    per.append(w)
wk_vec = np.array([np.mean([w.get(k, 0.0) for w in per]) for k in allweeks])
tt, pp = stats.ttest_1samp(wk_vec-ew_vec, 0)
print(f"WEEKLY baseline vs EW weeks n={len(allweeks)} mean_diff={np.mean(wk_vec-ew_vec):.5f} t={tt:.2f} p={pp:.4f}")

B = 999
results = {}
for gi, (nm, G) in enumerate(GATES):
    others = [GATES[j][1] for j in range(4) if j != gi]
    pool = {}; kk = {}
    for t in range(t0, t1):
        pm = BASE[t] & others[0][t] & others[1][t] & others[2][t]
        idx = np.where(pm)[0]
        k = int(G[t][idx].sum()) if len(idx) else 0
        if k > 0:
            pool[t] = idx; kk[t] = k
    tot_pool = sum(len(v) for v in pool.values()); tot_k = sum(kk.values())
    print(f"POOL {nm}: pool_cand_days={tot_pool} k_total={tot_k} k_share={tot_k/max(tot_pool,1):.4f} "
          f"days_with_k={len(pool)} pool_per_kday={tot_pool/max(len(pool),1):.2f}", flush=True)
    rng = np.random.default_rng(360000+gi)
    perm_fin = np.zeros((B, 3)); perm_cand = np.zeros(B); perm_ntr = np.zeros(B)
    for b in range(B):
        sig = {}; fs = 0.0; fn = 0
        for t, idx in pool.items():
            k = kk[t]
            sel = idx if k >= len(idx) else rng.choice(idx, k, replace=False)
            sig[t] = [int(i) for i in sel]
            g = GRET[t, sel]; g = g[np.isfinite(g)]
            fs += g.sum(); fn += len(g)
        perm_cand[b] = fs/max(fn, 1)
        o = run_port(sig, range(3))
        perm_fin[b] = np.median(o["fin"], axis=0); perm_ntr[b] = np.median(o["ntr"])
        if (b+1) % 250 == 0: print(f" {nm} {b+1}/{B} elapsed={time.time()-t_start:.0f}s", flush=True)
    ps = []
    for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
        pf = perm_fin[:, ci]; p = (1+np.sum(pf >= obs3[ci]))/(B+1); ps.append(p)
        print(f"PERM {nm} B={B} cost{c}: obs={obs3[ci]:.4f} perm_med={np.median(pf):.4f} "
              f"perm_p10={np.percentile(pf,10):.4f} perm_p90={np.percentile(pf,90):.4f} "
              f"perm_max={pf.max():.4f} obs/perm_med={obs3[ci]/np.median(pf):.4f} "
              f"n_perm_ge_obs={int(np.sum(pf>=obs3[ci]))} p={p:.4f}")
    pc = (1+np.sum(perm_cand >= obs_cand_mean))/(B+1)
    print(f"PERM_CAND {nm}: obs_mean={obs_cand_mean:.4f} perm_med={np.median(perm_cand):.4f} "
          f"perm_p10={np.percentile(perm_cand,10):.4f} perm_p90={np.percentile(perm_cand,90):.4f} "
          f"n_perm_ge_obs={int(np.sum(perm_cand>=obs_cand_mean))} p={pc:.4f} "
          f"perm_ntr_med_of_medians={np.median(perm_ntr):.1f}", flush=True)
    results[nm] = (ps, pc)

prim = [nm for nm, _ in GATES]
pvals = {n: results[n][0][1] for n in prim}
order = sorted(prim, key=lambda n: pvals[n]); holm = {}; run_max = 0.0
for rank, n in enumerate(order):
    run_max = max(run_max, min(1.0, (len(prim)-rank)*pvals[n])); holm[n] = run_max
for n in prim:
    ps, pc = results[n]
    print(f"PVAL {n}: portfolio p 0.25%={ps[0]:.4f} 0.5%={ps[1]:.4f} 1%={ps[2]:.4f} "
          f"cand_gross_p={pc:.4f} holm_0.5%={holm[n]:.4f}")
print(f"TRIALS 4 gates x B={B} permutations = {4*B} permuted portfolios (x3 picking seeds), "
      f"1 design, no parameter search; Holm family = 4 portfolio p at 0.5%. "
      f"One-sided p=(1+#perm>=obs)/(B+1), resolution floor {1/(B+1):.4f}. "
      f"Elapsed {time.time()-t_start:.0f}s. NOTE obs stat=median seeds0-2 (fair vs perm, "
      f"noisier than 30-seed); candidates same-day/overlapping exits make cand p optimistic; "
      f"open-fill slippage/auction queue 未核实; paper only, no orders.")
print("DONE 360")
