#!/usr/bin/env python3
"""5761 成交额门槛检验(62冻结,日均成交额>=5000万/1亿);原5751头: 62冻结容量约束终值(2%/5%参与率截断,基于5603口径);原5603头:62候选容量审计:复用5592前段冻结引擎(SHA门/窗口/8槽/30种子,基线臂),不改规则。实际成交笔入场日成交额AMT=Cf*V,V单位与5533八槽5%容量中位1289.2万对账;1%/5%参与率单票与八槽容量;10/50/100万总资金单票仓位(总/8)参与率分布与超1%/5%占比;平方根冲击模型系数为假设、未核实。formal_pass=0。"""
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


# ================= 5761 amount-threshold test (62 frozen) =================
# Background: 5603 capacity (entry amount median 3061.5 wan, 5% 8-slot static 1224.6 wan),
# 5751 truncation (usable A ~226 wan @2% / ~562 wan @5% keeping >=95% terminal).
# Question here: if we instead EXCLUDE low-amount candidates by a hard amount floor,
# how many candidates/trades remain (funnel) and what is the terminal?
# Amount caliber (stated): yuan amount ~= 100*Cf*V (V in lots, approx, unverified vs
# exchange exact amount, same as 5603/5751). Two calibers, thresholds 5000 wan / 1 yi:
#  A20 (PRIMARY, PIT/executable): prior-20d mean amount at signal day t-1,
#      100*amt20[t-1] >= thr, known before entry day t close buy.
#  DAY (descriptive only): entry-day amount 100*AMT[t] >= thr, known only at entry
#      close -> mild lookahead if used as a pre-trade filter, reported for contrast.
# Frozen rules unchanged otherwise: burst gate counted on ORIGINAL mask (>20 skip,
# threshold does NOT revive burst days), >=3 yuan, 8 slots, hold 10d, 30 seeds,
# sealed-limit-up entry excluded, limit-down/suspension exit deferral.
cands_base = cand_lists62(mask_base, elig_base)
base_pool = pool_count(cands_base)
print(f'62 pool baseline={base_pool} entry_days={len(cands_base)}', flush=True)

# amount distributions over baseline candidate pool (candidate-level, not trades)
a20_pool = np.array([100.0*amt20[t-1, i] for t, ii in cands_base.items() for i in ii])
day_pool = np.array([100.0*AMT[t, i] for t, ii in cands_base.items() for i in ii])
for nm, x in (('A20_prior20mean', a20_pool), ('DAY_entry', day_pool)):
    print(f'AMTDIST {nm} wan p10={np.percentile(x,10)/1e4:.1f} med={np.median(x)/1e4:.1f} '
          f'p90={np.percentile(x,90)/1e4:.1f} share>=5000wan={np.mean(x>=5e7):.2%} '
          f'share>=1yi={np.mean(x>=1e8):.2%}', flush=True)

for y in range(2021, 2027):
    idx=[(tt,i) for tt,ii in cands_base.items() if int(yrs[tt])==y for i in ii]
    a=np.array([100.0*amt20[tt-1,i] for tt,i in idx]); dd=np.array([100.0*AMT[tt,i] for tt,i in idx])
    print(f'POOLYEAR {y} pool={len(idx)} A20_med_wan={np.median(a)/1e4:.1f} A20_max_wan={a.max()/1e4:.1f} '
          f'A20>=5000={int((a>=5e7).sum())} DAY>=5000={int((dd>=5e7).sum())} DAY>=1yi={int((dd>=1e8).sum())}', flush=True)
print(f'A20_pool_max_wan={a20_pool.max()/1e4:.1f} DAY_pool_max_wan={day_pool.max()/1e4:.1f}', flush=True)

def cand_filtered(caliber, thr_yuan):
    out = {}
    for t, ii in cands_base.items():
        if caliber == 'A20':
            keep = [i for i in ii if 100.0*amt20[t-1, i] >= thr_yuan]
        else:
            keep = [i for i in ii if 100.0*AMT[t, i] >= thr_yuan]
        if keep: out[t] = np.array(keep)
    return out

def weekly_t(trades):
    wk = {}
    for en, i, fac, ex in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0: return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

ARMS = [('BASE', cands_base),
        ('A20>=5000wan', cand_filtered('A20', 5e7)),
        ('A20>=1yi', cand_filtered('A20', 1e8)),
        ('DAY>=5000wan', cand_filtered('DAY', 5e7)),
        ('DAY>=1yi', cand_filtered('DAY', 1e8))]
for nm, cands in ARMS:
    pc = pool_count(cands)
    print(f'FUNNEL {nm} pool={pc} retain={pc/base_pool:.2%} entry_days={len(cands)} '
          f'avg_cand_per_entry_day={pc/max(len(cands),1):.2f}', flush=True)
    meds = {}
    for cost in COSTS:
        terms, dds, all_tr = [], [], []
        for sd in range(30):
            eq, trades = run62(sd, cands, cost)
            terms.append(eq[-1]); all_tr.append(trades)
            if cost == 0.005: dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
        terms = np.array(terms); meds[cost] = float(np.median(terms))
        if cost == 0.005:
            ms = int(np.argsort(terms)[15]); nw, wt = weekly_t(all_tr[ms])
            seg = []
            for snm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
                vals = [float(np.prod([fac for en, i, fac, ex in tr if cond(int(yrs[en]))]) ** (1/8))
                        if any(cond(int(yrs[en])) for en, i, fac, ex in tr) else np.nan for tr in all_tr]
                seg.append(f'{snm}={np.nanmedian(vals):.4f}')
            yr = []
            for y in range(2021, 2027):
                cnt = np.mean([sum(1 for en, i, fac, ex in tr if int(yrs[en]) == y) for tr in all_tr])
                vals = [float(np.prod([fac for en, i, fac, ex in tr if int(yrs[en]) == y]) ** (1/8))
                        if any(int(yrs[en]) == y for en, i, fac, ex in tr) else np.nan for tr in all_tr]
                yr.append(f'{y}:{cnt:.1f}/{np.nanmedian(vals):.4f}')
            print(f'ARM {nm} term_med@0.5%={meds[cost]:.4f} p10={np.percentile(terms,10):.4f} '
                  f'p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} '
                  f'trades_med={np.median([len(t) for t in all_tr]):.0f} '
                  f'trades_p10={np.percentile([len(t) for t in all_tr],10):.0f} '
                  f'trades_p90={np.percentile([len(t) for t in all_tr],90):.0f} '
                  f'weeks={nw} weekly_t={wt:.2f} SEG ' + ' '.join(seg), flush=True)
            print(f'YEAR {nm} ' + ' '.join(yr), flush=True)
    print(f'COSTS {nm} @0.25%={meds[0.0025]:.4f} @0.5%={meds[0.005]:.4f} @1%={meds[0.01]:.4f}', flush=True)
    if nm == 'BASE':
        assert abs(meds[0.005] - 2.7307) < 0.00005, meds
        print('BASELINE ASSERT 2.7307 OK', flush=True)
print(f'ELAPSED {time.time()-t0:.1f}s formal_pass=0 DONE', flush=True)
