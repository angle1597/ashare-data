#!/usr/bin/env python3
"""5608 62按月份季节性拆分:各月入场的平均10日收益与笔数,剔除极端周后重算。
引擎逐字复用5601_task/run.py前段(62冻结规则引擎/数据SHA门/窗口2021-01-04..2026-11-30/8槽/爆发日候选>20不进槽/信号次日收盘买持10日/跌停停牌顺延/30种子),不改冻结;仅追加月份统计段。assert复现2.7307。
口径:主口径=候选层等权(全部候选逐笔假设成交,入场t信号次日收盘、离场exit62=t+10顺延至可卖/样本末截尾,净收益=P_coarse[exit]/P_coarse[t]-1-0.5%,与引擎fac-1一致);辅口径=30种子实际成交(槽位随机,pooled含跨种子重复,只作描述)。
极端周预先定义(只作敏感性、不立过滤):A=剔除2022-03整月入场;B=剔除候选层ISO入场周周均净收益绝对值top5周(规则预先定、名单由数据生成并打印);另报A+B;C=探索性补充(见B名单多为稀疏周后加,非预注册):候选数>=10的周中周均绝对值top5。
t:naive t=逐笔(同日/重叠10日相关,高估);周聚类t=先按ISO入场周求周均再对周均做t。12月多重检验Bonferroni。
formal_pass=0,不报过线,不立月份过滤。"""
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

# ================= 5608 monthly seasonality (appended; engine above verbatim) =================
from scipy import stats as _st

def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0: return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

# 核对(同5601):涨停封死剔除/池内末交易
sealed_would = 0; pool_n = 0
for t in range(s, e):
    if int(mask_base[t-1].sum()) > 20: continue
    mm0 = mask_base[t-1] & traded[t] & elig_base[t]
    sealed_would += int((mm0 & luS[t]).sum()); pool_n += int((mm0 & ~luS[t]).sum())
assert pool_n == pool_count(cands_base) == 6258
print(f'CHECK sealed_limitup_excluded_at_entry={sealed_would} pool_after_excl={pool_n}', flush=True)
pool_syms = sorted({int(i) for v in cands_base.values() for i in v})
gone = sum(1 for i in pool_syms if int(np.where(traded[:, i])[0].max()) < e)
print(f'CHECK pool_symbols={len(pool_syms)} last_traded_before_sample_end={gone} last_traded_eq_end={len(pool_syms)-gone}', flush=True)

# 三档成本终值/回撤(P2固定表);保留@0.5%成交
res_cost = {}; trades_005 = None; terms_005 = None
for cost in COSTS:
    eqs = []; all_tr = []; dds = []
    for sd in range(30):
        eq, trades = run62(sd, cands_base, cost)
        eqs.append(eq); all_tr.append(trades)
        dds.append(float(np.min(eq/np.maximum.accumulate(eq)-1)))
    eqs = np.array(eqs); terms = eqs[:, -1]
    res_cost[cost] = (terms, dds, all_tr, eqs)
    print(f'COST {cost:.4f} terminal_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
          f'p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} dd_p10={np.percentile(dds,10):.4f} '
          f'dd_p90={np.percentile(dds,90):.4f} trades_med={np.median([len(t) for t in all_tr]):.0f}', flush=True)
    if cost == 0.005:
        trades_005, terms_005 = all_tr, terms
        assert abs(float(np.median(terms)) - 2.7307) < 5e-5, np.median(terms)
        print('ASSERT reproduce_baseline_med@0.5%=2.7307 OK', flush=True)
        ms = int(np.argsort(terms)[15])
        nw, wt = weekly_t([(en, fac) for en, i, fac, ex in all_tr[ms]])
        print(f'WEEKLY cost=0.0050 median_seed={ms} weeks={nw} weekly_t={wt:.2f}', flush=True)
        for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
            vals = [math.exp(sum(math.log(fac)/8 for en, i, fac, ex in tr if cond(yrs[en]))) for tr in all_tr]
            print(f'SEGMENT {nm} slotlog_subprod_med={np.median(vals):.4f}', flush=True)
        ye23 = max(t for t in range(s, e+1) if yrs[t] == 2023)
        nav23 = eqs[:, ye23-s]
        print(f'SEGMENT navratio 21-23_med={np.median(nav23):.4f} 24-26_med={np.median(terms/nav23):.4f}', flush=True)

# ---- 候选层逐笔10日净收益@0.5%(与引擎fac-1同口径) ----
ent_l, net_l, exit_l = [], [], []
for t in sorted(cands_base):
    for i in cands_base[t]:
        u = exit62(t, int(i))
        ent_l.append(int(t)); exit_l.append(int(u))
        net_l.append(float(P_coarse[u, i]/P_coarse[t, i] - 1 - 0.005))
ent = np.array(ent_l); net = np.array(net_l); ex = np.array(exit_l)
mon = np.array([int(days[t][5:7]) for t in ent])
yr = np.array([int(days[t][:4]) for t in ent])
ym = np.array([days[t][:7] for t in ent])
isowk = [dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in ent]
print(f'CAND n={len(net)} mean={net.mean():.6f} median={np.median(net):.6f} win={np.mean(net>0):.4f} '
      f'deferred_exit={int(np.sum(ex>ent+10))} truncated_at_end={int(np.sum(ent+10>e))} '
      f'entry_days={len(set(ent_l))} entry_weeks={len(set(isowk))}', flush=True)

def stat_line(tag, mask):
    x = net[mask]; idx = np.where(mask)[0]
    if len(x) == 0:
        print(f'{tag} n=0', flush=True); return None
    sd = x.std(ddof=1) if len(x) > 1 else float('nan')
    t_naive = x.mean()/(sd/math.sqrt(len(x))) if len(x) > 1 and sd > 0 else float('nan')
    p_naive = 2*_st.t.sf(abs(t_naive), len(x)-1) if len(x) > 1 else float('nan')
    wk = {}
    for j in idx: wk.setdefault(isowk[j], []).append(net[j])
    wm = np.array([np.mean(v) for v in wk.values()])
    if len(wm) > 2 and wm.std(ddof=1) > 0:
        t_wk = wm.mean()/(wm.std(ddof=1)/math.sqrt(len(wm)))
        p_wk = 2*_st.t.sf(abs(t_wk), len(wm)-1)
    else:
        t_wk = p_wk = float('nan')
    print(f'{tag} n={len(x)} mean={x.mean():.6f} median={np.median(x):.6f} win={np.mean(x>0):.4f} '
          f'sd={sd:.6f} t_naive={t_naive:.3f} p_naive={p_naive:.4g} weeks={len(wm)} '
          f'wkmean={wm.mean():.6f} t_week={t_wk:.3f} p_week={p_wk:.4g}', flush=True)
    return dict(n=len(x), mean=float(x.mean()), median=float(np.median(x)), win=float(np.mean(x>0)),
                t_naive=float(t_naive), p_naive=float(p_naive), weeks=len(wm),
                wkmean=float(wm.mean()), t_week=float(t_wk), p_week=float(p_wk))

# 成交层按月(30种子):每种子笔数中位/pooled均值胜率(重复只描述)/逐种子月均中位
exec_by_mon = {}
for m in range(1, 13):
    cnt_seed, mean_seed, pooled = [], [], []
    for tr in trades_005:
        v = [fac-1 for en, i, fac, exx in tr if int(days[en][5:7]) == m]
        cnt_seed.append(len(v)); pooled += v
        if v: mean_seed.append(float(np.mean(v)))
    pooled = np.array(pooled)
    exec_by_mon[m] = (float(np.median(cnt_seed)), pooled)
    print(f'EXEC month={m:02d} trades_med_per_seed={np.median(cnt_seed):.0f} pooled_n={len(pooled)} '
          f'pooled_mean={pooled.mean():.6f} pooled_win={np.mean(pooled>0):.4f} '
          f'seed_monthmean_med={np.median(mean_seed):.6f}', flush=True)

print('--- BASE by entry month (candidate layer) ---', flush=True)
base = {}
for m in range(1, 13):
    mask = mon == m
    print(f'MONTHINST month={m:02d} year_months={len(set(ym[mask]))} years={sorted(set(yr[mask].tolist()))}', flush=True)
    base[m] = stat_line(f'BASE month={m:02d}', mask)
stat_line('BASE overall', np.ones(len(net), bool))

# ---- 极端周预先定义 ----
# B: 候选层ISO入场周周均净收益绝对值top5周
wk_all = {}
for j in range(len(net)): wk_all.setdefault(isowk[j], []).append(j)
wk_rank = sorted(wk_all.items(), key=lambda kv: -abs(float(np.mean(net[kv[1]]))))
top5 = [k for k, v in wk_rank[:5]]
for rank, (k, v) in enumerate(wk_rank[:8], 1):
    print(f'EXTWEEK rank={rank} iso={k[0]}-W{k[1]:02d} n={len(v)} wkmean={np.mean(net[v]):.6f} '
          f'entry_range={days[ent[v].min()]}..{days[ent[v].max()]} months={sorted(set(mon[v].tolist()))}', flush=True)
mask_top5 = np.array([w in set(top5) for w in isowk])
mask_202203 = ym == '2022-03'
print(f'EXTDEF A_drop_2022-03 n={int(mask_202203.sum())} mean={net[mask_202203].mean():.6f} '
      f'share_of_march={mask_202203.sum()/max(1,(mon==3).sum()):.4f}', flush=True)
print(f'EXTDEF B_drop_top5_abs_wkmean_weeks n={int(mask_top5.sum())} weeks={top5}', flush=True)
print(f'EXTDEF AB_overlap_n={int((mask_top5 & mask_202203).sum())}', flush=True)

# C(探索性补充,非预注册):B的top5周候选数仅1-14、合计24笔,周均被稀疏周主导;故补报n>=10周的top5
wk_rank10 = [kv for kv in wk_rank if len(kv[1]) >= 10]
top5_c = [k for k, v in wk_rank10[:5]]
for rank, (k, v) in enumerate(wk_rank10[:5], 1):
    print(f'EXTWEEK_C rank={rank} iso={k[0]}-W{k[1]:02d} n={len(v)} wkmean={np.mean(net[v]):.6f} '
          f'entry_range={days[ent[v].min()]}..{days[ent[v].max()]} months={sorted(set(mon[v].tolist()))}', flush=True)
mask_top5_c = np.array([w in set(top5_c) for w in isowk])
print(f'EXTDEF C_drop_top5_abs_wkmean_weeks_n_ge10 n={int(mask_top5_c.sum())} weeks={top5_c}', flush=True)

for tag, drop in (('SENS_A_no202203', mask_202203), ('SENS_B_notop5wk', mask_top5),
                  ('SENS_AB', mask_202203 | mask_top5), ('SENS_C_notop5wk_n10', mask_top5_c)):
    print(f'--- {tag} dropped={int(drop.sum())} ---', flush=True)
    for m in range(1, 13):
        r = stat_line(f'{tag} month={m:02d}', (mon == m) & ~drop)
        if r and base[m]:
            print(f'DELTA {tag} month={m:02d} dmean_pp={100*(r["mean"]-base[m]["mean"]):+.4f} '
                  f'dn={r["n"]-base[m]["n"]}', flush=True)
    stat_line(f'{tag} overall', ~drop)

# 多重检验:12个月
for key in ('p_naive', 'p_week'):
    ps = [base[m][key] for m in range(1, 13)]
    print(f'MULTITEST {key} min_p={min(ps):.4g} bonferroni_alpha={0.05/12:.5f} '
          f'n_p_lt_0.05={sum(p < 0.05 for p in ps)} n_p_lt_bonf={sum(p < 0.05/12 for p in ps)}', flush=True)
best = max(range(1, 13), key=lambda m: base[m]['mean'])
worst = min(range(1, 13), key=lambda m: base[m]['mean'])
print(f'RANGE best_month={best:02d} mean={base[best]["mean"]:.6f} worst_month={worst:02d} '
      f'mean={base[worst]["mean"]:.6f} spread_pp={100*(base[best]["mean"]-base[worst]["mean"]):.4f}', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5608')
