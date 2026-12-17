#!/usr/bin/env python3
"""5751 62冻结容量约束终值(2%/5%参与率截断,基于5603口径);原5603头:62候选容量审计:复用5592前段冻结引擎(SHA门/窗口/8槽/30种子,基线臂),不改规则。实际成交笔入场日成交额AMT=Cf*V,V单位与5533八槽5%容量中位1289.2万对账;1%/5%参与率单票与八槽容量;10/50/100万总资金单票仓位(总/8)参与率分布与超1%/5%占比;平方根冲击模型系数为假设、未核实。formal_pass=0。"""
import datetime as dt, hashlib, math, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
COSTS = (0.0025, 0.005, 0.01)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2', flush=True)
d = np.load(DATA/'cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK/'bs_aligned_v2.npz', allow_pickle=False)
isST = bs['isST'].astype(bool); ISST = bs['isST'].astype(float)
assert list(bs['days']) == days and list(bs['syms']) == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = days.index('2021-01-04'); e = days.index('2026-11-30')
print(f'v2 T={T} N={N} window {days[s]}..{days[e]}', flush=True)

# ================= 62 (verbatim 5540) =================
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_np = main & traded & (nhist >= 120) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
def make_mask(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_base, mask_np = make_mask(elig_base), make_mask(elig_np)
P_coarse = np.cumprod(1+Rc, axis=0)
def cand_lists62(mask, elig, sealed_excl=True):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t]
        if sealed_excl: mm = mm & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out
def pool_count(c): return sum(len(v) for v in c.values())
def exit62(t, i):
    for u in range(t+10, e+1):
        if traded[u, i] and not dnS[u, i]: return u
    return e
def run62(seed, cands, cost, force_lt3_10d=False):
    """verbatim 5540 run62; force_lt3_10d=True is diagnostic C only (non-executable)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e
                                           or (force_lt3_10d and Cf[ent[j], i] < 3)):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades

# ================= 5751 capacity-constrained terminal (62 frozen, truncation) =================
# Align 5603: yuan amount ~= 100*Cf*V (V in lots), entry-day amount, 8 slots, 30 seeds.
# Rule (truncation, NOT exclusion): at entry, slot yuan capital = A*cap[j] (A=initial total,
# cap includes prior slot gains). Invested = min(slot capital, r * entry-day yuan amount).
# Excess stays as idle cash inside that slot for the holding period (0 return, no redeploy
# to other slots, pick/timing/seeds unchanged). Cost charged only on invested part.
# Exit: invested part liquidated at frozen exit; exit-day participation reported descriptively
# (not constrained, exit amount unknown at entry). Impact/slippage beyond cost: unverified.
cands_base = cand_lists62(mask_base, elig_base)
print(f'62 pool baseline={pool_count(cands_base)}', flush=True)
def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

def run_cap(seed, cands, cost, A_wan, r):
    """r=None -> unconstrained (verbatim economics). Else truncation at r*entry amount."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    A = A_wan * 1e4
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int)
    exd = np.zeros(K, int); frac = np.ones(K)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                ret = P_coarse[t, i]/P_coarse[ent[j], i]-1
                fac_inv = 1 + ret - cost
                f = frac[j]
                fac_eff = (1-f) + f*fac_inv
                invested_yuan = A*cap[j]*f
                exit_val = invested_yuan*max(fac_inv, 0.0)
                exit_amt_yuan = 100.0*AMT[t, i]
                cap[j] *= fac_eff
                trades.append((int(ent[j]), int(i), float(fac_eff), int(t), float(f),
                               float(100.0*AMT[ent[j], i]),
                               float(exit_val/exit_amt_yuan) if exit_amt_yuan > 0 else np.nan))
                hold[j] = -1; frac[j] = 1.0
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                    if r is None:
                        frac[j] = 1.0
                    else:
                        slot_yuan = A*cap[j]
                        frac[j] = min(1.0, r*100.0*AMT[t, i]/slot_yuan) if slot_yuan > 0 else 0.0
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j]*((1-frac[j]) + frac[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]])
        eq[t-s] = v.sum()
    return eq, trades

# baseline reproduction (all costs) + segments/yearly/weekly on unconstrained
terms_by, all_tr, dds = {}, [], []
for cost in COSTS:
    terms = []
    for sd in range(30):
        eq, trades = run_cap(sd, cands_base, cost, 100.0, None); terms.append(eq[-1])
        if cost == 0.005:
            dds.append(np.min(eq/np.maximum.accumulate(eq)-1)); all_tr.append(trades)
    terms_by[cost] = np.array(terms)
meds = {c: float(np.median(terms_by[c])) for c in COSTS}
ms = int(np.argsort(terms_by[0.005])[15])
nw, wt = weekly_t([(en, fac) for en, i, fac, ex, f, ea, xp in all_tr[ms]])
print(f'BASE med@0.25%={meds[0.0025]:.4f} med@0.5%={meds[0.005]:.4f} med@1%={meds[0.01]:.4f} '
      f'p10@0.5%={np.percentile(terms_by[0.005],10):.4f} p90@0.5%={np.percentile(terms_by[0.005],90):.4f} '
      f'dd_med={np.median(dds):.4f} trades_med={np.median([len(t) for t in all_tr]):.0f} weeks={nw} weekly_t={wt:.2f}', flush=True)
assert abs(meds[0.005] - 2.7307) < 0.00005
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    vals = [float(np.prod([fac for en, i, fac, ex, f, ea, xp in tr if cond(int(yrs[en]))]) ** (1/8)) for tr in all_tr]
    print(f'SEG {nm} approx_slotlog_med={np.median(vals):.4f}', flush=True)
for y in range(2021, 2027):
    vals = [float(np.prod([fac for en, i, fac, ex, f, ea, xp in tr if int(yrs[en]) == y]) ** (1/8))
            if any(int(yrs[en]) == y for en, i, fac, ex, f, ea, xp in tr) else np.nan for tr in all_tr]
    cnt = np.mean([sum(1 for en, i, fac, ex, f, ea, xp in tr if int(yrs[en]) == y) for tr in all_tr])
    print(f'YEAR {y} trades_mean={cnt:.1f} approx_slotlog_med={np.nanmedian(vals):.4f}', flush=True)

# static capacity (5603 alignment): 8 * r * entry-amount percentile
amt_entry = np.array([ea for tr in all_tr for en, i, fac, ex, f, ea, xp in tr])
print(f'ENTRY_AMT_wan pooled_n={len(amt_entry)} p10={np.percentile(amt_entry,10)/1e4:.1f} '
      f'med={np.median(amt_entry)/1e4:.1f} p90={np.percentile(amt_entry,90)/1e4:.1f}', flush=True)
for r in (0.02, 0.05):
    for q in (10, 50, 90):
        print(f'STATIC r={r:.0%} amt_p{q} 8slot_cap_wan={8*r*np.percentile(amt_entry,q)/1e4:.1f} '
              f'single_cap_wan={r*np.percentile(amt_entry,q)/1e4:.1f}', flush=True)

# dynamic grid: initial total A (wan), truncation, cost 0.5%
GRID = [10, 50, 100, 200, 300, 500, 800, 1000, 1500, 2000, 3000, 5000, 8000]
base_med = meds[0.005]
results = {}
for r in (0.02, 0.05):
    for A_wan in GRID:
        terms, dds_r, breach, invfrac, exitbreach, ntr = [], [], [], [], [], []
        for sd in range(30):
            eq, trades = run_cap(sd, cands_base, 0.005, float(A_wan), r)
            terms.append(eq[-1]); dds_r.append(np.min(eq/np.maximum.accumulate(eq)-1))
            fr = np.array([f for en, i, fac, ex, f, ea, xp in trades])
            xp = np.array([x for en, i, fac, ex, f, ea, x in trades])
            breach.append(np.mean(fr < 1-1e-12)); invfrac.append(np.mean(fr))
            exitbreach.append(np.nanmean(xp > r)); ntr.append(len(trades))
        terms = np.array(terms); med = float(np.median(terms))
        results[(r, A_wan)] = med
        print(f'CAPGRID r={r:.0%} A_wan={A_wan} term_med={med:.4f} p10={np.percentile(terms,10):.4f} '
              f'p90={np.percentile(terms,90):.4f} ratio_vs_base={med/base_med:.4f} dd_med={np.median(dds_r):.4f} '
              f'trunc_share_med={np.median(breach):.2%} invested_frac_mean_med={np.median(invfrac):.4f} '
              f'exit_part_gt_r_med={np.median(exitbreach):.2%} trades_med={np.median(ntr):.0f}', flush=True)

# capacity limit: largest A (log-interp on grid) with median terminal >= k * base
for r in (0.02, 0.05):
    xs = np.log(np.array(GRID, float)); ys = np.array([results[(r, a)]/base_med for a in GRID])
    for k in (0.99, 0.95, 0.90, 0.80):
        if ys[0] < k:
            print(f'CAPLIMIT r={r:.0%} keep>={k:.0%} A_wan=below_grid', flush=True); continue
        if ys[-1] >= k:
            print(f'CAPLIMIT r={r:.0%} keep>={k:.0%} A_wan=>{GRID[-1]}', flush=True); continue
        j = int(np.where(ys < k)[0][0])
        # linear interp in log A between j-1 and j (ys assumed locally decreasing)
        xa = xs[j-1] + (k-ys[j-1])*(xs[j]-xs[j-1])/(ys[j]-ys[j-1])
        print(f'CAPLIMIT r={r:.0%} keep>={k:.0%} A_wan_interp={math.exp(xa):.0f} '
              f'(grid bracket {GRID[j-1]}:{ys[j-1]:.4f} .. {GRID[j]}:{ys[j]:.4f})', flush=True)

# cost sensitivity at selected A
for A_wan in (100, 500, 1000):
    for r in (0.02, 0.05):
        out = []
        for cost in COSTS:
            terms = [run_cap(sd, cands_base, cost, float(A_wan), r)[0][-1] for sd in range(30)]
            out.append(f'@{cost:.2%}={np.median(terms):.4f}')
        print(f'COSTSENS A_wan={A_wan} r={r:.0%} ' + ' '.join(out), flush=True)

# segment / weekly at A=500wan both r (median seed by terminal)
for r in (0.02, 0.05):
    trs, terms = [], []
    for sd in range(30):
        eq, trades = run_cap(sd, cands_base, 0.005, 500.0, r); terms.append(eq[-1]); trs.append(trades)
    m = int(np.argsort(terms)[15]); nw2, wt2 = weekly_t([(en, fac) for en, i, fac, ex, f, ea, xp in trs[m]])
    seg = []
    for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = [float(np.prod([fac for en, i, fac, ex, f, ea, xp in tr if cond(int(yrs[en]))]) ** (1/8)) for tr in trs]
        seg.append(f'{nm}={np.median(vals):.4f}')
    print(f'SEG500 r={r:.0%} ' + ' '.join(seg) + f' weeks={nw2} weekly_t={wt2:.2f}', flush=True)
print(f'ELAPSED {time.time()-t0:.1f}s formal_pass=0 DONE', flush=True)
