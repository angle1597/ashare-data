#!/usr/bin/env python3
"""5750 最强候选(62冻结)滑点敏感:0/0.5/1/1.5%四档终值与盈亏平衡成本。
口径分开(5601/5604原文核对,2026-12-17拉取):
 A 成本档(5601):信号次日收盘买,fac=P[离场]/P[入场]-cost,cost为每笔往返成本扣减;
   5601三档0.25/0.5/1%终值中位3.5975/2.7307/1.5725,本项扩到0/0.5/1/1.5%。
 B 入场滑点(5604):次日开盘价*(1+slip)买,另加固定0.5%成本,
   fac=P[离场]/P[入场]*Cf[入场]/(O[入场]*(1+slip))-0.005;开盘+0%桥梁2.6066,
   +0.5/1/2%终值1.4851/0.8501/0.2802。滑点档!=成本档:滑点只抬入场价(乘性),
   成本档每笔收益直接扣减(加性),且B已含0.5%成本。
引擎逐字复用5601前段(62冻结/SHA门/8槽/爆发日>20不进槽/持10日/顺延/30种子)+5604 run_arm。
盈亏平衡:选股/离场与cost/slip无关(rng只依赖空槽与候选),逐种子终值可解析写成
  sum_j (1/8) prod(fac)(已与全引擎逐种子assert<1e-9);对30种子终值中位=1做二分求根
  (tol 1e-7),另报逐种子根分布与相邻档对数线性插值根作方法对照。
formal_pass=0,不报过线。"""
import datetime as dt, hashlib, math, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
COSTS = (0.0, 0.005, 0.01, 0.015)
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

cands_base = cand_lists62(mask_base, elig_base)
print(f'62 pool baseline={pool_count(cands_base)}', flush=True)
assert pool_count(cands_base) == 6258

def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0: return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

def run_arm(seed, cands, cost, mode, slip):
    """5604 run_arm verbatim + slot index j recorded in trades (for analytic root)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    em = np.ones(K); eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                fac = P_coarse[t, i]/P_coarse[ent[j], i]*em[j] - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t), int(j))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                    em[j] = Cf[t, i]/(O[t, i]*(1+slip)) if mode == 'open' else 1.0
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]]*em[j]
        eq[t-s] = v.sum()
    tail = [(int(j), int(ent[j]), int(hold[j])) for j in range(K) if hold[j] >= 0]  # exd>e: marked, no cost
    return eq, trades, tail

# per-seed gross trade records: picks/exits independent of cost & slip (rng only on free/cl)
# gross_close = P[ex]/P[en]; gross_open0 = gross_close*Cf[en]/O[en]
seed_recs = []
for sd in range(30):
    eq, trades, tail = run_arm(sd, cands_base, 0.0, 'close', 0.0)
    recs = []
    for en, i, fac, ex, j in trades:
        g = P_coarse[ex, i]/P_coarse[en, i]
        recs.append((en, i, ex, j, float(g), float(g*Cf[en, i]/O[en, i])))
    tails = [(j, float(P_coarse[e, i]/P_coarse[en, i]),
              float(P_coarse[e, i]/P_coarse[en, i]*Cf[en, i]/O[en, i])) for j, en, i in tail]
    seed_recs.append((recs, tails))
print(f'TRADES med={np.median([len(r[0]) for r in seed_recs]):.0f} mean={np.mean([len(r[0]) for r in seed_recs]):.2f} '
      f'tail_open_med={np.median([len(r[1]) for r in seed_recs]):.0f} '
      f'min_gross_close={min(x[4] for recs, _ in seed_recs for x in recs):.4f}', flush=True)

def term_analytic(rec, cost, mode, slip):
    recs, tails = rec
    cap = np.full(8, 1.0/8)
    for en, i, ex, j, g, go in recs:
        fac = (go/(1+slip) if mode == 'open' else g) - cost
        cap[j] *= fac
    for j, g, go in tails:  # still held at e: engine marks to market, no cost deducted
        cap[j] *= (go/(1+slip) if mode == 'open' else g)
    return float(cap.sum())

def med_term(x, kind):
    if kind == 'cost':  # baseline close-buy, round-trip cost x per trade
        return float(np.median([term_analytic(r, x, 'close', 0.0) for r in seed_recs]))
    else:               # entry slip x on open, plus fixed 0.5% cost (5604 caliber)
        return float(np.median([term_analytic(r, 0.005, 'open', x) for r in seed_recs]))

def stats_arm(label, cost, mode, slip):
    terms, dds, all_tr = [], [], []
    for sd in range(30):
        eq, trades, _tail = run_arm(sd, cands_base, cost, mode, slip)
        terms.append(eq[-1]); dds.append(float(np.min(eq/np.maximum.accumulate(eq)-1))); all_tr.append(trades)
        # analytic cross-check
        assert abs(term_analytic(seed_recs[sd], cost, mode, slip) - eq[-1]) < 1e-9
    terms = np.array(terms); ms = int(np.argsort(terms)[15])
    nw, wt = weekly_t([(en, fac) for en, i, fac, ex, j in all_tr[ms]])
    seg = {}
    for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        seg[nm] = float(np.median([math.exp(sum(math.log(fac)/8 for en, i, fac, ex, j in tr if cond(yrs[en]))) for tr in all_tr]))
    yr = {y: float(np.median([math.exp(sum(math.log(fac)/8 for en, i, fac, ex, j in tr if yrs[en] == y)) for tr in all_tr])) for y in range(2021, 2027)}
    nets = np.array([fac-1 for tr in all_tr for en, i, fac, ex, j in tr])
    print(f'ARM {label} cost={cost:.4f} mode={mode} slip={slip:.4f} term_med={np.median(terms):.4f} '
          f'p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} mean={terms.mean():.4f} '
          f'dd_med={np.median(dds):.4f} trades_med={np.median([len(t) for t in all_tr]):.0f} weeks={nw} weekly_t={wt:.2f} '
          f'net_mean_pooled={nets.mean():+.4f} win_pooled={np.mean(nets>0)*100:.2f}% seg21-23={seg["21-23"]:.4f} seg24-26={seg["24-26"]:.4f}', flush=True)
    print(f'ARM {label} YEAR_SLOTLOG ' + ' '.join(f'{y}={yr[y]:.4f}' for y in yr), flush=True)
    return terms

print('== A cost tiers: baseline close-buy, fac=gross-cost (5601 caliber) ==', flush=True)
cost_terms = {}
for c in COSTS:
    cost_terms[c] = stats_arm(f'cost_{c:.3%}', c, 'close', 0.0)
# anchor checks vs 5601/5604 originals
for c, exp in ((0.0025, 3.5975), (0.005, 2.7307), (0.01, 1.5725)):
    got = med_term(c, 'cost'); print(f'ANCHOR5601 cost={c:.4f} med={got:.4f} exp={exp:.4f} dev={got-exp:+.4f}', flush=True)
    assert abs(got-exp) < 5e-5
print('ASSERT reproduce 5601 three tiers OK', flush=True)

print('== B entry-slip tiers: open*(1+slip) buy + fixed 0.5% cost (5604 caliber, NOT cost tier) ==', flush=True)
slip_terms = {}
for sl in COSTS:
    slip_terms[sl] = stats_arm(f'slip_{sl:.3%}', 0.005, 'open', sl)
for sl, exp in ((0.0, 2.6066), (0.005, 1.4851), (0.01, 0.8501), (0.02, 0.2802)):
    got = med_term(sl, 'slip'); print(f'ANCHOR5604 slip={sl:.4f} med={got:.4f} exp={exp:.4f} dev={got-exp:+.4f}', flush=True)
    assert abs(got-exp) < 5e-5
print('ASSERT reproduce 5604 bridge/slip anchors OK', flush=True)

def bisect_root(f, lo, hi, tol=1e-7):
    flo, fhi = f(lo)-1.0, f(hi)-1.0
    assert flo > 0 and fhi < 0, (lo, flo, hi, fhi)
    for _ in range(80):
        mid = 0.5*(lo+hi)
        if f(mid) > 1.0: lo = mid
        else: hi = mid
        if hi-lo < tol: break
    return 0.5*(lo+hi), lo, hi

for kind, lo, hi in (('cost', 0.01, 0.02), ('slip', 0.005, 0.01)):
    root, blo, bhi = bisect_root(lambda x: med_term(x, kind), lo, hi)
    print(f'BREAKEVEN {kind} median_terminal=1 root={root:.6f} ({root*100:.4f}%) bracket=[{blo:.6f},{bhi:.6f}] '
          f'med_at_root={med_term(root, kind):.6f} med_at_lo={med_term(lo, kind):.4f} med_at_hi={med_term(hi, kind):.4f}', flush=True)
    # per-seed roots
    roots = []
    for recs in seed_recs:
        f = (lambda x, r=recs: term_analytic(r, x, 'close', 0.0)) if kind == 'cost' else \
            (lambda x, r=recs: term_analytic(r, 0.005, 'open', x))
        r_, _, _ = bisect_root(f, 0.0, 0.05)
        roots.append(r_)
    roots = np.array(roots)
    print(f'BREAKEVEN {kind} per_seed_root med={np.median(roots)*100:.4f}% p10={np.percentile(roots,10)*100:.4f}% '
          f'p90={np.percentile(roots,90)*100:.4f}% min={roots.min()*100:.4f}% max={roots.max()*100:.4f}%', flush=True)
    # log-linear interpolation between adjacent printed tiers, for method comparison
    tiers = [(c, med_term(c, kind)) for c in COSTS]
    for (x1, y1), (x2, y2) in zip(tiers, tiers[1:]):
        if y1 >= 1.0 >= y2:
            xi = x1 + (x2-x1)*math.log(y1)/math.log(y1/y2)
            print(f'BREAKEVEN {kind} loglin_interp_between {x1:.3%}({y1:.4f})-{x2:.3%}({y2:.4f}) root={xi*100:.4f}% '
                  f'diff_vs_bisect_pp={(xi-root)*100:+.4f}', flush=True)
# sensitivity slope: log terminal per +0.1pp friction around 0.5%
for kind in ('cost', 'slip'):
    a, b = med_term(0.005, kind), med_term(0.006, kind)
    print(f'SLOPE {kind} at0.5%: med {a:.4f}->{b:.4f} per +0.1pp ratio={b/a:.4f}', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5750')
