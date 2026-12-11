#!/usr/bin/env python3
"""Item 342: alternative-gate search after removing G2 of strategy 62.

MANIFEST (frozen before run):
- Verified definitions (repo research/helper/334_permutation/report.md):
  62 = G1 r20 pct>0.6, G2 amt20 pct<=0.2, G3 off60 pct<=0.2 (signal t-1)
  + G4 main-board EW level>20d MA (entry day t); 8 slots, t close buy
  (eligible/traded/not sealed limit-up; T+1 vs signal), hold 10 trading
  days close sell (sealed limit-down/suspension defer), costs round trip.
- This item: drop original G2, search replacement amt20-percentile gate
  pa<=tau, tau in {0.1,0.2,...,0.9} = 9 levels (tau=0.2 is the original,
  replication check inside the grid). G1/G3/G4 and engine unchanged
  (helper-334). Reference only (not a searched level): no-G2 (tau=1.0).
- Trial count: 9 searched levels + 1 reference = 10 configs this item;
  prior-history trials that produced 62 are not countable here (未核实).
  ALL 9 levels reported; best level is post-hoc selected, its final is
  upward-biased. Nested thresholds are correlated.
- Permutation p per level (same design as 334 G2): on G4-open entry days,
  pool = G1&G3 at t-1 and entry-executable at t; k_tau = #pool with
  pa<=tau; shuffle label within pool/day (same shuffled order across tau
  within a replicate, preserving nesting; marginal null exact per level).
  B=499, statistic = median final over picking seeds 0,1,2 (obs and perm
  same seeds), primary cost 0.5%, one-sided p=(1+#{perm>=obs})/(B+1).
  Holm correction across the 9 primary p-values (family = this search).
  0.25%/1% p secondary, uncorrected. Aux: candidate fwd10 gross mean p.
- Baselines: 30 seeds (0..29) per level, costs 0.25/0.5/1%, segments
  2021-23 / 2024-26 standalone, yearly (continuous curve), weekly EW t.
  Pseudo-OOS check: best tau by 2021-23 segment final, its 2024-26 final
  (design chosen this item, still not a true rolling OOS).
- Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz;
  universe main board incl delisted, PIT isST excluded daily, listed>=120d,
  close>=3, no |R|>25% prior 60d; window 2021-01-04..2026-11-30.
- Paper only, no orders. Close-fill slippage 未核实.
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
G1 = elig & (pr > 0.6); G3 = elig & (po <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
base_n = elig[S-1:E-1].sum()
print(f"FUNNEL eligible_signal_days={int(base_n)} G1_pass={int(G1[S-1:E-1].sum())} G3_pass={int(G3[S-1:E-1].sum())} "
      f"G1&G3={int((G1&G3)[S-1:E-1].sum())}")
TAUS = [round(0.1*i, 1) for i in range(1, 10)] + [1.0]  # 9 searched + no-G2 reference
above_days = [t for t in range(S, E) if above[t]]
# pool per G4-open day: G1&G3 at t-1, executable at t; sorted by pa for obs sets
pool, pool_pa = {}, {}
for t in above_days:
    idx = np.where(G1[t-1] & G3[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    o = np.argsort(pa[t-1, idx]); pool[t] = idx[o]; pool_pa[t] = pa[t-1, idx][o]
tot_pool = sum(len(pool[t]) for t in above_days)
print(f"FUNNEL pool_G1G3_G4open cand_days={tot_pool} per_day={tot_pool/len(above_days):.2f} above_days={len(above_days)}")
cand, kvals = {}, {}
for tau in TAUS:
    cand[tau] = [None]*T; ks = {}
    for t in above_days:
        k = int(np.sum(pool_pa[t] <= tau)); ks[t] = k
        if k: cand[tau][t] = np.sort(pool[t][:k])  # index order: tau=0.2 replicates 334 seed draws exactly
    kvals[tau] = ks
    print(f"FUNNEL tau={tau:.1f}: cand_days={sum(ks.values())} per_above_day={sum(ks.values())/len(above_days):.2f} "
          f"share_of_pool={sum(ks.values())/tot_pool:.4f}")

def run_port(cnd, gate, seeds, start=S, end=E, equity=False, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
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
            if t < end and gate[t] and cnd[t] is not None and len(cnd[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cnd[t] if i not in held]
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

dd = np.array(days[S:E+1])
wk = {}
for i, x in enumerate(dd[1:]):
    k = dt.date.fromisoformat(x).isocalendar()[:2]; wk[k] = wk.get(k, 0) + mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
print(f"WEEKS n={len(br)}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
def weekly(curves):
    out = {}; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        k = dt.date.fromisoformat(x).isocalendar()[:2]; out[k] = out.get(k, 0) + lr[:, i]
    return np.array([out[k] for k in sorted(out)])

seg_bounds = []
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    seg_bounds.append((seg, days.index(next(x for x in days if x >= a)),
                       max(i for i, x in enumerate(days) if x <= b)))
obs3, seg_med, base_res = {}, {}, {}
for tau in TAUS:
    o = run_port(cand[tau], above, range(30), equity=True); base_res[tau] = o
    obs3[tau] = np.median(run_port(cand[tau], above, range(3))["fin"], axis=0)
    for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
        print(f"LEVEL tau={tau:.1f}{' REF_noG2' if tau==1.0 else ''} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}")
    print(f"LEVEL tau={tau:.1f} obs_stat_seeds0-2: 0.25%={obs3[tau][0]:.4f} 0.5%={obs3[tau][1]:.4f} 1%={obs3[tau][2]:.4f}")
    seg_med[tau] = {}
    for seg, s0, e0 in seg_bounds:
        so = run_port(cand[tau], above, range(30), start=s0, end=e0, equity=True)
        seg_med[tau][seg] = float(np.median(so["fin"][:, 1]))
        print(f"SEGMENT tau={tau:.1f} {seg} standalone 0.5%: {summ(so,1)} occ={so['occ'].mean():.2f}")
    cur = o["curves"][:, :, 1]; yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        i0 = max(idx[0]-1, 0); rr = cur[:, idx[-1]]/cur[:, i0]-1 if y > 2021 else cur[:, idx[-1]]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    wa = weekly(cur); tt, pp = stats.ttest_1samp(wa.mean(1)-br, 0)
    print(f"YEARLY tau={tau:.1f} 0.5% med/p10: {yr}")
    print(f"WEEKLY tau={tau:.1f} vs EW: n={len(br)} mean_diff={np.mean(wa.mean(1)-br):.5f} t={tt:.2f} p={pp:.4f}")

# candidate fwd10 gross mean (obs), G4-open days, t+10<=end
obs_cand = {}
for tau in TAUS:
    fs = fn = 0
    for t in above_days:
        if t <= E-10 and cand[tau][t] is not None:
            fs += np.sum(P[t+10, cand[tau][t]]/P[t, cand[tau][t]] - 1); fn += len(cand[tau][t])
    obs_cand[tau] = fs/max(fn, 1)
    print(f"OBS_CAND tau={tau:.1f} fwd10_gross_mean={obs_cand[tau]:.4f} n_cand={fn}")

# permutation: one shuffled pool order per replicate, nested first-k per tau
B = 499
perm_fin = {tau: np.zeros((B, 3)) for tau in TAUS}
perm_cand = {tau: np.zeros(B) for tau in TAUS}
rng = np.random.default_rng(342000)
for b in range(B):
    shuffled = {}
    for t in above_days:
        idx = pool[t]
        shuffled[t] = idx[rng.permutation(len(idx))] if len(idx) > 1 else idx
    for tau in TAUS:
        cnd = [None]*T; fs = 0.0; fn = 0
        for t in above_days:
            k = kvals[tau][t]
            if k == 0: continue
            sel = np.sort(shuffled[t][:k]); cnd[t] = sel
            if t <= E-10:
                fs += np.sum(P[t+10, sel]/P[t, sel] - 1); fn += len(sel)
        perm_cand[tau][b] = fs/max(fn, 1)
        perm_fin[tau][b] = np.median(run_port(cnd, above, range(3))["fin"], axis=0)
    if (b+1) % 100 == 0: print(f" perm {b+1}/{B} elapsed={time.time()-t0:.0f}s", flush=True)

p_primary = {}
for tau in TAUS:
    ps = []
    for ci in range(3):
        pf = perm_fin[tau][:, ci]
        ps.append((1 + np.sum(pf >= obs3[tau][ci])) / (B+1))
    p_primary[tau] = ps[1]
    pf = perm_fin[tau][:, 1]
    pc = (1 + np.sum(perm_cand[tau] >= obs_cand[tau])) / (B+1)
    print(f"PERM tau={tau:.1f}{' REF_noG2' if tau==1.0 else ''} B={B} 0.5%: obs={obs3[tau][1]:.3f} "
          f"perm_med={np.median(pf):.3f} perm_p10={np.percentile(pf,10):.3f} perm_p90={np.percentile(pf,90):.3f} "
          f"perm_max={pf.max():.3f} obs/perm_med={obs3[tau][1]/np.median(pf):.3f} p={ps[1]:.4f} "
          f"(0.25% p={ps[0]:.4f}, 1% p={ps[2]:.4f}) cand_fwd: obs={obs_cand[tau]:.4f} "
          f"perm_med={np.median(perm_cand[tau]):.4f} p={pc:.4f}")
# Holm across 9 searched levels (reference tau=1.0 excluded: k=pool, perm==obs by construction)
searched = TAUS[:9]
order = sorted(searched, key=lambda x: p_primary[x]); holm = {}; run_max = 0.0
for rank, tau in enumerate(order):
    run_max = max(run_max, min(1.0, (len(searched)-rank)*p_primary[tau])); holm[tau] = run_max
for tau in searched:
    print(f"PVAL tau={tau:.1f}: p_0.5%={p_primary[tau]:.4f} holm9={holm[tau]:.4f}")
best = max(searched, key=lambda x: np.median(base_res[x]["fin"][:, 1]))
print(f"BEST_POSTHOC tau={best:.1f} med0.5%={np.median(base_res[best]['fin'][:,1]):.3f} "
      f"(selected after seeing all 9; final upward-biased) vs original tau=0.2 "
      f"med={np.median(base_res[0.2]['fin'][:,1]):.3f} vs noG2 med={np.median(base_res[1.0]['fin'][:,1]):.3f}")
best_seg1 = max(searched, key=lambda x: seg_med[x]["2021-23"])
print(f"PSEUDO_OOS best_by_2021-23 tau={best_seg1:.1f} seg1_med={seg_med[best_seg1]['2021-23']:.3f} "
      f"its_2024-26_med={seg_med[best_seg1]['2024-26']:.3f} vs tau0.2_2024-26={seg_med[0.2]['2024-26']:.3f} "
      f"vs best_2024-26 tau={max(searched, key=lambda x: seg_med[x]['2024-26']):.1f} "
      f"med={max(seg_med[x]['2024-26'] for x in searched):.3f}")
print(f"TRIALS searched=9 levels (tau 0.1..0.9) + 1 reference (no-G2); B={B} permutations/level, "
      f"Holm across 9 primary p; prior 62-selection trials 未核实. Elapsed {time.time()-t0:.0f}s. "
      f"NOTE nested/correlated levels; overlapping 10d holds; close slippage未核实; paper only.")
