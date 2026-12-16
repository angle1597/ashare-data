#!/usr/bin/env python3
"""5602 62冻结规则滚动逐年测试段(扩张窗:训练前N年/测试下一年)+同入场日同笔数随机对照。逐字复用5592/62冻结引擎(数据SHA门/2021-01-04..2026-11-30/8槽/爆发日候选>20不进槽/信号次日收盘买持10日/30种子),不改规则不调参。诚实标注:规则冻结、训练期不选参不拟合,故非真OOS,只是逐年测试段分解。随机对照@0.5%:每策略种子200次x30种子=6000次/测试年,同入场日同笔数,随机抽主板非ST(PIT isST<0.5)价>=3当日有交易非涨停封死票(同日不重复,跨日可重复,不占槽),持10日跌停/停牌顺延至可卖或样本末,同成本,槽权对数子乘积exp(sum log fac/8)。formal_pass=0。"""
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

# ================= 5602 新增:滚动逐年测试段 + 随机对照(不改冻结) =================
assert pool_count(cands_base) == 6258, pool_count(cands_base)
def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0: return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

terms_by, eqs, all_tr, dds = {}, [], [], []
for cost in COSTS:
    terms = []
    for sd in range(30):
        eq, trades = run62(sd, cands_base, cost); terms.append(eq[-1])
        if cost == 0.005:
            eqs.append(eq); all_tr.append(trades)
            dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms_by[cost] = np.array(terms)
meds = {c: float(np.median(terms_by[c])) for c in COSTS}
for c, ref in ((0.0025, 3.5975), (0.005, 2.7307), (0.01, 1.5725)):
    assert abs(meds[c]-ref) < 1e-4, (c, meds[c], ref)
terms = terms_by[0.005]; ms = int(np.argsort(terms)[15])
nw_all, wt_all = weekly_t([(en, fac) for en, i, fac, ex in all_tr[ms]])
print(f'OVERALL med@0.25%={meds[0.0025]:.4f} med@0.5%={meds[0.005]:.4f} med@1%={meds[0.01]:.4f} '
      f'p10@0.5%={np.percentile(terms,10):.4f} p90@0.5%={np.percentile(terms,90):.4f} '
      f'dd_med@0.5%={np.median(dds):.4f} trades_med={np.median([len(t) for t in all_tr]):.0f} '
      f'median_seed={ms} weeks={nw_all} weekly_t_median_seed={wt_all:.2f}', flush=True)

def seg_stats(y0, y1):
    """入场年在[y0,y1]的成交:逐种子槽权对数子乘积exp(sum log fac/8)、笔数、周t;取30种子中位。"""
    subs, ns, wts, nws = [], [], [], []
    for tr in all_tr:
        sel = [(en, fac) for en, i, fac, ex in tr if y0 <= yrs[en] <= y1]
        subs.append(math.exp(sum(math.log(f) for _, f in sel)/8)); ns.append(len(sel))
        n_, t_ = weekly_t(sel); nws.append(n_); wts.append(t_)
    return dict(sub_med=float(np.median(subs)), sub_p10=float(np.percentile(subs,10)),
                sub_p90=float(np.percentile(subs,90)), n_med=float(np.median(ns)),
                wt_med=float(np.nanmedian(wts)), weeks_med=float(np.median(nws)), subs=subs)

def eq_seg(y0, y1):
    """权益曲线分段比:段末/段前一交易日(2021段前=1.0),30种子中位;含跨段持仓市值。"""
    idx = [t for t in range(s, e+1) if y0 <= yrs[t] <= y1]
    a, b = idx[0], idx[-1]
    ratios = [eqs[sd][b-s]/(eqs[sd][a-s-1] if a > s else 1.0) for sd in range(30)]
    return float(np.median(ratios))

for nm, (y0, y1) in [('2021-23', (2021, 2023)), ('2024-26', (2024, 2026))]:
    st = seg_stats(y0, y1)
    print(f'SEG {nm} subprod_med={st["sub_med"]:.4f} eq_ratio_med={eq_seg(y0,y1):.4f} '
          f'n_med={st["n_med"]:.0f} weeks_med={st["weeks_med"]:.0f} weekly_t_med={st["wt_med"]:.2f}', flush=True)
for y in range(2021, 2027):
    st = seg_stats(y, y)
    print(f'YEAR {y} subprod_med={st["sub_med"]:.4f} sub_p10={st["sub_p10"]:.4f} sub_p90={st["sub_p90"]:.4f} '
          f'eq_ratio_med={eq_seg(y,y):.4f} n_med={st["n_med"]:.0f} weeks_med={st["weeks_med"]:.0f} '
          f'weekly_t_med={st["wt_med"]:.2f}', flush=True)

# ---- 随机对照池与离场(与冻结同口径:持10日,停牌/跌停封死顺延至可卖,至样本末截尾) ----
sellable = traded & ~dnS
next_sell = np.full((T+1, N), e+1, dtype=int)
for t in range(T-1, -1, -1):
    next_sell[t] = np.where(sellable[t], t, next_sell[t+1])
def exit_idx(t, picks):
    u = next_sell[min(t+10, e+1), picks]
    return np.minimum(u, e)
rand_pool = {}
for t in range(s, e+1):
    rand_pool[t] = np.where(main & traded[t] & (ISST[t] < 0.5) & (Cf[t] >= 3) & ~luS[t])[0]
print(f'RAND pool size med={np.median([len(v) for v in rand_pool.values()]):.0f} '
      f'min={min(len(v) for v in rand_pool.values())} max={max(len(v) for v in rand_pool.values())}', flush=True)

REPS = 200  # 每策略种子200次,30种子共6000次/测试年
rand_logsum = {}   # year -> (30, REPS) sum log fac
rand_wt = {}
for Y in range(2022, 2027):
    tr_st, te_st = seg_stats(2021, Y-1), seg_stats(Y, Y)
    print(f'SPLIT train2021-{Y-1} subprod_med={tr_st["sub_med"]:.4f} eq_ratio_med={eq_seg(2021,Y-1):.4f} '
          f'n_med={tr_st["n_med"]:.0f} weeks_med={tr_st["weeks_med"]:.0f} weekly_t_med={tr_st["wt_med"]:.2f} | '
          f'test{Y} subprod_med={te_st["sub_med"]:.4f} sub_p10={te_st["sub_p10"]:.4f} sub_p90={te_st["sub_p90"]:.4f} '
          f'eq_ratio_med={eq_seg(Y,Y):.4f} n_med={te_st["n_med"]:.0f} weeks_med={te_st["weeks_med"]:.0f} '
          f'weekly_t_med={te_st["wt_med"]:.2f}', flush=True)
    logs = np.zeros((30, REPS)); wts_r = np.zeros((30, REPS))
    for sd in range(30):
        sched = {}
        for en, i, fac, ex in all_tr[sd]:
            if yrs[en] == Y: sched[en] = sched.get(en, 0) + 1
        dates_sorted = sorted(sched)
        wk_id = {}
        for t in dates_sorted:
            key = dt.date.fromisoformat(days[t]).isocalendar()[:2]
            if key not in wk_id: wk_id[key] = len(wk_id)
        wk_of = np.array([wk_id[dt.date.fromisoformat(days[t]).isocalendar()[:2]] for t in dates_sorted])
        cnt_of = np.array([sched[t] for t in dates_sorted])
        rng = np.random.default_rng(5602000 + Y*1000 + sd)
        for r in range(REPS):
            wk_sum = np.zeros(len(wk_id)); tot = 0.0
            for t, k, wid in zip(dates_sorted, cnt_of, wk_of):
                pool = rand_pool[t]
                idx = rng.integers(0, len(pool), k)
                while len(set(idx.tolist())) < k:  # 同日不重复
                    idx = rng.integers(0, len(pool), k)
                picks = pool[idx]
                facs = P_coarse[exit_idx(t, picks), picks]/P_coarse[t, picks] - 0.005
                assert np.all(facs > 0)
                lf = float(np.log(facs).sum()); tot += lf; wk_sum[wid] += lf
            logs[sd, r] = tot
            wts_r[sd, r] = wk_sum.mean()/(wk_sum.std(ddof=1)/math.sqrt(len(wk_sum)))
    rand_logsum[Y] = logs; rand_wt[Y] = wts_r
    rsub = np.exp(logs.ravel()/8)
    strat = te_st['sub_med']
    pctile = float((rsub < strat).mean()*100)
    per_seed_pct = [float((np.exp(logs[sd]/8) < te_st['subs'][sd]).mean()*100) for sd in range(30)]
    print(f'RAND test{Y} reps={30*REPS} subprod_med={np.median(rsub):.4f} p10={np.percentile(rsub,10):.4f} '
          f'p90={np.percentile(rsub,90):.4f} weekly_t_med={np.median(wts_r):.2f} '
          f'strat_med={strat:.4f} strat_pctile_in_rand={pctile:.1f} p_rand_ge_strat={1-pctile/100:.4f} '
          f'per_seed_pctile_med={np.median(per_seed_pct):.1f}', flush=True)

# 合并测试段2022-26(逐种子/逐次对数和)
te_all = seg_stats(2022, 2026)
logs_all = sum(rand_logsum[Y] for Y in range(2022, 2027))
rsub_all = np.exp(logs_all.ravel()/8)
pct_all = float((rsub_all < te_all['sub_med']).mean()*100)
print(f'COMBINED test2022-26 strat_subprod_med={te_all["sub_med"]:.4f} eq_ratio_med={eq_seg(2022,2026):.4f} '
      f'n_med={te_all["n_med"]:.0f} weeks_med={te_all["weeks_med"]:.0f} weekly_t_med={te_all["wt_med"]:.2f} | '
      f'rand reps={30*REPS} subprod_med={np.median(rsub_all):.4f} p10={np.percentile(rsub_all,10):.4f} '
      f'p90={np.percentile(rsub_all,90):.4f} strat_pctile_in_rand={pct_all:.1f} p_rand_ge_strat={1-pct_all/100:.4f}',
      flush=True)
print(f'ELAPSED {time.time()-t0:.1f}s DONE formal_pass=0', flush=True)
