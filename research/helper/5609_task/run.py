#!/usr/bin/env python3
"""5609 62与大盘涨跌状态交叉:沪深300 20日线上/下入场的收益差,t值与样本数。
本地无沪深300指数文件(18w-work/data仅cache/bs/fin/meta,无index/hs300文件),用主板等权指数代理并明说未核实/代理口径,结论不得当沪深300口径。
引擎逐字复用5601_task/run.py前段(62冻结规则/SHA门/8槽/爆发日>20不进槽/次日收盘买持10日顺延/30种子),不改冻结;assert复现2.7307。
状态:信号日(t-1,入场t前一日)可得的代理指数收盘 vs 其20日均线(含信号日),PIT无未来函数;>MA20为线上,<=为线下。
主口径:候选池全部6258笔事件10日净收益@0.5%(离场exit62顺延口径);辅:入场日等权聚合Welch t(状态为日级变量,防同日事件相关夸大t)、两段、30种子实际成交描述。
对照5542:事件集中跌破MA60系低位构造同义反复;本项查池事件是否亦集中于大盘线下日,不立状态过滤。formal_pass=0。"""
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

# ================= 5609 market-state cross (appended; engine above verbatim) =================
# 代理指数:主板等权。日收益=主板且当日与前日均traded且|R|<=0.25个股R等权均值;水平自首日=1累乘。
# 未核实:本地无沪深300文件,此为代理口径,与沪深300(市值加权大盘)成分/权重均不同,状态日划分会有出入。
mkt_ret = np.zeros(T); mkt_n = np.zeros(T, int)
for t in range(1, T):
    mm = main & traded[t] & traded[t-1] & ~bad[t]
    mkt_n[t] = int(mm.sum()); mkt_ret[t] = float(np.mean(R[t, mm])) if mm.any() else 0.0
mkt_lvl = np.cumprod(1 + mkt_ret)
ma20 = np.full(T, np.nan); ma20[19:] = np.convolve(mkt_lvl, np.ones(20)/20, mode='valid')
above = mkt_lvl > ma20  # 信号日收盘>MA20(含信号日20日);PIT
print(f'PROXY mainboard_EW_index n_stocks_med={np.median(mkt_n[s:e+1]):.0f} '
      f'lvl_start={mkt_lvl[s]:.4f} lvl_end={mkt_lvl[e]:.4f} HS300_local=NOT_FOUND proxy_only', flush=True)
# 窗口内全部交易日状态占比(信号日口径:t-1, t in [s,e) 入场候选日对应信号日)
sig_days_all = list(range(s-1, e))
print(f'STATE_DAYS signal_days={len(sig_days_all)} above={sum(above[t] for t in sig_days_all)} '
      f'below={sum(not above[t] for t in sig_days_all)} '
      f'above_share={np.mean([above[t] for t in sig_days_all]):.4f}', flush=True)

def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 2 or len(b) < 2: return float('nan')
    va, vb = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    return float((a.mean()-b.mean())/math.sqrt(va+vb)) if va+vb > 0 else float('nan')

def stats(nm, x):
    x = np.asarray(x, float)
    print(f'GROUP {nm} n={len(x)} mean={x.mean():.6f} median={np.median(x):.6f} '
          f'sd={x.std(ddof=1):.6f} win={np.mean(x>0):.4f} p10={np.percentile(x,10):.6f} '
          f'p90={np.percentile(x,90):.6f}', flush=True)
    return x

# 主口径:候选池事件,10日净收益@0.5%(exit62顺延,引擎同口径)
ev = []  # (entry_t, sym, net@0.5%, above_signal)
for t in sorted(cands_base):
    for i in cands_base[t]:
        u = exit62(t, int(i))
        net = P_coarse[u, i]/P_coarse[t, i]-1-0.005
        ev.append((t, int(i), float(net), bool(above[t-1])))
assert len(ev) == pool_count(cands_base) == 6258
up = stats('above_MA20_pool', [x[2] for x in ev if x[3]])
dn = stats('below_MA20_pool', [x[2] for x in ev if not x[3]])
allx = stats('all_pool', [x[2] for x in ev])
print(f'DIFF pool above-below mean_diff={up.mean()-dn.mean():.6f} welch_t={welch(up,dn):.3f} '
      f'n_above={len(up)} n_below={len(dn)} below_share_events={len(dn)/len(ev):.4f}', flush=True)
# 集中度对照5542:池事件落在线下日的占比 vs 全部信号日线下占比;及有候选的入场日数
entry_days = sorted(cands_base)
ed_up = [t for t in entry_days if above[t-1]]; ed_dn = [t for t in entry_days if not above[t-1]]
print(f'CONC entry_days={len(entry_days)} above_days={len(ed_up)} below_days={len(ed_dn)} '
      f'below_share_entry_days={len(ed_dn)/len(entry_days):.4f} '
      f'events_per_day_above={len(up)/max(len(ed_up),1):.2f} events_per_day_below={len(dn)/max(len(ed_dn),1):.2f} '
      f'below_share_all_signal_days={1-np.mean([above[t] for t in sig_days_all]):.4f}', flush=True)
# 日级聚合(状态为日级变量):入场日等权平均净收益,Welch t
day_mean = {}
for t, i, net, ab in ev: day_mean.setdefault(t, []).append(net)
d_up = stats('above_daymean', [np.mean(day_mean[t]) for t in ed_up])
d_dn = stats('below_daymean', [np.mean(day_mean[t]) for t in ed_dn])
print(f'DIFF daylevel above-below mean_diff={d_up.mean()-d_dn.mean():.6f} welch_t={welch(d_up,d_dn):.3f} '
      f'days_above={len(d_up)} days_below={len(d_dn)}', flush=True)
# 两段 2021-23/2024-26(入场年)
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    a = [x[2] for x in ev if x[3] and cond(yrs[x[0]])]; b = [x[2] for x in ev if not x[3] and cond(yrs[x[0]])]
    if a and b:
        print(f'SEG {nm} n_above={len(a)} mean_above={np.mean(a):.6f} win_above={np.mean(np.array(a)>0):.4f} '
              f'n_below={len(b)} mean_below={np.mean(b):.6f} win_below={np.mean(np.array(b)>0):.4f} '
              f'diff={np.mean(a)-np.mean(b):.6f} welch_t={welch(a,b):.3f}', flush=True)
# 逐年笔数/均值(描述)
for y in range(2021, 2027):
    a = [x[2] for x in ev if x[3] and yrs[x[0]] == y]; b = [x[2] for x in ev if not x[3] and yrs[x[0]] == y]
    print(f'YEAR {y} n_above={len(a)} mean_above={(np.mean(a) if a else float("nan")):.6f} '
          f'n_below={len(b)} mean_below={(np.mean(b) if b else float("nan")):.6f}', flush=True)
# 成本敏感:均值平移(0.25/1% 仅扣减差)
for c in COSTS:
    print(f'COST {c:.4f} mean_above={up.mean()+0.005-c:.6f} mean_below={dn.mean()+0.005-c:.6f} '
          f'diff={up.mean()-dn.mean():.6f}', flush=True)

# 基线复现 + 实际成交(30种子@0.5%)状态分组描述(成交含重复抽样,只作描述不作t推断)
terms, dds, all_tr = [], [], []
for sd in range(30):
    eq, trades = run62(sd, cands_base, 0.005)
    terms.append(eq[-1]); dds.append(float(np.min(eq/np.maximum.accumulate(eq)-1))); all_tr.append(trades)
terms = np.array(terms)
print(f'BASELINE terminal_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
      f'p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} '
      f'trades_med={np.median([len(t) for t in all_tr]):.0f}', flush=True)
assert abs(float(np.median(terms)) - 2.7307) < 5e-5, np.median(terms)
print('ASSERT reproduce_5601_baseline_med@0.5%=2.7307 OK', flush=True)
# 中位种子周t(同5601口径)
ms = int(np.argsort(terms)[15]); wk = {}
for en, i, fac, ex in all_tr[ms]:
    y, w, _ = dt.date.fromisoformat(days[en]).isocalendar(); wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
xw = np.array(list(wk.values()))
print(f'WEEKLY median_seed={ms} weeks={len(xw)} weekly_t={xw.mean()/(xw.std(ddof=1)/math.sqrt(len(xw))):.2f}', flush=True)
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    vals = [math.exp(sum(math.log(fac)/8 for en, i, fac, ex in tr if cond(yrs[en]))) for tr in all_tr]
    print(f'SEGMENT {nm} slotlog_subprod_med={np.median(vals):.4f}', flush=True)
# 实际成交按状态:每种子内分组均值,再取30种子中位(避免合并重复笔数夸大)
for lab, want in (('above', True), ('below', False)):
    ns, means, wins = [], [], []
    for tr in all_tr:
        x = [fac-1 for en, i, fac, ex in tr if bool(above[en-1]) == want]
        ns.append(len(x)); means.append(np.mean(x) if x else np.nan); wins.append(np.mean(np.array(x)>0) if x else np.nan)
    print(f'TRADES {lab} n_med={np.median(ns):.0f} mean_med={np.nanmedian(means):.6f} win_med={np.nanmedian(wins):.4f}', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5609')
