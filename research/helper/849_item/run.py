#!/usr/bin/env python3
"""849 冷门池剔除涨停买不进票后的真实成交率统计 (纸面, 零新参).

冷门冻结口径原样复用 773 (769/62): elig=主板&traded&nhist>=120&价>=3&~isST
&bad60==0; mask=elig&(pct(r20)>0.6)&(pct(off60)<=0.2)&(pct(amt20)<=0.2);
入场门=主板等权>MA20 (above[e]); 信号=mask[e-1] 且门开; 入场日 e 收盘买,
跳过停牌/封涨停 luS(R>=9.5%且收盘贴最高)/入场日失效(~elig[e]); 持10日收盘卖,
跌停封死 dnS/停牌顺延; 8槽30seeds, 成本0.25/0.5/1%往返每笔扣一次.

本项分三层, 防"剔除后成交率"同义反复:
 L1 信号层: 门内信号 -> 剔封涨停 -> 剩余分母内可买率 (残差=停牌+失效).
    另拆封涨停子集: 一字涨停(O=H=L且涨>=9.5%, 全天无成交机会) vs 非一字封板
    (盘中曾可交易、收盘封死; 本策略收盘买故仍买不进).
 L2 严格成交代理: 可买子集内收盘贴最高(C>=0.999H, 非涨停)占比 = 收盘排队风险
    上限代理; 日线无法验证排队/滑点, 只报占比不扣减.
 L3 组合层(8槽): (a)基线=剔封板后同日补位选股(773引擎原样), 记空槽日/未填槽;
    (b)压力=先从含封板池随机选、选中封板当日不补位(槽空置, 次日再试);
    (c)反事实=封板按封板收盘价买入(不可执行, 只量剔除的保护量级).
    (b)(c)为预先写死的对照口径, 非新候选/非参数搜索.
面板 cache_full5_v2+bs_aligned_v2 (~/workspace/18w-work, W4_DATA_DIR可覆盖).
"""
import os, json, warnings, hashlib, datetime as dt
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for rel in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    p = f'{BASE}/{rel}'
    print(f'INPUT849 {rel} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]} bytes={os.path.getsize(p)}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz', allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in 'OCHLV']
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
b = np.load(f'{BASE}/bs_aligned_v2.npz', allow_pickle=True); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
T, N = C.shape
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R); valid = np.isfinite(C) & ~bad
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
oneword = np.zeros_like(traded)
oneword[1:] = traded[1:] & np.isfinite(O[1:]) & (np.abs(O[1:]-H[1:]) < 1e-9) & (np.abs(O[1:]-L[1:]) < 1e-9) & (O[1:]/Cf[:-1]-1 >= 0.095)
close_at_high = traded & (Cf >= Hf*0.999)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
print(f'DATA849 panel {T}x{N} {days[0]}..{days[-1]} entry_window={days[S]}..{days[E-1]} main_all={bool(main.all())}')
P = np.cumprod(1+Rc, axis=0)
def f4(x): return 'nan' if x is None or (isinstance(x, float) and np.isnan(x)) else f'{x:.4f}'

# ---- 冷门池冻结定义 (773 原样) ----
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2); off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
_m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, _m[t]].mean() if _m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def cold_exit(e, i):
    x = e+10
    while x < T and not (traded[x, i] and not dnS[x, i]): x += 1
    return x if x < T else None

# ---- L1/L2 信号层 ----
rows = []; raw_n = 0; gated_days = 0; day_stats = []
for e in range(S, E):
    idx = np.where(mask[e-1])[0]; raw_n += len(idx)
    if not above[e]: continue
    gated_days += 1
    n_sealed_day = 0; n_buy_day = 0
    for i in idx:
        i = int(i)
        halt = not traded[e, i]; sealed = bool(luS[e, i]); ow = bool(oneword[e, i])
        buyable = bool(traded[e, i] and not sealed and elig[e, i])
        inelig = bool(traded[e, i] and not sealed and not elig[e, i])
        n_sealed_day += sealed; n_buy_day += buyable
        x = cold_exit(e, i)
        rows.append(dict(e=e, i=i, yr=int(yrs[e]), halt=halt, sealed=sealed, ow=ow,
                         buyable=buyable, inelig=inelig,
                         close_high=bool(close_at_high[e, i]),
                         ret_net=(P[x, i]/P[e, i]-1-0.005) if x else np.nan,
                         defer=(x-(e+10)) if x else None))
    day_stats.append(dict(e=e, yr=int(yrs[e]), n=len(idx), sealed=n_sealed_day, buy=n_buy_day))
print(f'FUNNEL849 entry_window_raw_cand={raw_n} gated_entry_days={gated_days} gated_signals={len(rows)}')

def layer1(rs, label):
    n = len(rs); sealed = sum(r['sealed'] for r in rs); ow = sum(r['ow'] for r in rs)
    halt = sum(r['halt'] for r in rs); inelig = sum(r['inelig'] for r in rs)
    buy = sum(r['buyable'] for r in rs)
    after = n - sealed                      # 剔封涨停后分母
    ch = sum(r['close_high'] for r in rs if r['buyable'])
    print(f'L1_849 {label} gated={n} sealed_lu={sealed} oneword_subset={ow} nononeword_sealed={sealed-ow} '
          f'after_excl_sealed_denom={after} halt={halt} inelig={inelig} buyable={buy} '
          f'fill_raw={f4(buy/n if n else np.nan)} fill_after_excl_sealed={f4(buy/after if after else np.nan)} '
          f'residual_unbuy_rate_after={f4((halt+inelig)/after if after else np.nan)} '
          f'sealed_share={f4(sealed/n if n else np.nan)} oneword_share_of_sealed={f4(ow/sealed if sealed else np.nan)} '
          f'buyable_close_at_high_nonlu={ch} close_at_high_share_of_buyable={f4(ch/buy if buy else np.nan)} '
          f'strict_fill_excl_closehigh={f4((buy-ch)/after if after else np.nan)}')
for y in range(2021, 2027): layer1([r for r in rows if r['yr'] == y], y)
layer1([r for r in rows if r['yr'] <= 2023], 'SEG21-23')
layer1([r for r in rows if r['yr'] >= 2024], 'SEG24-26')
layer1(rows, 'TOTAL')

ds = day_stats
print(f'DAY849 gated_days={len(ds)} days_with_sealed={sum(x["sealed"]>0 for x in ds)} '
      f'share={f4(np.mean([x["sealed"]>0 for x in ds]))} max_sealed_one_day={max(x["sealed"] for x in ds)} '
      f'sealed_per_day_mean={np.mean([x["sealed"] for x in ds]):.4f} '
      f'gated_per_day_mean={np.mean([x["n"] for x in ds]):.4f} gated_per_day_median={np.median([x["n"] for x in ds]):.1f} '
      f'buyable_per_day_median={np.median([x["buy"] for x in ds]):.1f} '
      f'days_buyable_lt8={sum(x["buy"]<8 for x in ds)} days_buyable_eq0={sum(x["buy"]==0 for x in ds)}')
# 封板集中: 最多封板的前10日占全部封板比例
top10 = sorted(ds, key=lambda x: -x['sealed'])[:10]
tot_sealed = sum(x['sealed'] for x in ds)
print(f'DAY849 top10_sealed_days_share={f4(sum(x["sealed"] for x in top10)/tot_sealed)} '
      f'top10={[(days[x["e"]], x["sealed"], x["n"]) for x in top10]}')

def bite(name, rets):
    r = np.array([x for x in rets if np.isfinite(x)])
    print(f'BITE849 {name} n={len(r)} mean_net0.5={f4(r.mean() if len(r) else np.nan)} '
          f'median={f4(np.median(r) if len(r) else np.nan)} win={f4(np.mean(r>0) if len(r) else np.nan)}')
buyrows = [r for r in rows if r['buyable']]
bite('buyable', [r['ret_net'] for r in buyrows])
bite('sealed_lu_hypothetical_not_executable', [r['ret_net'] for r in rows if r['sealed']])
bite('sealed_oneword_hypothetical', [r['ret_net'] for r in rows if r['sealed'] and r['ow']])
bite('sealed_nononeword_hypothetical', [r['ret_net'] for r in rows if r['sealed'] and not r['ow']])
bite('residual_halt_inelig_hypothetical', [r['ret_net'] for r in rows if r['halt'] or r['inelig']])
sell = [r for r in buyrows if r['defer'] is not None]
print(f'SELL849 buyable_sell_n={len(sell)} deferred={sum(r["defer"]>0 for r in sell)} '
      f'defer_rate={f4(np.mean([r["defer"]>0 for r in sell]))} pending={len(buyrows)-len(sell)}')

# ---- L3 组合层: 基线(补位) / 不补位压力 / 封板买入反事实 ----
def cold_run(mode='replace', mask_=None, start='2021-01-04', end='2026-11-30', nsim=30):
    """mode: replace=773基线(候选已剔封板); noreplace=候选含封板, 选中封板不补位;
    buysealed=候选含封板且按封板价买入(不可执行反事实)."""
    mask_ = mask if mask_ is None else mask_
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        if mode == 'replace':
            idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        else:
            idx = np.where(mask_[t-1] & traded[t] & elig[t])[0]   # 含封板(elig不含luS排除)
        if len(idx): cands[t] = idx
    costs = (0.0025, 0.005, 0.01); fin = np.zeros((nsim, 3)); mdd = np.zeros((nsim, 3))
    curves = []; stats_ = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8
        eq = np.zeros((e-s+1, 3)); npick = 0; ndefer = 0
        slot_offered = 0; slot_filled = 0; sealed_picked = 0; unfilled_days = 0
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    if t > exd[j]: ndefer += 1
                    cap[j] *= (P[t, i]/P[ent[j], i]-np.array(costs)); hold[j] = -1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    slot_offered += len(free)
                    cl = [i for i in cands[t] if i not in set(h for h in hold if h >= 0)]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    filled_today = 0
                    for j, i in zip(free, pick):
                        i = int(i)
                        if mode == 'noreplace' and luS[t, i]:
                            sealed_picked += 1; continue      # 不补位, 槽当日空置
                        if mode == 'buysealed' and luS[t, i]:
                            sealed_picked += 1
                        hold[j] = i; ent[j] = t; exd[j] = t+10; npick += 1; filled_today += 1
                    slot_filled += filled_today
                    if filled_today < len(free): unfilled_days += 1
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; mdd[k] = (eq/np.maximum.accumulate(eq, 0)-1).min(0); curves.append(eq)
        stats_.append(dict(npick=npick, ndefer=ndefer, offered=slot_offered, filled=slot_filled,
                           sealed_picked=sealed_picked, unfilled_days=unfilled_days))
    return fin, mdd, np.array(curves), s, e, stats_

def csumm(fin, mdd, ci=1):
    return (f'med={np.median(fin[:,ci]):.4f} p10={np.percentile(fin[:,ci],10):.4f} '
            f'p90={np.percentile(fin[:,ci],90):.4f} mdd_med={np.median(mdd[:,ci]):.4f}')

res = {}
for mode in ('replace', 'noreplace', 'buysealed'):
    fin, mdd, cur, s, e, st = cold_run(mode=mode)
    res[mode] = (fin, mdd, cur, s, e, st)
    off = np.median([x['offered'] for x in st]); fil = np.median([x['filled'] for x in st])
    print(f'L3_849 mode={mode} costs med 0.25%={np.median(fin[:,0]):.4f} 0.5%={np.median(fin[:,1]):.4f} '
          f'1%={np.median(fin[:,2]):.4f} | {csumm(fin,mdd)} picks_med={np.median([x["npick"] for x in st]):.1f} '
          f'defer_exit_med={np.median([x["ndefer"] for x in st]):.1f} slot_offered_med={off:.1f} '
          f'slot_filled_med={fil:.1f} slot_fill_rate_med={f4(np.median([x["filled"]/x["offered"] for x in st]))} '
          f'sealed_picked_med={np.median([x["sealed_picked"] for x in st]):.1f} '
          f'unfilled_slot_days_med={np.median([x["unfilled_days"] for x in st]):.1f}')
fin, mdd, cur, s, e, st = res['replace']
for seg, kw in [('2021-23', dict(end='2023-12-29')), ('2024-26', dict(start='2024-01-02'))]:
    f_, m_, _, _, _, _ = cold_run(**kw); print(f'SEG849 {seg} 0.5% {csumm(f_,m_)}')
dts = np.array(days[s:e+1]); med = np.median(cur[:, :, 1], axis=0)
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dts])[0]; i0 = max(idx[0]-1, 0)
    print(f'YEAR849_CURVE {y} medcurve_ret={med[idx[-1]]/(med[i0] if y>2021 else 1.0)-1:.4f}')
lr = np.diff(np.log(med)); br = mret[s+1:e+1]; wk = {}
for i, dd in enumerate(dts[1:]):
    k = dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(k, [0., 0.]); wk[k][0] += lr[i]; wk[k][1] += br[i]
a = np.array([wk[k][0] for k in sorted(wk)]); bb = np.array([wk[k][1] for k in sorted(wk)])
tt, pp = stats.ttest_rel(a, bb)
print(f'WEEKLY849 n={len(a)} mean_excess={np.mean(a-bb):.4f} t={tt:.2f} p={pp:.4f} EW_terminal={np.exp(bb.sum()):.4f}')
fr, mr, _, _, _, _ = cold_run(mask_=elig)
print(f'CTRL849 random_gated_elig 0.5% {csumm(fr,mr)} diff_med={np.median(fin[:,1])-np.median(fr[:,1]):.4f}')
roll = []
for y in range(2022, 2027):
    f_, m_, _, _, _, _ = cold_run(start=f'{y}-01-01', end=f'{y}-12-31'); roll.append(np.median(f_[:, 1]))
    print(f'ROLL849 {y} med={roll[-1]:.4f}')
print(f'ROLL849 product2022-26={np.prod(roll):.4f} (pseudo-OOS, params full-sample)')
print('TRIALS849 zero new signal params, zero search; cold frozen 773/769/62; '
      'layers=L1 signal excl-sealed + L2 close-at-high proxy + L3 replace/noreplace/buysealed fixed modes')
print('NOTE849 paper only, no orders; close-auction queue/slippage unverified; sealed-buy hypothetical not executable')
print('DONE849')
