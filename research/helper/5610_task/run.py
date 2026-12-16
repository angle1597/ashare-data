#!/usr/bin/env python3
"""5610 (engine front verbatim from 5601; original docstring follows)
5601 62冷门池冻结规则逐年净值曲线与0.25/0.5/1%三档成本终值。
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
print(f'62 pool baseline={pool_count(cands_base)}', flush=True)

# ================= 5610 earnings-filter ablation (appended) =================
# 核实: 冻结 elig_base/mask_base 无任何财报字段 (main/traded/nhist>=120/Cf>=3/ISST<0.5/bad60/r20/off60/amt20 + 三分位),
# 故本项口径 = 冻结基线(无财报条件) vs 候选层加"最近财报不亏"过滤, 非"去掉".
# 与5539区别: 5539为两段子乘积对照; 本项为全程终值中位/p10/p90/最大回撤 x 三档成本 + 配对种子差, 不冒充新证据.
# 财报: bs_aligned_v2.npz 仅含 isST/amt/close_bs (无eps), epsTTM 取 fin_bs.csv.gz, 按 pubDate<=信号日(t-1) PIT 对齐到同一 days/syms.
# 过滤定义: 信号日 t-1 时最近一期已公告 epsTTM>=0 保留; epsTTM<0 剔除; 无已公告记录/eps缺失剔除并计数.
# 爆发门/mask/分位不变 (过滤只作用于 cands_base 候选层), 隔离该条件本身贡献.
import bisect, pandas as pd
fin = pd.read_csv(DATA/'fin_bs.csv.gz', dtype={'code': str}).dropna(subset=['epsTTM','pubDate','statDate'])
fin['pub'] = fin['pubDate'].astype(str).str[:10]
fin['sym'] = fin['code'].str.replace('.', '', regex=False)  # sh.600000 -> sh600000
fin = fin.sort_values(['sym','pub','statDate']).drop_duplicates(subset=['sym','pub'], keep='last')
sym_idx = {s_: i for i, s_ in enumerate(syms)}
fin_by = {}
for sym_, g in fin.groupby('sym'):
    if sym_ in sym_idx:
        fin_by[sym_idx[sym_]] = (list(g['pub']), list(g['epsTTM'].astype(float)))
print(f'FIN rows={len(fin)} syms_matched={len(fin_by)}/{N} pub_range={fin.pub.min()}..{fin.pub.max()}', flush=True)
def eps_pit(t_sig, i):
    """latest epsTTM with pubDate <= days[t_sig]; None if none."""
    if i not in fin_by: return None
    pubs, vals = fin_by[i]
    k = bisect.bisect_right(pubs, days[t_sig]) - 1
    return vals[k] if k >= 0 else None
cands_fin = {}; n_keep = n_loss = n_miss = 0
for t, ii in cands_base.items():
    keep = []
    for i in ii:
        v = eps_pit(t-1, int(i))
        if v is None: n_miss += 1
        elif v >= 0: keep.append(i); n_keep += 1
        else: n_loss += 1
    if keep: cands_fin[t] = np.array(keep)
print(f'FILTER pool_base={pool_count(cands_base)} keep_eps_ge0={n_keep} drop_eps_lt0={n_loss} drop_missing={n_miss} '
      f'keep_rate={n_keep/pool_count(cands_base):.4f} entry_days_base={len(cands_base)} entry_days_fin={len(cands_fin)}', flush=True)
assert n_keep + n_loss + n_miss == pool_count(cands_base)

def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0: return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

results = {}
for arm, cands in (('base_nofin', cands_base), ('plus_eps_ge0', cands_fin)):
    for cost in COSTS:
        terms = []; dds = []; ntr = []; all_tr = []
        for sd in range(30):
            eq, trades = run62(sd, cands, cost)
            terms.append(eq[-1]); dds.append(float(np.min(eq/np.maximum.accumulate(eq)-1)))
            ntr.append(len(trades)); all_tr.append(trades)
        terms = np.array(terms); dds = np.array(dds)
        results[(arm, cost)] = (terms, dds, all_tr)
        print(f'ARM {arm} COST {cost:.4f} terminal_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
              f'p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} dd_p10={np.percentile(dds,10):.4f} '
              f'dd_p90={np.percentile(dds,90):.4f} trades_med={np.median(ntr):.0f}', flush=True)
        if cost == 0.005:
            ms = int(np.argsort(terms)[15])
            nw, wt = weekly_t([(en, fac) for en, i, fac, ex in all_tr[ms]])
            print(f'WEEKLY {arm} cost=0.0050 median_seed={ms} weeks={nw} weekly_t={wt:.2f}', flush=True)
            for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
                vals = [math.exp(sum(math.log(fac)/8 for en, i, fac, ex in tr if cond(yrs[en]))) for tr in all_tr]
                print(f'SEGMENT {arm} {nm} slotlog_subprod_med={np.median(vals):.4f}', flush=True)
for cost in COSTS:
    tb, db, _ = results[('base_nofin', cost)]; tf, df_, _ = results[('plus_eps_ge0', cost)]
    ratio = tf/tb
    print(f'PAIRED cost={cost:.4f} med_diff={np.median(tf)-np.median(tb):+.4f} ratio_med={np.median(ratio):.4f} '
          f'ratio_p10={np.percentile(ratio,10):.4f} ratio_p90={np.percentile(ratio,90):.4f} '
          f'fin_wins_seeds={int((tf>tb).sum())}/30 dd_med_diff={np.median(df_)-np.median(db):+.4f}', flush=True)
assert abs(float(np.median(results[('base_nofin',0.005)][0])) - 2.7307) < 5e-5
print('ASSERT reproduce_5601_baseline_med@0.5%=2.7307 OK', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5610')
