#!/usr/bin/env python3
"""5601 62冷门池冻结规则逐年净值曲线与0.25/0.5/1%三档成本终值。
引擎逐字复用5592_task/run.py前段(62冻结规则引擎/数据SHA门/窗口2021-01-04..2026-11-30/8槽/爆发日候选>20不进槽/信号次日收盘买持10日/跌停停牌顺延/30种子),不改规则;仅追加逐年统计段。
基线臂=含>=3过滤的冻结规则(mask_base/elig_base/cands_base)。
逐年:年末净值(该年最后交易日eq,2026为2026-11-30)30种子中位/p10/p90;当年子乘积=年末/上年末(2021上年末=1.0)逐种子后中位/p10/p90;当年最大回撤=年内逐日eq相对年内迄今峰值(含上年末净值作年首峰值种子)最小值,逐种子后中位/p10/p90。
formal_pass=0,不报过线。"""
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

cands_base = cand_lists62(mask_base, elig_base)
cands_np = cand_lists62(mask_np, elig_np)
# diagnostic D: noprice universe/mask/burst unchanged, drop lt3 at entry only
print(f'62 pool baseline={pool_count(cands_base)} noprice={pool_count(cands_np)}', flush=True)

# ================= 5601 yearly NAV (appended; engine above verbatim) =================
def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0: return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

# 核对:退市/涨跌停买不进剔除在引擎内
# - 宇宙含退市:v2冻结宇宙3446只,信号/入场均要求当日traded,退市后无交易不再入选;持有中退市/停牌则顺延至可卖或样本末截尾(run62离场条件)。
# - 涨停封死买不进:cand_lists62 sealed_excl=True 默认 mm & ~luS[t] 剔除入场日涨停封死。
# 量化核对(不改规则):入场日若不剔除涨停封死本会多出的候选数;池内实际入场涨停封死数应为0。
sealed_would = 0; pool_n = 0
for t in range(s, e):
    if int(mask_base[t-1].sum()) > 20: continue
    mm0 = mask_base[t-1] & traded[t] & elig_base[t]
    sealed_would += int((mm0 & luS[t]).sum()); pool_n += int((mm0 & ~luS[t]).sum())
assert pool_n == pool_count(cands_base)
print(f'CHECK sealed_limitup_excluded_at_entry={sealed_would} pool_after_excl={pool_n} burst_days_skipped_cand_gt20=engine', flush=True)
# 退市/末交易核对:池内股票中样本末前已无交易的只数(描述量)
pool_syms = sorted({int(i) for v in cands_base.values() for i in v})
last_traded = {}
for i in pool_syms:
    tt = np.where(traded[:, i])[0]; last_traded[i] = int(tt.max()) if len(tt) else -1
gone_before_end = [i for i in pool_syms if last_traded[i] < e]
print(f'CHECK pool_symbols={len(pool_syms)} last_traded_before_sample_end={len(gone_before_end)} '
      f'last_traded_eq_end={len(pool_syms)-len(gone_before_end)}', flush=True)

years = list(range(2021, 2027))
year_end_idx = {}
for y in years:
    idx = [t for t in range(s, e+1) if yrs[t] == y]
    year_end_idx[y] = idx[-1]
    print(f'YEARSPAN {y} {days[idx[0]]}..{days[idx[-1]]} ndays={len(idx)}', flush=True)

for cost in COSTS:
    eqs = []; all_tr = []; dds = []
    for sd in range(30):
        eq, trades = run62(sd, cands_base, cost)
        eqs.append(eq); all_tr.append(trades)
        dds.append(float(np.min(eq/np.maximum.accumulate(eq)-1)))
    eqs = np.array(eqs)  # 30 x (e-s+1)
    terms = eqs[:, -1]
    print(f'COST {cost:.4f} terminal_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
          f'p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} dd_p10={np.percentile(dds,10):.4f} '
          f'dd_p90={np.percentile(dds,90):.4f} trades_med={np.median([len(t) for t in all_tr]):.0f}', flush=True)
    prev_end = np.ones(30)
    for y in years:
        ye = year_end_idx[y]; seg_start = (min(t for t in range(s, e+1) if yrs[t] == y)) - s
        seg_end = ye - s
        yend = eqs[:, seg_end]
        sub = yend / prev_end
        # within-year DD incl prior year-end as initial peak
        seg = np.hstack([prev_end[:, None], eqs[:, seg_start:seg_end+1]])
        ydd = np.min(seg/np.maximum.accumulate(seg, axis=1)-1, axis=1)
        # trades entered in year (median seed count) & entry weeks
        ntr_y = [sum(1 for en, i, fac, ex in tr if yrs[en] == y) for tr in all_tr]
        print(f'YEAR cost={cost:.4f} {y} yearend_med={np.median(yend):.4f} p10={np.percentile(yend,10):.4f} '
              f'p90={np.percentile(yend,90):.4f} subprod_med={np.median(sub):.4f} sub_p10={np.percentile(sub,10):.4f} '
              f'sub_p90={np.percentile(sub,90):.4f} ydd_med={np.median(ydd):.4f} ydd_p10={np.percentile(ydd,10):.4f} '
              f'ydd_p90={np.percentile(ydd,90):.4f} trades_entered_med={np.median(ntr_y):.0f}', flush=True)
        prev_end = yend
    if cost == 0.005:
        ms = int(np.argsort(terms)[15])
        nw, wt = weekly_t([(en, fac) for en, i, fac, ex in all_tr[ms]])
        print(f'WEEKLY cost=0.0050 median_seed={ms} weeks={nw} weekly_t={wt:.2f}', flush=True)
        # two-segment slot-log approx (same口径 as 5592 P2) + NAV-ratio segments
        for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
            vals = []
            for tr in all_tr:
                vals.append(math.exp(sum(math.log(fac)/8 for en, i, fac, ex in tr if cond(yrs[en]))))
            print(f'SEGMENT {nm} slotlog_subprod_med={np.median(vals):.4f}', flush=True)
        nav23 = eqs[:, year_end_idx[2023]-s]
        print(f'SEGMENT navratio 21-23_med={np.median(nav23):.4f} 24-26_med={np.median(terms/nav23):.4f}', flush=True)
        # assert reproduce 5592 baseline key numbers
        assert abs(float(np.median(terms)) - 2.7307) < 5e-5, np.median(terms)
        print('ASSERT reproduce_5592_baseline_med@0.5%=2.7307 OK', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5601')
