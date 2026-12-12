#!/usr/bin/env python3
"""908 902窄篮子候选池(纸面,只描述不立规则,trials=0).

对象:902冷门引擎入场日候选池大小逐年分布、<=4只频率逐年、
窄池(<=4)实际入场笔入场后收益构成.
引擎逐字沿用902(run.py)/897/869/864/858 cold_curves(候选mask[t-1]、
门above[t]同日收盘口径348错位已知、8槽持10日、入场t收盘、离场日
扣往返成本、30 seeds;锚终值2.5349/675笔/门关613),仅新增候选池
大小记录与逐笔交易记录,不改任何规则/参数/RNG消耗.
候选池口径(902 ENTRYPOOL同式,未剔除已持有):t in [S,E)且above[t]时
pool[t]=|mask[t-1] & traded[t] & ~luS[t] & elig[t]|;门关日无入场,
不计入池分布.窄池=pool<=4(902段58入场日2025-03-26 pool=4为触发例,
阈值由任务给定,非本项搜索所得).
逐笔收益(0.5%成本列,引擎cap口径):ret=P[exit_actual]/P[entry]-1-0.005,
P=cumprod(1+Rc),Rc为引擎收益(|R|>0.25置0);exit_actual为引擎实际离场日
(到期exd=t_entry+10且可交易非封跌停,否则顺延;窗口末E强制离场).
seed池化笔非独立(同日同票多seed重复计),另报distinct(entry,sym)口径.
零新参零搜索,不立规则.
"""
import os, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST908 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL908 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01])
print(f'WINDOW908 S={days[S]} E={days[E]} trading_days={E-S+1} analysis_days={E-S}')

# ---- 公共特征(902/897逐字) ----
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2); off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma20 = np.full(T, np.nan); _cs = np.cumsum(lvl)
ma20[19:] = (_cs[19:] - np.concatenate([[0], _cs[:-20]]))/20
above = lvl > ma20

# 候选池(902引擎cands同式;pool含已持有票,902 ENTRYPOOL口径)
cands = {}; pool = {}
for t in range(S, E):
    if above[t]:
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        pool[t] = idx
        if len(idx): cands[t] = idx

# ---- 冷门62引擎(902逐字)+逐笔交易记录(不耗RNG) ----
def cold_track(nsim=30):
    fin = np.zeros((nsim, 3)); curves = []; ntrs = []
    occ = np.zeros((nsim, E-S)); share = np.zeros((nsim, E-S))
    trades = []   # dict seed/sym/entry/exd_planned/exit_actual/pool_n
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8
        ent = [0]*8; exd = [0]*8; eq = np.zeros((E-S+1, 3)); ntr = 0
        for t in range(S, E+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == E):
                    cap[j] *= (P[t, i]/P[ent[j], i]-COSTS); hold[j] = -1; ntr += 1
                    trades.append(dict(seed=k, sym=syms[i], idx=int(i), entry=ent[j],
                                       exd=exd[j], exit=t, pool_n=len(pool[ent[j]])))
            if t < E and t in cands:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    cl = [i for i in cands[t] if i not in set(h for h in hold if h >= 0)]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-S] = v.sum(0)
            if t < E:
                held = [j for j in range(8) if hold[j] >= 0]
                occ[k, t-S] = len(held)
                share[k, t-S] = float(v[held, 1].sum()/eq[t-S, 1]) if held else 0.0
        fin[k] = eq[-1]; curves.append(eq); ntrs.append(ntr)
    return fin, np.array(curves), ntrs, occ, share, trades

fin, cur, ntr, occ, share, trades = cold_track()
med_curve = np.median(cur[:, :, 1], axis=0)
gate = above[S:E]
print(f'ANCHOR908 term_c0.250%={np.median(fin[:,0]):.4f} term_c0.500%={np.median(fin[:,1]):.4f} term_c1.000%={np.median(fin[:,2]):.4f} p10={np.percentile(fin[:,1],10):.4f} p90={np.percentile(fin[:,1],90):.4f} ntr_med={np.median(ntr):.0f} (902载3.1188/2.5349/1.6756 p10=2.1854 p90=2.9467,675笔)')
assert f'{np.median(fin[:,1]):.4f}' == '2.5349' and np.median(ntr) == 675
print(f'GATE908 analysis_days={E-S} open={int(gate.sum())} closed={int((~gate).sum())} share_closed_mean={share[:,~gate].mean():.4f} occ_closed_mean={occ[:,~gate].mean():.4f} share_open_mean={share[:,gate].mean():.4f} (902载613/1430,0.2628,2.1204)')
assert int((~gate).sum()) == 613
# 902 ENTRYPOOL锚:2025-03-26 pool=4四票;2024-04-01/02/03/09 pool=65/85/91/70
for dt, exp in (('2024-04-01', 65), ('2024-04-02', 85), ('2024-04-03', 91),
                ('2024-04-09', 70), ('2025-03-26', 4)):
    t = didx[dt]; got = len(pool[t]) if t in pool else -1
    print(f'ANCHORPOOL908 entry={dt} pool_n={got} pool902={exp} match={got == exp}')
    assert got == exp
t = didx['2025-03-26']
print(f'ANCHORPOOL908 entry=2025-03-26 syms={sorted(syms[i] for i in pool[t])} (902载sh600421/sh603001/sz002082/sz003030)')
assert sorted(syms[i] for i in pool[t]) == ['sh600421', 'sh603001', 'sz002082', 'sz003030']
print(f'TRADES908 total_seedpool={len(trades)} per_seed_min={min(ntr)} med={np.median(ntr):.0f} max={max(ntr)} distinct_entry_sym={len(set((x["entry"],x["sym"]) for x in trades))} distinct_entry_days={len(set(x["entry"] for x in trades))}')
for x in trades:
    x['ret05'] = float(P[x['exit'], x['idx']]/P[x['entry'], x['idx']]-1-COSTS[1])
    x['ret_gross'] = float(P[x['exit'], x['idx']]/P[x['entry'], x['idx']]-1)
    x['hold'] = x['exit']-x['entry']; x['delay'] = x['exit']-x['exd']

def q(x):
    x = np.asarray(x, float)
    if len(x) == 0: return 'n=0'
    return (f'n={len(x)} mean={x.mean():.6f} med={np.median(x):.6f} p10={np.percentile(x,10):.6f} '
            f'p25={np.percentile(x,25):.6f} p75={np.percentile(x,75):.6f} p90={np.percentile(x,90):.6f} '
            f'min={x.min():.6f} max={x.max():.6f}')
def qi(x):
    x = np.asarray(x, float)
    if len(x) == 0: return 'n=0'
    return (f'n={len(x)} mean={x.mean():.4f} med={np.median(x):.4f} p10={np.percentile(x,10):.4f} '
            f'p25={np.percentile(x,25):.4f} p75={np.percentile(x,75):.4f} p90={np.percentile(x,90):.4f} '
            f'min={x.min():.0f} max={x.max():.0f}')

# ---- 候选池大小逐年分布 + <=4频率 ----
pool_ts = sorted(pool)                       # 门开日(含pool=0)
pool_pos = [t for t in pool_ts if len(pool[t]) > 0]
print(f'POOL908 gate_open_days={len(pool_ts)} pool_pos_days={len(pool_pos)} pool_zero_days={len(pool_ts)-len(pool_pos)} analysis_days={E-S} gate_closed={E-S-len(pool_ts)}')
print(f'POOL908 all_pos {qi([len(pool[t]) for t in pool_pos])}')
print(f'POOL908 all_gateopen_incl_zero {qi([len(pool[t]) for t in pool_ts])}')
for lab, ts in (('all', pool_ts),):
    narrow = [t for t in ts if 0 < len(pool[t]) <= 4]
    print(f'NARROW908 {lab} narrow_days={len(narrow)} freq_of_poolpos={len(narrow)/len(pool_pos):.6f} freq_of_gateopen={len(narrow)/len(pool_ts):.6f} freq_of_analysis={len(narrow)/(E-S):.6f}')
for y in range(2021, 2027):
    ts = [t for t in pool_ts if days[t][:4] == str(y)]
    pos = [t for t in ts if len(pool[t]) > 0]
    narrow = [t for t in ts if 0 < len(pool[t]) <= 4]
    ntr_y = [x for x in trades if days[x['entry']][:4] == str(y)]
    ntr_n = [x for x in ntr_y if x['pool_n'] <= 4]
    print(f'YEAR908 year={y} gate_open={len(ts)} pool_pos={len(pos)} pool_zero={len(ts)-len(pos)} '
          f'pool_pos_dist {qi([len(pool[t]) for t in pos])} '
          f'narrow_days={len(narrow)} narrow_freq_poolpos={len(narrow)/len(pos) if pos else float("nan"):.6f} '
          f'narrow_freq_gateopen={len(narrow)/len(ts) if ts else float("nan"):.6f} '
          f'actual_entry_trades_seedpool={len(ntr_y)} narrow_entry_trades_seedpool={len(ntr_n)} '
          f'narrow_entry_days_actual={len(set(x["entry"] for x in ntr_n))}')
# 池大小分桶(全期,门开pool>0日;分桶仅描述,非搜索)
for lo, hi in ((1, 4), (5, 8), (9, 20), (21, 50), (51, 100), (101, 10**9)):
    ts = [t for t in pool_pos if lo <= len(pool[t]) <= hi]
    print(f'BUCKET908 pool_{lo}-{hi if hi < 10**9 else "inf"} days={len(ts)} share_poolpos={len(ts)/len(pool_pos):.6f} years={ {y: sum(1 for t in ts if days[t][:4]==str(y)) for y in range(2021,2027)} }')
# 窄池日逐日清单
narrow_ts = [t for t in pool_pos if len(pool[t]) <= 4]
for t in narrow_ts:
    ent_tr = [x for x in trades if x['entry'] == t]
    print(f'NARROWDAY908 date={days[t]} pool_n={len(pool[t])} syms={sorted(syms[i] for i in pool[t])} '
          f'actual_entry_trades_seedpool={len(ent_tr)} distinct_entered_syms={sorted(set(x["sym"] for x in ent_tr))} '
          f'seeds_entering={len(set(x["seed"] for x in ent_tr))}')

# ---- 窄池入场后收益构成(实际入场笔) ----
def retstat(lab, xs):
    if not xs:
        print(f'RET908 {lab} n=0'); return
    r = np.array([x['ret05'] for x in xs]); g = np.array([x['ret_gross'] for x in xs])
    print(f'RET908 {lab} n={len(xs)} ret05_mean={r.mean():.6f} med={np.median(r):.6f} '
          f'p10={np.percentile(r,10):.6f} p25={np.percentile(r,25):.6f} p75={np.percentile(r,75):.6f} '
          f'p90={np.percentile(r,90):.6f} min={r.min():.6f} max={r.max():.6f} '
          f'win_rate={float((r>0).mean()):.6f} n_win={int((r>0).sum())} n_loss={int((r<0).sum())} n_zero={int((r==0).sum())} '
          f'gross_mean={g.mean():.6f} gross_med={np.median(g):.6f} '
          f'hold_mean={np.mean([x["hold"] for x in xs]):.4f} hold_med={np.median([x["hold"] for x in xs]):.4f} '
          f'delay_gt0_n={sum(1 for x in xs if x["delay"]>0)} delay_max={max(x["delay"] for x in xs)} '
          f'distinct_entry_sym={len(set((x["entry"],x["sym"]) for x in xs))} distinct_entry_days={len(set(x["entry"] for x in xs))} '
          f'distinct_syms={len(set(x["sym"] for x in xs))}')
narrow_tr = [x for x in trades if x['pool_n'] <= 4]
wide_tr = [x for x in trades if x['pool_n'] > 4]
retstat('narrow_le4_seedpool', narrow_tr)
retstat('wide_gt4_seedpool_ref', wide_tr)
retstat('all_seedpool', trades)
for pn in sorted(set(x['pool_n'] for x in narrow_tr)):
    retstat(f'narrow_pool_eq{pn}_seedpool', [x for x in narrow_tr if x['pool_n'] == pn])
for y in range(2021, 2027):
    retstat(f'narrow_year{y}_seedpool', [x for x in narrow_tr if days[x['entry']][:4] == str(y)])
# distinct(entry,sym)口径:同日同票多seed只计一笔(收益同票同入场,离场日可因顺延/槽位同?逐笔exit可不同,取distinct(entry,sym,exit))
seen = {}
for x in narrow_tr: seen.setdefault((x['entry'], x['sym'], x['exit']), x)
retstat('narrow_le4_distinct_entry_sym_exit', list(seen.values()))
seen2 = {}
for x in wide_tr: seen2.setdefault((x['entry'], x['sym'], x['exit']), x)
retstat('wide_gt4_distinct_entry_sym_exit_ref', list(seen2.values()))
# 窄池逐笔清单(seed池化)
for x in sorted(narrow_tr, key=lambda z: (z['entry'], z['seed'], z['sym'])):
    print(f'NARROWTRADE908 entry={days[x["entry"]]} pool_n={x["pool_n"]} seed={x["seed"]} sym={x["sym"]} '
          f'planned_exit={days[x["exd"]]} exit_actual={days[x["exit"]]} hold={x["hold"]} delay={x["delay"]} '
          f'ret_gross={x["ret_gross"]:.6f} ret05={x["ret05"]:.6f}')
# 窄池日候选全票前向(未入场票亦计,描述候选本身;离场口径同引擎计划exd顺延规则逐票模拟)
def fwd_ret(t, i):
    exd = t+10; x = exd
    while x < E and not (traded[x, i] and not dnS[x, i]): x += 1
    x = min(x, E)
    return float(P[x, i]/P[t, i]-1-COSTS[1]), x
cand_rows = []
for t in narrow_ts:
    for i in pool[t]:
        r, x = fwd_ret(t, int(i))
        cand_rows.append(dict(entry=t, sym=syms[i], exit=x, ret05=r, pool_n=len(pool[t]),
                              entered_any=any(z['entry'] == t and z['sym'] == syms[i] for z in trades)))
if cand_rows:
    r = np.array([z['ret05'] for z in cand_rows])
    print(f'CAND908 narrow_candidates_all n={len(cand_rows)} ret05_mean={r.mean():.6f} med={np.median(r):.6f} '
          f'win_rate={float((r>0).mean()):.6f} min={r.min():.6f} max={r.max():.6f} '
          f'entered_any_n={sum(z["entered_any"] for z in cand_rows)} not_entered_n={sum(not z["entered_any"] for z in cand_rows)}')
    for z in cand_rows:
        print(f'CAND908 entry={days[z["entry"]]} pool_n={z["pool_n"]} sym={z["sym"]} exit_sim={days[z["exit"]]} ret05={z["ret05"]:.6f} entered_any={int(z["entered_any"])}')
# P2辅助(902同口径)
dts = days[S:E+1]
i23 = max(i for i, x in enumerate(dts) if x <= '2023-12-29'); i24 = min(i for i, x in enumerate(dts) if x >= '2024-01-02')
yr = {}
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
    yr[y] = round(float(med_curve[idx[-1]]/(med_curve[idx[0]-1] if idx[0] > 0 else 1.0)-1), 4)
mdd = float((med_curve/np.maximum.accumulate(med_curve)-1).min())
print(f'LINE908 mdd_medcurve={mdd:.4f} seg21-23={med_curve[i23]/med_curve[0]:.4f} seg24-26={med_curve[-1]/med_curve[i24-1]:.4f} yr_ret={yr} (902载-0.1956/1.1748/2.1578)')
print('TRIALS908 trials=0 零新参零参数搜索;窄池阈值<=4由任务给定(902段58例),分桶仅描述;只描述不立规则')
print('NOTE908 paper only;pool=门开日mask[t-1]&traded[t]&~luS[t]&elig[t]只数(未剔已持有,902 ENTRYPOOL口径),门关日不计池分布;ret05=P[exit_actual]/P[entry]-1-0.005(引擎Rc口径,|R|>0.25置0),exit_actual含顺延与E强制离场;seed池化非独立,distinct口径另报;门above[t]同日收盘口径(348错位已知,lag1差未核实);滑点未核实;宽池仅作构成参照不立规则')
print('DONE908')
