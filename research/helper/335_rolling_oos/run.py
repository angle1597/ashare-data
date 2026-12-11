#!/usr/bin/env python3
"""Item 335: rolling out-of-sample for item 62 - prior 3 years select params, next 1 year tests.
FROZEN DESIGN (before run): grid ONLY existing neighbourhood from item 313:
gate MA 10/20/60d x hold 5/10/15/20d = 12 cells; baseline g20h10 (item 62).
Folds (calendar): train 2021-2023 -> test 2024; train 2022-2024 -> test 2025;
train 2023-2025 -> test 2026 (partial, to 2026-11-30). Only 3 folds exist in sample.
Selection rule (pre-registered, single primary): argmax over 12 cells of median
terminal wealth at 0.5% round-trip cost, 30 seeds, continuous standalone run over
the 3-year train window (fresh capital at train start, forced exit at train end);
ties -> smaller gate, then smaller hold. Test year = standalone fresh-capital run.
All 12 cells also run on test year ONLY for rank/regret/oracle diagnostics.
Comparators: fixed baseline g20h10 on same test years; oracle = best test cell by
median (in-sample, NOT achievable); main-board equal-weight benchmark.
Costs 0.25/0.5/1% carried simultaneously; selection uses 0.5% only (would-be picks
at other costs printed as sensitivity diagnostic, not alternative strategies).
Engine/universe identical to items 292/313: main board incl. delisted, point-in-time
isST, listed>=120, price>=3, no |R|>25% in 60d, cold = r20 pct>0.6 & amt20 pct<=0.2
& off60 pct<=0.2, T signal / T+1 close buy (entry eligible/traded/not sealed
limit-up), hold Hd close sell (sealed limit-down/suspension defer, window-end forced
exit), 8 slots, gate-closed = no new entries. Same seed stream across cells (paired).
CAVEAT: this is OOS only w.r.t. parameter re-selection. The strategy structure/grid
itself was discovered on the full sample incl. 2024-2026, so it is NOT pristine OOS
for the strategy. Trial count: 3 folds x 12 cells = 36 train cell-folds selected
over; 72 runs total (36 train + 36 test), 30 seeds each.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (daily_bs-derived, point-in-time isST).
"""
import hashlib, os
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
GATES = (10, 20, 60); HOLDS = (5, 10, 15, 20); COSTS = (0.0025, 0.005, 0.01)
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    print(f"INPUT {os.path.basename(f)} sha256={h.hexdigest()[:16]} bytes={os.path.getsize(f)}")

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
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = {g: lvl > pd.Series(lvl).rolling(g).mean().values for g in GATES}

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) TRIALS cells=12 folds=3 train_cell_folds=36 runs=72(36train+36test) seeds=30 selection=argmax_train_median_0.5pct")
cn = np.array([int(mask[t].sum()) for t in range(S, E)])
print(f"FUNNEL cold candidates/day med={np.median(cn):.0f} mean={cn.mean():.2f} zero_days={int((cn==0).sum())} elig/day med={np.median(elig[S:E].sum(1)):.0f} main_syms={int(main.sum())}")
for g in GATES:
    print(f"GATE{g} open_share_full={above[g][S:E].mean():.3f} open_days={int(above[g][S:E].sum())}/{(E-S)}")

cold = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cold[t] = idx

def run(gate, Hd, start, end, K=8, nsim=30):
    ab = above[gate]; nc = len(COSTS); costs = np.array(COSTS)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); occ = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); nt = 0; oc = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+r-costs); hold[j] = -1; nt += 1
            if t < end and ab[t] and cold[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cold[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0); oc += sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0)
        ntr[k] = nt; occ[k] = oc/(end-start+1)
    return dict(fin=fin, mdd=mdd, ntr=ntr, occ=occ)

def med(o, ci=1): return float(np.median(o["fin"][:, ci]))
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f}")

cells = [(g, h) for g in GATES for h in HOLDS]
BASE = (20, 10)
def yspan(y):
    s0 = days.index(next(x for x in days if x >= ("2021-01-04" if y == 2021 else f"{y}-01-01")))
    e0 = max(i for i, x in enumerate(days) if x <= ("2026-11-30" if y == 2026 else f"{y}-12-31"))
    return s0, e0
FOLDS = [(2021, 2024), (2022, 2025), (2023, 2026)]  # (train start year, test year); train = 3 calendar years
# item-313 baseline yearcell medians (0.5%) for engine reproduction check on test years
CHECK313 = {2024: 1.239, 2025: 1.639, 2026: 0.989}

chosen_seq, oracle_seq = [], []
test_fin = {}   # (test_year, cell) -> fin array (30 x 3 costs)
for tr0, ty in FOLDS:
    ts, _ = yspan(tr0); _, te = yspan(ty - 1)
    xs, xe = yspan(ty)
    bench = float(np.prod(1 + mret[xs+1:xe+1]))
    print(f"FOLD train {days[ts]}..{days[te]} ({te-ts+1}td) -> test {days[xs]}..{days[xe]} ({xe-xs+1}td) bench_eqw_test_fin={bench:.3f}", flush=True)
    train, test = {}, {}
    for g, h in cells:
        train[(g, h)] = run(g, h, ts, te)
        print(f"TRAIN {tr0}-{ty-1} gate{g} hold{h}: 0.5% med={med(train[(g,h)]):.3f} p10={np.percentile(train[(g,h)]['fin'][:,1],10):.3f} "
              f"mdd_med={np.median(train[(g,h)]['mdd'][:,1]):.3f} 0.25%med={med(train[(g,h)],0):.3f} 1%med={med(train[(g,h)],2):.3f} ntr_med={int(np.median(train[(g,h)]['ntr']))}", flush=True)
    for g, h in cells:
        test[(g, h)] = run(g, h, xs, xe); test_fin[(ty, (g, h))] = test[(g, h)]["fin"]
        print(f"TEST {ty} gate{g} hold{h}: 0.5% med={med(test[(g,h)]):.3f} ret={med(test[(g,h)])-1:+.3f} p10={np.percentile(test[(g,h)]['fin'][:,1],10):.3f} "
              f"mdd_med={np.median(test[(g,h)]['mdd'][:,1]):.3f} 0.25%med={med(test[(g,h)],0):.3f} 1%med={med(test[(g,h)],2):.3f} ntr_med={int(np.median(test[(g,h)]['ntr']))}", flush=True)
    tr_order = sorted(cells, key=lambda c: (-med(train[c]), c[0], c[1]))
    te_order = sorted(cells, key=lambda c: (-med(test[c]), c[0], c[1]))
    chosen, oracle = tr_order[0], te_order[0]
    chosen_seq.append(chosen); oracle_seq.append(oracle)
    print(f"TRAIN_RANK {tr0}-{ty-1} 0.5%: " + " > ".join(f"g{g}h{h}={med(train[(g,h)]):.3f}" for g, h in tr_order))
    print(f"TEST_RANK {ty} 0.5%: " + " > ".join(f"g{g}h{h}={med(test[(g,h)]):.3f}" for g, h in te_order))
    for ci, cl in ((0, "0.25%"), (2, "1%")):
        b = sorted(cells, key=lambda c: (-med(train[c], ci), c[0], c[1]))[0]
        print(f"SELECT_SENSITIVITY train{tr0}-{ty-1} cost{cl}: would_pick=g{b[0]}h{b[1]} train_med={med(train[b],ci):.3f} (diagnostic only)")
    rho, p = stats.spearmanr([med(train[c]) for c in cells], [med(test[c]) for c in cells])
    ch, ba, orc = test[chosen], test[BASE], test[oracle]
    d = ch["fin"][:, 1] - ba["fin"][:, 1]
    print(f"FOLD_RESULT test{ty}: chosen=g{chosen[0]}h{chosen[1]} train_med={med(train[chosen]):.3f} train_rank=1/12 "
          f"test_med={med(ch):.3f} test_ret={med(ch)-1:+.3f} test_rank={te_order.index(chosen)+1}/12 "
          f"test_p10={np.percentile(ch['fin'][:,1],10):.3f} test_mdd_med={np.median(ch['mdd'][:,1]):.3f} "
          f"test_0.25%med={med(ch,0):.3f} test_1%med={med(ch,2):.3f} | baseline_g20h10 train_med={med(train[BASE]):.3f} train_rank={tr_order.index(BASE)+1}/12 "
          f"test_med={med(ba):.3f} test_rank={te_order.index(BASE)+1}/12 test_p10={np.percentile(ba['fin'][:,1],10):.3f} "
          f"test_mdd_med={np.median(ba['mdd'][:,1]):.3f} test_0.25%med={med(ba,0):.3f} test_1%med={med(ba,2):.3f} | "
          f"oracle=g{oracle[0]}h{oracle[1]} test_med={med(orc):.3f} regret_oracle-chosen={med(orc)-med(ch):.3f} "
          f"chosen-baseline_med={med(ch)-med(ba):+.3f} paired_seed_diff_med={np.median(d):+.3f} seeds_chosen>baseline={int((d>0).sum())}/30 "
          f"train_gap_chosen-baseline={med(train[chosen])-med(train[BASE]):+.3f} train_top3_gap_1st-3rd={med(train[tr_order[0]])-med(train[tr_order[2]]):.3f} "
          f"spearman_train_vs_test_rho={rho:.3f} p={p:.3f} bench_eqw={bench:.3f}", flush=True)
    print(f"CHECK313 baseline test{ty}: med={med(ba):.3f} item313={CHECK313[ty]:.3f} match={abs(med(ba)-CHECK313[ty])<0.0005}")

print("CHOSEN_SEQUENCE " + " ".join(f"{ty}:g{g}h{h}" for (_, ty), (g, h) in zip(FOLDS, chosen_seq)) +
      " ORACLE_SEQUENCE " + " ".join(f"{ty}:g{g}h{h}" for (_, ty), (g, h) in zip(FOLDS, oracle_seq)))
# Aggregate over the 3 OOS test years: per-seed chained product (annual reset) + product of medians
for ci, cl in ((0, "0.25%"), (1, "0.5%"), (2, "1%")):
    def chained(seq):
        f = np.ones(30)
        for (_, ty), c in zip(FOLDS, seq): f = f * test_fin[(ty, c)][:, ci]
        return f
    ch_f, ba_f, or_f = chained(chosen_seq), chained([BASE]*3), chained(oracle_seq)
    fixed = {c: chained([c]*3) for c in cells}
    best_fixed = max(cells, key=lambda c: np.median(fixed[c]))
    print(f"OOS_CHAINED cost{cl} (3 test years, per-seed product, median/p10): rolling_chosen med={np.median(ch_f):.3f} p10={np.percentile(ch_f,10):.3f} | "
          f"fixed_baseline_g20h10 med={np.median(ba_f):.3f} p10={np.percentile(ba_f,10):.3f} | oracle med={np.median(or_f):.3f} p10={np.percentile(or_f,10):.3f} | "
          f"best_fixed_cell_insample=g{best_fixed[0]}h{best_fixed[1]} med={np.median(fixed[best_fixed]):.3f} | "
          f"seeds_chosen>baseline={int((ch_f>ba_f).sum())}/30 paired_diff_med={np.median(ch_f-ba_f):+.3f} ratio_med={np.median(ch_f/ba_f):.3f}")
    print(f"OOS_PRODUCT_OF_MEDIANS cost{cl}: rolling_chosen={np.prod([np.median(test_fin[(ty,c)][:,ci]) for (_,ty),c in zip(FOLDS,chosen_seq)]):.3f} "
          f"fixed_baseline={np.prod([np.median(test_fin[(ty,BASE)][:,ci]) for _,ty in FOLDS]):.3f} "
          f"oracle={np.prod([np.median(test_fin[(ty,c)][:,ci]) for (_,ty),c in zip(FOLDS,oracle_seq)]):.3f}")
    print(f"OOS_FIXED_CELLS cost{cl} chained medians: " + " ".join(f"g{g}h{h}={np.median(fixed[(g,h)]):.3f}" for g, h in sorted(cells, key=lambda c: -np.median(fixed[c]))))
print("NOTE: 3 folds only (2026 partial to 2026-11-30); OOS w.r.t. parameter re-selection only - strategy/grid "
      "were discovered on full sample incl. test years, NOT pristine strategy OOS. Oracle/best-fixed are in-sample. "
      "Close-fill slippage 未核实. Seeds paired across cells; test years standalone fresh capital, chained = annual reset.")
