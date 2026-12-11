#!/usr/bin/env python3
"""Item 341: G2 (low amt20) gate yearly split - standalone return + permutation p.

MANIFEST (frozen before run):
- Source of rule/calibre: helper 334_permutation report.md+run.py (fetched via PAT).
  62 gates: G1 r20 pct>0.6, G2 amt20 pct<=0.2, G3 off60 pct<=0.2 (signal t-1),
  G4 main-board EW level>20d MA (entry day t). 8 slots, entry t close
  (eligible/traded/not sealed limit-up), hold 10 trading days, exit close
  (sealed limit-down/suspension defer), costs 0.25/0.5/1% round trip.
  Universe: main board incl delisted, point-in-time isST excluded daily,
  listed>=120d, close>=3, no |R|>25% prior 60d. Window 2021-01-04..2026-11-30.
  Data cache_full5_v2.npz + bs_aligned_v2.npz, SHA256 printed.
- Two layers, both yearly standalone (capital resets each Jan; 2026 to 11-30):
  A) MARGINAL (primary, 334 design split by year): other gates G1/G3/G4 kept;
     on G4-open entry days pool=pass G1&G3 at t-1 & executable at t,
     k=# in pool passing G2; shuffle G2 label within pool/day (k/day fixed).
     B=999/year + B=999 full-window replication of 334.
  B) G2-ONLY standalone: candidates=G2 only (no G1/G3/G4), gate always open;
     pool=eligible t-1 & executable t, k=# passing G2; shuffle G2 label
     within pool/day. B=199/year (pool ~2500/day, k~500/day; coarser p
     resolution 0.005 stated wherever used).
- Statistic: median final value over picking seeds 0,1,2 (same seeds obs/perm),
  per cost; obs also 30 seeds for med/p10/p90/mdd/ntr. One-sided
  p=(1+#{perm>=obs})/(B+1). Holm across 6 yearly p at 0.5%, per layer.
- Auxiliary: candidate 10d gross fwd mean (t close->t+10 close) same shuffles.
- Trial count: 1 gate x (6yr marginal + 6yr G2-only + 1 full marginal) = 13
  permutation families, no parameter search. Yearly standalone with
  full-sample-chosen params = pseudo-OOS only, NOT true rolling OOS.
- Limits: overlapping 10d holds; 3-seed median noisy (fair obs vs perm);
  close-fill slippage unverified. Paper only, no orders.
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
G = [elig & (pr > 0.6), elig & (pa <= 0.2), elig & (po <= 0.2)]
mask = G[0] & G[1] & G[2]
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
for i, nm in enumerate(["G1_r20>0.6", "G2_amt20<=0.2", "G3_off60<=0.2"]):
    base = elig[S-1:E-1].sum(); pas = G[i][S-1:E-1].sum()
    print(f"FUNNEL {nm}: pass={int(pas)}/{int(base)} share={pas/base:.4f} per_day={pas/(E-S-1):.1f}")
exec_t = traded & ~luS & elig  # executable at entry day t (plus signal-day mask)
cand62 = [None]*T; cand_g2 = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & exec_t[t])[0]
    if len(idx): cand62[t] = idx
    idx2 = np.where(G[1][t-1] & exec_t[t])[0]
    if len(idx2): cand_g2[t] = idx2
print(f"FUNNEL cand62_above={sum(len(cand62[t]) for t in range(S,E) if above[t] and cand62[t] is not None)} "
      f"cand_g2only_alldays={sum(len(c) for c in cand_g2 if c is not None)}")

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

always = np.ones(T, bool)
base62 = run_port(cand62, above, range(30), equity=True)
base_g2 = run_port(cand_g2, always, range(30), equity=True)
for nm, o in (("BASELINE62", base62), ("G2ONLY", base_g2)):
    for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
        print(f"{nm} FULL cost={c}: {summ(o, ci)} occ_mean={o['occ'].mean():.2f}")
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    for nm, cand, gate in (("62", cand62, above), ("G2ONLY", cand_g2, always)):
        o = run_port(cand, gate, range(30), start=s0, end=e0, equity=True)
        print(f"SEGMENT {seg} {nm} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])))
# weekly t vs EW + bench
dd = np.array(days[S:E+1])
wk = {}
for i, x in enumerate(dd[1:]):
    k = dt.date.fromisoformat(x).isocalendar()[:2]; wk[k] = wk.get(k, 0) + mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
def weekly(curves):
    out = {}; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        k = dt.date.fromisoformat(x).isocalendar()[:2]; out[k] = out.get(k, 0) + lr[:, i]
    return np.array([out[k] for k in sorted(out)])
for nm, o in (("62", base62), ("G2ONLY", base_g2)):
    wa = weekly(o["curves"][:, :, 1])
    tt, pp = stats.ttest_1samp(wa.mean(1)-br, 0)
    print(f"WEEKLY {nm} vs EW: n_weeks={len(br)} mean_diff={np.mean(wa.mean(1)-br):.5f} t={tt:.2f} p={pp:.4f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
# EW yearly
for y in range(2021, 2027):
    idx = [t for t in range(S, E+1) if days[t][:4] == str(y)]
    print(f"BENCH_EW year={y} ret={np.prod(1+mret[idx])-1:.4f} ndays={len(idx)}")

# pools
pool_marg, k_marg, pool_g2, k_g2 = {}, {}, {}, {}
for t in range(S, E):
    if above[t]:
        idx = np.where(G[0][t-1] & G[2][t-1] & exec_t[t])[0]
        pool_marg[t] = idx; k_marg[t] = int(np.sum(G[1][t-1][idx])) if len(idx) else 0
    idx2 = np.where(elig[t-1] & exec_t[t])[0]
    pool_g2[t] = idx2; k_g2[t] = int(np.sum(G[1][t-1][idx2])) if len(idx2) else 0
print(f"POOL marginal(G1&G3,above): pool_days={sum(len(v) for v in pool_marg.values())} k={sum(k_marg.values())} "
      f"k_share={sum(k_marg.values())/max(sum(len(v) for v in pool_marg.values()),1):.4f}")
print(f"POOL g2only(elig): pool_days={sum(len(v) for v in pool_g2.values())} k={sum(k_g2.values())} "
      f"k_share={sum(k_g2.values())/max(sum(len(v) for v in pool_g2.values()),1):.4f}")

def perm_layer(layer, cand_obs, gate, pool, kk, day_list, start, end, B, seed0):
    """obs stat + B label shuffles within [start,end); returns dict."""
    obs3 = np.median(run_port(cand_obs, gate, range(3), start=start, end=end)["fin"], axis=0)
    # candidate fwd10 obs (entry days in day_list, t+10<=end)
    fs = fn = 0
    for t in day_list:
        if t <= end-10 and cand_obs[t] is not None:
            fs += np.sum(P[t+10, cand_obs[t]]/P[t, cand_obs[t]] - 1); fn += len(cand_obs[t])
    obs_cand = fs/max(fn, 1); obs_fn = fn
    rng = np.random.default_rng(seed0)
    perm_fin = np.zeros((B, 3)); perm_cand = np.zeros(B)
    for b in range(B):
        cand = [None]*T; fs = fn = 0
        for t in day_list:
            idx, k = pool[t], kk[t]
            if k == 0 or len(idx) == 0: continue
            sel = idx if k >= len(idx) else rng.choice(idx, k, replace=False)
            cand[t] = sel
            if t <= end-10:
                fs += np.sum(P[t+10, sel]/P[t, sel] - 1); fn += len(sel)
        perm_cand[b] = fs/max(fn, 1)
        perm_fin[b] = np.median(run_port(cand, gate, range(3), start=start, end=end)["fin"], axis=0)
    ps = [(1+np.sum(perm_fin[:, ci] >= obs3[ci]))/(B+1) for ci in range(3)]
    pc = (1+np.sum(perm_cand >= obs_cand))/(B+1)
    print(f"PERM {layer} B={B} obs3=" + "/".join(f"{x:.4f}" for x in obs3) +
          " perm_med=" + "/".join(f"{np.median(perm_fin[:,ci]):.3f}" for ci in range(3)) +
          " perm_p10=" + "/".join(f"{np.percentile(perm_fin[:,ci],10):.3f}" for ci in range(3)) +
          " perm_p90=" + "/".join(f"{np.percentile(perm_fin[:,ci],90):.3f}" for ci in range(3)) +
          " p=" + "/".join(f"{p:.4f}" for p in ps) +
          f" cand_fwd obs={obs_cand:.4f} n_cand={int(obs_fn)} perm_med={np.median(perm_cand):.4f} cand_p={pc:.4f}", flush=True)
    return dict(obs3=obs3, ps=ps, pc=pc, perm_fin=perm_fin, obs_cand=obs_cand,
                perm_cand_med=float(np.median(perm_cand)))

years = []
for y in range(2021, 2027):
    s0 = S if y == 2021 else days.index(next(x for x in days if x >= f"{y}-01-01"))
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    years.append((y, s0, e0))
res_marg, res_g2 = {}, {}
for y, s0, e0 in years:
    for nm, cand, gate in (("62", cand62, above), ("G2ONLY", cand_g2, always)):
        o = run_port(cand, gate, range(30), start=s0, end=e0, equity=True)
        nwk = len(set(dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in range(s0, e0+1)))
        print(f"YEAR {y} {days[s0]}..{days[e0]} {nm} ndays={e0-s0+1} nweeks={nwk}: " +
              " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])) +
              f" occ={o['occ'].mean():.2f}")
    dl_m = [t for t in range(s0, e0) if above[t]]
    print(f"FUNNEL year={y} marginal above_days={len(dl_m)} pool={sum(len(pool_marg[t]) for t in dl_m)} k={sum(k_marg[t] for t in dl_m)} "
          f"g2only pool={sum(len(pool_g2[t]) for t in range(s0,e0))} k={sum(k_g2[t] for t in range(s0,e0))}")
    res_marg[y] = perm_layer(f"MARGINAL year={y}", cand62, above, pool_marg, k_marg, dl_m, s0, e0, 999, 341000+y)
    res_g2[y] = perm_layer(f"G2ONLY year={y}", cand_g2, always, pool_g2, k_g2, list(range(s0, e0)), s0, e0, 199, 341100+y)
# full-window marginal replication of 334
full_marg = perm_layer("MARGINAL FULL", cand62, above, pool_marg, k_marg,
                       [t for t in range(S, E) if above[t]], S, E, 999, 341999)
def holm(pdict):
    order = sorted(pdict, key=lambda k: pdict[k]); out = {}; run = 0.0
    for rank, k in enumerate(order):
        run = max(run, min(1.0, (len(pdict)-rank)*pdict[k])); out[k] = run
    return out
for nm, res in (("MARGINAL", res_marg), ("G2ONLY", res_g2)):
    h = holm({y: res[y]["ps"][1] for y in res})
    hc = holm({y: res[y]["pc"] for y in res})
    for y in sorted(res):
        print(f"SUMMARY {nm} year={y} obs0.5={res[y]['obs3'][1]:.4f} perm_med0.5={np.median(res[y]['perm_fin'][:,1]):.3f} "
              f"p0.5={res[y]['ps'][1]:.4f} holm0.5={h[y]:.4f} cand_obs={res[y]['obs_cand']:.4f} "
              f"cand_perm_med={res[y]['perm_cand_med']:.4f} cand_p={res[y]['pc']:.4f} cand_holm={hc[y]:.4f}")
    print(f"SUMMARY {nm} years_p0.5_lt0.05={sum(1 for y in res if res[y]['ps'][1] < 0.05)}/6 "
          f"holm_lt0.05={sum(1 for y in res if h[y] < 0.05)}/6 cand_p_lt0.05={sum(1 for y in res if res[y]['pc'] < 0.05)}/6")
print(f"TRIALS 13 permutation families (6yr marginal B=999 + 6yr G2-only B=199 + full marginal B=999), "
      f"1 gate, no search. Yearly=standalone pseudo-OOS (params full-sample). Elapsed {time.time()-t0:.0f}s. "
      f"NOTE overlapping holds; close slippage未核实; paper only.")
